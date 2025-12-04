#!/usr/bin/env python3
"""
METRICS VALIDATION & DEDUPLICATION SYSTEM
Complete Operational Guide

This is your step-by-step manual for using the validation system.
"""

# ═══════════════════════════════════════════════════════════════════════════
# METRICS VALIDATION & DEDUPLICATION SYSTEM - OPERATIONAL GUIDE
# ═══════════════════════════════════════════════════════════════════════════

## TABLE OF CONTENTS

1. [Quick Start (5 minutes)](#quick-start)
2. [System Overview](#system-overview)
3. [Complete Operational Workflow](#complete-workflow)
4. [Command Reference](#command-reference)
5. [Understanding Reports](#understanding-reports)
6. [Troubleshooting](#troubleshooting)

---

## QUICK START (5 MINUTES)

### Phase 1: Collect Raw Metrics (2-4 hours)

```bash
cd /home/darawi/Projects/opentelemetry-demo

# Start metrics collection
./start_ml_stream.sh -o logs/raw_metrics.jsonl

# In another terminal, generate load (optional)
python generate_load.py
```

### Phase 2: Clean Data (2 minutes)

```bash
cd src/metrics-collector

# Deduplicate
python validate_metrics.py deduplicate ../../logs/raw_metrics.jsonl \
  --output ../../logs/clean_metrics.jsonl

# Validate
python validate_metrics.py validate ../../logs/clean_metrics.jsonl \
  --report ../../logs/validation_report.json
```

### Phase 3: Use Clean Data (Ready for ML)

```bash
# Your clean metrics are ready!
cat ../../logs/clean_metrics.jsonl | wc -l  # Count records
```

---

## SYSTEM OVERVIEW

### What Is This System?

A three-layer data validation pipeline that ensures your metrics data is:
- **Clean**: Free of exact and logical duplicates
- **Valid**: Conforming to schema and value constraints
- **Consistent**: Reproducible across multiple collection runs

### System Architecture

```
Raw Metrics (JSONL)
    ↓
[Layer 1: Deduplication]  ← Remove exact & logical duplicates
    ↓
Clean Metrics + Duplicates Log
    ↓
[Layer 2: Validation]     ← Check schema, ranges, anomalies
    ↓
Validated Metrics + Validation Report
    ↓
[Layer 3: Session Comparison] (Optional) ← Compare across runs
    ↓
ML-Ready Training Data
```

### Key Concepts

**Exact Duplicates**: Byte-for-byte identical records
- Example: Same timestamp, service, and ALL metric values identical
- Detection: SHA256 hashing of all values
- Cause: Cache responses, message broker replay

**Logical Duplicates**: Near-identical records (within tolerance)
- Example: Same timestamp/service, metrics differ by <1%
- Detection: Hashing of rounded metric values
- Cause: Time window overlap, collection retries

**Validation Issues**: Schema, range, or statistical problems
- Schema: Missing required fields
- Range: Metric values outside acceptable bounds
- Anomaly: Statistical outliers (Z-score > 3.0)

---

## COMPLETE OPERATIONAL WORKFLOW

### Step 1: Setup (First Time Only)

```bash
cd /home/darawi/Projects/opentelemetry-demo

# Verify all validation files exist
ls -la src/metrics-collector/dedup*.py          # deduplication.py
ls -la src/metrics-collector/valid*.py          # validation.py
ls -la src/metrics-collector/session*.py        # session_analyzer.py
ls -la src/metrics-collector/validate_metrics.py

# Verify documentation
ls -la DATA_VALIDATION_GUIDE.md
ls -la VALIDATION_IMPLEMENTATION_SUMMARY.md

# Create logs directory if needed
mkdir -p logs
```

### Step 2: Generate Load & Collect Metrics

```bash
# Terminal 1: Start metrics collection
cd /home/darawi/Projects/opentelemetry-demo
./start_ml_stream.sh -o logs/session_1_raw.jsonl

# Let it run for 2-4 hours to collect good data
# Monitor progress with:
tail -f logs/session_1_raw.jsonl | head

# Terminal 2: Generate load (optional, in new terminal)
cd /home/darawi/Projects/opentelemetry-demo
python generate_load.py
```

### Step 3: Deduplicate Metrics

```bash
cd /home/darawi/Projects/opentelemetry-demo/src/metrics-collector

# Basic deduplication (recommended)
python validate_metrics.py deduplicate \
  ../../logs/session_1_raw.jsonl \
  --output ../../logs/session_1_clean.jsonl \
  --log ../../logs/session_1_duplicates.json

# Output will show:
# Total records: 50000
# Unique records: 48500
# Exact duplicates removed: 1200
# Logical duplicates removed: 300
# Removal rate: 3%

# Expected signs of health:
# ✓ <5% removal rate = Good
# ⚠ 5-15% removal rate = Investigate
# ✗ >15% removal rate = Major issue
```

### Step 4: Validate Metrics

```bash
cd /home/darawi/Projects/opentelemetry-demo/src/metrics-collector

# Full validation (includes anomaly detection)
python validate_metrics.py validate \
  ../../logs/session_1_clean.jsonl \
  --report ../../logs/session_1_validation.json

# Or fast validation (schema + range only)
python validate_metrics.py validate \
  ../../logs/session_1_clean.jsonl \
  --report ../../logs/session_1_validation.json \
  --no-anomaly

# Output will show:
# Total records: 48500
# Valid records: 48350
# Issues found: 150
# Errors: 5
# Warnings: 145

# Expected signs of health:
# ✓ 0 errors, <5% warnings = Good
# ⚠ 0-2 errors, 5-20% warnings = Review warnings
# ✗ >2 errors, >20% warnings = Investigate
```

### Step 5: Review Validation Reports

```bash
cd /home/darawi/Projects/opentelemetry-demo

# View deduplication summary
cat logs/session_1_duplicates.json | python -m json.tool | head -20

# View validation issues
cat logs/session_1_validation.json | python -m json.tool | head -50

# Count specific issue types
python << 'PYTHON'
import json

with open('logs/session_1_validation.json') as f:
    report = json.load(f)

print("Issues by type:")
for issue in report['issues']:
    print(f"  {issue['issue_type']}: {issue['message']}")
PYTHON
```

### Step 6: Compare Multiple Sessions (Optional)

```bash
cd /home/darawi/Projects/opentelemetry-demo/src/metrics-collector

# Collect 2-3 sessions using same procedure as Steps 2-4

# Compare them
python validate_metrics.py compare-sessions \
  ../../logs/session_1_clean.jsonl \
  ../../logs/session_2_clean.jsonl \
  ../../logs/session_3_clean.jsonl \
  --report ../../logs/session_comparison.json \
  --names "light_load" "medium_load" "heavy_load" \
  --threshold 20

# Output will show:
# Common services: 12 services
# Consistency issues: 0 issues
# Divergence analysis: metrics variance across sessions

# Expected signs of health:
# ✓ <10% divergence = Excellent reproducibility
# ⚠ 10-25% divergence = Good, acceptable variance
# ✗ >25% divergence = Investigate load test differences
```

### Step 7: Prepare for ML Training

```bash
cd /home/darawi/Projects/opentelemetry-demo

# Your clean data is ready!
ls -lh logs/session_*_clean.jsonl

# Count total training records
wc -l logs/session_*_clean.jsonl | tail -1

# Quick sanity check (first 2 records)
head -2 logs/session_1_clean.jsonl | python -m json.tool
```

---

## COMMAND REFERENCE

### Deduplication Command

```bash
python validate_metrics.py deduplicate <input.jsonl> [OPTIONS]
```

**Options:**
- `--output, -o` : Output file path (default: input_clean.jsonl)
- `--log, -l` : Duplicates log path (default: input_duplicates.json)
- `--exact-only` : Only detect exact duplicates (faster)
- `--tolerance` : JSON dict for logical duplicate thresholds
  - Example: `--tolerance '{"rps": 5, "cpu_percent": 10}'`

**Examples:**
```bash
# Default (exact + logical dedup)
python validate_metrics.py deduplicate data.jsonl

# Fast mode (exact duplicates only)
python validate_metrics.py deduplicate data.jsonl --exact-only

# With custom tolerance
python validate_metrics.py deduplicate data.jsonl \
  --tolerance '{"rps": 5, "latency_p95_ms": 2, "cpu_percent": 10}'
```

**Output:**
- `<input>_clean.jsonl` - Deduplicated metrics (USE THIS FOR TRAINING)
- `<input>_duplicates.json` - Detailed log of removed records

---

### Validation Command

```bash
python validate_metrics.py validate <input.jsonl> [OPTIONS]
```

**Options:**
- `--report, -r` : Report path (default: input_validation.json)
- `--no-anomaly` : Skip statistical anomaly detection (faster)

**Examples:**
```bash
# Full validation (with anomaly detection)
python validate_metrics.py validate clean_data.jsonl

# Fast validation (schema + range only)
python validate_metrics.py validate clean_data.jsonl --no-anomaly

# Custom report location
python validate_metrics.py validate clean_data.jsonl \
  --report /tmp/validation_report.json
```

**Output:**
- `<input>_validation.json` - Detailed validation report with all issues

---

### Session Comparison Command

```bash
python validate_metrics.py compare-sessions <file1> <file2> [<file3> ...] [OPTIONS]
```

**Options:**
- `--report, -r` : Report path (default: session_comparison.json)
- `--names, -n` : Custom session names (must match number of files)
- `--threshold, -t` : Divergence threshold % (default: 20)

**Examples:**
```bash
# Compare three sessions
python validate_metrics.py compare-sessions \
  session1_clean.jsonl session2_clean.jsonl session3_clean.jsonl

# With custom names
python validate_metrics.py compare-sessions \
  session1_clean.jsonl session2_clean.jsonl \
  --names "light_load" "heavy_load"

# With tight threshold (strict comparison)
python validate_metrics.py compare-sessions \
  session1_clean.jsonl session2_clean.jsonl \
  --threshold 10
```

**Output:**
- `session_comparison.json` - Cross-session analysis report

---

## UNDERSTANDING REPORTS

### Duplicates Report (`*_duplicates.json`)

```json
{
  "total_records": 50000,
  "unique_records": 48500,
  "exact_duplicates_removed": 1200,
  "logical_duplicates_removed": 300,
  "duplicates": [
    {
      "original_timestamp": "2025-10-13T12:00:00Z",
      "original_index": 42,
      "duplicate_timestamp": "2025-10-13T12:00:00Z",
      "duplicate_index": 156,
      "hash": "abc123...",
      "reason": "exact",
      "metric_delta": null
    }
  ]
}
```

**Key Metrics:**
- `total_records` - Input record count
- `unique_records` - Output record count (use for training)
- `removal_rate` = (total - unique) / total * 100
  - <5% = Excellent
  - 5-15% = Investigate
  - >15% = Major issue

**Duplicate Reasons:**
- `"exact"` - Identical records (same all metrics)
- `"logical"` - Near-identical (within rounded precision)

**How to Use:**
1. Check removal_rate percentage
2. If >15%, investigate first few duplicates
3. Consider adjusting tolerance thresholds

---

### Validation Report (`*_validation.json`)

```json
{
  "total_records": 48500,
  "valid_records": 48350,
  "issues_found": 150,
  "errors": 5,
  "warnings": 145,
  "issues": [
    {
      "record_index": 42,
      "service": "cart",
      "issue_type": "range",
      "field_name": "error_rate",
      "field_value": 150,
      "message": "error_rate out of range: 150 (expected 0-100)",
      "severity": "warning"
    }
  ],
  "per_service_stats": {
    "cart": {
      "rps": {"count": 4000, "mean": 95.4, "min": 10, "max": 200, "stdev": 35.2},
      "cpu_percent": {"count": 4000, "mean": 52.1, "min": 10, "max": 95}
    }
  }
}
```

**Key Metrics:**
- `total_records` - Input record count
- `valid_records` - Records without errors
- `errors` - Schema/critical issues
- `warnings` - Range/statistical issues

**Issue Types:**
- `"schema"` - Missing/wrong type field (severity: error)
- `"range"` - Value outside acceptable bounds (severity: warning)
- `"anomaly"` - Statistical outlier (severity: warning)

**Per-Service Statistics:**
- `count` - Number of metric samples
- `mean` - Average value
- `min/max` - Range
- `stdev` - Standard deviation

**How to Use:**
1. Check error count (should be 0)
2. Review warning types
3. Use per-service stats to understand metric distributions
4. Proceed to ML training if errors < 5

---

### Session Comparison Report (`session_comparison.json`)

```json
{
  "session_names": ["light_load", "medium_load", "heavy_load"],
  "services_common": ["cart", "checkout", "frontend"],
  "session_overview": {
    "light_load": {
      "total_records": 5000,
      "services_present": ["cart", "checkout"],
      "records_per_service": {"cart": 2000, "checkout": 3000}
    }
  },
  "consistency_issues": [
    {
      "type": "record_count_divergence",
      "session": "heavy_load",
      "count": 7500,
      "average": 6000,
      "divergence_pct": 25.0,
      "severity": "warning"
    }
  ],
  "divergence_analysis": {
    "cart": {
      "rps": 15.2,
      "cpu_percent": 8.5,
      "latency_p95_ms": 22.1
    }
  }
}
```

**Key Metrics:**
- `services_common` - Services in ALL sessions
- `consistency_issues` - Problems detected
- `divergence_analysis` - Metric variance % across sessions

**Issue Types:**
- `"missing_service"` - Service not in all sessions
- `"record_count_divergence"` - Total records differ >30%
- `"service_record_divergence"` - Service records differ >40%

**Divergence Values:**
- <10% = Excellent reproducibility
- 10-25% = Good
- >25% = Investigate load test differences

**How to Use:**
1. Check services_common (should be 12 microservices)
2. Review consistency_issues (should be empty)
3. Check divergence percentages (should be <20%)
4. Investigate if >25% divergence

---

## TROUBLESHOOTING

### Problem: High Deduplication Rate (>15%)

**Symptoms:** 
- `removal_rate > 15%` in duplicates report
- Many "exact" duplicates in log

**Causes:**
1. Load balancer caching repeated requests
2. Message broker replay (Kafka rebalancing)
3. Collection window overlap
4. Service crashes causing metric resubmission

**Investigation:**
```bash
# Examine duplicate patterns
python << 'PYTHON'
import json

with open('logs/session_1_duplicates.json') as f:
    report = json.load(f)

# Count by reason
exact = len([d for d in report['duplicates'] if d['reason'] == 'exact'])
logical = len([d for d in report['duplicates'] if d['reason'] == 'logical'])

print(f"Exact duplicates: {exact}")
print(f"Logical duplicates: {logical}")
print(f"Example exact duplicates:")
for d in report['duplicates'][:3]:
    if d['reason'] == 'exact':
        print(f"  {d['original_timestamp']} {d['original_index']} -> {d['duplicate_index']}")
PYTHON
```

**Resolution:**
1. **For caching**: Bypass cache during load test
   ```bash
   # Disable caching in load balancer config
   ```

2. **For broker replay**: Check Kafka configuration
   ```bash
   # Verify deterministic consumer configuration
   docker logs kafka 2>&1 | grep -i rebalance
   ```

3. **For overlap**: Adjust collection intervals
   ```bash
   # Increase COLLECTION_INTERVAL in environment
   export COLLECTION_INTERVAL=10  # seconds
   ```

---

### Problem: Many Validation Warnings (>20%)

**Symptoms:**
- `warnings > 1000` in validation report
- Warnings about error_rate, latency ordering, etc.

**Causes:**
1. Metrics under extreme load exceed expected ranges
2. System behavior different from baseline assumptions
3. Prometheus query configuration issues
4. Timestamp precision problems

**Investigation:**
```bash
# Group issues by type and field
python << 'PYTHON'
import json
from collections import Counter

with open('logs/session_1_validation.json') as f:
    report = json.load(f)

issues_by_type = Counter()
issues_by_field = Counter()

for issue in report['issues']:
    issues_by_type[issue['issue_type']] += 1
    issues_by_field[issue['field_name']] += 1

print("Issues by type:")
for itype, count in issues_by_type.most_common():
    print(f"  {itype}: {count}")

print("\nTop problematic fields:")
for field, count in issues_by_field.most_common(5):
    print(f"  {field}: {count}")
PYTHON
```

**Resolution:**

1. **For range violations**: Adjust VALUE_RANGES in validation.py
   ```python
   # Edit src/metrics-collector/validation.py
   VALUE_RANGES = {
       'error_rate': (0, 100),      # Current
       'cpu_percent': (0, 300),     # Increase if needed
       'rps': (0, 100000),          # Adjust based on workload
   }
   ```

2. **For latency ordering**: Check latency capture logic
   ```bash
   # Sample raw metrics to verify ordering
   head -1 logs/session_1_clean.jsonl | python -m json.tool | grep latency
   ```

3. **For extreme load**: This may be normal behavior
   ```bash
   # Accept warnings if load is intentionally extreme
   echo "Review context: Is extreme load expected? Proceed if yes."
   ```

---

### Problem: High Divergence Across Sessions (>25%)

**Symptoms:**
- `divergence_pct > 25%` in comparison report
- Metric values differ significantly between sessions

**Causes:**
1. Load test configuration differs between sessions
2. Services not stable/restarted between tests
3. Infrastructure conditions change
4. Load generator not deterministic

**Investigation:**
```bash
# Compare session characteristics
python << 'PYTHON'
import json

with open('logs/session_comparison.json') as f:
    report = json.load(f)

print("Session overview:")
for session, overview in report['session_overview'].items():
    print(f"\n{session}:")
    print(f"  Total records: {overview['total_records']}")
    print(f"  Services: {len(overview['services_present'])}")
    print(f"  Records per service: {overview['records_per_service']}")

print("\nDivergence analysis (by metric):")
for service, metrics in report['divergence_analysis'].items():
    high_div = [(m, v) for m, v in metrics.items() if v > 25]
    if high_div:
        print(f"\n{service} (high divergence >25%):")
        for metric, divergence in high_div:
            print(f"  {metric}: {divergence:.1f}%")
PYTHON
```

**Resolution:**

1. **Standardize load configuration**
   ```bash
   # Ensure same parameters across sessions
   # - Same number of concurrent users
   # - Same request distribution
   # - Same test duration
   # - Same think time between requests
   ```

2. **Verify service stability**
   ```bash
   # Check for service restarts between tests
   docker logs <service> --since 1h | grep -E "(crash|restart|error)"
   ```

3. **Increase threshold if acceptable**
   ```bash
   # If variance is acceptable, increase threshold
   python validate_metrics.py compare-sessions \
     session1_clean.jsonl session2_clean.jsonl \
     --threshold 30
   ```

---

### Problem: Script Errors/Won't Run

**Symptom:** `ModuleNotFoundError` or `FileNotFoundError`

**Solution:**
```bash
# 1. Verify location
cd /home/darawi/Projects/opentelemetry-demo/src/metrics-collector
pwd

# 2. Check files exist
ls -la deduplication.py validation.py session_analyzer.py validate_metrics.py

# 3. Try with explicit Python path
python3 validate_metrics.py deduplicate --help

# 4. If still fails, check Python version
python3 --version  # Should be 3.7+

# 5. Try importing modules
python3 << 'PYTHON'
import sys
print(f"Python path: {sys.path}")
from deduplication import MetricsDeduplicator
print("✓ Import successful")
PYTHON
```

---

## SYSTEM FILES ORGANIZATION

```
/home/darawi/Projects/opentelemetry-demo/
│
├── DATA_VALIDATION_GUIDE.md                 (Technical architecture)
├── VALIDATION_IMPLEMENTATION_SUMMARY.md     (Project overview)
├── METRICS_VALIDATION_OPERATIONAL_GUIDE.md  (This file - operational how-to)
│
├── src/metrics-collector/
│   ├── deduplication.py                     (Dedup module)
│   ├── validation.py                        (Validation module)
│   ├── session_analyzer.py                  (Session comparison module)
│   ├── validate_metrics.py                  (CLI tool - MAIN ENTRY POINT)
│   ├── test_validation.py                   (Unit tests)
│   ├── app.py                               (Original metrics collector)
│   ├── stream_logs.py                       (Stream logs utility)
│   └── README.md                            (Updated with validation docs)
│
└── logs/
    ├── session_1_raw.jsonl                  (Raw collected metrics)
    ├── session_1_clean.jsonl                (After dedup - USE FOR TRAINING)
    ├── session_1_duplicates.json            (Audit log)
    ├── session_1_validation.json            (Quality report)
    └── session_comparison.json              (Cross-session analysis)
```

---

## QUICK REFERENCE TABLE

| Task | Command | Output |
|------|---------|--------|
| **Deduplicate** | `python validate_metrics.py deduplicate input.jsonl` | `input_clean.jsonl` |
| **Validate** | `python validate_metrics.py validate input_clean.jsonl` | `input_validation.json` |
| **Compare** | `python validate_metrics.py compare-sessions s1.jsonl s2.jsonl s3.jsonl` | `session_comparison.json` |
| **Run tests** | `python -m pytest test_validation.py -v` | Test results |
| **View dedup** | `cat logs/session_1_duplicates.json \| python -m json.tool` | Formatted output |
| **View validation** | `cat logs/session_1_validation.json \| python -m json.tool` | Formatted output |
| **Count records** | `wc -l logs/session_1_clean.jsonl` | Record count |
| **Sample data** | `head -2 logs/session_1_clean.jsonl \| python -m json.tool` | First 2 records |

---

## KEY SUCCESS INDICATORS

### ✓ System is Working Well

- Deduplication rate: 2-5%
- Validation errors: 0
- Validation warnings: <5%
- Session divergence: <15%
- All services present in all sessions
- Clean data count: 90-95% of raw count

### ⚠ Review System / Investigate

- Deduplication rate: 5-15%
- Validation errors: 1-5
- Validation warnings: 5-20%
- Session divergence: 15-25%
- One or two services missing in some sessions

### ✗ System Needs Attention

- Deduplication rate: >15%
- Validation errors: >5
- Validation warnings: >20%
- Session divergence: >25%
- More than 2 services missing
- Clean data count: <80% of raw count

---

## FINAL CHECKLIST: Ready for ML Training

- [ ] Raw metrics collected (2-4 hours of data)
- [ ] Deduplication completed (<5% removal rate)
- [ ] Validation passed (0 errors, <5% warnings)
- [ ] Multiple sessions compared (<20% divergence)
- [ ] All 12 services present in clean data
- [ ] Clean data file created: `session_*_clean.jsonl`
- [ ] Reports reviewed and understood
- [ ] No critical issues in reports
- [ ] Data ready for ML model training

---

**Status**: Production Ready
**Version**: 1.0
**Last Updated**: October 24, 2025
