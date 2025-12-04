#!/usr/bin/env python3
"""
Session Runner - Automated Load Testing & Metrics Collection
Runs multiple load testing sessions and saves metrics for validation
"""

import subprocess
import json
import time
import os
import signal
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import threading


class SessionRunner:
    """Manages automated load testing sessions"""
    
    def __init__(self, logs_dir: str = "logs", load_script: str = "../generate_load.py"):
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(exist_ok=True)
        self.load_script = Path(load_script)
        self.current_processes = []
        
    def run_session(self, duration_minutes: int, session_id: int) -> Path:
        """
        Run a single load testing session and collect metrics
        
        Args:
            duration_minutes: How long to run the session
            session_id: Unique identifier for this session
            
        Returns:
            Path to the saved metrics file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = self.logs_dir / f"session_{timestamp}_id{session_id}.jsonl"
        
        print(f"\n{'='*80}")
        print(f"🚀 SESSION {session_id} STARTED")
        print(f"{'='*80}")
        print(f"⏱️  Duration: {duration_minutes} minutes")
        print(f"📁 Output: {output_file}")
        print(f"🕐 Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*80}\n")
        
        # Start load generator in background
        load_process = self._start_load_generator()
        self.current_processes.append(load_process)
        
        # Wait a bit for load to stabilize
        print("⏳ Waiting 10 seconds for load to stabilize...")
        time.sleep(10)
        
        # Start metrics collection
        metrics_collected = []
        start_time = time.time()
        end_time = start_time + (duration_minutes * 60)
        
        print(f"📊 Collecting metrics for {duration_minutes} minutes...\n")
        
        try:
            # Collect metrics via docker logs (metrics-collector outputs JSON)
            with subprocess.Popen(
                ['docker', 'logs', '-f', 'metrics-collector'],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1
            ) as metrics_process:
                
                self.current_processes.append(metrics_process)
                sample_count = 0
                
                while time.time() < end_time:
                    line = metrics_process.stdout.readline()
                    
                    if not line:
                        time.sleep(0.1)
                        continue
                    
                    # Try to parse as JSON
                    try:
                        if line.strip().startswith('{'):
                            metric = json.loads(line.strip())
                            # Only collect service metrics (has 'service' field)
                            if 'service' in metric and 'rps' in metric:
                                metrics_collected.append(metric)
                                sample_count += 1
                                
                                # Progress indicator every 30 samples
                                if sample_count % 30 == 0:
                                    elapsed = time.time() - start_time
                                    remaining = end_time - time.time()
                                    progress = (elapsed / (duration_minutes * 60)) * 100
                                    print(f"   📈 Collected {sample_count} samples "
                                          f"({progress:.1f}% complete, "
                                          f"{remaining/60:.1f}m remaining)")
                    except json.JSONDecodeError:
                        continue
                    
                    # Check if we should stop
                    if time.time() >= end_time:
                        break
        
        except KeyboardInterrupt:
            print("\n⚠️  Session interrupted by user")
        finally:
            # Stop collection
            self._cleanup_processes()
        
        # Save collected metrics
        print(f"\n💾 Saving {len(metrics_collected)} metrics to {output_file}...")
        with open(output_file, 'w') as f:
            for metric in metrics_collected:
                f.write(json.dumps(metric) + '\n')
        
        print(f"\n{'='*80}")
        print(f"✅ SESSION {session_id} COMPLETED")
        print(f"{'='*80}")
        print(f"📊 Total samples collected: {len(metrics_collected)}")
        print(f"📁 Saved to: {output_file}")
        print(f"⏱️  Duration: {(time.time() - start_time)/60:.2f} minutes")
        print(f"{'='*80}\n")
        
        return output_file
    
    def run_multiple_sessions(
        self, 
        num_sessions: int, 
        duration_minutes: int,
        pause_between_seconds: int = 30
    ) -> List[Path]:
        """
        Run multiple load testing sessions
        
        Args:
            num_sessions: Number of sessions to run
            duration_minutes: Duration of each session
            pause_between_seconds: Pause between sessions
            
        Returns:
            List of paths to saved metrics files
        """
        output_files = []
        
        print(f"\n{'#'*80}")
        print(f"# AUTOMATED LOAD TESTING - {num_sessions} SESSIONS")
        print(f"{'#'*80}")
        print(f"# Each session: {duration_minutes} minutes")
        print(f"# Pause between: {pause_between_seconds} seconds")
        print(f"# Total estimated time: {(num_sessions * duration_minutes) + ((num_sessions-1) * pause_between_seconds/60):.1f} minutes")
        print(f"{'#'*80}\n")
        
        for session_id in range(1, num_sessions + 1):
            output_file = self.run_session(duration_minutes, session_id)
            output_files.append(output_file)
            
            # Pause between sessions (except after last)
            if session_id < num_sessions:
                print(f"\n⏸️  Pausing {pause_between_seconds} seconds before next session...\n")
                time.sleep(pause_between_seconds)
        
        print(f"\n{'#'*80}")
        print(f"# ALL SESSIONS COMPLETED")
        print(f"{'#'*80}")
        print(f"# Total sessions: {len(output_files)}")
        print(f"# Output directory: {self.logs_dir}")
        print(f"{'#'*80}\n")
        
        return output_files
    
    def _start_load_generator(self) -> subprocess.Popen:
        """Start the load generator script"""
        # Check if load generator is already running
        try:
            result = subprocess.run(
                ['pgrep', '-f', 'generate_load.py'],
                capture_output=True,
                text=True
            )
            if result.stdout.strip():
                print("ℹ️  Load generator already running, using existing instance")
                return None
        except Exception:
            pass
        
        # Start load generator
        print("🔄 Starting load generator...")
        process = subprocess.Popen(
            ['python3', str(self.load_script)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True  # Create new process group
        )
        time.sleep(2)  # Give it time to start
        print(f"✅ Load generator started (PID: {process.pid})")
        return process
    
    def _cleanup_processes(self):
        """Clean up all running processes"""
        for process in self.current_processes:
            if process and process.poll() is None:
                try:
                    process.terminate()
                    process.wait(timeout=5)
                except Exception:
                    try:
                        process.kill()
                    except Exception:
                        pass
        self.current_processes = []


def main():
    """CLI interface for session runner"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Run automated load testing sessions and collect metrics'
    )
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
    parser.add_argument(
        '--logs-dir', 
        type=str, 
        default='logs', 
        help='Directory to save logs (default: logs/)'
    )
    
    args = parser.parse_args()
    
    runner = SessionRunner(logs_dir=args.logs_dir)
    
    try:
        output_files = runner.run_multiple_sessions(
            num_sessions=args.sessions,
            duration_minutes=args.duration,
            pause_between_seconds=args.pause
        )
        
        print("\n📋 SUMMARY OF COLLECTED DATA:")
        for i, file in enumerate(output_files, 1):
            size_kb = file.stat().st_size / 1024
            print(f"   {i}. {file.name} ({size_kb:.1f} KB)")
        
        print(f"\n✅ Ready for validation! Run:")
        print(f"   python3 validate_data.py --logs-dir {args.logs_dir}")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Process interrupted by user")
        sys.exit(1)


if __name__ == "__main__":
    main()
