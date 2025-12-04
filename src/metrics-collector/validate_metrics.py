#!/usr/bin/env python3
"""
CLI tool for metrics validation and deduplication.
Provides commands for cleaning and validating metrics JSONL files.
"""

import argparse
import sys
import json
from pathlib import Path

from deduplication import MetricsDeduplicator
from validation import MetricsValidator
from session_analyzer import SessionComparator


def command_deduplicate(args):
    """Handle deduplicate command."""
    print(f"Deduplicating metrics from: {args.input}")
    
    deduplicator = MetricsDeduplicator(tolerance=args.tolerance)
    
    output_file = args.output or f"{Path(args.input).stem}_clean.jsonl"
    duplicates_log = args.log or f"{Path(args.input).stem}_duplicates.json"
    
    report = deduplicator.deduplicate_file(
        input_file=args.input,
        output_file=output_file,
        duplicates_log=duplicates_log,
        detect_logical=not args.exact_only,
        tolerance=args.tolerance if args.tolerance else None,
    )
    
    print(f"\nDeduplication Report:")
    print(f"  Total records:        {report.total_records}")
    print(f"  Unique records:       {report.unique_records}")
    print(f"  Exact duplicates:     {report.exact_duplicates_removed}")
    print(f"  Logical duplicates:   {report.logical_duplicates_removed}")
    print(f"  Removal rate:         {(1 - report.unique_records / report.total_records) * 100:.1f}%")
    print(f"\nOutputs:")
    print(f"  Clean metrics:   {output_file}")
    print(f"  Duplicates log:  {duplicates_log}")


def command_validate(args):
    """Handle validate command."""
    print(f"Validating metrics from: {args.input}")
    
    # Load records
    records = []
    with open(args.input, 'r') as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))
    
    # Validate
    validator = MetricsValidator(use_anomaly_detection=not args.no_anomaly)
    report = validator.comprehensive_validation(
        records=records,
        detect_anomalies=not args.no_anomaly,
    )
    
    # Write report
    output_file = args.report or f"{Path(args.input).stem}_validation.json"
    validator.write_validation_report(report, output_file)
    
    print(f"\nValidation Report:")
    print(f"  Total records:    {report.total_records}")
    print(f"  Valid records:    {report.valid_records}")
    print(f"  Issues found:     {report.issues_found}")
    print(f"  Errors:           {report.errors}")
    print(f"  Warnings:         {report.warnings}")
    
    if report.issues:
        # Show top issues
        print(f"\nTop Issues:")
        for issue in report.issues[:5]:
            print(f"  [{issue.severity.upper()}] {issue.service}: {issue.message}")
        if len(report.issues) > 5:
            print(f"  ... and {len(report.issues) - 5} more issues")
    
    print(f"\nFull report: {output_file}")
    
    # Show per-service stats
    if report.per_service_stats:
        print(f"\nPer-Service Statistics:")
        for service in sorted(report.per_service_stats.keys()):
            stats = report.per_service_stats[service]
            if 'rps' in stats:
                rps_stats = stats['rps']
                print(f"  {service}:")
                print(f"    RPS: mean={rps_stats['mean']}, min={rps_stats['min']}, max={rps_stats['max']}")


