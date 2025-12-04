# generate_load.py - Advanced Multi-Service Load Generator

## Overview

`generate_load.py` is a **standalone Python load generator** that distributes traffic across **ALL 9 microservices simultaneously** with random weighted distribution. Unlike the Locust-based approach, this uses pure Python with threading for maximum flexibility and simplicity.

## Key Features

✅ **Multi-Service Load Distribution** - ALL services receive traffic simultaneously
✅ **Weighted Random Distribution** - Services get random selection based on configurable weights
✅ **Indefinite Execution** - Runs continuously until manually stopped (Ctrl+C)
✅ **Multiple Concurrent Workers** - Simulates 50 concurrent virtual users by default
✅ **Realistic User Behavior** - Random browsing patterns mimicking real user activity
✅ **Real-time Statistics** - Live monitoring of load distribution and metrics
✅ **Service-Level Tracking** - Monitor which services receive how much traffic
✅ **Error Handling** - Graceful handling of timeouts and connection errors

## Problem Fixed

### Original Issues
The original `generate_load.py` had several limitations:
1. **Limited Endpoints** - Only hit 7 basic endpoints
2. **Fixed Iteration** - Ran for fixed number of requests (1000 per worker)
3. **Limited Service Coverage** - Only tested 4 main services
4. **No Service Metrics** - Didn't track which service received which load
5. **No Indefinite Mode** - Had to restart script to generate continuous load

### New Solutions
- ✅ Covers **all 9 backend services**
- ✅ Runs **indefinitely** until Ctrl+C
- ✅ **Random weighted distribution** for realistic traffic
- ✅ **Real-time dashboard** showing load per service
- ✅ **Realistic user simulation** with browsing patterns

## Configuration

### Quick Start (Default)
```bash
python generate_load.py
```

This runs with default settings:
- **50 concurrent workers** (simulated users)
- **9 services** with weighted distribution
- **0.3s average delay** between requests
- **Indefinite execution** (Ctrl+C to stop)
- **Target:** http://localhost:3000

### Custom Configuration

Edit these variables at the top of `generate_load.py`:

```python
# Number of concurrent virtual users
NUM_WORKERS = 50  # Increase for more load, decrease for less

# Average delay between requests (in seconds)
DELAY_BETWEEN_REQUESTS = 0.3  # Lower = faster requests

# Frontend URL
FRONTEND_URL = "http://localhost:3000"  # Change if frontend is on different port

# Service weights (adjust to change load distribution)
SERVICE_WEIGHTS = {
    "frontend": 25,           # Higher number = more requests
    "product_catalog": 23,
    "cart": 24,
    "checkout": 14,
    "recommendations": 12,
    "ads": 10,
    "currency": 8,
    "shipping": 7,
    "quote": 6,
}
```

## Service Weights and Load Distribution

The generator uses **weighted random selection** to distribute requests:

```python
service = random.choices(
    list(SERVICE_WEIGHTS.keys()),
    weights=list(SERVICE_WEIGHTS.values()),
    k=1
)[0]
```

### Default Weight Distribution

| Service | Weight | Percentage | Purpose |
|---------|--------|-----------|---------|
| frontend | 25 | 17.7% | Homepage, navigation, cart, checkout pages |
| product_catalog | 23 | 16.3% | Browse products, get product list |
| cart | 24 | 17.0% | View cart, add items |
| checkout | 14 | 9.9% | Complete purchases |
| recommendations | 12 | 8.5% | Get product recommendations |
| ads | 10 | 7.1% | Get targeted ads |
| currency | 8 | 5.7% | Currency conversion |
| shipping | 7 | 5.0% | Shipping info |
| quote | 6 | 4.3% | Generate quotes |

**Total: 141 weight units = 100% of requests**

### How Weighting Works

Each request:
1. Randomly selects a service based on weights
2. Lower weight doesn't mean "no traffic" - it means "less frequent"
3. Even weight=1 service still gets selected occasionally
4. Over time, distribution approaches the weight percentages

