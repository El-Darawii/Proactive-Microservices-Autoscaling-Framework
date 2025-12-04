# 🚀 Quick Start Guide

## 30-Second Setup

```bash
cd data_validation
pip install -r requirements.txt
chmod +x *.py
```

## Run Complete Validation

```bash
# One command to rule them all!
python3 run_validation_pipeline.py
```

This will:
1. ✅ Run 3 load testing sessions (5 minutes each)
2. ✅ Collect metrics from all services
3. ✅ Save data to `logs/` directory
4. ✅ Validate data quality, uniqueness, and diversity
5. ✅ Generate ML readiness report

## What to Expect

### During Collection (~15 minutes)
```
🚀 SESSION 1 STARTED
⏱️  Duration: 5 minutes
📊 Collecting metrics...
   📈 Collected 180 samples (60% complete)
✅ SESSION 1 COMPLETED
```

### During Validation (~1 minute)
```
🔍 DUPLICATE DETECTION
✅ No significant duplicates

📊 VARIANCE ANALYSIS  
✓ All metrics show healthy variance

🔗 SIMILARITY ANALYSIS
✅ EXCELLENT: Sessions show good diversity

🎯 ML READINESS SCORE: 87.5/100
✅ EXCELLENT - Ready for ML training
```

## Custom Configurations

### Quick Test (3 minutes total)
```bash
python3 run_validation_pipeline.py --sessions 2 --duration 1
```

### Production Quality (150 minutes total)
```bash
python3 run_validation_pipeline.py --sessions 10 --duration 15 --pause 120
```

### Validate Existing Data
```bash
python3 validate_data.py --logs-dir logs/
```

## Understanding Your Results

| Score | Meaning | Action |
|-------|---------|--------|
| 85-100 | ✅ Excellent | Start ML training! |
| 70-84  | ✓ Good | Proceed with training |
| 50-69  | ⚠️ Fair | Collect more data |
| 0-49   | ❌ Poor | Review collection setup |

## Key Metrics

- **Duplicates:** Should be <2%
- **Variance (CV):** Should be >10%
- **Similarity:** Should be 0.70-0.90
- **Entropy:** Should be >2.0

## Output Files

```
data_validation/
├── logs/
│   ├── session_20251025_1430_id1.jsonl  (360 records)
│   ├── session_20251025_1435_id2.jsonl  (360 records)
│   └── session_20251025_1440_id3.jsonl  (360 records)
└── validation_report.json               (Full analysis)
```

## Troubleshooting

**Error: No session files found**
→ Run `session_runner.py` first

**Error: Cannot connect to metrics-collector**
→ Check: `docker-compose ps`

**Warning: High duplicate rate**
→ Increase `--pause` between sessions

**Warning: Sessions too similar**
→ Vary load patterns or increase duration

## Next Steps

1. ✅ Review `validation_report.json`
2. ✅ Check ML readiness score
3. ✅ If score >80: Proceed to ML training
4. ✅ If score <80: Review recommendations

## Need Help?

See full documentation: `README.md`

---

**Typical Session Flow:**
```
Start → Collect (15m) → Validate (1m) → Review → Train ML Modele
```

**That's it! You're ready to ensure your ML training data is top quality! 🎉**
