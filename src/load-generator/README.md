# Load Generator

The load generator creates simulated traffic to the demo and distributes load across **all microservices simultaneously** with random weighting.

## Features

✅ **Simultaneous Multi-Service Load Distribution** - All backend services receive traffic concurrently
✅ **Random Weighted Load** - Services get random weights to simulate realistic traffic patterns
✅ **Continuous Indefinite Execution** - Runs continuously until manually stopped
✅ **Reduced Wait Times** - Between 0.5-2 seconds to generate high frequency traffic
✅ **Full Service Coverage** - Includes tasks for:
   - Frontend (20% weight)
   - Product Catalog (15% weight)
   - Recommendations (12% weight)
   - Cart Service (14% weight)
   - Checkout Service (10% weight)
   - Ad Service (10% weight)
   - Currency Service (8% weight)
   - Shipping Service (7% weight)
   - Quote Service (6% weight)

## Accessing the Load Generator

You can access the Locust web interface at `http://localhost:8080/loadgen/`.

## Running the Load Generator

### Quick Start
```bash
# With default number of users (10)
locust -f locustfile.py --host http://frontend:3000

# With specific number of users
locust -f locustfile.py --host http://frontend:3000 -u 50 -r 10

# With headless mode (no UI, runs indefinitely)
locust -f locustfile.py --host http://frontend:3000 -u 100 -r 20 --headless -t 0
```

### Parameters Explained
- `-u`: Number of concurrent users (simulated clients)
- `-r`: Ramp-up rate (users spawned per second)
- `--headless`: Run without web UI
- `-t`: Duration (0 = infinite/indefinite)
- `--host`: Target URL (should point to frontend service)

### Docker Compose Usage
If running via docker-compose, the load generator should automatically start with the demo.

## How the Load Distribution Works

The improved load generator uses **Locust's @task decorator with weights** to distribute requests:

```python
@task(20)  # Frontend - 20% of requests
def index(self): ...

@task(15)  # Product Catalog - 15% of requests  
def browse_product(self): ...

@task(12)  # Recommendations - 12% of requests
def get_recommendations(self): ...
```

**Key Improvements:**

1. **All services get simultaneous traffic** - Each virtual user executes tasks across different services
2. **Weighted distribution** - Higher weight = more requests (but never 0%)
3. **Reduced wait times** - `between(0.5, 2)` seconds instead of `between(1, 10)` for continuous load
4. **Comprehensive endpoint coverage** - Added missing service endpoints:
   - Currency conversion (`/api/currency`)
   - Shipping (`/api/shipping`)
   - Quote service (`/api/quote`)
   - Product list (`/api/products`)

## Monitoring Load Generation

### View Load in Real-time
1. Open Locust UI: `http://localhost:8080/loadgen/`
2. Check service metrics in Prometheus: `http://localhost:9090/`
3. View traces in Jaeger: `http://localhost:16686/`
4. Check Grafana dashboards: `http://localhost:3000/`

### Expected Behavior
- All services should show non-zero request counts
- No service should remain idle for extended periods
- Metrics should show requests distributed across all endpoints
- Traces should include requests from all backend services

## Task Weights Summary

| Service | Task Weights | Total Weight | Purpose |
|---------|-------------|--------------|---------|
| Frontend | index(20) + flood(5) | 25 | Navigation & stress test |
| Product Catalog | browse(15) + list(8) | 23 | Product browsing |
| Cart | view(14) + add(10) | 24 | Shopping cart operations |
| Checkout | single(8) + multi(6) | 14 | Purchase flows |
| Recommendations | get_recommendations(12) | 12 | Personalization service |
| Ad Service | get_ads(10) | 10 | Ad targeting |
| Currency | get_currency(8) | 8 | Currency conversion |
| Shipping | get_shipping(7) | 7 | Shipping info |
| Quote | get_quote(6) | 6 | Quote generation |

## Troubleshooting

### Some services still show no traffic
- Ensure load generator is running with sufficient users: `locust -u 100 -r 20`
- Check if services are healthy: `docker-compose ps`
- Verify services aren't returning errors in logs
- Try increasing user count or ramp-up rate

### Load seems uneven
- This is expected due to random weighting - run for longer periods to see average distribution
- To verify, check metrics over 5+ minute windows

### Load generator exits
- Run with `-t 0` for infinite run: `locust -u 50 -r 10 -t 0 --headless`
- Or use Locust UI and set duration to 0 (infinite)

## Modifying the Load Generator

To adjust task weights or add new endpoints:

1. Edit the `@task(weight)` decorator on specific methods
2. Adjust `wait_time = between(X, Y)` to change request frequency
3. Add new service tasks following the pattern of existing ones
4. Restart the load generator

See the [Locust documentation](https://docs.locust.io/en/2.16.0/writing-a-locustfile.py) for more advanced customization.
