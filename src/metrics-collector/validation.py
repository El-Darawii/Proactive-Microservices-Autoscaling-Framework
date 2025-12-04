#!/usr/bin/env python3
"""
Metrics validation module for data quality checks.
Includes schema validation, range checking, and anomaly detection.
"""

import json
import statistics
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from collections import defaultdict


@dataclass
class ValidationIssue:
    """Record of a validation issue found"""
    record_index: int
    record_timestamp: str
    service: str
    issue_type: str  # "schema", "range", "anomaly"
    field_name: str
    field_value: Any
    message: str
    severity: str  # "error", "warning"


@dataclass
class ValidationReport:
    """Summary of validation process"""
    total_records: int
    valid_records: int
    issues_found: int
    errors: int
    warnings: int
    issues: List[ValidationIssue]
    per_service_stats: Dict[str, Dict[str, Any]]


class MetricsValidator:
    """
    Validates metrics records for data quality issues.
    Checks schema compliance, value ranges, and statistical anomalies.
    """

    # Expected schema
    REQUIRED_FIELDS = {
        'timestamp': str,
        'service': str,
        'rps': (int, float),
        'latency_p50_ms': (int, float),
        'latency_p95_ms': (int, float),
        'latency_p99_ms': (int, float),
        'latency_mean_ms': (int, float),
        'error_rate': (int, float),
        'success_rate': (int, float),
        'cpu_percent': (int, float),
        'memory_mb': (int, float),
        'memory_utilization_percent': (int, float),
        'active_connections': (int, float),
        'queue_depth': (int, float),
        'replica_count': (int, float),
        'thread_count': (int, float),
    }

    # Value range constraints
    VALUE_RANGES = {
        'rps': (0, 100000),
        'latency_p50_ms': (0, 60000),
        'latency_p95_ms': (0, 60000),
        'latency_p99_ms': (0, 60000),
        'latency_mean_ms': (0, 60000),
        'error_rate': (0, 100),
        'success_rate': (0, 100),
        'cpu_percent': (0, 300),  # Can exceed 100% in multi-core
        'memory_mb': (0, 100000),
        'memory_utilization_percent': (0, 150),  # Allow some overcommit
        'active_connections': (0, 10000),
        'queue_depth': (0, 100000),
        'replica_count': (0, 1000),
        'thread_count': (0, 10000),
    }

    # Services that should exist
    VALID_SERVICES = {
        'cart', 'checkout', 'frontend', 'product-catalog',
        'recommendation', 'payment', 'shipping', 'currency',
        'email', 'ad', 'accounting', 'fraud-detection'
    }

    def __init__(self, use_anomaly_detection: bool = True):
        """
        Initialize validator.
        
        Args:
            use_anomaly_detection: Whether to perform statistical anomaly detection
        """
        self.use_anomaly_detection = use_anomaly_detection
        self.per_service_values = defaultdict(lambda: defaultdict(list))

    def validate_schema(self, record: Dict[str, Any], index: int) -> List[ValidationIssue]:
        """
        Validate record schema compliance.
        
        Args:
            record: Metrics record
            index: Record index
            
        Returns:
            List of validation issues found
        """
        issues = []
        timestamp = record.get('timestamp', '')
        service = record.get('service', '')

        # Check required fields
        for field_name, field_type in self.REQUIRED_FIELDS.items():
            if field_name not in record:
                issues.append(
                    ValidationIssue(
                        record_index=index,
                        record_timestamp=timestamp,
                        service=service,
                        issue_type='schema',
                        field_name=field_name,
                        field_value=None,
                        message=f"Missing required field: {field_name}",
                        severity='error'
                    )
                )
            else:
                value = record[field_name]
                # Check type
                if isinstance(field_type, tuple):
                    if not isinstance(value, field_type):
                        issues.append(
                            ValidationIssue(
                                record_index=index,
                                record_timestamp=timestamp,
                                service=service,
                                issue_type='schema',
                                field_name=field_name,
                                field_value=value,
                                message=f"Invalid type for {field_name}: expected {field_type}, got {type(value).__name__}",
                                severity='error'
                            )
                        )
                else:
                    if not isinstance(value, field_type):
                        issues.append(
                            ValidationIssue(
                                record_index=index,
                                record_timestamp=timestamp,
                                service=service,
                                issue_type='schema',
                                field_name=field_name,
                                field_value=value,
                                message=f"Invalid type for {field_name}: expected {field_type.__name__}, got {type(value).__name__}",
                                severity='error'
                            )
                        )

        # Validate timestamp format
        if timestamp:
            if not self._is_valid_timestamp(timestamp):
                issues.append(
                    ValidationIssue(
                        record_index=index,
                        record_timestamp=timestamp,
                        service=service,
                        issue_type='schema',
                        field_name='timestamp',
                        field_value=timestamp,
                        message="Invalid timestamp format (expected ISO 8601)",
                        severity='error'
                    )
                )

        # Validate service name
        if service and service not in self.VALID_SERVICES:
            issues.append(
                ValidationIssue(
                    record_index=index,
                    record_timestamp=timestamp,
                    service=service,
                    issue_type='schema',
                    field_name='service',
                    field_value=service,
                    message=f"Unknown service: {service}",
                    severity='warning'
                )
            )

        return issues

    def check_value_ranges(self, record: Dict[str, Any], index: int) -> List[ValidationIssue]:
        """
        Check if metric values are within acceptable ranges.
        
        Args:
            record: Metrics record
            index: Record index
            
        Returns:
            List of validation issues found
        """
        issues = []
        timestamp = record.get('timestamp', '')
        service = record.get('service', '')

        for field_name, (min_val, max_val) in self.VALUE_RANGES.items():
            if field_name in record:
                value = record[field_name]
                if isinstance(value, (int, float)):
                    if value < min_val or value > max_val:
                        issues.append(
                            ValidationIssue(
                                record_index=index,
                                record_timestamp=timestamp,
                                service=service,
                                issue_type='range',
                                field_name=field_name,
                                field_value=value,
                                message=f"{field_name} out of range: {value} (expected {min_val}-{max_val})",
                                severity='warning'
                            )
                        )

        # Cross-field validation: error_rate + success_rate should ~= 100
        error_rate = record.get('error_rate', 0)
        success_rate = record.get('success_rate', 0)
        if isinstance(error_rate, (int, float)) and isinstance(success_rate, (int, float)):
            if abs((error_rate + success_rate) - 100) > 1:  # Allow 1% tolerance
                issues.append(
                    ValidationIssue(
                        record_index=index,
                        record_timestamp=timestamp,
                        service=service,
                        issue_type='range',
                        field_name='error_rate + success_rate',
                        field_value=error_rate + success_rate,
                        message=f"Error rate + success rate = {error_rate + success_rate}%, expected ~100%",
                        severity='warning'
                    )
                )

        # Latency ordering: p50 <= p95 <= p99 <= mean should generally hold
        latencies = {
            'p50': record.get('latency_p50_ms', 0),
            'p95': record.get('latency_p95_ms', 0),
            'p99': record.get('latency_p99_ms', 0),
        }
        if all(isinstance(v, (int, float)) for v in latencies.values()):
            if not (latencies['p50'] <= latencies['p95'] <= latencies['p99']):
                issues.append(
                    ValidationIssue(
                        record_index=index,
                        record_timestamp=timestamp,
                        service=service,
                        issue_type='range',
                        field_name='latency_percentiles',
                        field_value=f"p50={latencies['p50']}, p95={latencies['p95']}, p99={latencies['p99']}",
                        message="Latency percentiles not in expected order (p50 <= p95 <= p99)",
                        severity='warning'
                    )
                )

        return issues

    def collect_per_service_metrics(self, record: Dict[str, Any]):
        """Collect metric values for later anomaly detection."""
        service = record.get('service', 'unknown')
        for field_name in self.VALUE_RANGES.keys():
            if field_name in record:
                value = record[field_name]
                if isinstance(value, (int, float)):
                    self.per_service_values[service][field_name].append(value)

    def detect_anomalies(
        self, 
        record: Dict[str, Any], 
        index: int,
        z_threshold: float = 3.0
    ) -> List[ValidationIssue]:
        """
        Detect statistical anomalies using Z-score method.
        
        Args:
            record: Metrics record
            index: Record index
            z_threshold: Z-score threshold for anomaly detection
            
        Returns:
            List of validation issues found
        """
        if not self.use_anomaly_detection:
            return []

        issues = []
        timestamp = record.get('timestamp', '')
        service = record.get('service', '')

        # Need at least 30 samples for reliable Z-score calculation
        if service not in self.per_service_values:
            return []

        service_metrics = self.per_service_values[service]
        
        for field_name in self.VALUE_RANGES.keys():
            if field_name not in record or field_name not in service_metrics:
                continue

            values = service_metrics[field_name]
            if len(values) < 30:  # Need sufficient history
                continue

            value = record[field_name]
            if not isinstance(value, (int, float)):
                continue

            # Calculate Z-score
            try:
                mean = statistics.mean(values)
                stdev = statistics.stdev(values)
                if stdev > 0:
                    z_score = abs((value - mean) / stdev)
                    if z_score > z_threshold:
                        issues.append(
                            ValidationIssue(
                                record_index=index,
                                record_timestamp=timestamp,
                                service=service,
                                issue_type='anomaly',
                                field_name=field_name,
                                field_value=value,
                                message=f"{field_name} is anomalous (Z-score: {z_score:.2f}, mean: {mean:.2f}, stdev: {stdev:.2f})",
                                severity='warning'
                            )
                        )
            except (statistics.StatisticsError, ZeroDivisionError):
                pass

        return issues

    def comprehensive_validation(
        self, 
        records: List[Dict[str, Any]],
        detect_anomalies: bool = True
    ) -> ValidationReport:
        """
        Perform comprehensive validation on all records.
        
        Args:
            records: List of metrics records
            detect_anomalies: Whether to perform anomaly detection
            
        Returns:
            ValidationReport with full details
        """
        issues = []
        self.per_service_values = defaultdict(lambda: defaultdict(list))

        # First pass: collect metrics and validate schema/ranges
        for idx, record in enumerate(records):
            self.collect_per_service_metrics(record)
            issues.extend(self.validate_schema(record, idx))
            issues.extend(self.check_value_ranges(record, idx))

        # Second pass: anomaly detection (needs statistics from first pass)
        if detect_anomalies and self.use_anomaly_detection:
            for idx, record in enumerate(records):
                issues.extend(self.detect_anomalies(record, idx))

        # Compute per-service statistics
        per_service_stats = {}
        for service, metrics_dict in self.per_service_values.items():
            service_stats = {}
            for metric_name, values in metrics_dict.items():
                if values:
                    service_stats[metric_name] = {
                        'count': len(values),
                        'mean': round(statistics.mean(values), 2),
                        'min': round(min(values), 2),
                        'max': round(max(values), 2),
                    }
                    if len(values) > 1:
                        service_stats[metric_name]['stdev'] = round(statistics.stdev(values), 2)
            per_service_stats[service] = service_stats

        # Create report
        error_count = len([i for i in issues if i.severity == 'error'])
        warning_count = len([i for i in issues if i.severity == 'warning'])
        valid_count = len(records) - len(set(i.record_index for i in issues if i.severity == 'error'))

        return ValidationReport(
            total_records=len(records),
            valid_records=valid_count,
            issues_found=len(issues),
            errors=error_count,
            warnings=warning_count,
            issues=issues,
            per_service_stats=per_service_stats
        )

    def _is_valid_timestamp(self, timestamp: str) -> bool:
        """Check if timestamp is in valid ISO 8601 format."""
        try:
            # Basic format check: should end with Z and contain T
            if not timestamp.endswith('Z') or 'T' not in timestamp:
                return False
            # Try parsing
            from datetime import datetime
            datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            return True
        except (ValueError, TypeError):
            return False

    def write_validation_report(self, report: ValidationReport, output_file: str):
        """Write validation report to JSON file."""
        report_dict = {
            'total_records': report.total_records,
            'valid_records': report.valid_records,
            'issues_found': report.issues_found,
            'errors': report.errors,
            'warnings': report.warnings,
            'issues': [
                {
                    'record_index': i.record_index,
                    'record_timestamp': i.record_timestamp,
                    'service': i.service,
                    'issue_type': i.issue_type,
                    'field_name': i.field_name,
                    'field_value': i.field_value,
                    'message': i.message,
                    'severity': i.severity,
                }
                for i in report.issues
            ],
            'per_service_stats': report.per_service_stats,
        }
        
        with open(output_file, 'w') as f:
            json.dump(report_dict, f, indent=2)
