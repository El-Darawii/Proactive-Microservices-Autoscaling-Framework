#!/usr/bin/env python3
"""
Complete Validation Pipeline - Run load sessions and validate data
One-command solution for automated testing and validation
"""

import sys
import argparse
from pathlib import Path
from session_runner import SessionRunner
from validate_data import MetricsValidator


def main():
    parser = argparse.ArgumentParser(
        description='Run complete data validation pipeline: collect metrics and validate'
    )
    
    # Session parameters
    parser.add_argument(
        '--sessions',
        type=int,
        default=3,
        help='Number of sessions to run (default: 3)'
    )
    parser.add_argument(
        '--duration',
        type=int,
        default=5,
        help='Duration of each session in minutes (default: 5)'
    )
    parser.add_argument(
        '--pause',
        type=int,
        default=30,
        help='Pause between sessions in seconds (default: 30)'
    )
    
    # Output parameters
    parser.add_argument(
        '--logs-dir',
        type=str,
        default='logs',
        help='Directory to save logs (default: logs/)'
    )
    parser.add_argument(
        '--report',
        type=str,
        default='validation_report.json',
        help='Output file for validation report (default: validation_report.json)'
    )
    
    # Pipeline control
    parser.add_argument(
        '--skip-collection',
        action='store_true',
        help='Skip data collection, only run validation on existing logs'
    )
    parser.add_argument(
        '--skip-validation',
        action='store_true',
        help='Only collect data, skip validation'
    )
    
    args = parser.parse_args()
    
    print("\n" + "="*80)
    print("🚀 AUTOMATED DATA VALIDATION PIPELINE")
    print("="*80)
    print(f"📊 Sessions: {args.sessions} × {args.duration} minutes")
    print(f"📁 Logs directory: {args.logs_dir}")
    print(f"📄 Report output: {args.report}")
    print("="*80 + "\n")
    
    try:
        # Step 1: Collect data
        if not args.skip_collection:
            print("\n🔄 STEP 1: DATA COLLECTION")
            print("-" * 80)
            
            runner = SessionRunner(logs_dir=args.logs_dir)
            output_files = runner.run_multiple_sessions(
                num_sessions=args.sessions,
                duration_minutes=args.duration,
                pause_between_seconds=args.pause
            )
            
            print(f"\n✅ Data collection complete: {len(output_files)} sessions saved\n")
        else:
            print("\n⏭️  Skipping data collection (using existing logs)\n")
        
        # Step 2: Validate data
        if not args.skip_validation:
            print("\n🔍 STEP 2: DATA VALIDATION")
            print("-" * 80)
            
            validator = MetricsValidator(logs_dir=args.logs_dir)
            report = validator.run_full_validation(output_report=args.report)
            
            print(f"\n✅ Validation complete\n")
            
            # Print final summary
            score = report['ml_readiness_score']['overall_score']
            assessment = report['ml_readiness_score']['assessment']
            
            print("\n" + "="*80)
            print("🎯 PIPELINE SUMMARY")
            print("="*80)
            print(f"Sessions analyzed: {report['sessions_analyzed']}")
            print(f"Total records: {report['total_records']}")
            print(f"ML Readiness Score: {score:.1f}/100")
            print(f"Assessment: {assessment}")
            print("="*80 + "\n")
        else:
            print("\n⏭️  Skipping validation\n")
        
        print("✅ Pipeline completed successfully!\n")
        return 0
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Pipeline interrupted by user\n")
        return 1
    except Exception as e:
        print(f"\n❌ Pipeline failed: {e}\n")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