def command_compare_sessions(args):
    """Handle compare-sessions command."""
    print(f"Comparing sessions: {', '.join(args.sessions)}")
    
    comparator = SessionComparator(divergence_threshold=args.threshold)
    
    # Load sessions
    for i, session_file in enumerate(args.sessions):
        session_name = f"session_{i+1}" if not args.names else args.names[i]
        print(f"  Loading {session_name}: {session_file}")
        comparator.load_session(session_name, session_file)
    
    # Get session names
    session_names = [f"session_{i+1}" for i in range(len(args.sessions))]
    if args.names:
        session_names = args.names[:len(args.sessions)]
    
    # Generate report
    output_file = args.report or "session_comparison.json"
    comparator.generate_cross_session_report(session_names, output_file)
    
    print(f"\nSession Comparison Report:")
    
    # Show summaries
    for session_name in session_names:
        summary = comparator.get_session_summary(session_name)
        if summary:
            print(f"\n  {session_name}:")
            print(f"    Total records: {summary['total_records']}")
            print(f"    Services: {len(summary['services'])}")
            print(f"    Records per service: {summary['records_per_service']}")
    
    # Show comparison
    comparison = comparator.compare_sessions(session_names)
    print(f"\nCommonality:")
    print(f"  Common services: {len(comparison.services_common)}")
    if comparison.services_common:
        print(f"    {', '.join(sorted(comparison.services_common))}")
    
    print(f"\nConsistency Issues Found: {len(comparison.consistency_issues)}")
    for issue in comparison.consistency_issues[:5]:
        print(f"  {issue['type']}: {issue}")
    if len(comparison.consistency_issues) > 5:
        print(f"  ... and {len(comparison.consistency_issues) - 5} more issues")
    
    print(f"\nFull report: {output_file}")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Metrics validation and deduplication tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Deduplicate a metrics file
  python validate_metrics.py deduplicate training_data.jsonl \\
    --output clean_data.jsonl

  # Validate metrics and generate report
  python validate_metrics.py validate training_data.jsonl \\
    --report validation_report.json

  # Compare multiple sessions
  python validate_metrics.py compare-sessions \\
    session1.jsonl session2.jsonl session3.jsonl \\
    --report comparison.json --names "load_test_1" "load_test_2" "load_test_3"
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to run')
    
    # Deduplicate command
    dedup_parser = subparsers.add_parser(
        'deduplicate',
        help='Remove duplicate records from metrics file'
    )
    dedup_parser.add_argument(
        'input',
        help='Input JSONL metrics file'
    )
    dedup_parser.add_argument(
        '--output', '-o',
        help='Output file for clean metrics (default: input_clean.jsonl)'
    )
    dedup_parser.add_argument(
        '--log', '-l',
        help='Output file for duplicates log (default: input_duplicates.json)'
    )
    dedup_parser.add_argument(
        '--exact-only',
        action='store_true',
        help='Only detect exact duplicates (skip logical duplicates)'
    )
    dedup_parser.add_argument(
        '--tolerance',
        type=json.loads,
        help='JSON dict of metric name -> tolerance % for logical duplicates'
    )
    dedup_parser.set_defaults(func=command_deduplicate)
    
    # Validate command
    validate_parser = subparsers.add_parser(
        'validate',
        help='Validate metrics for data quality issues'
    )
    validate_parser.add_argument(
        'input',
        help='Input JSONL metrics file'
    )
    validate_parser.add_argument(
        '--report', '-r',
        help='Output file for validation report (default: input_validation.json)'
    )
    validate_parser.add_argument(
        '--no-anomaly',
        action='store_true',
        help='Skip statistical anomaly detection'
    )
    validate_parser.set_defaults(func=command_validate)
    
    # Compare sessions command
    compare_parser = subparsers.add_parser(
        'compare-sessions',
        help='Compare metrics across multiple load test sessions'
    )
    compare_parser.add_argument(
        'sessions',
        nargs='+',
        help='JSONL files for sessions to compare (at least 2)'
    )
    compare_parser.add_argument(
        '--report', '-r',
        help='Output file for comparison report (default: session_comparison.json)'
    )
    compare_parser.add_argument(
        '--names', '-n',
        nargs='+',
        help='Custom names for sessions'
    )
    compare_parser.add_argument(
        '--threshold', '-t',
        type=float,
        default=20.0,
        help='Divergence threshold % for consistency check (default: 20)'
    )
    compare_parser.set_defaults(func=command_compare_sessions)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    try:
        args.func(args)
        print("\n✓ Command completed successfully")
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
