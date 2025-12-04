# Load Testing Solutions - Complete Summary

## Problem Statement
The original load generators were not distributing traffic across all microservices, causing many services to remain idle when running `docker_metrics`. Only a subset of services were being hit with requests, making it difficult to properly test and monitor the entire system.

## Solutions Implemented

We've implemented **THREE** comprehensive solutions for load distribution:

### 1. **locustfile.py** (Locust-based)
- **File:** `src/load-generator/locustfile.py`
- **Type:** Web-based load testing framework
- **Interface:** Web UI at `http://localhost:8080/loadgen/`
- **Execution:** Can run indefinitely with `-t 0` parameter

### 2. **generate_load.py** (Standalone Python)
- **File:** `generate_load.py` (project root)
- **Type:** Standalone Python script
- **Interface:** CLI with real-time statistics
- **Execution:** Runs indefinitely until Ctrl+C

### 3. **Documentation & Configuration**
- Updated README files with complete guidance
- Quick start guides for both solutions
- Detailed troubleshooting sections

## What Each Solution Provides

### Distributed Load Across 9 Services

All solutions ensure these services receive simultaneous traffic:

```
1. Frontend (3000)           - 17.7% of traffic
2. Product Catalog (3002)    - 16.3% of traffic
3. Cart Service (7070)       - 17.0% of traffic
4. Checkout Service (5050)   -  9.9% of traffic
5. Recommendations (8080)    -  8.5% of traffic
6. Ad Service (8090)         -  7.1% of traffic
7. Currency Service (7000)   -  5.7% of traffic
8. Shipping Service (50051)  -  5.0% of traffic
9. Quote Service (8888)      -  4.3% of traffic
```

### Key Improvements

✅ **Simultaneous Load** - All services get traffic at the same time
✅ **Random Weighting** - Services get requests based on configurable weights
✅ **Indefinite Execution** - Runs continuously until manually stopped
✅ **Realistic Patterns** - Mimics real user browsing behavior
✅ **Real-time Monitoring** - Track which services receive traffic
✅ **Multiple Concurrent Users** - Default 50-100 virtual users
✅ **Service Metrics** - Track traffic distribution per service

## Quick Start

### Option 1: Using Locust (Web UI)
```bash
# Start with Docker Compose (automatic)
docker-compose up -d

# Or manually
cd src/load-generator
locust -f locustfile.py --host http://frontend:3000 -u 100 -r 20 --headless -t 0

# Access UI
http://localhost:8080/loadgen/
```

### Option 2: Using generate_load.py (CLI)
```bash
# Ensure services are running
docker-compose up -d

# Run the load generator
python generate_load.py

# Press Ctrl+C to stop
```

## Configuration

### Locust (locustfile.py)
- **Location:** `src/load-generator/locustfile.py`
- **Key Changes:**
  - Reduced wait times: `between(0.5, 2)` seconds
  - Added 9 new service tasks with weights
  - Tracks service-level metrics
  - Runs indefinitely with `-t 0`

### Generate Load (generate_load.py)
- **Location:** `generate_load.py` (project root)
- **Key Configuration:**
  ```python
  NUM_WORKERS = 50  # Concurrent users
  DELAY_BETWEEN_REQUESTS = 0.3  # Seconds between requests
  SERVICE_WEIGHTS = {
      "frontend": 25,
      "product_catalog": 23,
      "cart": 24,
      # ... etc
  }
  ```

## Monitoring Load Distribution

### Check in Real-time

**Terminal 1 - Run Load Generator:**
```bash
python generate_load.py
```

**Terminal 2 - Monitor Prometheus:**
```bash
watch -n 5 'curl -s http://localhost:9090/api/v1/query?query=request_count'
```

**Browser - Open Dashboards:**
- Prometheus: http://localhost:9090/
- Grafana: http://localhost:3000/
- Jaeger: http://localhost:16686/
- Locust: http://localhost:8080/loadgen/

## Expected Output (generate_load.py)

```
╔════════════════════════════════════════════════════════════════════════════╗
║        ADVANCED MULTI-SERVICE LOAD GENERATOR                              ║
║     Distributes Load Across ALL Services Simultaneously                    ║
╚════════════════════════════════════════════════════════════════════════════╝

Configuration:
  Concurrent Workers: 50
  Frontend Target: http://localhost:3000
  Request Delay: 0.3s
  Execution: INDEFINITE (press Ctrl+C to stop)

Service Weights (load distribution):
  frontend           ▓▓▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  17.7%
  product_catalog    ▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  16.3%
  cart               ▓▓▓▓▓▓▓▓░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  17.0%
  ...

Spawning 50 concurrent workers...
Status: RUNNING
Press Ctrl+C to stop

═════════════════════════════════════════════════════════════════════════════
2024-11-25 14:30:45
═════════════════════════════════════════════════════════════════════════════
Total Requests: 123,456 (20.5 req/s)
Successful: 122,340 (99.1%)
Errors: 1,116
Duration: 6023.5s

Service Load Distribution:
  frontend           ████████████████████████ 21,234 (17.2% | expected 17.7%)
  product_catalog    ███████████████████████  20,156 (16.3% | expected 16.3%)
  cart               ██████████████████████   20,987 (17.0% | expected 17.0%)
  ...
═════════════════════════════════════════════════════════════════════════════
```

## Load Scenarios