**Example:** With 1000 requests:
- Frontend (25%): ~250 requests
- Product Catalog (23%): ~230 requests
- Cart (24%): ~240 requests
- Etc.

## Services and Their Endpoints

### 1. Frontend Service (25% weight)
**Endpoints:**
- `GET /` - Homepage
- `GET /cart` - Shopping cart page
- `GET /checkout` - Checkout page

**Behavior:** Random selection between these 3 endpoints

### 2. Product Catalog Service (23% weight)
**Endpoints:**
- `GET /api/products` - Get all products
- `GET /api/products/{product_id}` - Get specific product

**Behavior:** 75% browse individual products, 25% get product list

### 3. Cart Service (24% weight)
**Endpoints:**
- `GET /api/cart` - View current cart
- `POST /api/cart` - Add item to cart

**Behavior:** 67% view cart, 33% add items

**POST Body Example:**
```json
{
  "item": {
    "productId": "0PUK6V6EV0",
    "quantity": 2
  },
  "userId": "user_1_a1b2c3d4"
}
```

### 4. Checkout Service (14% weight)
**Endpoints:**
- `POST /api/checkout` - Complete purchase

**Behavior:** 
1. First adds item to cart
2. Then submits checkout with full order data

**POST Body Example:**
```json
{
  "userId": "user_1_a1b2c3d4",
  "email": "user_1@example.com",
  "address": "Address 1",
  "country": "US",
  "city": "San Francisco",
  "zipCode": "94105",
  "creditCardNumber": "4532015112830366",
  "creditCardExpirationYear": 2026,
  "creditCardExpirationMonth": 1,
  "creditCardCvv": "123"
}
```

### 5. Recommendations Service (12% weight)
**Endpoints:**
- `GET /api/recommendations?productIds=[product]`

**Behavior:** Fetches product recommendations for a random product

### 6. Ad Service (10% weight)
**Endpoints:**
- `GET /api/data/?contextKeys=[category]`

**Behavior:** Gets targeted ads for a random category (or null)

### 7. Currency Service (8% weight)
**Endpoints:**
- `GET /api/currency` - Currency exchange rates

**Behavior:** Fetches current currency exchange information

### 8. Shipping Service (7% weight)
**Endpoints:**
- `GET /api/shipping` - Shipping options

**Behavior:** Fetches available shipping methods

### 9. Quote Service (6% weight)
**Endpoints:**
- `GET /api/quote?productIds=[product]`

**Behavior:** Gets quotes for a random product

## Execution Model

### Worker Threads
- **Default: 50 concurrent workers** = 50 simulated users
- Each worker runs independently in a thread
- Each worker has its own `user_id` for session tracking

### Request Loop
Each worker:
1. Selects a random service based on weights
2. Selects a random action for that service
3. Makes the HTTP request
4. Sleeps for random duration (0.15s - 0.45s with default config)
5. **Repeats indefinitely** until Ctrl+C

### Threading Model
```
Main Thread (User Input)
    ├─ Stats Thread (prints every 10s)
    ├─ Worker Thread 1 (infinite loop)
    ├─ Worker Thread 2 (infinite loop)
    ├─ ...
    └─ Worker Thread 50 (infinite loop)
```

## Usage

### Basic Execution
```bash
# Run with defaults (50 workers, all services)
python generate_load.py
```

### Increase Load (100 workers)
```python
# Edit generate_load.py
NUM_WORKERS = 100
```

### Decrease Load (10 workers)
```python
# Edit generate_load.py
NUM_WORKERS = 10
```

### Faster Requests
```python
# Edit generate_load.py
DELAY_BETWEEN_REQUESTS = 0.1  # Shorter delays = faster
```

### Slower Requests
```python
# Edit generate_load.py
DELAY_BETWEEN_REQUESTS = 1.0  # Longer delays = slower
```

### Stop Gracefully
```bash
# While running, press Ctrl+C
^C
# Script will:
# 1. Stop accepting new requests
# 2. Print final statistics
# 3. Exit cleanly
```

## Statistics Output

Every 10 seconds, the generator prints:

