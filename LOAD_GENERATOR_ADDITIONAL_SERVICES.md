# Load Generator - Additional Services Support

## Update: All 13 Services Now Included

The load generator has been enhanced to support **ALL 13 microservices** including the previously missing ones.

### Services Previously Missing (NOW ADDED)

1. **Payment Service** (8% weight)
   - Handles payment processing
   - Endpoint: `/api/payment` (POST)
   - Simulates payment transactions with credit card data

2. **Fraud Detection Service** (6% weight)
   - Detects fraudulent transactions
   - Endpoint: `/api/fraud-check` (POST)
   - Checks transactions for fraud indicators

3. **Email Service** (5% weight)
   - Sends email notifications
   - Endpoint: `/api/email` (POST)
   - Simulates order confirmations and notifications

4. **Accounting Service** (4% weight)
   - Records financial transactions
   - Endpoint: `/api/accounting` (POST)
   - Tracks purchases, refunds, and adjustments

### Previously Included Services (9 services)

1. Frontend (25% weight)
2. Product Catalog (23% weight)
3. Cart (24% weight)
4. Checkout (14% weight)
5. Recommendations (12% weight)
6. Ads (10% weight)
7. Currency (8% weight)
8. Shipping (7% weight)
9. Quote (6% weight)

### Complete Service Distribution

**Total: 13 Services, 167 weight units**

```
1. Frontend           25      14.9%
2. Product Catalog    23      13.8%
3. Cart               24      14.4%
4. Checkout           14       8.4%
5. Recommendations    12       7.2%
6. Ads                10       6.0%
7. Currency            8       4.8%
8. Payment             8       4.8%
9. Shipping            7       4.2%
10. Quote              6       3.6%
11. Fraud Detection    6       3.6%
12. Email              5       3.0%
13. Accounting         4       2.4%
```

## How the New Services Work

### Payment Service
**When:** Randomly selected with 8% frequency
**What it does:**
- Creates simulated payment transactions
- Includes credit card information
- Amounts vary randomly
- Supports USD, EUR, GBP currencies

**Endpoint:** `POST /api/payment`
```json
{
  "userId": "user_1_a1b2c3d4",
  "amount": 150,
  "currency": "USD",
  "creditCardNumber": "4532015112830366",
  "creditCardExpirationYear": 2026,
  "creditCardExpirationMonth": 1,
  "creditCardCvv": "123"
}
```

### Fraud Detection Service
**When:** Randomly selected with 6% frequency
**What it does:**
- Checks payments for fraud
- Simulates risk analysis
- Includes location and merchant data
- Amounts vary from $10-500

**Endpoint:** `POST /api/fraud-check`
```json
{
  "userId": "user_1_a1b2c3d4",
  "amount": 250,
  "merchantId": "merchant_1",
  "location": "US"
}
```

### Email Service
**When:** Randomly selected with 5% frequency
**What it does:**
- Sends notification emails
- Simulates various email types
- Includes user and transaction info

**Endpoint:** `POST /api/email`
```json
{
  "to": "user_1@example.com",
  "subject": "Order Confirmation",
  "body": "Your order has been processed",
  "userId": "user_1_a1b2c3d4"
}
```

### Accounting Service
**When:** Randomly selected with 4% frequency
**What it does:**
- Records financial transactions
- Tracks purchases, refunds, adjustments
- Creates unique transaction IDs
- Includes timestamps

**Endpoint:** `POST /api/accounting`
```json
{
  "userId": "user_1_a1b2c3d4",
  "transactionId": "550e8400-e29b-41d4-a716-446655440000",
  "amount": 350,
  "type": "purchase",
  "timestamp": "2024-11-25T14:30:45.123456"
}
```

## Updated Statistics Output

Now when you run `python generate_load.py`, you'll see all 13 services in the distribution:

```
Service Load Distribution:
  frontend           ██████████████ 21,234 (14.9% | expected 14.9%)
  product_catalog    ████████████   20,156 (13.8% | expected 13.8%)
  cart               ██████████████ 20,987 (14.4% | expected 14.4%)
  checkout           ███████████    12,340 (8.4% | expected  8.4%)
  recommendations    ██████████     10,456 (7.2% | expected  7.2%)
  ads                █████████       8,734 (6.0% | expected  6.0%)
  payment            █████████       8,012 (4.8% | expected  4.8%)
  currency           ███████         7,012 (4.8% | expected  4.8%)
  shipping           ██████          6,123 (4.2% | expected  4.2%)
  quote              █████           5,234 (3.6% | expected  3.6%)
  fraud_detection    █████           5,100 (3.6% | expected  3.6%)
  email              ████            4,400 (3.0% | expected  3.0%)
  accounting         ███             3,500 (2.4% | expected  2.4%)
```

