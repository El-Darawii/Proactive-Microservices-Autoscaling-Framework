#!/usr/bin/env python3
"""
Session comparison and analysis module for cross-session metrics validation.
Detects inconsistencies and anomalies across multiple load test runs.
"""

import json
import statistics
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from collections import defaultdict


@dataclass
class ServiceDistribution:
    """Statistical distribution of a metric across a session"""
    service: str
    metric_name: str
    count: int
    mean: float
    median: float
    min: float
    max: float
    stdev: float


@dataclass
class SessionStats:
    """Statistics for a single session"""
    session_name: str
    total_records: int
    services_present: set
    records_per_service: Dict[str, int]
    metric_distributions: Dict[str, Dict[str, ServiceDistribution]]


@dataclass
class CrossSessionComparison:
    """Comparison of metrics across sessions"""
    session_names: List[str]
    services_common: set
    services_unique_per_session: Dict[str, set]
    consistency_issues: List[Dict[str, Any]]
    divergence_analysis: Dict[str, Dict[str, float]]


class SessionComparator:
    """
    Compares metrics across multiple sessions to ensure consistency.
    Detects when metrics diverge significantly between load test runs.
    """

    def __init__(self, divergence_threshold: float = 20.0):
        """
        Initialize comparator.
        
        Args:
            divergence_threshold: Percentage threshold for metric divergence alerts
        """
        self.divergence_threshold = divergence_threshold
        self.sessions = {}
        self.session_stats = {}

    def load_session(self, session_name: str, file_path: str):
        """
        Load a metrics session from JSONL file.
        
        Args:
            session_name: Label for this session
            file_path: Path to JSONL metrics file
        """
        records = []
        with open(file_path, 'r') as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))
        
        self.sessions[session_name] = records
        self._compute_session_stats(session_name, records)

    def _compute_session_stats(self, session_name: str, records: List[Dict[str, Any]]):
        """Compute statistics for a session."""
        per_service_records = defaultdict(list)
        per_service_metrics = defaultdict(lambda: defaultdict(list))

        for record in records:
            service = record.get('service', 'unknown')
            per_service_records[service].append(record)
            
            # Collect metric values
            for key, value in record.items():
                if key not in ['timestamp', 'service'] and isinstance(value, (int, float)):
                    per_service_metrics[service][key].append(value)

        # Compute distributions
        metric_distributions = {}
        for service, metrics_dict in per_service_metrics.items():
            service_dists = {}
            for metric_name, values in metrics_dict.items():
                if values:
                    sorted_values = sorted(values)
                    median = (
                        sorted_values[len(values) // 2]
                        if len(values) % 2 == 1
                        else (sorted_values[len(values) // 2 - 1] + sorted_values[len(values) // 2]) / 2
                    )
                    
                    stdev = 0.0
                    if len(values) > 1:
                        try:
                            stdev = statistics.stdev(values)
                        except statistics.StatisticsError:
                            stdev = 0.0
                    
                    service_dists[metric_name] = ServiceDistribution(
                        service=service,
                        metric_name=metric_name,
                        count=len(values),
                        mean=round(statistics.mean(values), 2),
                        median=round(median, 2),
                        min=round(min(values), 2),
                        max=round(max(values), 2),
                        stdev=round(stdev, 2),
                    )
            metric_distributions[service] = service_dists

        self.session_stats[session_name] = SessionStats(
            session_name=session_name,
            total_records=len(records),
            services_present=set(per_service_records.keys()),
            records_per_service=dict(
                (s, len(r)) for s, r in per_service_records.items()
            ),
            metric_distributions=metric_distributions,
        )

    def compare_distributions(
        self, 
        session_names: List[str],
        metric_name: str,
        service: str
    ) -> Dict[str, Any]:
        """
        Compare a metric distribution across sessions.
        
        Args:
            session_names: List of session names to compare
            metric_name: Name of metric to compare
            service: Service to compare
            
        Returns:
            Comparison result with divergence info
        """
        distributions = {}
        for session_name in session_names:
            if session_name in self.session_stats:
                stats = self.session_stats[session_name]
                if service in stats.metric_distributions:
                    if metric_name in stats.metric_distributions[service]:
                        distributions[session_name] = stats.metric_distributions[service][metric_name]

        if len(distributions) < 2:
            return {'status': 'insufficient_data'}

        # Compute divergence
        means = [d.mean for d in distributions.values()]
        mean_of_means = statistics.mean(means)
        
        divergences = {}
        for session_name, dist in distributions.items():
            if mean_of_means > 0:
                divergence_pct = abs(dist.mean - mean_of_means) / mean_of_means * 100
                divergences[session_name] = round(divergence_pct, 2)

        # Check if divergence exceeds threshold
        max_divergence = max(divergences.values()) if divergences else 0
        has_issue = max_divergence > self.divergence_threshold

        return {
            'status': 'ok' if not has_issue else 'divergence_detected',
            'metric': metric_name,
            'service': service,
            'distributions': {
                s: {
                    'mean': d.mean,
                    'median': d.median,
                    'min': d.min,
                    'max': d.max,
                    'stdev': d.stdev,
                    'count': d.count,
                }
                for s, d in distributions.items()
            },
            'divergences': divergences,
            'threshold': self.divergence_threshold,
        }

    def detect_session_anomalies(self, session_names: List[str]) -> List[Dict[str, Any]]:
        """
        Detect anomalies in metrics across sessions.
        
        Args:
            session_names: List of session names to compare
            
        Returns:
            List of anomaly findings
        """
        anomalies = []

        # Check for missing services
        all_services = set()
        for session_name in session_names:
            if session_name in self.session_stats:
                all_services.update(self.session_stats[session_name].services_present)

        for service in all_services:
            missing_in = []
            for session_name in session_names:
                if session_name in self.session_stats:
                    if service not in self.session_stats[session_name].services_present:
                        missing_in.append(session_name)
            
            if missing_in:
                anomalies.append({
                    'type': 'missing_service',
                    'service': service,
                    'missing_in_sessions': missing_in,
                    'severity': 'warning',
                })

        # Check for record count discrepancies
        record_counts = {}
        for session_name in session_names:
            if session_name in self.session_stats:
                record_counts[session_name] = self.session_stats[session_name].total_records

        if record_counts:
            avg_count = statistics.mean(record_counts.values())
            for session_name, count in record_counts.items():
                if avg_count > 0:
                    divergence_pct = abs(count - avg_count) / avg_count * 100
                    if divergence_pct > 30:  # 30% variance in record counts
                        anomalies.append({
                            'type': 'record_count_divergence',
                            'session': session_name,
                            'count': count,
                            'average': round(avg_count, 0),
                            'divergence_pct': round(divergence_pct, 2),
                            'severity': 'warning',
                        })

        # Check per-service record distribution
        for service in all_services:
            service_counts = {}
            for session_name in session_names:
                if session_name in self.session_stats:
                    stats = self.session_stats[session_name]
                    service_counts[session_name] = stats.records_per_service.get(service, 0)

            if service_counts and any(c > 0 for c in service_counts.values()):
                non_zero_counts = [c for c in service_counts.values() if c > 0]
                if non_zero_counts:
                    avg_count = statistics.mean(non_zero_counts)
                    for session_name, count in service_counts.items():
                        if count > 0 and avg_count > 0:
                            divergence_pct = abs(count - avg_count) / avg_count * 100
                            if divergence_pct > 40:
                                anomalies.append({
                                    'type': 'service_record_divergence',
                                    'service': service,
                                    'session': session_name,
                                    'count': count,
                                    'average': round(avg_count, 0),
                                    'divergence_pct': round(divergence_pct, 2),
                                    'severity': 'warning',
                                })

        return anomalies

    def compare_sessions(self, session_names: List[str]) -> CrossSessionComparison:
        """
        Perform comprehensive comparison across sessions.
        
        Args:
            session_names: List of session names to compare
            
        Returns:
            CrossSessionComparison with full analysis
        """
        # Find common and unique services
        all_services_per_session = {
            s: self.session_stats[s].services_present
            for s in session_names
            if s in self.session_stats
        }

        if not all_services_per_session:
            raise ValueError("No valid sessions to compare")

        services_common = set.intersection(*all_services_per_session.values())
        services_unique = {}
        for service_list in all_services_per_session.values():
            for service in service_list:
                if service not in services_common:
                    if service not in services_unique:
                        services_unique[service] = []
        
        for session_name, services in all_services_per_session.items():
            for service in services:
                if service not in services_common:
                    if service not in services_unique:
                        services_unique[service] = []
                    services_unique[service].append(session_name)

        # Analyze divergence for common metrics
        divergence_analysis = {}
        for service in services_common:
            divergence_analysis[service] = {}
            
            # Get metric names from first session
            first_session = None
            for session_name in session_names:
                if session_name in self.session_stats:
                    stats = self.session_stats[session_name]
                    if service in stats.metric_distributions:
                        first_session = session_name
                        break
            
            if first_session:
                metric_names = list(
                    self.session_stats[first_session].metric_distributions[service].keys()
                )
                
                for metric_name in metric_names:
                    comparison = self.compare_distributions(
                        session_names, metric_name, service
                    )
                    if comparison['status'] != 'insufficient_data':
                        max_divergence = max(comparison['divergences'].values())
                        divergence_analysis[service][metric_name] = max_divergence

        # Detect anomalies
        anomalies = self.detect_session_anomalies(session_names)

        return CrossSessionComparison(
            session_names=session_names,
            services_common=services_common,
            services_unique_per_session=services_unique,
            consistency_issues=anomalies,
            divergence_analysis=divergence_analysis,
        )

    def generate_cross_session_report(
        self, 
        session_names: List[str],
        output_file: str
    ):
        """
        Generate comprehensive cross-session analysis report.
        
        Args:
            session_names: List of session names to compare
            output_file: Path to output JSON report
        """
        comparison = self.compare_sessions(session_names)

        # Build report
        report = {
            'session_names': comparison.session_names,
            'session_overview': {},
            'services_common': list(comparison.services_common),
            'services_unique_per_session': {
                s: list(services) for s, services in comparison.services_unique_per_session.items()
            },
            'consistency_issues': comparison.consistency_issues,
            'divergence_analysis': comparison.divergence_analysis,
        }

        # Add per-session overview
        for session_name in session_names:
            if session_name in self.session_stats:
                stats = self.session_stats[session_name]
                report['session_overview'][session_name] = {
                    'total_records': stats.total_records,
                    'services_present': list(stats.services_present),
                    'records_per_service': stats.records_per_service,
                }

        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2)

    def get_session_summary(self, session_name: str) -> Dict[str, Any]:
        """Get summary statistics for a single session."""
        if session_name not in self.session_stats:
            return {}

        stats = self.session_stats[session_name]
        return {
            'session_name': session_name,
            'total_records': stats.total_records,
            'services': list(stats.services_present),
            'records_per_service': stats.records_per_service,
        }