```
═══════════════════════════════════════════════════════════════════════════════════
2024-11-25 14:30:45
═══════════════════════════════════════════════════════════════════════════════════
Total Requests: 123,456 (20.5 req/s)
Successful: 122,340 (99.1%)
Errors: 1,116
Duration: 6023.5s

Service Load Distribution:
  frontend           ████████████████████████ 21,234 (17.2% | expected 17.7%)
  product_catalog    ███████████████████████  20,156 (16.3% | expected 16.3%)
  cart               ██████████████████████   20,987 (17.0% | expected 17.0%)
  checkout           ██████████              12,340 (10.0% | expected  9.9%)
  recommendations    █████████                10,456 (8.5% | expected  8.5%)
  ads                ███████                   8,734 (7.1% | expected  7.1%)
  currency           ███████                   7,012 (5.7% | expected  5.7%)
  shipping           ██████                    6,123 (5.0% | expected  5.0%)
  quote              █████                     5,234 (4.3% | expected  4.3%)
═══════════════════════════════════════════════════════════════════════════════════
```

### Understanding the Output

- **Total Requests:** Cumulative count since start
- **RPS:** Requests per second (useful for tuning load)
- **Successful:** Requests with status < 400
- **Errors:** Requests that failed (timeouts, connection errors, 4xx/5xx)
- **Duration:** How long generator has been running
- **Service Distribution:** Shows actual vs expected percentage
  - `█` blocks = visual bar chart
  - Count = actual requests to that service
  - Percentage = actual vs expected percentage

## Real-World Usage Patterns

### Scenario 1: Light Load Testing
```python
NUM_WORKERS = 10
DELAY_BETWEEN_REQUESTS = 0.5
```
Result: ~10-20 req/s, minimal system stress

### Scenario 2: Normal Load Testing
```python
NUM_WORKERS = 50
DELAY_BETWEEN_REQUESTS = 0.3  # Default
```
Result: ~50-100 req/s, realistic user behavior

### Scenario 3: Heavy Load Testing
```python
NUM_WORKERS = 200
DELAY_BETWEEN_REQUESTS = 0.1
```
Result: ~200+ req/s, stress test

### Scenario 4: Stress Testing
```python
NUM_WORKERS = 500
DELAY_BETWEEN_REQUESTS = 0.05
```
Result: ~1000+ req/s, maximum load

## Monitoring While Running

### In Separate Terminal 1 - Load Generator
```bash
python generate_load.py
```

### In Separate Terminal 2 - Prometheus Metrics
```bash
# Watch service request rates
watch -n 5 'curl -s http://localhost:9090/api/v1/query?query=rate(http_requests_total\[1m\]) | python -m json.tool'
```

### In Browser
- **Prometheus:** http://localhost:9090/
- **Grafana:** http://localhost:3000/
- **Jaeger:** http://localhost:16686/

## Error Handling

The generator handles various error conditions:

### Connection Errors
```python
except requests.exceptions.ConnectionError:
    return False, "CONNECTION_ERROR"
```
- Indicates service is not responding
- Counted as error but doesn't crash generator
- Next request will retry

### Timeouts
```python
except requests.exceptions.Timeout:
    return False, "TIMEOUT"
```
- Request took > 10 seconds
- Counted as error
- Normal under heavy load

### Non-2xx/3xx Status Codes
```python
success = response.status_code < 400
```
- 4xx and 5xx responses counted as errors
- Logged but doesn't stop generator

### Other Exceptions
```python
except Exception as e:
    return False, str(type(e).__name__)
```
- Catch-all for unexpected errors
- Prevents generator crash

## Advanced Customization

### Change Service Weights
To send 50% of traffic to product catalog:
```python
SERVICE_WEIGHTS = {
    "frontend": 5,
    "product_catalog": 50,  # Changed from 23 to 50
    "cart": 5,
    # ...rest unchanged
}
```

### Add New Service Endpoint
```python
# Add to SERVICE_WEIGHTS
SERVICE_WEIGHTS = {
    # ...existing services...
    "new_service": 10,
}

# Add logic in user_session function
elif service == "new_service":
    success, status_code = make_request(f"{FRONTEND_URL}/api/new-endpoint")
    update_stats(success, "new_service")
```

