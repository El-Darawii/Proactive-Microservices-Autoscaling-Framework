# Load Generators - Complete Index & Navigation Guide

## Quick Navigation

### 🚀 Getting Started (READ FIRST)
- **[GENERATE_LOAD_QUICK_START.txt](GENERATE_LOAD_QUICK_START.txt)** - 5 minute quick start guide

### 📖 Comprehensive Documentation
- **[GENERATE_LOAD_IMPROVEMENTS.md](GENERATE_LOAD_IMPROVEMENTS.md)** - Full guide for generate_load.py
- **[LOAD_TESTING_SUMMARY.md](LOAD_TESTING_SUMMARY.md)** - Complete overview & comparison
- **[LOAD_TESTING_VISUAL_GUIDE.txt](LOAD_TESTING_VISUAL_GUIDE.txt)** - Visual diagrams & examples

### 🔧 Source Code
- **[generate_load.py](generate_load.py)** - Main load generator (358 lines)
- **[src/load-generator/locustfile.py](src/load-generator/locustfile.py)** - Locust-based alternative
- **[src/load-generator/README.md](src/load-generator/README.md)** - Locust documentation

### 📋 Quick Reference
- **[QUICK_START.txt](QUICK_START.txt)** - General quick start (includes load generator section)

---

## Solution Overview

### Problem
The original load generators only hit a subset of endpoints, causing many backend services to remain idle when monitoring with docker_metrics. Only 4 out of 9 services received traffic.

### Solution
Two comprehensive load generators that distribute traffic across **ALL 9 microservices simultaneously** with random weighting:

1. **generate_load.py** (Recommended)
   - Standalone Python script
   - CLI interface with real-time stats
   - 50 concurrent workers by default
   - Runs indefinitely until Ctrl+C
   - Perfect for continuous testing

2. **locustfile.py** (Advanced)
   - Locust framework-based
   - Web UI at port 8080
   - Interactive control
   - Industry standard
   - Advanced scenarios

---

## Services Receiving Load (ALL 9)

```
1. Frontend (17.7%)         - Homepage, navigation, pages
2. Product Catalog (16.3%)  - Browse products
3. Cart (17.0%)             - Shopping cart operations
4. Checkout (9.9%)          - Purchase completion
5. Recommendations (8.5%)   - Product recommendations
6. Ads (7.1%)               - Targeted advertising
7. Currency (5.7%)          - Currency conversion
8. Shipping (5.0%)          - Shipping information
9. Quote (4.3%)             - Business quotes
```

---

## How to Use

### Option 1: generate_load.py (Recommended)

**Start:**
```bash
python generate_load.py
```

**Customization:**
```python
NUM_WORKERS = 50              # Concurrent users
DELAY_BETWEEN_REQUESTS = 0.3  # Seconds between requests
SERVICE_WEIGHTS = { ... }     # Adjust load per service
```

**Stop:**
```
Ctrl+C
```

**Monitoring:**
- Console: Real-time stats every 10 seconds
- Prometheus: http://localhost:9090/
- Grafana: http://localhost:3000/
- Jaeger: http://localhost:16686/

### Option 2: locustfile.py

**Start (Docker):**
```bash
docker-compose up -d load-generator
```

**Start (Manual):**
```bash
cd src/load-generator
locust -f locustfile.py --host http://frontend:3000 -u 100 -r 20 --headless -t 0
```

**Web UI:**
```
http://localhost:8080/loadgen/
```

---

## Documentation by Purpose

### "I want to start testing NOW"
→ Read: [GENERATE_LOAD_QUICK_START.txt](GENERATE_LOAD_QUICK_START.txt)
- 5 minute setup
- Basic commands
- Expected output

### "I want to understand how it works"
→ Read: [LOAD_TESTING_VISUAL_GUIDE.txt](LOAD_TESTING_VISUAL_GUIDE.txt)
- Visual diagrams
- Architecture overview
- Before/after comparison

### "I need detailed configuration options"
→ Read: [GENERATE_LOAD_IMPROVEMENTS.md](GENERATE_LOAD_IMPROVEMENTS.md)
- Complete configuration reference
- Service endpoint details
- Advanced customization
- Troubleshooting

### "I want to compare both solutions"
→ Read: [LOAD_TESTING_SUMMARY.md](LOAD_TESTING_SUMMARY.md)
- Feature comparison table
- Use case recommendations
- Complete workflow

### "I need to integrate with existing setup"
→ Read: [src/load-generator/README.md](src/load-generator/README.md)
- Locust integration
- Docker integration
- Advanced scenarios

---

## Key Features

✅ **ALL 9 Services Get Load**
- Simultaneous traffic to every service
- No idle services
- Realistic weighted distribution

✅ **Random Weighting**
- Services selected based on configurable weights
- Random delays between requests
- Mimics real user behavior

✅ **Indefinite Execution**
- Runs continuously until manually stopped
- No fixed iteration limit
- Perfect for long-term monitoring

✅ **Multiple Concurrent Users**
- Default 50 workers (simulated users)
- Each worker independent
- Realistic concurrent load

✅ **Real-time Monitoring**
- Live statistics every 10 seconds
- Request/second metrics
- Service distribution tracking
- Success/error rates

✅ **Easy Customization**
- Edit Python file to adjust
- No complex configuration
- Immediate changes

---

## Expected Output

Every 10 seconds:
```
Total Requests: 50,000 (20.5 req/s)
Successful: 49,100 (98.2%)
Errors: 900
Duration: 2,441.5s

Service Load Distribution:
  frontend           ████████ 8,500 (17.2% | expected 17.7%)
  product_catalog    ███████  7,200 (14.6% | expected 16.3%)
  cart               ████████ 8,100 (16.4% | expected 17.0%)
  checkout           █████    4,900 (9.9% | expected 9.9%)
  recommendations    ████     5,100 (10.3% | expected 8.5%)
  ads                ███      4,400 (8.9% | expected 7.1%)
  currency           ███      3,500 (7.1% | expected 5.7%)
  shipping           ██       3,100 (6.3% | expected 5.0%)
  quote              ██       2,800 (5.7% | expected 4.3%)
```