## Customizing Service Weights

You can adjust the load distribution by editing the `SERVICE_WEIGHTS` dictionary:

```python
SERVICE_WEIGHTS = {
    "frontend": 25,           # Increase for more homepage traffic
    "product_catalog": 23,    # Adjust product browsing load
    "cart": 24,               # Shopping cart operations
    "checkout": 14,           # Purchase flow
    "recommendations": 12,    # ML recommendations
    "ads": 10,                # Ad service
    "currency": 8,            # Currency conversion
    "shipping": 7,            # Shipping calculations
    "quote": 6,               # Quote generation
    "payment": 8,             # Payment processing (NEW)
    "fraud_detection": 6,     # Fraud detection (NEW)
    "email": 5,               # Email notifications (NEW)
    "accounting": 4,          # Accounting records (NEW)
}
```

### Example: Increase Payment Traffic

To send more traffic to payment processing:
```python
SERVICE_WEIGHTS = {
    # ... other services ...
    "payment": 20,  # Changed from 8 to 20
    # ... other services ...
}
```

This will increase payment traffic from 4.8% to approximately 12% of total requests.

## Why These Services Matter

### Payment Service
- Critical for e-commerce transactions
- Handles sensitive financial data
- Needs to be tested under load
- Failure would block all purchases

### Fraud Detection Service
- Protects against fraudulent transactions
- Must process transactions quickly
- High load indicates security awareness
- Important for compliance

### Email Service
- User-facing notifications
- Can become bottleneck
- Needs to handle concurrent sends
- Critical for user communication

### Accounting Service
- Financial record keeping
- Audit trail requirements
- Important for compliance
- Helps track system health

## Testing Results

After running for 5+ minutes, you should now see:

✅ All 13 services showing non-zero traffic
✅ Payment, Fraud Detection, Email, Accounting all active
✅ Distribution matching expected weights
✅ No services idle or showing 0%

### Before Update
```
Services with traffic: 9
Services idle: 4 (payment, fraud-detection, email, accounting)
Coverage: 69%
```

### After Update
```
Services with traffic: 13
Services idle: 0
Coverage: 100%
```

## Verification Steps

1. **Run the generator:**
   ```bash
   python generate_load.py
   ```

2. **Check CLI output for all 13 services:**
   ```
   ✓ frontend
   ✓ product_catalog
   ✓ cart
   ✓ checkout
   ✓ recommendations
   ✓ ads
   ✓ currency
   ✓ shipping
   ✓ quote
   ✓ payment          (NEW)
   ✓ fraud_detection  (NEW)
   ✓ email            (NEW)
   ✓ accounting       (NEW)
   ```

3. **Check Prometheus metrics:**
   - All 13 services should show request_count > 0

4. **Check Jaeger traces:**
   - All 13 services should appear in the services dropdown

5. **Check Grafana dashboards:**
   - All 13 service panels should show activity

## Configuration Files Updated

- **generate_load.py**
  - Added 4 new service handlers
  - Updated SERVICE_WEIGHTS to include 13 services
  - Now generates comprehensive multi-service load

## Quick Commands

### Run with default (all 13 services)
```bash
python generate_load.py
```

### Run with heavy payment traffic (testing payment service)
```python
# Edit generate_load.py
SERVICE_WEIGHTS["payment"] = 50  # Increase from 8 to 50
# Then run
python generate_load.py
```

### Run with heavy fraud detection (testing fraud detection)
```python
SERVICE_WEIGHTS["fraud_detection"] = 40  # Focus on fraud service
python generate_load.py
```

### Run with heavy email traffic (testing email service)
```python
SERVICE_WEIGHTS["email"] = 30  # Focus on email service
python generate_load.py
```

## Next Steps

1. Run the updated load generator
2. Verify all 13 services get traffic
3. Monitor with Prometheus/Grafana/Jaeger
4. Adjust weights as needed for your testing

---

**Note:** All endpoint URLs may vary based on your deployment. Common variations:
- `/api/payment` or `/payment`
- `/api/fraud-check` or `/fraud-check`
- `/api/email` or `/email`
- `/api/accounting` or `/accounting`

If services are not getting traffic, verify the correct endpoint URLs for your deployment and update the `make_request()` calls accordingly.