### Change Request Delay Range
Default: `0.3s ± 50%` = `0.15s - 0.45s`

To make faster/slower:
```python
# More realistic (slower)
time.sleep(random.uniform(DELAY_BETWEEN_REQUESTS * 0.8, DELAY_BETWEEN_REQUESTS * 1.5))

# Burst mode (faster)
time.sleep(random.uniform(0.01, 0.05))
```

## Troubleshooting

### Problem: "Cannot connect to frontend"
**Solution:** Check if frontend is running
```bash
docker-compose ps frontend
# Should show "Up" status
```

### Problem: High error rate
**Causes:**
- Services are overloaded
- Services have bugs/crashes
- Network issues

**Solutions:**
```bash
# Reduce load
NUM_WORKERS = 10

# Increase request delay
DELAY_BETWEEN_REQUESTS = 1.0

# Check service logs
docker-compose logs checkout
```

### Problem: Uneven load distribution
**Expected:** Some variation is normal
**Solution:** Run for longer, check % vs expected %
- If cart shows 15% vs expected 17%, it's fine
- Variations are normal due to randomization
- Run for 5+ minutes to see true averages

### Problem: Generator crashes/exits
**Causes:**
- Out of memory
- Port already in use
- Frontend crashed

**Solutions:**
```bash
# Check system resources
free -h
df -h

# Restart services
docker-compose restart

# Lower worker count
NUM_WORKERS = 20
```

### Problem: Some services never get traffic
**Debug:**
```python
# Add this to see which service was selected
print(f"Selected service: {service}")

# Check if endpoint exists
curl http://localhost:3000/api/quote
# Should return 200, not 404
```

## Performance Tips

1. **CPU Usage:** Increase NUM_WORKERS gradually
2. **Network:** Monitor with `iftop` or similar
3. **Disk:** Metrics storage may use disk; ensure >10GB free
4. **Memory:** Each worker uses ~5-10MB; 500 workers = 2.5-5GB

## Comparison: generate_load.py vs locustfile.py

| Feature | generate_load.py | locustfile.py |
|---------|------------------|---------------|
| **Setup** | Standalone Python | Requires Locust |
| **Workers** | Thread-based | Coroutine-based |
| **Web UI** | No | Yes (8080) |
| **Indefinite** | Yes (Ctrl+C) | Yes (set duration 0) |
| **Customization** | Edit Python | Edit Python or UI |
| **Performance** | ~100-200 req/s | ~50-100 req/s |
| **Dependencies** | requests, stdlib | locust, plugins |
| **Best For** | Simple load gen | Complex scenarios |

## Example Complete Workflow

```bash
# Terminal 1: Start Docker Compose
docker-compose up -d

# Terminal 2: Wait for services to be ready
sleep 30

# Terminal 3: Run load generator
python generate_load.py

# Terminal 4 (optional): Monitor in Prometheus
watch -n 5 'curl -s http://localhost:9090/api/v1/query?query=request_count'

# Browser: Open Grafana dashboard
open http://localhost:3000

# After testing: Stop load generator
# Press Ctrl+C in Terminal 3
```

## Expected Results

After running for 5+ minutes with default configuration:

✅ All 9 services show non-zero request counts
✅ Load distribution matches weights (±5% variance is fine)
✅ Error rate < 5% (unless services are failing)
✅ No services idle or heavily skewed
✅ Metrics visible in Prometheus, Grafana, Jaeger
✅ Traces show requests from all services
✅ Resource usage reasonable (CPU < 70%, Memory < 80%)

## Files Modified

- **generate_load.py** - Complete rewrite with multi-service support
- **GENERATE_LOAD_IMPROVEMENTS.md** - This documentation

## Next Steps

1. Run the script: `python generate_load.py`
2. Let it run for 5-10 minutes
3. Check metrics in Prometheus/Grafana/Jaeger
4. Adjust NUM_WORKERS if needed for desired load
5. Monitor service-level distribution





