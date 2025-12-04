# 📊 Microservice Metrics Data Validation System

Comprehensive automated system for collecting, validating, and assessing microservice metrics data for ML training readiness.

## 🎯 Purpose

This system ensures that metrics data collected during load testing is:
- **Clean** - No duplicates or corrupted data
- **Unique** - Each session provides distinct data points
- **Varied** - Sufficient variance for ML model training
- **Diverse** - Sessions differ enough to capture different behaviors
- **Anomaly-free** - No significant outliers or data quality issues

## 📁 Structure

```
data_validation/
├── session_runner.py           # Automated session collection
├── validate_data.py             # Comprehensive validation engine
├── run_validation_pipeline.py  # One-command full pipeline
├── requirements.txt             # Python dependencies
├── README.md                    # This file
└── logs/                        # Generated session data (created automatically)
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run Complete Pipeline

```bash
# Default: 3 sessions × 5 minutes each
python3 run_validation_pipeline.py

# Custom configuration
python3 run_validation_pipeline.py --sessions 5 --duration 10 --pause 60
```

### 3. View Results

The pipeline automatically generates:
- **Console output** with detailed validation results
- **validation_report.json** with complete analysis
- **logs/** directory with all session data

## 📚 Individual Components

### Session Runner

Automates load testing sessions and metrics collection:

```bash
# Run 3 sessions of 5 minutes each
python3 session_runner.py --sessions 3 --duration 5

# Options:
#   --sessions N      Number of sessions (default: 3)
#   --duration M      Minutes per session (default: 5)
#   --pause S         Seconds between sessions (default: 30)
#   --logs-dir DIR    Output directory (default: logs/)
```

**What it does:**
1. Starts the load generator (`generate_load.py`)
2. Collects metrics from `metrics-collector` container
3. Saves each session to `logs/session_YYYYMMDD_HHMM_idN.jsonl`
4. Provides progress updates and statistics

### Data Validator

Performs comprehensive validation on collected data:

```bash
# Validate all sessions in logs/
python3 validate_data.py

# Options:
#   --logs-dir DIR    Directory with session logs (default: logs/)
#   --output FILE     Report output file (default: validation_report.json)
```

**Validation Checks:**

1. **Duplicate Detection** 
   - Within-session duplicates
   - Cross-session duplicates
   - Hash-based exact match detection

2. **Variance Analysis**
   - Statistical variance per metric
   - Coefficient of variation (CV)
   - Cross-session variance comparison

3. **Similarity Analysis**
   - Cosine similarity between sessions
   - Pearson correlation
   - Diversity assessment

4. **Entropy Measurement**
   - Data diversity quantification
   - Distribution uniformity
   - Information content

5. **Anomaly Detection**
   - IQR-based outlier detection
   - Statistical bounds
   - Percentage of anomalies

6. **ML Readiness Score**
   - Composite score (0-100)
   - Component scores
   - Recommendations

## 📊 Understanding the Output

### Console Output Example

```
================================================================================
🔍 DUPLICATE DETECTION
================================================================================

📊 session_20251025_1430_id1.jsonl
   Total records: 360
   Duplicates: 3 (0.83%)
   ✅ No significant duplicates found

📋 DUPLICATE SUMMARY:
   Exact duplicates: 3
   Sessions with duplicates: 1/3

================================================================================
📊 VARIANCE ANALYSIS
================================================================================

📊 session_20251025_1430_id1.jsonl
   Metric                         Mean     StdDev      CV%
   ------------------------------------------------------------
   rps                           45.23      12.45    27.5%
   latency_p50_ms                23.12       8.34    36.1%
   ...

================================================================================
🔗 SIMILARITY ANALYSIS
================================================================================

📊 PAIRWISE SIMILARITY MATRIX
Session Pair                                         Cosine    Pearson        Status
-------------------------------------------------------------------------------------
session_20251025_1430_id1 ↔ session_...            0.8523     0.8234    ✓ GOOD