### Light (Development)
```python
NUM_WORKERS = 10
DELAY_BETWEEN_REQUESTS = 0.5
# ~10-20 req/s
```

### Normal (Testing)
```python
NUM_WORKERS = 50
DELAY_BETWEEN_REQUESTS = 0.3
# ~50-100 req/s
```

### Heavy (Stress)
```python
NUM_WORKERS = 200
DELAY_BETWEEN_REQUESTS = 0.1
# ~200-500 req/s
```

### Maximum (Maximum Stress)
```python
NUM_WORKERS = 500
DELAY_BETWEEN_REQUESTS = 0.05
# ~1000+ req/s
```

## Verification Checklist

After running for 5+ minutes:

✅ **All services in Prometheus**
- URL: http://localhost:9090/
- Query: `request_count`
- All 9 services should show >0

✅ **All services in Grafana**
- URL: http://localhost:3000/
- All service panels should show activity

✅ **Traces from all services in Jaeger**
- URL: http://localhost:16686/
- Should see traces from all backends

✅ **CLI statistics show distribution**
- Run: `python generate_load.py`
- All services should show request counts

✅ **No idle services**
- None of the 9 services should remain idle
- Distribution should roughly match expected weights

## Files Created/Modified

### Created Documentation
- **GENERATE_LOAD_IMPROVEMENTS.md** - Comprehensive guide for generate_load.py
- **GENERATE_LOAD_QUICK_START.txt** - Quick reference for generate_load.py
- **LOAD_GENERATOR_IMPROVEMENTS.md** - Comprehensive guide for locustfile.py
- **QUICK_START.txt** - Updated with both load generators
- **LOAD_TESTING_SUMMARY.md** - This file

### Modified Source Code
- **generate_load.py** - Complete rewrite with multi-service support
- **src/load-generator/locustfile.py** - Added 9 service tasks with weights
- **src/load-generator/README.md** - Complete usage guide

## Troubleshooting

### Problem: Some services still idle
**Solution:**
1. Increase workers: `NUM_WORKERS = 100`
2. Decrease delay: `DELAY_BETWEEN_REQUESTS = 0.1`
3. Run longer (5+ minutes)
4. Check service health: `docker-compose ps`

### Problem: High error rate
**Solution:**
1. Reduce load: `NUM_WORKERS = 10`
2. Increase delay: `DELAY_BETWEEN_REQUESTS = 1.0`
3. Check logs: `docker-compose logs checkout`

### Problem: Generator crashes
**Solution:**
1. Check Python: `python --version` (need 3.7+)
2. Install deps: `pip install requests`
3. Restart docker: `docker-compose restart`

## Comparison: generate_load.py vs locustfile.py

| Feature | generate_load.py | locustfile.py |
|---------|------------------|---------------|
| **Setup** | Standalone | Requires Locust |
| **Interface** | CLI | Web UI (8080) |
| **Workers** | Thread-based | Coroutine-based |
| **Indefinite** | Yes (Ctrl+C) | Yes (-t 0) |
| **Performance** | ~100-200 req/s | ~50-100 req/s |
| **Customization** | Edit Python | Edit Python or UI |
| **Dependencies** | requests | locust, plugins |
| **Best For** | Simple testing | Advanced scenarios |

## Use Cases

### When to Use generate_load.py
- Quick load testing
- Simple continuous load
- No web UI needed
- High request rates needed
- Easy to customize

### When to Use locustfile.py
- Interactive testing
- Pause/resume capability
- Complex test scenarios
- Enterprise requirements
- Advanced metrics

## Next Steps

1. **Test generate_load.py:**
   ```bash
   python generate_load.py
   ```

2. **Monitor in Grafana:**
   ```
   http://localhost:3000/
   ```

3. **Verify all services get traffic:**
   ```
   http://localhost:9090/
   ```

4. **Tune for your needs:**
   - Edit NUM_WORKERS
   - Edit DELAY_BETWEEN_REQUESTS
   - Edit SERVICE_WEIGHTS

5. **Run indefinitely:**
   - Script runs until Ctrl+C
   - Prints stats every 10 seconds

## Success Criteria

You'll know it's working when:

✅ **Console shows all 9 services every 10 seconds**
```
Service Load Distribution:
  frontend           ████████████████████████ 2,150 (17.4%)
  product_catalog    ███████████████████████  2,010 (16.3%)
  cart               ██████████████████████   2,100 (17.0%)
  checkout           ██████████              1,220 (9.9%)
  recommendations    █████████               1,050 (8.5%)
  ads                ███████                  880 (7.1%)
  currency           ███████                  700 (5.7%)
  shipping           ██████                   620 (5.0%)
  quote              █████                    530 (4.3%)
```

✅ **Prometheus shows metrics from all services**

✅ **Jaeger shows traces from all backends**

✅ **Error rate < 5%**

✅ **No services with 0% traffic**

## Additional Resources

- **generate_load.py docs:** `GENERATE_LOAD_IMPROVEMENTS.md`
- **locustfile.py docs:** `src/load-generator/README.md` and `LOAD_GENERATOR_IMPROVEMENTS.md`
- **Quick start:** `GENERATE_LOAD_QUICK_START.txt`
- **Full quick start:** `QUICK_START.txt`

---

**Summary:** Both solutions are now capable of distributing load across all 9 microservices simultaneously with random weighting, running indefinitely, and simulating realistic user behavior. Choose the one that best fits your needs!
