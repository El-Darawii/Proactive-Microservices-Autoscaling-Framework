#!/usr/bin/env python3
"""
Real-time metrics collector for ML autoscaling training data.
Collects comprehensive service metrics and outputs structured JSON logs.
"""

import asyncio
import json
import logging
import time
from datetime import datetime
from typing import Dict, List, Optional
import aiohttp
import psutil
import os
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class ServiceMetrics:
    """Structured metrics for a service - optimized for ML training"""
    # Timestamp and identification
    timestamp: str
    service: str
    
    # Performance Metrics (from Prometheus/OpenTelemetry)
    rps: float
    latency_p50_ms: float
    latency_p95_ms: float
    latency_p99_ms: float
    latency_mean_ms: float
    error_rate: float
    success_rate: float
    
    # Scaling Context
    replica_count: int

class MetricsCollector:
    def __init__(self):
        self.prometheus_url = os.getenv('PROMETHEUS_URL', 'http://prometheus:9090')
        # Only HTTP-accessible services that receive direct traffic from load generator
        self.services = [
            'frontend', 'product-catalog', 'cart', 'checkout', 'ad', 'quote'
        ]
        self.session = None
        # Use 2m window for rate calculations to ensure enough data points
        self.rate_window = '2m'
        
    async def start(self):
        """Initialize the metrics collector"""
        self.session = aiohttp.ClientSession()
        logger.info("Metrics collector started")
        
    async def stop(self):
        """Cleanup resources"""
        if self.session:
            await self.session.close()
            
    async def query_prometheus(self, query: str) -> Optional[List]:
        """Query Prometheus for metrics"""
        try:
            url = f"{self.prometheus_url}/api/v1/query"
            params = {'query': query}
            
            async with self.session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as response:
                if response.status == 200:
                    data = await response.json()
                    result = data.get('data', {}).get('result', [])
                    return result
                else:
                    logger.warning(f"Prometheus query failed: {response.status} for query: {query[:100]}")
                    return []
        except asyncio.TimeoutError:
            logger.error(f"Timeout querying Prometheus: {query[:100]}")
            return []
        except Exception as e:
            logger.error(f"Error querying Prometheus: {e}, query: {query[:100]}")
            return []
            
    async def get_service_rps(self, service: str) -> float:
        """Get requests per second for a service"""
        # Try multiple metric and label combinations
        queries_to_try = [
            # Standard OpenTelemetry metrics with service_name label
            f'sum(rate(http_server_duration_milliseconds_count{{service_name="{service}"}}[{self.rate_window}]))',
            f'sum(rate(http_server_request_duration_seconds_count{{service_name="{service}"}}[{self.rate_window}]))',
            # Alternative label name: service
            f'sum(rate(http_server_duration_milliseconds_count{{service="{service}"}}[{self.rate_window}]))',
            f'sum(rate(http_server_request_duration_seconds_count{{service="{service}"}}[{self.rate_window}]))',
            # Alternative label name: job
            f'sum(rate(http_server_duration_milliseconds_count{{job="{service}"}}[{self.rate_window}]))',
            # gRPC metrics
            f'sum(rate(rpc_server_duration_milliseconds_count{{service_name="{service}"}}[{self.rate_window}]))',
        ]
        
        for query in queries_to_try:
            result = await self.query_prometheus(query)
            if result and len(result) > 0:
                value = result[0]['value'][1]
                if value != 'NaN' and float(value) > 0:
                    return float(value)
        
        return 0.0
        
    async def get_service_latency(self, service: str, percentile: str) -> float:
        """Get latency percentile for a service"""
        # Try multiple label variations
        queries_to_try = [
            f'histogram_quantile({percentile}, sum(rate(http_server_duration_milliseconds_bucket{{service_name="{service}"}}[{self.rate_window}])) by (le))',
            f'histogram_quantile({percentile}, sum(rate(http_server_duration_milliseconds_bucket{{service="{service}"}}[{self.rate_window}])) by (le))',
            f'histogram_quantile({percentile}, sum(rate(http_server_request_duration_seconds_bucket{{service_name="{service}"}}[{self.rate_window}])) by (le)) * 1000',
            f'histogram_quantile({percentile}, sum(rate(rpc_server_duration_milliseconds_bucket{{service_name="{service}"}}[{self.rate_window}])) by (le))',
        ]
        
        for query in queries_to_try:
            result = await self.query_prometheus(query)
            if result and len(result) > 0:
                value = result[0]['value'][1]
                if value != 'NaN' and float(value) > 0:
                    return float(value)
        
        return 0.0
        
    async def get_service_cpu(self, service: str) -> float:
        """Get CPU usage percentage for a service"""
        # Try process CPU metrics
        query = f'rate(process_cpu_seconds_total{{service_name="{service}"}}[{self.rate_window}]) * 100'
        result = await self.query_prometheus(query)
        if result and len(result) > 0:
            value = result[0]['value'][1]
            if value != 'NaN':
                return float(value)
        
        # Fallback to runtime CPU metrics
        query = f'rate(runtime_cpuTime{{service_name="{service}"}}[{self.rate_window}]) * 100'
        result = await self.query_prometheus(query)
        if result and len(result) > 0:
            value = result[0]['value'][1]
            if value != 'NaN':
                return float(value)
        
        return 0.0
        
    async def get_service_memory(self, service: str) -> float:
        """Get memory usage in MB for a service"""
        query = f'process_resident_memory_bytes{{service_name="{service}"}} / 1024 / 1024'
        result = await self.query_prometheus(query)
        if result:
            return float(result[0]['value'][1])
        return 0.0
        
    async def get_service_error_rate(self, service: str) -> float:
        """Get error rate percentage for a service"""
        # Try http_server_duration_milliseconds with status code (most common)
        error_query = f'sum(rate(http_server_duration_milliseconds_count{{service_name="{service}",http_status_code=~"5.."}}[{self.rate_window}]))'
        total_query = f'sum(rate(http_server_duration_milliseconds_count{{service_name="{service}"}}[{self.rate_window}]))'
        
        error_result = await self.query_prometheus(error_query)
        total_result = await self.query_prometheus(total_query)
        
        errors = 0.0
        total = 0.0
        
        if error_result and len(error_result) > 0:
            value = error_result[0]['value'][1]
            if value != 'NaN':
                errors = float(value)
        
        if total_result and len(total_result) > 0:
            value = total_result[0]['value'][1]
            if value != 'NaN':
                total = float(value)
        
        # If no data from milliseconds metrics, try seconds metrics
        if total == 0.0:
            error_query = f'sum(rate(http_server_request_duration_seconds_count{{service_name="{service}",http_response_status_code=~"5.."}}[{self.rate_window}]))'
            total_query = f'sum(rate(http_server_request_duration_seconds_count{{service_name="{service}"}}[{self.rate_window}]))'
            
            error_result = await self.query_prometheus(error_query)
            total_result = await self.query_prometheus(total_query)
            
            if error_result and len(error_result) > 0:
                value = error_result[0]['value'][1]
                if value != 'NaN':
                    errors = float(value)
            
            if total_result and len(total_result) > 0:
                value = total_result[0]['value'][1]
                if value != 'NaN':
                    total = float(value)
        
        return (errors / total * 100) if total > 0 else 0.0
        
    async def get_service_connections(self, service: str) -> int:
        """Get active connections for a service"""
        query = f'http_server_active_requests{{service_name="{service}"}}'
        result = await self.query_prometheus(query)
        if result:
            return int(float(result[0]['value'][1]))
        return 0
        
    async def get_service_queue_depth(self, service: str) -> int:
        """Get queue depth for a service"""
        query = f'http_server_request_queue_size{{service_name="{service}"}}'
        result = await self.query_prometheus(query)
        if result:
            return int(float(result[0]['value'][1]))
        return 0
        
    async def get_service_response_size(self, service: str) -> float:
        """Get average response size in KB"""
        query = f'rate(http_server_response_body_size_sum{{service_name="{service}"}}[{self.rate_window}]) / rate(http_server_response_body_size_count{{service_name="{service}"}}[{self.rate_window}]) / 1024'
        result = await self.query_prometheus(query)
        if result and len(result) > 0:
            value = result[0]['value'][1]
            if value != 'NaN':
                return float(value)
        return 0.0
        
    async def get_service_disk_read(self, service: str) -> float:
        """Get disk read I/O in MB/sec"""
        query = f'rate(process_io_storage_read_bytes_total{{service_name="{service}"}}[{self.rate_window}]) / 1024 / 1024'
        result = await self.query_prometheus(query)
        if result:
            return float(result[0]['value'][1])
        return 0.0
        
    async def get_service_disk_write(self, service: str) -> float:
        """Get disk write I/O in MB/sec"""
        query = f'rate(process_io_storage_written_bytes_total{{service_name="{service}"}}[{self.rate_window}]) / 1024 / 1024'
        result = await self.query_prometheus(query)
        if result:
            return float(result[0]['value'][1])
        return 0.0
        
    async def get_service_disk_io(self, service: str) -> float:
        """Get total disk I/O in MB/sec"""
        read_io = await self.get_service_disk_read(service)
        write_io = await self.get_service_disk_write(service)
        return read_io + write_io
        
    async def get_service_network_receive(self, service: str) -> float:
        """Get network receive I/O in MB/sec"""
        query = f'rate(process_network_receive_bytes_total{{service_name="{service}"}}[{self.rate_window}]) / 1024 / 1024'
        result = await self.query_prometheus(query)
        if result:
            return float(result[0]['value'][1])
        return 0.0
        
    async def get_service_network_transmit(self, service: str) -> float:
        """Get network transmit I/O in MB/sec"""
        query = f'rate(process_network_transmit_bytes_total{{service_name="{service}"}}[{self.rate_window}]) / 1024 / 1024'
        result = await self.query_prometheus(query)
        if result:
            return float(result[0]['value'][1])
        return 0.0
        
    async def get_service_network_io(self, service: str) -> float:
        """Get total network I/O in MB/sec"""
        receive_io = await self.get_service_network_receive(service)
        transmit_io = await self.get_service_network_transmit(service)
        return receive_io + transmit_io
        
    async def get_replica_count(self, service: str) -> int:
        """Get current replica count"""
        query = f'count(up{{service_name="{service}"}})'
        result = await self.query_prometheus(query)
        if result:
            return int(float(result[0]['value'][1]))
        return 1
        
    async def get_gc_collections(self, service: str) -> float:
        """Get garbage collection rate per second"""
        query = f'rate(process_gc_collections_total{{service_name="{service}"}}[{self.rate_window}])'
        result = await self.query_prometheus(query)
        if result:
            return float(result[0]['value'][1])
        return 0.0
        
    async def get_thread_count(self, service: str) -> int:
        """Get thread count for a service"""
        query = f'process_threads{{service_name="{service}"}}'
        result = await self.query_prometheus(query)
        if result:
            return int(float(result[0]['value'][1]))
        return 0
        
    async def get_heap_usage(self, service: str) -> float:
        """Get heap usage in MB"""
        query = f'process_heap_bytes{{service_name="{service}"}} / 1024 / 1024'
        result = await self.query_prometheus(query)
        if result:
            return float(result[0]['value'][1])
        return 0.0
        
    async def get_gc_pause_time(self, service: str) -> float:
        """Get average GC pause time in ms"""
        query = f'rate(process_gc_pause_seconds_total{{service_name="{service}"}}[{self.rate_window}]) * 1000'
        result = await self.query_prometheus(query)
        if result:
            return float(result[0]['value'][1])
        return 0.0
        
    async def get_request_size(self, service: str) -> float:
        """Get average request size in KB"""
        query = f'rate(http_server_request_body_size_sum{{service_name="{service}"}}[{self.rate_window}]) / rate(http_server_request_body_size_count{{service_name="{service}"}}[{self.rate_window}]) / 1024'
        result = await self.query_prometheus(query)
        if result and len(result) > 0:
            value = result[0]['value'][1]
            if value != 'NaN':
                return float(value)
        return 0.0
        
    async def get_latency_mean(self, service: str) -> float:
        """Get mean latency for a service"""
        # Try multiple label variations  
        queries_to_try = [
            f'rate(http_server_duration_milliseconds_sum{{service_name="{service}"}}[{self.rate_window}]) / rate(http_server_duration_milliseconds_count{{service_name="{service}"}}[{self.rate_window}])',
            f'rate(http_server_duration_milliseconds_sum{{service="{service}"}}[{self.rate_window}]) / rate(http_server_duration_milliseconds_count{{service="{service}"}}[{self.rate_window}])',
            f'rate(http_server_request_duration_seconds_sum{{service_name="{service}"}}[{self.rate_window}]) / rate(http_server_request_duration_seconds_count{{service_name="{service}"}}[{self.rate_window}]) * 1000',
            f'rate(rpc_server_duration_milliseconds_sum{{service_name="{service}"}}[{self.rate_window}]) / rate(rpc_server_duration_milliseconds_count{{service_name="{service}"}}[{self.rate_window}])',
        ]
        
        for query in queries_to_try:
            result = await self.query_prometheus(query)
            if result and len(result) > 0:
                value = result[0]['value'][1]
                if value != 'NaN' and float(value) > 0:
                    return float(value)
        
        return 0.0
        
    async def collect_service_metrics(self, service: str) -> ServiceMetrics:
        """Collect comprehensive metrics for a single service"""
        timestamp = datetime.utcnow().isoformat() + "Z"
        
        # Collect only metrics that are actually available in Prometheus
        tasks = [
            self.get_service_rps(service),
            self.get_service_latency(service, "0.50"),
            self.get_service_latency(service, "0.95"),
            self.get_service_latency(service, "0.99"),
            self.get_latency_mean(service),
            self.get_service_error_rate(service),
            self.get_replica_count(service),
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle any exceptions and provide defaults
        safe_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.debug(f"Error collecting metric {i} for {service}: {result}")
                safe_results.append(0.0 if i != 6 else 1)  # replica_count defaults to 1
            else:
                safe_results.append(result)
        
        # Extract values
        rps = safe_results[0]
        latency_p50 = safe_results[1]
        latency_p95 = safe_results[2]
        latency_p99 = safe_results[3]
        latency_mean = safe_results[4]
        error_rate = safe_results[5]
        replica_count = safe_results[6]
        
        # Calculate derived metrics
        success_rate = 100.0 - error_rate
        # Use latency_mean if available, otherwise fall back to p50, or p95 as last resort
        if latency_mean > 0:
            avg_latency = latency_mean
        elif latency_p50 > 0:
            avg_latency = latency_p50
        else:
            avg_latency = latency_p95
        
        return ServiceMetrics(
            timestamp=timestamp,
            service=service,
            # Performance Metrics
            rps=rps,
            latency_p50_ms=latency_p50,
            latency_p95_ms=latency_p95,
            latency_p99_ms=latency_p99,
            latency_mean_ms=avg_latency,
            error_rate=error_rate,
            success_rate=success_rate,
            # Scaling Context
            replica_count=replica_count
        )
        
    async def collect_all_metrics(self) -> List[ServiceMetrics]:
        """Collect metrics for all services"""
        tasks = [self.collect_service_metrics(service) for service in self.services]
        return await asyncio.gather(*tasks, return_exceptions=True)
        
    def log_metrics(self, metrics: ServiceMetrics):
        """Log metrics in structured JSON format"""
        # Convert to dict and ensure all values are JSON serializable
        metrics_dict = asdict(metrics)
        
        # Round floating point numbers for cleaner logs
        for key, value in metrics_dict.items():
            if isinstance(value, float):
                metrics_dict[key] = round(value, 2)
        
        # Debug: Log warning if any monitored service shows 0 RPS
        if metrics.rps == 0.0:
            logger.warning(f"Service '{metrics.service}' has 0 RPS - check if load generator is running and service is healthy")
                
        # Log as structured JSON
        print(json.dumps(metrics_dict, separators=(',', ':')))
        
    async def run_collection_loop(self, interval: int = 10):
        """Main collection loop - ENHANCED: 10 second interval for more diverse timestamps"""
        logger.info(f"Starting metrics collection every {interval} seconds")
        
        while True:
            try:
                start_time = time.time()
                
                # Collect metrics for all services
                all_metrics = await self.collect_all_metrics()
                
                # Log each service's metrics
                for metrics in all_metrics:
                    if not isinstance(metrics, Exception):
                        self.log_metrics(metrics)
                    else:
                        logger.error(f"Failed to collect metrics: {metrics}")
                
                # Calculate sleep time to maintain interval
                elapsed = time.time() - start_time
                sleep_time = max(0, interval - elapsed)
                
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)
                    
            except KeyboardInterrupt:
                logger.info("Shutting down metrics collector")
                break
            except Exception as e:
                logger.error(f"Error in collection loop: {e}")
                await asyncio.sleep(interval)

async def main():
    """Main entry point"""
    collector = MetricsCollector()
    
    try:
        await collector.start()
        
        # Get collection interval from environment
        interval = int(os.getenv('COLLECTION_INTERVAL', '5'))
        
        await collector.run_collection_loop(interval)
        
    finally:
        await collector.stop()

if __name__ == "__main__":
    asyncio.run(main())