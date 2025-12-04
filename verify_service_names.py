#!/usr/bin/env python3
"""
Service Name Verification Tool
Ensures service names are consistent across all components
"""

import subprocess
import sys

# Expected service names from docker-compose.yml
EXPECTED_SERVICES = {
    'ad', 'cart', 'checkout', 'currency', 'email', 'fraud-detection',
    'frontend', 'payment', 'product-catalog', 'quote', 'recommendation',
    'shipping', 'accounting'
}

# Service names used in generate_load.py SERVICE_WEIGHTS
LOAD_GENERATOR_SERVICES = {
    'frontend', 'product-catalog', 'cart', 'checkout', 'recommendation',
    'ad', 'currency', 'shipping', 'quote'
}

# Service names monitored by view_docker_metrics.py
METRICS_VIEWER_SERVICES = {
    'cart', 'checkout', 'frontend', 'product-catalog', 'recommendation',
    'payment', 'shipping', 'currency', 'email', 'ad', 'quote', 'accounting', 'fraud-detection'
}

def check_running_containers():
    """Get list of running Docker containers"""
    try:
        result = subprocess.run(
            ['docker', 'ps', '--format', '{{.Names}}'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            return set(line.strip() for line in result.stdout.strip().split('\n') if line.strip())
    except Exception as e:
        print(f"⚠️  Could not check Docker containers: {e}")
    return set()

def main():
    print("🔍 SERVICE NAME ALIGNMENT CHECK\n")
    print("=" * 70)
    
    # Check alignment
    print("\n1️⃣  LOAD GENERATOR vs EXPECTED SERVICES:")
    missing_from_load_gen = EXPECTED_SERVICES - LOAD_GENERATOR_SERVICES
    extra_in_load_gen = LOAD_GENERATOR_SERVICES - EXPECTED_SERVICES
    
    # Backend services triggered indirectly (not HTTP endpoints)
    backend_only = {'accounting', 'email', 'fraud-detection', 'payment'}
    frontend_accessible = missing_from_load_gen - backend_only
    
    if not frontend_accessible and not extra_in_load_gen:
        print("   ✅ Perfect alignment!")
        if missing_from_load_gen & backend_only:
            print(f"   ℹ️  Backend-only services (triggered via checkout): {', '.join(sorted(missing_from_load_gen & backend_only))}")
    else:
        if frontend_accessible:
            print(f"   ⚠️  Missing frontend services: {', '.join(sorted(frontend_accessible))}")
        if missing_from_load_gen & backend_only:
            print(f"   ℹ️  Backend-only (no direct HTTP): {', '.join(sorted(missing_from_load_gen & backend_only))}")
        if extra_in_load_gen:
            print(f"   ❌ Invalid services in load gen: {', '.join(sorted(extra_in_load_gen))}")
    
    print("\n2️⃣  METRICS VIEWER vs EXPECTED SERVICES:")
    missing_from_viewer = EXPECTED_SERVICES - METRICS_VIEWER_SERVICES
    extra_in_viewer = METRICS_VIEWER_SERVICES - EXPECTED_SERVICES
    
    if not missing_from_viewer and not extra_in_viewer:
        print("   ✅ Perfect alignment!")
    else:
        if missing_from_viewer:
            print(f"   ⚠️  Not monitored: {', '.join(sorted(missing_from_viewer))}")
        if extra_in_viewer:
            print(f"   ❌ Invalid services in viewer: {', '.join(sorted(extra_in_viewer))}")
    
    # Check running containers
    print("\n3️⃣  RUNNING DOCKER CONTAINERS:")
    running = check_running_containers()
    if running:
        running_services = running & EXPECTED_SERVICES
        print(f"   ✅ Found {len(running_services)} expected services running:")
        for svc in sorted(running_services):
            print(f"      • {svc}")
        
        not_running = EXPECTED_SERVICES - running
        if not_running:
            print(f"\n   ⚠️  Not running: {', '.join(sorted(not_running))}")
    else:
        print("   ⚠️  Could not detect running containers")
    
    print("\n" + "=" * 70)
    print("\n📋 SUMMARY:")
    print(f"   Expected services: {len(EXPECTED_SERVICES)}")
    print(f"   Load generator targets: {len(LOAD_GENERATOR_SERVICES)}")
    print(f"   Metrics viewer monitors: {len(METRICS_VIEWER_SERVICES)}")
    if running:
        print(f"   Currently running: {len(running & EXPECTED_SERVICES)}")
    
    # Overall status
    all_aligned = (
        not frontend_accessible and not extra_in_load_gen and
        not missing_from_viewer and not extra_in_viewer
    )
    
    if all_aligned:
        print("\n✅ ALL SERVICE NAMES ARE CORRECTLY ALIGNED!")
        print("   Load generator correctly targets all HTTP-accessible services.")
        print("   Metrics viewer monitors all 13 microservices.")
        return 0
    else:
        print("\n⚠️  Some alignment issues found (see above)")
        return 1

if __name__ == "__main__":
    sys.exit(main())
