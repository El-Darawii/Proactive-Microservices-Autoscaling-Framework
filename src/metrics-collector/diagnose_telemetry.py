#!/usr/bin/env python3
"""
Telemetry Diagnosis Tool
Checks what service names and metrics are actually available in Prometheus
"""

import asyncio
import aiohttp
import json
import os
from collections import defaultdict

PROMETHEUS_URL = os.getenv('PROMETHEUS_URL', 'http://prometheus:9090')

async def query_prometheus(session, query):
    """Query Prometheus"""
    try:
        url = f"{PROMETHEUS_URL}/api/v1/query"
        params = {'query': query}
        async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as response:
            if response.status == 200:
                data = await response.json()
                return data.get('data', {}).get('result', [])
    except Exception as e:
        print(f"Error querying: {e}")
    return []

async def diagnose():
    """Run diagnostic checks"""
    async with aiohttp.ClientSession() as session:
        print("=" * 80)
        print("TELEMETRY DIAGNOSIS REPORT")
        print("=" * 80)
        
        # Check 1: What service_name values exist in http metrics?
        print("\n1️⃣  SERVICE NAMES IN HTTP METRICS:")
        print("-" * 80)
        
        queries = [
            'http_server_duration_milliseconds_count',
            'http_server_request_duration_seconds_count',
            'rpc_server_duration_milliseconds_count'
        ]
        
        service_names = set()
        for metric in queries:
            result = await query_prometheus(session, f'{metric}')
            if result:
                print(f"\n   ✓ Found metric: {metric}")
                for item in result[:10]:  # Show first 10
                    labels = item.get('metric', {})
                    svc = labels.get('service_name') or labels.get('service') or labels.get('job')
                    if svc:
                        service_names.add(svc)
                        print(f"      - service_name: {svc}")
            else:
                print(f"   ✗ No data for: {metric}")
        
        print(f"\n   📋 Unique service names found: {sorted(service_names)}")
        
        # Check 2: Specific service checks
        print("\n2️⃣  CHECKING EXPECTED SERVICES:")
        print("-" * 80)
        
        expected = ['recommendation', 'currency', 'shipping', 'quote', 'ad']
        for service in expected:
            query = f'http_server_duration_milliseconds_count{{service_name="{service}"}}'
            result = await query_prometheus(session, query)
            if result:
                print(f"   ✅ {service:20} - Found {len(result)} time series")
            else:
                print(f"   ❌ {service:20} - NO DATA")
                # Try alternative label names
                alt_query = f'http_server_duration_milliseconds_count{{service="{service}"}}'
                alt_result = await query_prometheus(session, alt_query)
                if alt_result:
                    print(f"      💡 Found using 'service' label instead of 'service_name'!")
        
        # Check 3: What label names are used?
        print("\n3️⃣  LABEL NAMES IN USE:")
        print("-" * 80)
        
        result = await query_prometheus(session, 'http_server_duration_milliseconds_count')
        if result and len(result) > 0:
            labels = result[0].get('metric', {})
            print(f"   Available labels: {list(labels.keys())}")
        
        # Check 4: Service name patterns
        print("\n4️⃣  SERVICE NAME PATTERNS:")
        print("-" * 80)
        
        # Check if services use underscores vs hyphens
        for service in ['recommendation', 'recommendationservice', 
                       'recommendation-service', 'ad', 'adservice', 'ad-service']:
            query = f'up{{service_name="{service}"}}'
            result = await query_prometheus(session, query)
            if result:
                print(f"   ✓ Found: {service}")
        
        print("\n" + "=" * 80)
        print("RECOMMENDATIONS:")
        print("=" * 80)
        
        if not service_names:
            print("⚠️  No service_name labels found!")
            print("   - Check if services are exporting telemetry")
            print("   - Check if metrics are reaching Prometheus")
        else:
            missing = set(expected) - service_names
            if missing:
                print(f"⚠️  Missing services: {missing}")
                print("   - These services may use different service_name values")
                print("   - Or they may not be instrumented yet")

if __name__ == "__main__":
    asyncio.run(diagnose())
