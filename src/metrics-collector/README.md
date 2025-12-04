# Metrics Collector for ML Autoscaling Training

This service collects comprehensive real-time metrics from all microservices for training machine learning models for autoscaling decisions.

## Features

- **Real-time data collection** every 5 seconds (configurable)
- **30+ comprehensive metrics** including performance, resource usage, and application metrics
- **Structured JSON output** optimized for ML training
- **Service-aware** - collects data from all 12 microservices
- **Prometheus integration** - leverages existing monitoring infrastructure
- **Derived ML features** - pre-computed efficiency and throughput metrics

## Metrics Collected

Each log entry contains 30+ metrics for optimal ML training:

### Core Performance Metrics
- `timestamp`: ISO 8601 timestamp
- `service`: Service name (cart, checkout, frontend, etc.)
- `rps`: Requests per second
- `latency_p50_ms`: 50th percentile latency in milliseconds
- `latency_p95_ms`: 95th percentile latency in milliseconds  
- `latency_p99_ms`: 99th percentile latency in milliseconds
- `latency_mean_ms`: Mean latency in milliseconds
- `error_rate`: Error rate percentage
- `success_rate`: Success rate percentage

### Resource Utilization
- `cpu_percent`: CPU usage percentage
- `memory_mb`: Memory usage in MB
- `memory_utilization_percent`: Memory utilization as percentage of limit
- `disk_read_mb_per_sec`: Disk read I/O in MB/second
- `disk_write_mb_per_sec`: Disk write I/O in MB/second
- `disk_io_mb_per_sec`: Total disk I/O in MB/second
- `network_receive_mb_per_sec`: Network receive I/O in MB/second
- `network_transmit_mb_per_sec`: Network transmit I/O in MB/second
- `network_io_mb_per_sec`: Total network I/O in MB/second

### Application Metrics
- `active_connections`: Number of active connections
- `queue_depth`: Request queue depth
- `response_size_kb`: Average response size in KB
- `request_size_kb`: Average request size in KB
- `thread_count`: Number of threads
- `heap_usage_mb`: Heap memory usage in MB
- `gc_collections_per_sec`: Garbage collection rate
- `gc_pause_time_ms`: Average GC pause time in milliseconds

### Scaling Context
- `replica_count`: Current number of replicas
- `target_cpu_utilization`: Target CPU for autoscaling (70%)
- `target_memory_utilization`: Target memory for autoscaling (70%)

### Derived ML Features
- `requests_per_connection`: Request efficiency per connection
- `avg_response_time_ms`: Average response time
- `throughput_mb_per_sec`: Data throughput in MB/second
- `resource_efficiency_score`: Requests per unit of resource

## Usage

### Quick Start

1. **Start the entire demo environment:**
   ```bash
   docker-compose up -d
   ```

2. **Stream metrics in real-time:**
   ```bash
   # From project root directory
   ./start_ml_stream.sh
   
   # Or save to file
   ./start_ml_stream.sh -o logs/training_data.jsonl
   
   # Filter specific service
   ./start_ml_stream.sh -s cart -o logs/cart_metrics.jsonl
   ```

3. **Generate load** (in another terminal):
   ```bash
   # Access Locust at http://localhost:8089
   # Configure load testing to generate realistic traffic
   ```

### Manual Usage

1. **Build and start the metrics collector:**
   ```bash
   docker-compose build metrics-collector
   docker-compose up -d metrics-collector
   ```

2. **Stream metrics to console:**
   ```bash
   python src/metrics-collector/stream_logs.py
   ```

3. **Save metrics to file:**
   ```bash
   python src/metrics-collector/stream_logs.py --output training_data.jsonl
   ```

4. **Filter by specific service:**
   ```bash
   python src/metrics-collector/stream_logs.py --service cart --output cart_metrics.jsonl
   ```

### Configuration

