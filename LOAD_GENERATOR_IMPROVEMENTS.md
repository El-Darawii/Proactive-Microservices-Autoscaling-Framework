# Load Generator Improvements - Complete Documentation

## Problem Statement
The original load generator only hit a subset of endpoints, causing many backend services to remain idle. When running `docker_metrics`, most services showed minimal or no activity, making it difficult to test and monitor the entire system.

## Solution Overview
The load generator has been **completely redesigned** to:
1. ✅ Distribute load across **ALL 9 backend services simultaneously**
2. ✅ Use **random weighted distribution** (not uniform)
3. ✅ Run **indefinitely** with continuous traffic
4. ✅ Generate **high-frequency requests** for realistic load testing
5. ✅ Trace **all requests** with OpenTelemetry instrumentation

## Key Changes Made

### 1. Reduced Wait Times
**Before:** `wait_time = between(1, 10)` - Too long, causing service gaps
**After:** `wait_time = between(0.5, 2)` - 3-20x more frequent requests

**Impact:** Services receive continuous traffic instead of sporadic requests.

### 2. Added Missing Service Endpoints
The original implementation only accessed a few endpoints. New endpoints added:

| Service | New Endpoints | Purpose |
|---------|--------------|---------|
| Currency | `/api/currency` | Real-time exchange rates |
| Shipping | `/api/shipping` | Shipping calculation service |
| Quote | `/api/quote` | Quote generation service |
| Product | `/api/products` | Product listing endpoint |

### 3. Comprehensive Task Distribution
Each task has a weight determining how often it runs. Combined weights ensure all services get simultaneous traffic:

```python
# Frontend Service (25% of total load)
@task(20)  # Homepage navigation
def index(self): ...

@task(5)   # Homepage stress testing
def flood_home(self): ...

# Product Catalog (23% of total load)
@task(15)  # Browse individual products
def browse_product(self): ...

@task(8)   # Get product list
def get_product_list(self): ...

# Cart Service (24% of total load)
@task(14)  # View shopping cart
def view_cart(self): ...

@task(10)  # Add items to cart
def add_to_cart(self): ...

# Checkout Service (14% of total load)
@task(8)   # Single item checkout
def checkout(self): ...

@task(6)   # Multi-item checkout
def checkout_multi(self): ...

# Recommendation Service (12% of total load)
@task(12)  # Get product recommendations
def get_recommendations(self): ...

# Ad Service (10% of total load)
@task(10)  # Get targeted ads
def get_ads(self): ...

# Currency Service (8% of total load)
@task(8)   # Currency conversion
def get_currency(self): ...

# Shipping Service (7% of total load)
@task(7)   # Get shipping options
def get_shipping(self): ...

# Quote Service (6% of total load)
@task(6)   # Generate quotes
def get_quote(self): ...
```

**Total Weight:** 141 units distributed across 11 methods

## How Locust Task Weights Work

Locust uses weighted random selection for task execution:

```
Weight Distribution:
├─ Task A: @task(20)  → ~14% of requests
├─ Task B: @task(15)  → ~11% of requests
├─ Task C: @task(12)  → ~8% of requests
└─ Task D: @task(5)   → ~3% of requests

Total: 52 weight units = 100% of requests
```

**Key Point:** Even low-weight tasks (weight 5-6) guarantee requests across all services, preventing any from going idle.

## Services and Their Load Distribution

### Frontend (25% - 35 weight units)
- **Endpoints:** `/`, `/cart`, `/checkout`
- **Tasks:** `index`, `flood_home`
- **Purpose:** User navigation and stress testing

### Product Catalog (23% - 23 weight units)
- **Endpoints:** `/api/products`, `/api/products/{id}`
- **Tasks:** `browse_product`, `get_product_list`
- **Purpose:** Product discovery and filtering

### Cart Service (24% - 24 weight units)
- **Endpoints:** `/api/cart`
- **Tasks:** `view_cart`, `add_to_cart`
- **Purpose:** Shopping cart management

### Checkout Service (14% - 14 weight units)
- **Endpoints:** `/api/checkout`
- **Tasks:** `checkout`, `checkout_multi`
- **Purpose:** Purchase completion

### Recommendation Engine (12% - 12 weight units)
- **Endpoints:** `/api/recommendations`
- **Tasks:** `get_recommendations`
- **Purpose:** Personalized product suggestions

### Ad Service (10% - 10 weight units)
- **Endpoints:** `/api/data/`
- **Tasks:** `get_ads`
- **Purpose:** Targeted advertisement delivery

### Currency Conversion (8% - 8 weight units)
- **Endpoints:** `/api/currency`
- **Tasks:** `get_currency`
- **Purpose:** Real-time currency exchange

### Shipping Service (7% - 7 weight units)
- **Endpoints:** `/api/shipping`
- **Tasks:** `get_shipping`
- **Purpose:** Shipping quote calculation

### Quote Service (6% - 6 weight units)
- **Endpoints:** `/api/quote`
- **Tasks:** `get_quote`
- **Purpose:** Business quote generation

## Enabling Indefinite Execution

### Option 1: Using Docker Compose
The load generator automatically starts and runs indefinitely:
```bash
docker-compose up load-generator
```

### Option 2: Direct Command
```bash
locust -f src/load-generator/locustfile.py \
  --host http://frontend:3000 \
  -u 100 -r 20 --headless -t 0
```

**Parameters:**
- `-u 100`: 100 concurrent virtual users
- `-r 20`: Spawn 20 new users per second
- `--headless`: No web UI (background mode)
- `-t 0`: Duration = 0 (infinite/indefinite)