📋 SIMILARITY SUMMARY:
   Average cosine similarity: 0.8234
   ✅ EXCELLENT: Sessions show good diversity

================================================================================
🎯 ML READINESS SCORE: 87.5/100
================================================================================

   Component Scores:
   - Data Quality:     95.2/100 ✅
   - Diversity:        82.1/100 ✅
   - Variance:         88.3/100 ✅
   - Uniqueness:       99.2/100 ✅

   Overall Assessment: ✅ EXCELLENT - Ready for ML training

   Recommendations:
   - Data quality is excellent - proceed with ML training
```

### ML Readiness Score

**Components:**

- **Data Quality (30%)** - Based on duplicate rate and data integrity
- **Diversity (25%)** - How different sessions are from each other
- **Variance (25%)** - Statistical variation within sessions
- **Uniqueness (20%)** - Percentage of unique records

**Score Ranges:**

- **85-100**: ✅ EXCELLENT - Ready for ML training
- **70-84**: ✓ GOOD - Suitable for ML training
- **50-69**: ⚠️ FAIR - May need more data or diversity
- **0-49**: ❌ POOR - Significant improvements needed

### Similarity Metrics

**Cosine Similarity:**
- **0.98-1.0**: ⚠️ TOO SIMILAR - Sessions are nearly identical
- **0.70-0.98**: ✓ GOOD - Reasonable similarity with differences
- **0.0-0.70**: ✅ DIVERSE - Significant differences (excellent for ML)

**Pearson Correlation:**
- Measures linear relationship between sessions
- Similar interpretation to cosine similarity
- Values closer to 1 indicate high correlation

### Variance Metrics

**Coefficient of Variation (CV):**
- **<5%**: ⚠️ Very low variance (potential issue)
- **5-20%**: ✓ Good variance
- **>20%**: ✅ High variance (excellent for ML)

### Entropy

**Information Entropy:**
- **>2.0**: ✅ High diversity
- **1.0-2.0**: ✓ Moderate diversity
- **<1.0**: ⚠️ Low diversity

## 📋 Validation Report JSON

The `validation_report.json` contains:

```json
{
  "timestamp": "2025-10-25T14:30:00.123456",
  "sessions_analyzed": 3,
  "total_records": 1080,
  "validation_results": {
    "duplicates": { ... },
    "variance": { ... },
    "similarity": { ... },
    "entropy": { ... },
    "anomalies": { ... }
  },
  "ml_readiness_score": {
    "overall_score": 87.5,
    "data_quality": 95.2,
    "diversity": 82.1,
    "variance": 88.3,
    "uniqueness": 99.2,
    "assessment": "✅ EXCELLENT - Ready for ML training",
    "recommendations": [ ... ]
  }
}
```

## 🔧 Advanced Usage

### Validate Existing Data Only

```bash
# Skip collection, validate existing logs
python3 run_validation_pipeline.py --skip-collection
```

### Collect Data Only

```bash
# Collect data without validation
python3 run_validation_pipeline.py --skip-validation
```

### Custom Sessions

```bash
# 10 sessions × 10 minutes with 2-minute pauses
python3 session_runner.py \
  --sessions 10 \
  --duration 10 \
  --pause 120 \
  --logs-dir my_experiment/logs
```

### Batch Validation

```bash
# Validate multiple log directories
for dir in experiment_*/logs; do
  python3 validate_data.py \
    --logs-dir "$dir" \
    --output "${dir}_report.json"
