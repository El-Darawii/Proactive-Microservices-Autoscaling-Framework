#!/usr/bin/env python3
"""
Unit tests for metrics validation and deduplication modules.
Tests cover deduplication, validation, and session comparison functionality.
"""

import json
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Any, List

from deduplication import MetricsDeduplicator, DuplicateRecord
from validation import MetricsValidator
from session_analyzer import SessionComparator


class TestDeduplication(unittest.TestCase):
    """Tests for deduplication module."""

    def setUp(self):
        """Set up test fixtures."""
        self.deduplicator = MetricsDeduplicator()
        
        # Sample metric record
        self.sample_record = {
            'timestamp': '2025-10-13T12:00:00Z',
            'service': 'cart',
            'rps': 100.0,
            'latency_p50_ms': 50.0,
            'latency_p95_ms': 100.0,
            'latency_p99_ms': 150.0,
            'latency_mean_ms': 60.0,
            'error_rate': 0.5,
            'success_rate': 99.5,
            'cpu_percent': 50.0,
            'memory_mb': 200.0,
            'memory_utilization_percent': 40.0,
            'active_connections': 10,
            'queue_depth': 2,
            'replica_count': 2,
            'thread_count': 20,
        }

    def test_exact_duplicate_detection(self):
        """Test detection of exact duplicates."""
        records = [self.sample_record, self.sample_record.copy()]
        duplicates = self.deduplicator.identify_exact_duplicates(records)
        
        self.assertEqual(len(duplicates), 1)
        # Should have both indices
        dup_indices = list(duplicates.values())[0]
        self.assertEqual(len(dup_indices), 2)

    def test_logical_duplicate_detection(self):
        """Test detection of logical duplicates."""
        record1 = self.sample_record.copy()
        record2 = self.sample_record.copy()
        record2['rps'] = 101.0  # Slightly different
        
        records = [record1, record2]
        # Without tolerance, should be treated as same
        duplicates = self.deduplicator.identify_logical_duplicates(records)
        
        self.assertEqual(len(duplicates), 1)

    def test_different_records_not_duplicates(self):
        """Test that different records are not marked as duplicates."""
        record1 = self.sample_record.copy()
        record2 = self.sample_record.copy()
        record2['service'] = 'checkout'  # Different service
        
        records = [record1, record2]
        duplicates = self.deduplicator.identify_exact_duplicates(records)
        
        self.assertEqual(len(duplicates), 0)

    def test_compute_hash_consistency(self):
        """Test that hash computation is consistent."""
        hash1 = self.deduplicator.compute_record_hash(self.sample_record, use_full_precision=True)
        hash2 = self.deduplicator.compute_record_hash(self.sample_record, use_full_precision=True)
        
        self.assertEqual(hash1, hash2)

    def test_deduplicate_file_creates_outputs(self):
        """Test that deduplicate_file creates expected output files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create input file
            input_file = Path(tmpdir) / 'input.jsonl'
            records = [self.sample_record, self.sample_record.copy()]
            with open(input_file, 'w') as f:
                for record in records:
                    f.write(json.dumps(record) + '\n')
            
            # Deduplicate
            output_file = Path(tmpdir) / 'output.jsonl'
            duplicates_log = Path(tmpdir) / 'duplicates.json'
            
            report = self.deduplicator.deduplicate_file(
                input_file=str(input_file),
                output_file=str(output_file),
                duplicates_log=str(duplicates_log),
                detect_logical=False,
            )
            
            # Check outputs exist
            self.assertTrue(output_file.exists())
            self.assertTrue(duplicates_log.exists())
            
            # Check report
            self.assertEqual(report.total_records, 2)
            self.assertEqual(report.unique_records, 1)
            self.assertEqual(report.exact_duplicates_removed, 1)
            
            # Check output file has only 1 record
            with open(output_file, 'r') as f:
                lines = [l.strip() for l in f if l.strip()]
            self.assertEqual(len(lines), 1)


class TestValidation(unittest.TestCase):
    """Tests for validation module."""

    def setUp(self):
        """Set up test fixtures."""
        self.validator = MetricsValidator(use_anomaly_detection=False)
        
        # Valid record
        self.valid_record = {
            'timestamp': '2025-10-13T12:00:00Z',
            'service': 'cart',
            'rps': 100.0,
            'latency_p50_ms': 50.0,
            'latency_p95_ms': 100.0,
            'latency_p99_ms': 150.0,
            'latency_mean_ms': 60.0,
            'error_rate': 0.5,
            'success_rate': 99.5,
            'cpu_percent': 50.0,
            'memory_mb': 200.0,
            'memory_utilization_percent': 40.0,
            'active_connections': 10,
            'queue_depth': 2,
            'replica_count': 2,
            'thread_count': 20,
        }

    def test_valid_record_passes_schema(self):
        """Test that valid record passes schema validation."""
        issues = self.validator.validate_schema(self.valid_record, 0)
        # Should have no errors (warnings OK)
        errors = [i for i in issues if i.severity == 'error']
        self.assertEqual(len(errors), 0)

    def test_missing_field_fails_schema(self):
        """Test that missing field fails schema validation."""
        record = self.valid_record.copy()
        del record['rps']
        
        issues = self.validator.validate_schema(record, 0)
        errors = [i for i in issues if i.severity == 'error']
        self.assertGreater(len(errors), 0)

    def test_out_of_range_value_detected(self):
        """Test detection of out-of-range values."""
        record = self.valid_record.copy()
        record['error_rate'] = 150  # Should be 0-100
        
        issues = self.validator.check_value_ranges(record, 0)
        self.assertGreater(len(issues), 0)

    def test_invalid_timestamp_detected(self):
        """Test detection of invalid timestamp format."""
        record = self.valid_record.copy()
        record['timestamp'] = 'invalid-timestamp'
        
        issues = self.validator.validate_schema(record, 0)
        timestamp_issues = [i for i in issues if i.field_name == 'timestamp']
        self.assertGreater(len(timestamp_issues), 0)

    def test_latency_ordering_check(self):
        """Test latency percentile ordering validation."""
        record = self.valid_record.copy()
        record['latency_p99_ms'] = 40  # Less than p50
        
        issues = self.validator.check_value_ranges(record, 0)
        latency_issues = [i for i in issues if 'latency' in i.field_name]
        self.assertGreater(len(latency_issues), 0)

    def test_comprehensive_validation_creates_report(self):
        """Test that comprehensive validation creates report."""
        records = [self.valid_record, self.valid_record.copy()]
        
        report = self.validator.comprehensive_validation(
            records=records,
            detect_anomalies=False
        )
        
        self.assertEqual(report.total_records, 2)
        self.assertGreater(report.valid_records, 0)
        self.assertEqual(report.errors, 0)

    def test_per_service_stats_computed(self):
        """Test that per-service statistics are computed."""
        records = [self.valid_record, self.valid_record.copy()]
        
        report = self.validator.comprehensive_validation(records=records)
        
        self.assertIn('cart', report.per_service_stats)
        stats = report.per_service_stats['cart']
        self.assertIn('rps', stats)


class TestSessionComparison(unittest.TestCase):
    """Tests for session comparison module."""

    def setUp(self):
        """Set up test fixtures."""
        self.comparator = SessionComparator(divergence_threshold=20.0)
        
        self.sample_record = {
            'timestamp': '2025-10-13T12:00:00Z',
            'service': 'cart',
            'rps': 100.0,
            'latency_p50_ms': 50.0,
            'latency_p95_ms': 100.0,
            'latency_p99_ms': 150.0,
            'latency_mean_ms': 60.0,
            'error_rate': 0.5,
            'success_rate': 99.5,
            'cpu_percent': 50.0,
            'memory_mb': 200.0,
            'memory_utilization_percent': 40.0,
            'active_connections': 10,
            'queue_depth': 2,
            'replica_count': 2,
            'thread_count': 20,
        }

    def test_load_session_creates_stats(self):
        """Test that loading a session creates statistics."""
        with tempfile.TemporaryDirectory() as tmpdir:
            session_file = Path(tmpdir) / 'session.jsonl'
            
            # Write sample records
            records = [self.sample_record for _ in range(10)]
            with open(session_file, 'w') as f:
                for record in records:
                    f.write(json.dumps(record) + '\n')
            
            self.comparator.load_session('test_session', str(session_file))
            
            summary = self.comparator.get_session_summary('test_session')
            self.assertEqual(summary['total_records'], 10)
            self.assertIn('cart', summary['services'])

    def test_compare_identical_sessions(self):
        """Test comparison of identical sessions."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create two identical sessions
            for session_num in [1, 2]:
                session_file = Path(tmpdir) / f'session{session_num}.jsonl'
                records = [self.sample_record for _ in range(5)]
                with open(session_file, 'w') as f:
                    for record in records:
                        f.write(json.dumps(record) + '\n')
                
                self.comparator.load_session(f'session{session_num}', str(session_file))
            
            # Compare
            comparison = self.comparator.compare_sessions(['session1', 'session2'])
            
            self.assertEqual(len(comparison.services_common), 1)
            self.assertIn('cart', comparison.services_common)

    def test_detect_missing_services(self):
        """Test detection of missing services across sessions."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Session 1: cart service
            session_file1 = Path(tmpdir) / 'session1.jsonl'
            records = [self.sample_record for _ in range(5)]
            with open(session_file1, 'w') as f:
                for record in records:
                    f.write(json.dumps(record) + '\n')
            
            # Session 2: different service
            session_file2 = Path(tmpdir) / 'session2.jsonl'
            record2 = self.sample_record.copy()
            record2['service'] = 'checkout'
            records = [record2 for _ in range(5)]
            with open(session_file2, 'w') as f:
                for record in records:
                    f.write(json.dumps(record) + '\n')
            
            self.comparator.load_session('session1', str(session_file1))
            self.comparator.load_session('session2', str(session_file2))
            
            # Detect anomalies
            anomalies = self.comparator.detect_session_anomalies(['session1', 'session2'])
            
            # Should detect missing services
            missing_anomalies = [a for a in anomalies if a['type'] == 'missing_service']
            self.assertGreater(len(missing_anomalies), 0)

    def test_generate_cross_session_report(self):
        """Test generation of cross-session report."""
        with tempfile.TemporaryDirectory() as tmpdir:
            session_file = Path(tmpdir) / 'session.jsonl'
            records = [self.sample_record for _ in range(5)]
            with open(session_file, 'w') as f:
                for record in records:
                    f.write(json.dumps(record) + '\n')
            
            self.comparator.load_session('session', str(session_file))
            
            report_file = Path(tmpdir) / 'report.json'
            self.comparator.generate_cross_session_report(['session'], str(report_file))
            
            self.assertTrue(report_file.exists())
            
            with open(report_file, 'r') as f:
                report = json.load(f)
            
            self.assertIn('session_names', report)
            self.assertIn('session_overview', report)


if __name__ == '__main__':
    unittest.main()
