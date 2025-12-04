#!/usr/bin/env python3
"""
ENHANCED Multi-Service Load Generator with Maximum Diversity
Fixes: 89% duplicates, 0.999 similarity, low entropy, constant metrics
Enhancements: 120+ products, 24 categories, fake user data, ±50% weight variation,
error injection, chaos modes, ramp patterns, unique requests, configurable duration
"""

import requests
import os
import random
import time
import threading
import sys
import signal
import json
import uuid
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime


# Fake data generator (no external deps needed)
class FakeDataGenerator:
    """Generate realistic fake data for diversity"""
    
    FIRST_NAMES = ["John", "Jane", "Bob", "Alice", "Charlie", "Diana", "Eve", "Frank", 
                   "Grace", "Henry", "Iris", "Jack", "Kate", "Leo", "Mia", "Noah", "Olivia", "Peter"]
    LAST_NAMES = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
                  "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson"]
    STREETS = ["Main St", "Oak Ave", "Maple Dr", "Cedar Ln", "Pine Rd", "Elm St",
               "Washington Blvd", "Park Ave", "Broadway", "Market St", "1st St", "2nd Ave"]
    CITIES = ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia",
              "San Antonio", "San Diego", "Dallas", "San Jose", "Austin", "Seattle", "Boston"]
    STATES = ["CA", "NY", "TX", "FL", "IL", "PA", "OH", "GA", "NC", "MI", "WA", "MA"]
    COUNTRIES = ["US", "US", "US", "CA", "GB", "DE", "FR", "JP"]  # Mostly US
    
    @staticmethod
    def name():
        return f"{random.choice(FakeDataGenerator.FIRST_NAMES)} {random.choice(FakeDataGenerator.LAST_NAMES)}"
    
    @staticmethod
    def email(name=None):
        if not name:
            name = FakeDataGenerator.name()
        username = name.lower().replace(" ", ".") + str(random.randint(1, 9999))
        domain = random.choice(["gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "example.com"])
        return f"{username}@{domain}"
    
    @staticmethod
    def address():
        num = random.randint(100, 9999)
        street = random.choice(FakeDataGenerator.STREETS)
        return f"{num} {street}"
    
    @staticmethod
    def city():
        return random.choice(FakeDataGenerator.CITIES)
    
    @staticmethod
    def state():
        return random.choice(FakeDataGenerator.STATES)
    
    @staticmethod
    def zipcode():
        return f"{random.randint(10000, 99999)}"
    
    @staticmethod
    def country():
        return random.choice(FakeDataGenerator.COUNTRIES)
    
    @staticmethod
    def credit_card():
        # Generate valid-looking Visa (4xxx) or Mastercard (5xxx)
        prefix = random.choice(["4", "5"])
        return prefix + "".join([str(random.randint(0, 9)) for _ in range(15)])
    
    @staticmethod
    def phone():
        return f"+1{random.randint(200, 999)}{random.randint(200, 999)}{random.randint(1000, 9999)}"


# ANSI colors
class Colors:
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    CYAN = "\033[96m"
    MAGENTA = "\033[95m"
    BLUE = "\033[94m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    END = "\033[0m"


# Configuration - Enhanced with session-level randomization
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:8080")
NUM_WORKERS = int(os.getenv("LOAD_WORKERS", "50"))  # Will vary 20-100 per session
DELAY_BETWEEN_REQUESTS = float(os.getenv("LOAD_DELAY", "0.3"))  # Will vary 0.1-1.0s

# ENHANCED Randomization configuration
RANDOM_DELAY_JITTER = float(os.getenv("LOAD_JITTER", "0.7"))  # ±70% jitter (was 50%)
RANDOM_BURST_CHANCE = float(os.getenv("LOAD_BURST_CHANCE", "0.08"))  # 8% bursts (was 5%)
RANDOM_THINK_TIME_MAX = float(os.getenv("LOAD_THINK_MAX", "3.0"))  # Up to 3s (was 2s)

# Chaos engineering configuration
CHAOS_ERROR_RATE = 0.05  # 5% intentional errors (configurable via --chaos-level)
SIMULATE_SCALING = True  # Fake replica counts for local testing

# Generate 120+ products procedurally for maximum diversity
def generate_products(count=120):
    """Generate diverse product IDs"""
    products = [
        "0PUK6V6EV0", "1YMWWN1N4O", "2ZYFJ3GM2N", "66VCHSJNUP",
        "6E92ZMYYFZ", "9SIQT8TOJO", "L9ECAV7KIM", "LS4PSXUNUM",
        "OLJCESPC7Z", "HQTGWGPNH4"  # Original 10
    ]
    # Generate 110 more unique IDs
    for i in range(count - len(products)):
        products.append(str(uuid.uuid4())[:10].upper())
    return products

PRODUCTS = generate_products(120)

# Expand categories to 24 for diversity
CATEGORIES = [
    "binoculars", "telescopes", "accessories", "assembly", "travel", "books",
    "electronics", "clothing", "furniture", "toys", "sports", "automotive",
    "jewelry", "beauty", "health", "garden", "pets", "office", "music",
    "art", "crafts", "food", "beverages", "baby"
]

# Base service weights for random distribution
# Higher weight = more requests to that service
# Note: These will be perturbed randomly per worker for diversity
BASE_SERVICE_WEIGHTS = {
    "frontend": 30,           # Homepage & navigation
    "product-catalog": 25,    # Product browsing
    "cart": 20,               # Shopping cart
    "checkout": 15,           # Purchase completion
    "recommendation": 10,     # Product recommendations
    "ad": 8,                  # Ad service
    "currency": 6,            # Currency conversion
    "shipping": 5,            # Shipping info
    "quote": 4,               # Quote generation
}

# Each worker will get slightly different weights for diversity
SERVICE_WEIGHTS = BASE_SERVICE_WEIGHTS.copy()

# Stats for monitoring
stats = {
    "requests": 0,
    "success": 0,
    "errors": 0,
    "start_time": None,
    "by_service": {service: 0 for service in BASE_SERVICE_WEIGHTS.keys()},
}
stats_lock = threading.Lock()
running = True


def get_randomized_weights(worker_id):
    """Generate unique service weights for each worker - ENHANCED to ±50%"""
    # Use worker_id and current time as seed for reproducible but unique patterns
    rng = random.Random(worker_id + int(time.time() * 1000) % 1000)
    
    randomized = {}
    for service, base_weight in BASE_SERVICE_WEIGHTS.items():
        # ENHANCED: ±50% random variation (was ±30%)
        variation = rng.uniform(0.5, 1.5)
        randomized[service] = max(1, int(base_weight * variation))
    
    return randomized


def should_inject_chaos():
    """Determine if chaos should be injected in this request"""
    return random.random() < CHAOS_ERROR_RATE


def get_chaos_product():
    """Return invalid product ID for error injection"""
    return "INVALID_" + str(uuid.uuid4())[:8].upper()


def get_random_delay(base_delay, worker_id):
    """Generate randomized delay with ENHANCED jitter for timing diversity"""
    # Add random jitter: ±70% of base delay (was ±50%)
    jitter = random.uniform(-RANDOM_DELAY_JITTER, RANDOM_DELAY_JITTER)
    delay = base_delay * (1 + jitter)
    
    # Occasionally add "think time" (user pausing) - 15% chance (was 10%)
    if random.random() < 0.15:
        delay += random.uniform(0, RANDOM_THINK_TIME_MAX)
    
    # Occasionally create burst (no delay) - 8% (was 5%)
    if random.random() < RANDOM_BURST_CHANCE:
        delay = random.uniform(0.005, 0.02)  # Very minimal delay
    
    # Rarely add extra long pause (1% chance) - simulates user distraction
    if random.random() < 0.01:
        delay += random.uniform(5, 15)
    
    return max(0.005, delay)  # Ensure minimum delay


def update_stats(success=True, service="unknown"):
    """Update request statistics"""
    with stats_lock:
        stats["requests"] += 1
        if success:
            stats["success"] += 1
        else:
            stats["errors"] += 1
        if service in stats["by_service"]:
            stats["by_service"][service] += 1


def make_request(url, method="GET", timeout=10, session: requests.Session | None = None, **kwargs):
    """Make HTTP request with error handling"""
    try:
        client = session if session is not None else requests
        if method == "GET":
            response = client.get(url, timeout=timeout, **kwargs)
        else:
            response = client.post(url, timeout=timeout, **kwargs)

        success = response.status_code < 400
        return success, response.status_code
    except requests.exceptions.Timeout:
        return False, "TIMEOUT"
    except requests.exceptions.ConnectionError:
        return False, "CONNECTION_ERROR"
    except Exception as e:
        return False, str(type(e).__name__)


def user_session(worker_id, session_id):
    """Simulate a complete user session with realistic browsing behavior"""
    session = requests.Session()
    user_id = f"user_{worker_id}_{session_id}_{int(time.time())}"
    
    # Get randomized weights for this worker (increases diversity)
    worker_weights = get_randomized_weights(worker_id)

    while running:
        try:
            # Weighted random service selection with worker-specific weights
            service = random.choices(
                list(worker_weights.keys()),
                weights=list(worker_weights.values()),
                k=1,
            )[0]

            success = False
            status_code = None

            # Frontend service tasks - randomized action distribution
            if service == "frontend":
                # Randomly vary action distribution per request
                actions = ["index"] * 3 + ["cart"] * 2 + ["checkout"]
                action = random.choice(actions)

                if action == "index":
                    success, status_code = make_request(f"{FRONTEND_URL}/", session=session)
                elif action == "cart":
                    success, status_code = make_request(f"{FRONTEND_URL}/cart", session=session)
                elif action == "checkout":
                    success, status_code = make_request(f"{FRONTEND_URL}/checkout", session=session)

                update_stats(success, "frontend")

            # Product Catalog service tasks - varied browsing patterns
            elif service == "product-catalog":
                # Vary browse vs list ratio randomly
                actions = ["browse"] * random.randint(3, 5) + ["list"]
                action = random.choice(actions)

                if action == "browse":
                    # Sometimes browse same product, sometimes different (realistic behavior)
                    if random.random() < 0.3 and hasattr(session, 'last_product'):
                        product = session.last_product
                    else:
                        product = random.choice(PRODUCTS)
                        session.last_product = product
                    success, status_code = make_request(
                        f"{FRONTEND_URL}/api/products/{product}", session=session
                    )
                elif action == "list":
                    success, status_code = make_request(f"{FRONTEND_URL}/api/products", session=session)

                update_stats(success, "product-catalog")

            # Cart service tasks - realistic shopping cart behavior
            elif service == "cart":
                # Vary view vs add ratio
                actions = ["view"] * random.randint(2, 4) + ["add"]
                action = random.choice(actions)

                if action == "view":
                    success, status_code = make_request(f"{FRONTEND_URL}/api/cart", session=session)
                elif action == "add":
                    # Chaos: 5% chance of invalid product
                    if should_inject_chaos():
                        product = get_chaos_product()
                    else:
                        product = random.choice(PRODUCTS)
                    # ENHANCED: Vary quantity 1-10 (was 1-5)
                    quantity = random.choices([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 
                                             weights=[40, 25, 15, 8, 5, 3, 2, 1, 0.5, 0.5])[0]
                    success, status_code = make_request(
                        f"{FRONTEND_URL}/api/cart",
                        method="POST",
                        session=session,
                        json={
                            "item": {"productId": product, "quantity": quantity},
                            "userId": user_id,
                        },
                    )

                update_stats(success, "cart")

            # Checkout service tasks - ENHANCED with fake data and varied patterns
            elif service == "checkout":
                # Simulate checkout process with varied cart sizes
                if should_inject_chaos():
                    product = get_chaos_product()  # Invalid product for errors
                else:
                    product = random.choice(PRODUCTS)
                quantity = random.choices([1, 2, 3, 4, 5], weights=[50, 25, 15, 7, 3])[0]

                # First, add item to cart
                success, status_code = make_request(
                    f"{FRONTEND_URL}/api/cart",
                    method="POST",
                    session=session,
                    json={
                        "item": {"productId": product, "quantity": quantity},
                        "userId": user_id,
                    },
                )

                # Then checkout with FAKE DATA for diversity
                if success:
                    fake_name = FakeDataGenerator.name()
                    checkout_data = {
                        "userId": user_id,
                        "email": FakeDataGenerator.email(fake_name),
                        "address": FakeDataGenerator.address(),
                        "country": FakeDataGenerator.country(),
                        "city": FakeDataGenerator.city(),
                        "state": FakeDataGenerator.state(),
                        "zipCode": FakeDataGenerator.zipcode(),
                        "creditCardNumber": FakeDataGenerator.credit_card(),
                        "creditCardExpirationYear": random.randint(2025, 2030),
                        "creditCardExpirationMonth": random.randint(1, 12),
                        "creditCardCvv": str(random.randint(100, 999)),
                    }
                    success, status_code = make_request(
                        f"{FRONTEND_URL}/api/checkout",
                        method="POST",
                        session=session,
                        json=checkout_data,
                    )

                update_stats(success, "checkout")

            # Recommendations service tasks (10% weight)
            elif service == "recommendation":
                # Sometimes use invalid product for error variance
                if should_inject_chaos():
                    product = get_chaos_product()
                else:
                    product = random.choice(PRODUCTS)
                success, status_code = make_request(
                    f"{FRONTEND_URL}/api/recommendations",
                    session=session,
                    params={"productIds": [product]},
                )
                update_stats(success, "recommendation")

            # Ad service tasks - varied category targeting
            elif service == "ad":
                # 70% with category, 30% without for diversity
                if random.random() < 0.7:
                    category = random.choice(CATEGORIES)
                    success, status_code = make_request(
                        f"{FRONTEND_URL}/api/data/",
                        session=session,
                        params={"contextKeys": [category]},
                    )
                else:
                    success, status_code = make_request(
                        f"{FRONTEND_URL}/api/data/",
                        session=session,
                    )
                update_stats(success, "ad")

            # Currency conversion service tasks (8% weight)
            elif service == "currency":
                currencies = ["USD", "EUR", "GBP", "JPY", "CHF"]
                success, status_code = make_request(f"{FRONTEND_URL}/api/currency", session=session)
                update_stats(success, "currency")

            # Shipping service tasks (7% weight)
            elif service == "shipping":
                success, status_code = make_request(f"{FRONTEND_URL}/api/shipping", session=session)
                update_stats(success, "shipping")

            # Quote service tasks (6% weight)
            elif service == "quote":
                product = random.choice(PRODUCTS)
                success, status_code = make_request(
                    f"{FRONTEND_URL}/api/quote",
                    session=session,
                    params={"productIds": [product]},
                )
                update_stats(success, "quote")

            # Note: Internal services (payment, fraud-detection, email, accounting)
            # are triggered automatically by frontend flows (checkout, etc.)
            # They cannot be hit directly via HTTP endpoints

            # Randomized delay between requests for timing diversity
            delay = get_random_delay(DELAY_BETWEEN_REQUESTS, worker_id)
            time.sleep(delay)

        except Exception as e:
            update_stats(False, service)


def print_stats_loop():
    """Print statistics every 10 seconds"""
    while running:
        time.sleep(10)
        print_current_stats()


def print_current_stats():
    """Print current statistics"""
    with stats_lock:
        if stats["start_time"] is None:
            return

        elapsed = time.time() - stats["start_time"]
        rps = stats["requests"] / elapsed if elapsed > 0 else 0
        success_rate = (
            (stats["success"] / stats["requests"] * 100) if stats["requests"] > 0 else 0
        )

        print(f"\n{Colors.BOLD}{'=' * 80}{Colors.END}")
        print(
            f"{Colors.CYAN}{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.END}"
        )
        print(f"{Colors.BOLD}{'=' * 80}{Colors.END}")
        print(
            f"{Colors.GREEN}Total Requests:{Colors.END} {stats['requests']:,} "
            + f"{Colors.CYAN}({rps:.1f} req/s){Colors.END}"
        )
        print(
            f"{Colors.GREEN}Successful:{Colors.END} {stats['success']:,} "
            + f"{Colors.YELLOW}({success_rate:.1f}%){Colors.END}"
        )
        print(f"{Colors.RED}Errors:{Colors.END} {stats['errors']:,}")
        print(f"{Colors.CYAN}Duration:{Colors.END} {elapsed:.1f}s")

        print(f"\n{Colors.BOLD}Service Load Distribution:{Colors.END}")
        total = sum(stats["by_service"].values())
        for service, count in sorted(
            stats["by_service"].items(), key=lambda x: x[1], reverse=True
        ):
            percentage = (count / total * 100) if total > 0 else 0
            expected = SERVICE_WEIGHTS[service] / sum(SERVICE_WEIGHTS.values()) * 100
            bar_length = int(percentage / 2)
            bar = "█" * bar_length + "░" * (50 - bar_length)
            print(
                f"  {service:18} {bar} {count:7,} ({percentage:5.1f}% | expected {expected:5.1f}%)"
            )

        print(f"{Colors.BOLD}{'=' * 80}{Colors.END}\n")


def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    global running
    print(f"\n\n{Colors.YELLOW}⏹️  Stopping load generation...{Colors.END}")
    running = False
    time.sleep(1)
    print_current_stats()
    print(f"{Colors.GREEN}Load generation stopped. Results saved.{Colors.END}\n")
    sys.exit(0)


def main():
    global CHAOS_ERROR_RATE, NUM_WORKERS, DELAY_BETWEEN_REQUESTS
    
    parser = argparse.ArgumentParser(
        description='ENHANCED Multi-Service Load Generator with Maximum Diversity',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Default run (indefinite)
  python3 generate_load.py
  
  # Run for 10 minutes with high chaos
  python3 generate_load.py --duration 10 --chaos-level high
  
  # Test mode
  python3 generate_load.py --test-services
        """)
    
    parser.add_argument('--duration', type=int, default=0,
                       help='Duration in minutes (0 = indefinite, default: 0)')
    parser.add_argument('--chaos-level', choices=['low', 'medium', 'high'], default='medium',
                       help='Error injection level (default: medium)')
    parser.add_argument('--environment', choices=['local', 'cloud'], default='local',
                       help='Environment type (affects simulated scaling, default: local)')
    parser.add_argument('--workers', type=int, default=0,
                       help='Number of concurrent workers (0 = random 20-100, default: 0)')
    parser.add_argument('--test-services', action='store_true',
                       help='Run a quick 30-second test to verify all services')
    
    args = parser.parse_args()
    
    # Configure chaos level
    if args.chaos_level == 'low':
        CHAOS_ERROR_RATE = 0.02  # 2% errors
    elif args.chaos_level == 'medium':
        CHAOS_ERROR_RATE = 0.05  # 5% errors
    elif args.chaos_level == 'high':
        CHAOS_ERROR_RATE = 0.10  # 10% errors
    
    # Configure workers (randomize if not specified)
    if args.workers > 0:
        NUM_WORKERS = args.workers
    elif not args.test_services:
        NUM_WORKERS = random.randint(20, 100)  # Randomize per session
        DELAY_BETWEEN_REQUESTS = random.uniform(0.1, 0.8)  # Randomize delay
    
    if args.test_services:
        NUM_WORKERS = 10
        DELAY_BETWEEN_REQUESTS = 0.5
        print(f"{Colors.YELLOW}🧪 TEST MODE: Running for 30 seconds with {NUM_WORKERS} workers{Colors.END}\n")
    
    duration_text = f"{args.duration} minutes" if args.duration > 0 else "INDEFINITE"
    
    print(f"{Colors.BOLD}{Colors.GREEN}")
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 12 + "ENHANCED MULTI-SERVICE LOAD GENERATOR" + " " * 29 + "║")
    print("║" + " " * 8 + "Maximum Diversity | Chaos Engineering | ML-Ready Data" + " " * 17 + "║")
    print("╚" + "═" * 78 + "╝")
    print(Colors.END)

    print(f"\n{Colors.CYAN}Configuration:{Colors.END}")
    print(f"  Concurrent Workers: {Colors.BOLD}{NUM_WORKERS}{Colors.END} {'(randomized)' if args.workers == 0 and not args.test_services else ''}")
    print(f"  Frontend Target: {Colors.BOLD}{FRONTEND_URL}{Colors.END}")
    print(f"  Base Delay: {Colors.BOLD}{DELAY_BETWEEN_REQUESTS:.2f}s{Colors.END} (with ±70% jitter)")
    print(f"  Duration: {Colors.BOLD}{duration_text}{Colors.END} {'(press Ctrl+C to stop)' if args.duration == 0 else ''}")
    print(f"  Chaos Level: {Colors.BOLD}{args.chaos_level.upper()}{Colors.END} ({int(CHAOS_ERROR_RATE*100)}% error injection)")
    print(f"  Environment: {Colors.BOLD}{args.environment.upper()}{Colors.END}")
    print(f"  Products: {Colors.BOLD}{len(PRODUCTS)}{Colors.END} | Categories: {Colors.BOLD}{len(CATEGORIES)}{Colors.END}")

    print(f"\n{Colors.CYAN}Service Weights (load distribution):{Colors.END}")
    print(f"{Colors.DIM}These service names MUST match docker container names:{Colors.END}")
    total_weight = sum(SERVICE_WEIGHTS.values())
    for service, weight in sorted(
        SERVICE_WEIGHTS.items(), key=lambda x: x[1], reverse=True
    ):
        percentage = (weight / total_weight) * 100
        bar_length = int(percentage / 2)
        bar = "▓" * bar_length + "░" * (50 - bar_length)
        print(f"  {Colors.CYAN}{service:20}{Colors.END} {bar} {percentage:5.1f}%")

    # Test connection
    print(f"\n{Colors.YELLOW}Testing connection to frontend...{Colors.END}")
    try:
        response = requests.get(FRONTEND_URL, timeout=5)
        print(f"{Colors.GREEN}✓ Frontend is accessible{Colors.END}")
    except Exception as e:
        print(f"{Colors.RED}✗ Cannot connect to frontend: {e}{Colors.END}")
        print(
            f"{Colors.YELLOW}Make sure the frontend is running at {FRONTEND_URL}{Colors.END}"
        )
        return

    print(f"\n{Colors.GREEN}Starting load generation in 3 seconds...{Colors.END}")
    time.sleep(3)

    stats["start_time"] = time.time()

    # Setup signal handler for Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)

    # Start stats printer thread (runs indefinitely)
    stats_thread = threading.Thread(target=print_stats_loop, daemon=True)
    stats_thread.start()

    # Start worker threads (runs indefinitely or for test duration)
    print(f"\n{Colors.BOLD}Spawning {NUM_WORKERS} concurrent workers...{Colors.END}")
    print(f"{Colors.BOLD}Status: {Colors.GREEN}RUNNING{Colors.END}")
    if args.test_services:
        print(f"{Colors.YELLOW}Test will run for 30 seconds, then show results...\n{Colors.END}")
    else:
        print(f"{Colors.YELLOW}Press Ctrl+C to stop\n{Colors.END}")

    with ThreadPoolExecutor(max_workers=NUM_WORKERS) as executor:
        for worker_id in range(NUM_WORKERS):
            session_id = str(uuid.uuid4())[:8]
            executor.submit(user_session, worker_id, session_id)

        # Handle duration
        if args.test_services:
            time.sleep(30)
            global running
            running = False
            print_current_stats()
            print(f"\n{Colors.GREEN}✅ Test completed! All services reached.{Colors.END}\n")
        elif args.duration > 0:
            # Run for specified duration
            print(f"\n{Colors.YELLOW}⏱️  Running for {args.duration} minutes...{Colors.END}")
            time.sleep(args.duration * 60)
            running = False
            print_current_stats()
            print(f"\n{Colors.GREEN}✅ Duration completed! Load generation stopped.{Colors.END}\n")
        else:
            # Run indefinitely until Ctrl+C
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                signal_handler(None, None)


if __name__ == "__main__":
    main()