done
```

## 🎓 Interpreting Results for ML

### ✅ Good Dataset Indicators

- **Low duplicate rate** (<2%)
- **High variance** (CV >10% for key metrics)
- **Moderate similarity** (0.70-0.90 cosine)
- **High entropy** (>2.0 for most features)
- **Few anomalies** (<5% outliers)
- **ML Readiness Score** >80

### ⚠️ Warning Signs

- **High duplicate rate** (>10%)
- **Very low variance** (CV <5%)
- **Too similar sessions** (cosine >0.95)
- **Low entropy** (<1.0)
- **Many anomalies** (>15% outliers)
- **ML Readiness Score** <70

### 🔧 Improvement Actions

If scores are low:

1. **Increase session duration** - More time = more variance
2. **Vary load patterns** - Change worker count, request rates
3. **Add delay between sessions** - Allow system state to change
4. **Check load generator** - Ensure it's exercising all services
5. **Verify metrics collector** - Ensure clean data capture

## 🛠️ Troubleshooting

### No Session Files Found

```
Error: No session files found in logs/
```

**Solution:** Run `session_runner.py` first or check `--logs-dir` path

### Metrics Collector Not Running

```
Error: Cannot connect to metrics-collector container
```

**Solution:** Ensure Docker containers are running:
```bash
docker-compose ps
docker-compose up -d metrics-collector
```

### Load Generator Fails to Start

```
Error: generate_load.py not found
```

**Solution:** Check relative path in `session_runner.py`:
```python
load_script: str = "../generate_load.py"  # Adjust if needed
```

### Empty or Invalid Sessions

```
Warning: Empty or invalid file
```

**Solution:** 
- Ensure metrics-collector is outputting JSON
- Check Docker logs: `docker logs metrics-collector`
- Verify load generator is running

## 📈 Best Practices

### Session Configuration

- **Development:** 3 sessions × 5 minutes (quick validation)
- **Testing:** 5 sessions × 10 minutes (thorough validation)
- **Production:** 10 sessions × 15 minutes (comprehensive dataset)

### Pause Duration

- **Minimum:** 30 seconds (allow metrics to settle)
- **Recommended:** 60 seconds (ensure system state changes)
- **Long experiments:** 120+ seconds (maximize diversity)

### Data Collection

- Run sessions at different times of day
- Vary load generator parameters between runs
- Monitor system resources during collection
- Keep session duration consistent

### Validation Frequency

- **During development:** After every code change
- **Before ML training:** Always validate full dataset
- **Periodic checks:** Weekly for production systems

## 🔬 Validation Methods Explained

### Duplicate Detection

Uses MD5 hashing of feature vectors (excluding timestamps) to identify exact duplicates. This ensures unique training examples.

### Variance Analysis

Computes standard deviation and coefficient of variation (CV = σ/μ × 100%) to measure data spread. Higher CV indicates better feature diversity.

### Similarity Metrics

- **Cosine Similarity:** Measures angle between feature vectors (0-1)
- **Pearson Correlation:** Measures linear relationship (-1 to 1)

Both help identify if sessions are too similar (lack diversity).

### Entropy

Shannon entropy quantifies information content:
```
H(X) = -Σ p(x) log₂ p(x)
```
Higher entropy = more diverse, unpredictable data = better for ML.

### Anomaly Detection

Uses Interquartile Range (IQR) method:
```
Outliers: x < Q1 - 3×IQR  OR  x > Q3 + 3×IQR
```
Flags extreme values that may indicate errors or interesting edge cases.

## 📝 Dependencies

- **pandas** - Data manipulation and analysis
- **numpy** - Numerical computing
- **scipy** - Statistical functions
- **scikit-learn** - ML utilities and preprocessing

All specified in `requirements.txt`.

## 🤝 Contributing

To extend validation:

1. Add new validation methods to `validate_data.py`
2. Update `_calculate_ml_readiness()` to include new metrics
3. Add corresponding tests
4. Update this README

## 📄 License

Part of the OpenTelemetry Demo project.

## 🆘 Support

For issues or questions:
1. Check troubleshooting section above
2. Review Docker logs: `docker logs metrics-collector`
3. Verify load generator: `python3 ../generate_load.py --test-services`
4. Check validation report JSON for detailed diagnostics

---

**Happy Validating! 🎉**