Environment variables:
- `PROMETHEUS_URL`: Prometheus endpoint (default: http://prometheus:9090)
- `COLLECTION_INTERVAL`: Collection interval in seconds (default: 5)

## Sample Output

```json
{
  "timestamp": "2024-10-12T18:27:45.123Z",
  "service": "cart",
  "rps": 120.4,
  "latency_p50_ms": 28.5,
  "latency_p95_ms": 42.1,
  "latency_p99_ms": 89.3,
  "latency_mean_ms": 31.2,
  "error_rate": 0.12,
  "success_rate": 99.88,
  "cpu_percent": 57.8,
  "memory_mb": 243.2,
  "memory_utilization_percent": 48.6,
  "disk_read_mb_per_sec": 0.8,
  "disk_write_mb_per_sec": 0.4,
  "disk_io_mb_per_sec": 1.2,
  "network_receive_mb_per_sec": 3.2,
  "network_transmit_mb_per_sec": 2.2,
  "network_io_mb_per_sec": 5.4,
  "active_connections": 15,
  "queue_depth": 3,
  "response_size_kb": 2.8,
  "request_size_kb": 1.2,
  "thread_count": 12,
  "heap_usage_mb": 180.5,
  "gc_collections_per_sec": 0.8,
  "gc_pause_time_ms": 2.1,
  "replica_count": 2,
  "target_cpu_utilization": 70.0,
  "target_memory_utilization": 70.0,
  "requests_per_connection": 8.03,
  "avg_response_time_ms": 31.2,
  "throughput_mb_per_sec": 0.33,
  "resource_efficiency_score": 1.89
}
```

## ML Training Considerations

The metrics are designed to provide optimal features for autoscaling ML models:

### Input Features
- Current resource utilization (CPU, memory, network, disk)
- Performance metrics (latency percentiles, RPS, error rate)
- Application-specific metrics (connections, queue depth, GC rate)
- Temporal context (timestamp for time-series analysis)

### Target Variables
- `replica_count`: Current scaling state
- Future resource needs can be derived from trends

### Data Quality
- 5-second intervals provide good temporal resolution
- Comprehensive metrics reduce feature engineering needs
- Structured JSON format enables easy ingestion
- Service-specific data allows per-service model training

## Integration with Existing Tools

- **Grafana**: Visualize metrics trends and patterns
- **Locust**: Generate realistic load patterns for training data
- **Prometheus**: Source of truth for all metrics
- **OpenTelemetry**: Leverages existing instrumentation

## Data Validation and Deduplication

This section covers the new validation and deduplication tools designed to ensure metrics data quality for ML model training.

### Overview

The metrics collection pipeline now includes comprehensive validation and deduplication capabilities to:

- **Detect duplicates**: Find exact and logical (near-identical) duplicate records
- **Validate schema**: Ensure all records conform to expected structure
- **Check ranges**: Verify metrics fall within acceptable value ranges
- **Detect anomalies**: Identify statistical outliers using Z-score analysis
- **Compare sessions**: Ensure metrics consistency across multiple load test runs

### Why Data Quality Matters

- **Model accuracy**: Duplicates bias the training data and degrade model generalization
- **Reproducibility**: Consistent data across sessions validates collection pipeline reliability
- **Preventing hallucinations**: Detecting synthetic or cached data prevents ML model degradation

### Tools

#### 1. Deduplication Tool

Removes exact and logical duplicates from metrics files.

**Usage:**

```bash
cd src/metrics-collector

# Basic deduplication (detect exact and logical duplicates)
python validate_metrics.py deduplicate logs/training_data.jsonl \\
  --output logs/training_data_clean.jsonl \\
  --log logs/duplicates_report.json

# Exact duplicates only (fastest)
python validate_metrics.py deduplicate logs/training_data.jsonl \\
  --output logs/training_data_clean.jsonl \\
  --exact-only

# With tolerance for logical duplicates
python validate_metrics.py deduplicate logs/training_data.jsonl \\
  --output logs/training_data_clean.jsonl \\
  --tolerance '{"rps": 5, "cpu_percent": 10, "memory_mb": 20}'
```

**Output Files:**

- `training_data_clean.jsonl` - Deduplicated metrics (ready for ML training)
- `duplicates_report.json` - Detailed log of removed duplicates

**Report Format:**

```json
{
  "total_records": 10000,
  "unique_records": 9850,
  "exact_duplicates_removed": 100,
  "logical_duplicates_removed": 50,
  "duplicates": [
    {
      "original_timestamp": "2025-10-13T12:00:00Z",
      "original_index": 42,
      "duplicate_timestamp": "2025-10-13T12:00:00Z",
      "duplicate_index": 156,
      "hash": "abc123...",
      "reason": "exact",
      "metric_delta": null
    },
    {
      "reason": "logical",
      "metric_delta": {"rps": 2.5, "cpu_percent": 1.2}
    }
  ]
}
```

#### 2. Validation Tool

Performs comprehensive data quality checks on metrics files.

**Usage:**

```bash
cd src/metrics-collector

# Full validation including anomaly detection
python validate_metrics.py validate logs/training_data.jsonl \\
  --report logs/validation_report.json

# Schema and range only (faster)
python validate_metrics.py validate logs/training_data.jsonl \\
  --report logs/validation_report.json \\
  --no-anomaly
```

**Validation Checks:**

1. **Schema Validation**
   - All required fields present
   - Correct data types (int/float/str)
   - Valid ISO 8601 timestamps
   - Service names from known list

2. **Range Validation**
   - RPS: 0-100,000
   - Latencies: 0-60,000 ms
   - Error/success rate: 0-100%
   - CPU: 0-300% (multi-core systems)
   - Memory utilization: 0-150% (allow overcommit)

3. **Cross-Field Validation**
   - error_rate + success_rate ≈ 100%
   - Latency ordering: p50 ≤ p95 ≤ p99

4. **Statistical Anomaly Detection**
   - Z-score based outlier detection (threshold: 3.0)
   - Requires ≥30 samples per service/metric
   - Flags unusual values based on service-specific distributions

**Report Format:**

```json
{
  "total_records": 10000,
  "valid_records": 9950,
  "issues_found": 50,
  "errors": 5,
  "warnings": 45,
  "issues": [
    {
      "record_index": 42,
      "service": "cart",
      "issue_type": "range",
      "field_name": "error_rate",
      "field_value": 150,
      "message": "error_rate out of range: 150 (expected 0-100)",
      "severity": "warning"
    }
  ],
  "per_service_stats": {
    "cart": {
      "rps": {"count": 1000, "mean": 95.4, "min": 10, "max": 200, "stdev": 35.2},
      "cpu_percent": {"count": 1000, "mean": 52.1, "min": 10, "max": 95}
    }
  }
}
```

#### 3. Session Comparison Tool

Compares metrics across multiple load test sessions to ensure consistency.

**Usage:**

```bash
cd src/metrics-collector

# Compare three load test sessions
python validate_metrics.py compare-sessions \\
  logs/load_test_1.jsonl \\
  logs/load_test_2.jsonl \\
  logs/load_test_3.jsonl \\
  --report logs/comparison_report.json \\
  --names "light_load" "medium_load" "heavy_load" \\
  --threshold 20

# Custom divergence threshold (detect >25% metric changes)
python validate_metrics.py compare-sessions \\
  session1.jsonl session2.jsonl \\
  --threshold 25
```

**Consistency Checks:**

1. **Service Presence** - All sessions must have same services
2. **Record Count** - Warn if session record counts diverge >30%
3. **Per-Service Records** - Warn if service records diverge >40%
4. **Metric Distribution** - Detect metric value divergence >threshold%

**Report Format:**

```json
{
  "session_names": ["light_load", "medium_load", "heavy_load"],
  "session_overview": {
    "light_load": {
      "total_records": 5000,
      "services_present": ["cart", "checkout", "frontend"],
      "records_per_service": {"cart": 500, "checkout": 400}
    }
  },
  "services_common": ["cart", "checkout", "frontend"],
  "services_unique_per_session": {},
  "consistency_issues": [
    {
      "type": "record_count_divergence",
      "session": "heavy_load",
      "count": 7500,
      "average": 6000,
      "divergence_pct": 25.0,
      "severity": "warning"
    }
  ],
  "divergence_analysis": {
    "cart": {
      "rps": 15.2,
      "cpu_percent": 8.5,
      "latency_p95_ms": 22.1
    }
  }
}
```

### Workflow: Collecting Clean Training Data

**Step 1: Generate Load and Collect Metrics**

```bash
# Terminal 1: Start load tests
python generate_load.py

# Terminal 2: Stream metrics
./start_ml_stream.sh -o logs/raw_training_data.jsonl

# Let it run for 2-4 hours to collect good data
```

**Step 2: Deduplicate**

```bash
cd src/metrics-collector

python validate_metrics.py deduplicate \\
  ../../logs/raw_training_data.jsonl \\
  --output ../../logs/training_data_clean.jsonl \\
  --log ../../logs/duplicates_report.json
```

**Step 3: Validate**

```bash
python validate_metrics.py validate \\
  ../../logs/training_data_clean.jsonl \\
  --report ../../logs/validation_report.json
```

**Step 4: Compare Sessions (Optional)**

```bash
# After running multiple load tests
python validate_metrics.py compare-sessions \\
  ../../logs/session_1.jsonl \\
  ../../logs/session_2.jsonl \\
  ../../logs/session_3.jsonl \\
  --report ../../logs/session_comparison.json \\
  --threshold 20
```

**Step 5: Review Reports**

```bash
# View summary
cat logs/duplicates_report.json | jq '.total_records, .unique_records'

# Check validation issues
cat logs/validation_report.json | jq '.issues_found, .errors'

# Verify session consistency
cat logs/session_comparison.json | jq '.consistency_issues'
```

### Best Practices

**Data Collection:**

1. **Multiple load patterns**: Collect data under light, medium, and heavy loads
2. **Different durations**: Vary load test durations (15min, 30min, 1hour)
3. **Realistic traffic**: Use representative user journeys and request patterns
4. **Clean state**: Restart services between load tests to avoid cache artifacts
5. **Monitor infrastructure**: Ensure stable resource availability during collection

**Quality Assurance:**

1. **Always deduplicate**: Remove duplicates before training to prevent bias
2. **Validate consistently**: Validate before each training experiment
3. **Compare sessions**: Ensure reproducibility across load test runs
4. **Check reports**: Review validation issues and understand why they occur
5. **Iterate**: Refine collection process based on validation findings

**Avoiding Data Issues:**

1. **Metric extraction**: Verify Prometheus queries capture intended metrics
2. **Timestamp precision**: Ensure consistent timestamp formatting
3. **Service coverage**: Confirm all 12 services are instrumented
4. **Cache effects**: Detect and remove cached response artifacts
5. **Replay issues**: Identify message broker replay scenarios

### Running Tests

```bash
cd src/metrics-collector

# Run all validation tests
python -m pytest test_validation.py -v

# Run specific test class
python -m pytest test_validation.py::TestDeduplication -v

# Run with coverage
python -m pytest test_validation.py --cov=deduplication --cov=validation
```

### Integration with ML Pipeline

```python
# After validation, data is ready for ML training
import json

# Load clean training data
training_records = []
with open('logs/training_data_clean.jsonl', 'r') as f:
    for line in f:
        if line.strip():
            training_records.append(json.loads(line))

# Load validation report
with open('logs/validation_report.json', 'r') as f:
    validation = json.load(f)

# Proceed with feature engineering
print(f"Training on {len(training_records)} clean records")
print(f"Validation: {validation['valid_records']} valid, {validation['errors']} errors")

# Feature engineering, model training, etc.
```

### Troubleshooting

**Problem: High deduplication rate (>10%)**
- Check for cached responses
- Verify load test is creating varied load
- Inspect duplicates_report.json for patterns
- Consider increasing load test variance

**Problem: Many validation warnings**
- Review validation_report.json for specific issues
- Check if metrics are within expected ranges for your workload
- Verify Prometheus query configuration
- May need to adjust VALUE_RANGES if baseline is different

**Problem: High divergence across sessions (>50%)**
- Sessions may have different load patterns
- Check session_comparison.json for specific anomalies
- Verify services are stable across runs
- Ensure load test configuration is consistent

**Problem: Script errors**
- Ensure JSONL files exist and are readable
- Check file format (one JSON per line)
- Verify all required metric fields present
- Run with `--no-anomaly` flag to speed up validation if needed

### Architecture

```
Raw Metrics (JSONL)
    ↓
[Deduplication]
    ├→ Clean Metrics (JSONL)
    └→ Duplicates Log (JSON)
    ↓
[Validation]
    ├→ Validation Report (JSON)
    └→ Per-Service Stats
    ↓
[Session Comparison] (optional)
    └→ Comparison Report (JSON)
    ↓
ML Training Data
```

### Performance Notes

- **Deduplication**: ~5,000 records/second on modern hardware
- **Validation**: ~2,000 records/second (with anomaly detection)
- **Session comparison**: Loads all sessions into memory, adjust for large files

For large datasets (>1GB), consider processing in batches or disabling anomaly detection.