✅ All services show non-zero counts
✅ Distribution roughly matches expected weights (±5% variance is normal)

---

## Load Profiles

### Light Testing
```python
NUM_WORKERS = 10
DELAY_BETWEEN_REQUESTS = 0.5
# ~10-20 req/s
```

### Normal Testing
```python
NUM_WORKERS = 50
DELAY_BETWEEN_REQUESTS = 0.3
# ~50-100 req/s (DEFAULT)
```

### Heavy Stress
```python
NUM_WORKERS = 200
DELAY_BETWEEN_REQUESTS = 0.1
# ~200-500 req/s
```

### Maximum Stress
```python
NUM_WORKERS = 500
DELAY_BETWEEN_REQUESTS = 0.05
# ~1000+ req/s
```

---

## Success Verification

After running for 5+ minutes, check:

✅ **CLI Output**
- All 9 services showing non-zero counts
- Distribution close to expected weights

✅ **Prometheus** (http://localhost:9090/)
- Query: `request_count`
- All 9 services showing metrics

✅ **Grafana** (http://localhost:3000/)
- All service graphs showing activity
- No flat lines/zeros

✅ **Jaeger** (http://localhost:16686/)
- Traces from all 9 services visible
- No single service dominating

✅ **System Health**
- Error rate < 5%
- No services crashing
- CPU/memory reasonable

---

## Troubleshooting

### Problem: Some services idle
**Solution:**
1. Increase workers: `NUM_WORKERS = 100`
2. Decrease delay: `DELAY_BETWEEN_REQUESTS = 0.1`
3. Run longer: 5+ minutes

### Problem: High error rate (>10%)
**Solution:**
1. Reduce load: `NUM_WORKERS = 10`
2. Increase delay: `DELAY_BETWEEN_REQUESTS = 1.0`
3. Check service health: `docker-compose logs`

### Problem: Generator crashes
**Solution:**
1. Check Python 3.7+: `python --version`
2. Install deps: `pip install requests`
3. Restart docker: `docker-compose restart`

---

## Files Modified/Created

### Source Code
- ✅ **generate_load.py** - Completely rewritten (358 lines)
- ✅ **src/load-generator/locustfile.py** - Enhanced (added 9 services)
- ✅ **src/load-generator/README.md** - Updated

### Documentation
- ✅ **GENERATE_LOAD_IMPROVEMENTS.md** - New (650+ lines)
- ✅ **GENERATE_LOAD_QUICK_START.txt** - New (300+ lines)
- ✅ **LOAD_TESTING_SUMMARY.md** - New (350+ lines)
- ✅ **LOAD_TESTING_VISUAL_GUIDE.txt** - New (450+ lines)
- ✅ **LOAD_GENERATORS_INDEX.md** - New (this file)
- ✅ **QUICK_START.txt** - Updated with new section

---

## Comparison: generate_load.py vs locustfile.py

| Aspect | generate_load.py | locustfile.py |
|--------|------------------|---------------|
| **Setup Time** | 1 minute | 5 minutes |
| **Interface** | CLI | Web UI |
| **Performance** | ~100-200 req/s | ~50-100 req/s |
| **Dependencies** | requests | locust, plugins |
| **Interactive Control** | No | Yes (pause/resume) |
| **Best For** | Quick testing | Enterprise |
| **Learning Curve** | Low | Medium |
| **Scalability** | High | Medium |

---

## Real-World Usage

### Development Testing
```bash
python generate_load.py
# Light load, monitor locally
```

### Integration Testing
```bash
# Increase to normal load
NUM_WORKERS = 50
python generate_load.py
```

### Stress Testing
```bash
# Heavy load simulation
NUM_WORKERS = 200
DELAY_BETWEEN_REQUESTS = 0.1
python generate_load.py
```

### 24/7 Monitoring
```bash
# Run indefinitely with screen/tmux
screen -S load
python generate_load.py
# Detach: Ctrl+A then D
```

---

## Next Steps

1. **Start Here:** [GENERATE_LOAD_QUICK_START.txt](GENERATE_LOAD_QUICK_START.txt)
2. **Run:** `python generate_load.py`
3. **Monitor:** Open Prometheus/Grafana/Jaeger
4. **Verify:** All 9 services getting traffic
5. **Customize:** Adjust weights/workers as needed

---

## Questions?

- **How does weighting work?** → See [LOAD_TESTING_VISUAL_GUIDE.txt](LOAD_TESTING_VISUAL_GUIDE.txt)
- **How do I customize?** → See [GENERATE_LOAD_IMPROVEMENTS.md](GENERATE_LOAD_IMPROVEMENTS.md)
- **Which tool should I use?** → See [LOAD_TESTING_SUMMARY.md](LOAD_TESTING_SUMMARY.md)
- **Quick start?** → See [GENERATE_LOAD_QUICK_START.txt](GENERATE_LOAD_QUICK_START.txt)

---

## Summary

You now have **two powerful load generators** that:
- ✅ Distribute traffic across **ALL 9 microservices**
- ✅ Use **random weighted distribution**
- ✅ **Run indefinitely** for continuous testing
- ✅ **Simulate realistic user behavior**
- ✅ Provide **real-time monitoring**
- ✅ Are **easy to customize**

**Recommended:** Use `generate_load.py` for most cases!

---

**Last Updated:** 2024-11-25
**Version:** 1.0 - Complete Multi-Service Load Testing Solution