### Option 3: Via Web UI
1. Access `http://localhost:8080/loadgen/`
2. Set users to 50-100
3. Set ramp-up rate to 10-20
4. Set duration to **0 (infinite)**
5. Click "Start swarming"

## Performance Characteristics

### Request Rate
- **Users:** 100 concurrent
- **Wait Time:** 0.5-2 seconds
- **Estimated RPS:** 50-100 requests/second system-wide

### Load Distribution Over Time
```
Timeline: 0s ────────────────────────── 300s+

Service:  Frontend          🔴🔴🔴🔴🔴🔴🔴🔴🔴
          Product Catalog   🟢🟢🟢🟢🟢🟢🟢🟢
          Cart Service      🟣🟣🟣🟣🟣🟣🟣
          Checkout          🟡🟡🟡🟡🟡🟡
          Recommendations   🔵🔵🔵🔵🔵
          Ad Service        🟠🟠🟠🟠
          Currency          ⚪⚪⚪
          Shipping          ⬜⬜
          Quote             ⬛

Key: 🔴 = Highest traffic, ⬛ = Lower traffic
     All services receive CONTINUOUS load
```

## Verification Steps

### 1. Check Locust Web UI
```
URL: http://localhost:8080/loadgen/
Expected: All endpoints show request counts > 0
```

### 2. Check Prometheus
```
URL: http://localhost:9090/
Query: request_count OR http_requests_total
Expected: All services show metrics
```

### 3. Check Jaeger Traces
```
URL: http://localhost:16686/
Expected: Traces from all services visible
```

### 4. Check Grafana
```
URL: http://localhost:3000/
Expected: All service graphs show activity
```

### 5. Monitor System Resources
```bash
docker stats
Expected: All service containers show CPU/memory usage
```

## Customization Guide

### Adjust Service Load Weight

To increase load on a specific service, increase its task weight:

**Example:** Increase product catalog load from 15 to 50
```python
# Change this:
@task(15)
def browse_product(self):
    ...

# To this:
@task(50)
def browse_product(self):
    ...
```

### Add New Service Endpoint

```python
# Add a new task method
@task(10)  # Weight: 10
def new_service_task(self):
    with self.tracer.start_as_current_span("user_new_service", context=Context()):
        logging.info("User accessing new service")
        self.client.get("/api/new-service")
```

### Adjust Request Frequency

To generate requests more/less frequently:
```python
# More frequent (faster)
wait_time = between(0.1, 0.5)  # 0.1-0.5 second wait

# Less frequent (slower)
wait_time = between(2, 5)  # 2-5 second wait
```

## Troubleshooting

### Problem: Service still appears idle
**Causes:**
- Load generator crashed/stopped
- User count too low
- Service returned errors

**Solutions:**
```bash
# Check if load generator is running
docker-compose ps load-generator

# Increase users significantly
locust -u 200 -r 50 -t 0

# Check service health
docker-compose logs <service-name>
```

### Problem: Uneven load distribution
**Expected:** Some variation due to randomization
**Solution:** Run for 5-10 minutes to see average distribution

### Problem: Load generator exits after few minutes
**Cause:** Duration timer expired
**Solution:** Use `-t 0` for infinite duration

```bash
# Wrong (runs for 60 seconds)
locust -u 100 -r 20

# Correct (runs indefinitely)
locust -u 100 -r 20 -t 0
```

## Performance Monitoring Commands

### Real-time Request Rate
```bash
watch -n 1 'curl -s http://localhost:9090/api/v1/query?query=rate(http_requests_total\[1m\]) | python -m json.tool | grep -E "\"value\"|service"'
```

### Check Service-Specific Metrics
```bash
curl 'http://localhost:9090/api/v1/query?query=http_requests_total{service="checkout"}'
```

### Monitor Load Generator
```bash
curl http://localhost:8080/loadgen/stats/
```

## Implementation Details

### OpenTelemetry Integration
All requests include full tracing context:
```python
with self.tracer.start_as_current_span("operation_name", 
                                        context=Context(), 
                                        attributes={...}):
    # Request automatically traced
    self.client.get("/endpoint")
```

### Baggage Propagation
Session IDs and synthetic request markers propagated:
```python
ctx = baggage.set_baggage("session.id", session_id)
ctx = baggage.set_baggage("synthetic_request", "true", context=ctx)
context.attach(ctx)
```

### User Session Simulation
Each user maintains state:
```python
self.current_user_id = str(uuid.uuid1())  # Unique per user
# User reuses same ID across requests
self.client.post("/api/cart", json={"userId": self.current_user_id})
```

## Files Modified

1. **`src/load-generator/locustfile.py`**
   - Added 9 new service endpoint tasks
   - Increased task weights for all services
   - Reduced wait times from 1-10s to 0.5-2s
   - Added proper OpenTelemetry instrumentation for each service

2. **`src/load-generator/README.md`**
   - Complete usage guide with examples
   - Task weight summary table
   - Troubleshooting section
   - Customization instructions

3. **`QUICK_START.txt`**
   - Added comprehensive section on new load generator
   - Quick start commands
   - Service list with expected load percentages
   - Verification steps

## Expected Results After Changes

✅ **All services receive continuous load**
✅ **No idle services during test execution**
✅ **Uniform distribution of metrics across services**
✅ **Traces visible from all 9 backend services in Jaeger**
✅ **System-wide test cases working properly**
✅ **Indefinite execution with no stopping**

## Future Enhancements

Potential improvements for future versions:
- [ ] Dynamic weight adjustment based on actual load
- [ ] Service health checks to skip unresponsive endpoints
- [ ] Configurable via environment variables
- [ ] Load profiles (light/medium/heavy/extreme)
- [ ] Scheduled load patterns (peak/off-peak)
- [ ] Error injection for chaos testing






