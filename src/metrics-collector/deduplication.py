#!/usr/bin/env python3
"""
Metrics deduplication module for detecting and removing duplicate records.
Supports both exact and logical duplicates based on configurable tolerance.
"""

import hashlib
import json
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass


@dataclass
class DuplicateRecord:
    """Record of a duplicate and why it was flagged"""
    original_timestamp: str
    original_index: int
    duplicate_timestamp: str
    duplicate_index: int
    hash_value: str
    reason: str  # "exact" or "logical"
    metric_delta: Optional[Dict[str, float]] = None  # Differences for logical duplicates


@dataclass
class DeduplicationReport:
    """Summary of deduplication process"""
    total_records: int
    unique_records: int
    exact_duplicates_removed: int
    logical_duplicates_removed: int
    duplicates: List[DuplicateRecord]
    fingerprint_config: Dict[str, int]


class MetricsDeduplicator:
    """
    Detects and removes duplicate metrics records from JSONL files.
    Uses composite hashing with configurable metric precision.
    """

    def __init__(self, tolerance: Optional[Dict[str, float]] = None):
        """
        Initialize deduplicator.
        
        Args:
            tolerance: Dict of metric names to tolerance percentages for logical duplicates.
                      Default: None (exact duplicates only)
        """
        self.tolerance = tolerance or {}
        
        # Default fingerprint precision (decimal places)
        self.fingerprint_config = {
            'rps': 0,                                # Whole number
            'latency_p50_ms': 1,
            'latency_p95_ms': 1,
            'latency_p99_ms': 1,
            'latency_mean_ms': 1,
            'error_rate': 1,
            'success_rate': 1,
            'cpu_percent': 1,
            'memory_mb': 1,
            'memory_utilization_percent': 1,
            'active_connections': 0,
            'queue_depth': 0,
            'replica_count': 0,
            'thread_count': 0,
        }

    def compute_record_hash(self, record: Dict[str, Any], use_full_precision: bool = False) -> str:
        """
        Compute hash of a metrics record using timestamp, service, and metric fingerprint.
        
        Args:
            record: Metrics record dictionary
            use_full_precision: If True, use full values; if False, use rounded fingerprint
            
        Returns:
            Hex hash string
        """
        timestamp = record.get('timestamp', '')
        service = record.get('service', '')
        
        if use_full_precision:
            # Exact duplicate detection: use all field values
            fingerprint_data = self._create_exact_fingerprint(record)
        else:
            # Logical duplicate detection: use rounded values
            fingerprint_data = self._create_rounded_fingerprint(record)
        
        composite_key = f"{timestamp}:{service}:{fingerprint_data}"
        return hashlib.sha256(composite_key.encode()).hexdigest()

    def _create_exact_fingerprint(self, record: Dict[str, Any]) -> str:
        """Create fingerprint using exact values for exact duplicate detection."""
        # Use all metrics in order for exact matching
        metric_values = []
        for key in sorted(record.keys()):
            if key not in ['timestamp', 'service']:
                value = record[key]
                metric_values.append(str(value))
        
        return '|'.join(metric_values)

    def _create_rounded_fingerprint(self, record: Dict[str, Any]) -> str:
        """Create fingerprint using rounded values for logical duplicate detection."""
        metric_values = []
        for metric_name in sorted(self.fingerprint_config.keys()):
            if metric_name in record:
                value = record[metric_name]
                precision = self.fingerprint_config[metric_name]
                
                if isinstance(value, (int, float)):
                    rounded = round(value, precision)
                    metric_values.append(str(rounded))
        
        return '|'.join(metric_values)

    def identify_exact_duplicates(self, records: List[Dict[str, Any]]) -> Dict[str, List[int]]:
        """
        Identify exact duplicates (identical records).
        
        Args:
            records: List of metrics records
            
        Returns:
            Dict mapping hash -> list of record indices with that hash
        """
        hash_map = {}
        for idx, record in enumerate(records):
            hash_val = self.compute_record_hash(record, use_full_precision=True)
            if hash_val not in hash_map:
                hash_map[hash_val] = []
            hash_map[hash_val].append(idx)
        
        # Return only hashes with duplicates
        return {h: indices for h, indices in hash_map.items() if len(indices) > 1}

    def identify_logical_duplicates(
        self, 
        records: List[Dict[str, Any]], 
        tolerance: Optional[Dict[str, float]] = None
    ) -> Dict[str, List[int]]:
        """
        Identify logical duplicates (same timestamp + service + similar metrics).
        
        Args:
            records: List of metrics records
            tolerance: Dict of metric names to tolerance percentages
            
        Returns:
            Dict mapping hash -> list of record indices with that hash
        """
        use_tolerance = tolerance or self.tolerance
        
        if not use_tolerance:
            # No tolerance configured, just use rounded fingerprint
            hash_map = {}
            for idx, record in enumerate(records):
                hash_val = self.compute_record_hash(record, use_full_precision=False)
                if hash_val not in hash_map:
                    hash_map[hash_val] = []
                hash_map[hash_val].append(idx)
        else:
            # Tolerance-based matching
            hash_map = {}
            for idx, record in enumerate(records):
                hash_val = self.compute_record_hash(record, use_full_precision=False)
                
                # Check if similar record already exists
                found_match = False
                for existing_hash, indices in hash_map.items():
                    if self._records_within_tolerance(
                        records[indices[0]], record, use_tolerance
                    ):
                        indices.append(idx)
                        found_match = True
                        break
                
                if not found_match:
                    if hash_val not in hash_map:
                        hash_map[hash_val] = []
                    hash_map[hash_val].append(idx)
        
        return {h: indices for h, indices in hash_map.items() if len(indices) > 1}

    def _records_within_tolerance(
        self, 
        record1: Dict[str, Any], 
        record2: Dict[str, Any],
        tolerance: Dict[str, float]
    ) -> bool:
        """Check if two records are within tolerance thresholds."""
        # Must have same timestamp and service
        if (record1.get('timestamp') != record2.get('timestamp') or
            record1.get('service') != record2.get('service')):
            return False
        
        # Check metric tolerances
        for metric_name, tolerance_pct in tolerance.items():
            if metric_name not in record1 or metric_name not in record2:
                continue
            
            val1 = record1[metric_name]
            val2 = record2[metric_name]
            
            if isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
                # Calculate percentage difference
                max_val = max(abs(val1), abs(val2))
                if max_val > 0:
                    diff_pct = abs(val1 - val2) / max_val * 100
                    if diff_pct > tolerance_pct:
                        return False
        
        return True

    def deduplicate_file(
        self,
        input_file: str,
        output_file: str,
        duplicates_log: str,
        detect_logical: bool = True,
        tolerance: Optional[Dict[str, float]] = None
    ) -> DeduplicationReport:
        """
        Deduplicate a JSONL metrics file.
        
        Args:
            input_file: Path to input JSONL file
            output_file: Path to output clean JSONL file
            duplicates_log: Path to duplicates log file (JSON)
            detect_logical: Whether to detect logical duplicates
            tolerance: Tolerance config for logical duplicates
            
        Returns:
            DeduplicationReport with statistics
        """
        # Load all records
        records = []
        with open(input_file, 'r') as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))
        
        total_records = len(records)
        
        # Find exact duplicates
        exact_dup_map = self.identify_exact_duplicates(records)
        
        # Find logical duplicates if requested
        logical_dup_map = {}
        if detect_logical and (tolerance or self.tolerance):
            logical_dup_map = self.identify_logical_duplicates(
                records, 
                tolerance or self.tolerance
            )
        
        # Mark records to keep (first occurrence of each duplicate group)
        indices_to_keep = set(range(total_records))
        duplicate_records = []
        
        # Process exact duplicates
        for hash_val, indices in exact_dup_map.items():
            # Keep first, mark rest as duplicates
            for idx in indices[1:]:
                indices_to_keep.discard(idx)
                duplicate_records.append(
                    DuplicateRecord(
                        original_timestamp=records[indices[0]].get('timestamp', ''),
                        original_index=indices[0],
                        duplicate_timestamp=records[idx].get('timestamp', ''),
                        duplicate_index=idx,
                        hash_value=hash_val,
                        reason='exact',
                        metric_delta=None
                    )
                )
        
        # Process logical duplicates (skip if already marked as exact duplicate)
        for hash_val, indices in logical_dup_map.items():
            # Skip if all records are already marked as exact duplicates
            active_indices = [i for i in indices if i in indices_to_keep]
            if len(active_indices) > 1:
                # Keep first, mark rest as duplicates
                for idx in active_indices[1:]:
                    indices_to_keep.discard(idx)
                    delta = self._compute_metric_delta(
                        records[active_indices[0]], 
                        records[idx]
                    )
                    duplicate_records.append(
                        DuplicateRecord(
                            original_timestamp=records[active_indices[0]].get('timestamp', ''),
                            original_index=active_indices[0],
                            duplicate_timestamp=records[idx].get('timestamp', ''),
                            duplicate_index=idx,
                            hash_value=hash_val,
                            reason='logical',
                            metric_delta=delta
                        )
                    )
        
        # Write clean output
        with open(output_file, 'w') as f:
            for idx in sorted(indices_to_keep):
                f.write(json.dumps(records[idx]) + '\n')
        
        # Write duplicates log
        with open(duplicates_log, 'w') as f:
            json.dump(
                {
                    'total_records': total_records,
                    'unique_records': len(indices_to_keep),
                    'exact_duplicates_removed': sum(
                        len(indices) - 1 for indices in exact_dup_map.values()
                    ),
                    'logical_duplicates_removed': sum(
                        len(indices) - 1 for indices in logical_dup_map.values()
                    ),
                    'duplicates': [
                        {
                            'original_timestamp': d.original_timestamp,
                            'original_index': d.original_index,
                            'duplicate_timestamp': d.duplicate_timestamp,
                            'duplicate_index': d.duplicate_index,
                            'hash': d.hash_value,
                            'reason': d.reason,
                            'metric_delta': d.metric_delta,
                        }
                        for d in duplicate_records
                    ]
                },
                f,
                indent=2
            )
        
        # Create report
        report = DeduplicationReport(
            total_records=total_records,
            unique_records=len(indices_to_keep),
            exact_duplicates_removed=sum(
                len(indices) - 1 for indices in exact_dup_map.values()
            ),
            logical_duplicates_removed=sum(
                len(indices) - 1 for indices in logical_dup_map.values()
            ),
            duplicates=duplicate_records,
            fingerprint_config=self.fingerprint_config
        )
        
        return report

    def _compute_metric_delta(
        self, 
        record1: Dict[str, Any], 
        record2: Dict[str, Any]
    ) -> Dict[str, float]:
        """Compute metric differences between two records."""
        delta = {}
        for key in record1.keys():
            if key not in ['timestamp', 'service']:
                val1 = record1.get(key, 0)
                val2 = record2.get(key, 0)
                if isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
                    delta[key] = round(val2 - val1, 2)
        return delta
