# Observability & Evaluation Guide

This guide explains how observability and evaluation work in production mode.

## Observability System

### Automatic Request Tracking

When `ENV=prod` or `ENABLE_OBSERVABILITY=true`, all FastAPI requests are automatically tracked:

- **Request ID**: Unique identifier for each request (UUID)
- **Session ID**: Session identifier from path or query params
- **User ID**: User identifier from session
- **Start/End Time**: Request timing
- **Latency**: Total request latency in milliseconds
- **Tools Invoked**: List of tools called (PubMed, Gemini API, etc.)
- **Errors**: Any errors that occurred
- **Costs**: Estimated costs (Gemini API calls)
- **Token Usage**: Token counts (prompt, completion, total)

### Metrics Stored in Supabase

All metrics are pushed to `agent_logs` table in Supabase:

```sql
-- View recent requests
SELECT * FROM "OncoTrials".agent_logs 
WHERE event_type = 'request_metrics'
ORDER BY timestamp DESC 
LIMIT 10;

-- View tool usage
SELECT 
    payload->>'tool_name' as tool,
    COUNT(*) as count,
    AVG((payload->>'latency_ms')::float) as avg_latency_ms
FROM "OncoTrials".agent_logs
WHERE event_type = 'tool_call'
GROUP BY tool;

-- View cost estimates
SELECT 
    SUM((payload->>'cost_estimate')::float) as total_cost,
    DATE(timestamp) as date
FROM "OncoTrials".agent_logs
WHERE event_type = 'gemini_call'
GROUP BY DATE(timestamp);
```

### Logging Structure

The system logs events as JSON to stdout and Supabase:

```json
{
  "event_id": "uuid",
  "event_type": "request_received|request_completed|tool_call|gemini_call|request_metrics",
  "request_id": "uuid",
  "session_id": "uuid",
  "user_id": "user_123",
  "timestamp": "2024-11-21T21:00:00Z",
  "payload": {
    "latency_ms": 1250.5,
    "tools_invoked": [...],
    "costs": {"gemini_api": 0.0015},
    "token_usage": {"prompt_tokens": 500, "completion_tokens": 300, "total_tokens": 800}
  }
}
```

## Evaluation Suite

### Running Evaluations

Use the CLI command to run evaluations before deploying:

```bash
# Run with config file
python -m agent_app.evaluation --config eval_configs/baseline.yaml

# Save results to Supabase
python -m agent_app.evaluation --config eval_configs/baseline.yaml --save-results

# Save results to JSON file
python -m agent_app.evaluation --config eval_configs/baseline.yaml --output results.json

# Dry run (validate config without running)
python -m agent_app.evaluation --config eval_configs/baseline.yaml --dry-run
```

### Configuration Files

Evaluation configs are YAML files in `eval_configs/`:

**baseline.yaml** (standard testing):
```yaml
name: baseline
description: Baseline evaluation configuration
dataset_path: data/eval_cases.jsonl
agent_version: baseline
max_cases: null  # Run all cases
skip_errors: true
thresholds:
  pico_avg_recall: 0.70
  error_rate: 0.10
```

**production.yaml** (pre-deployment):
```yaml
name: production
description: Production evaluation configuration
dataset_path: data/eval_cases.jsonl
agent_version: production
max_cases: null
skip_errors: false  # Fail on errors
thresholds:
  pico_avg_recall: 0.75
  error_rate: 0.05
  avg_latency_ms: 20000
```

### Metrics Tracked

The evaluation suite tracks:

- **PICO Average Recall**: Token overlap in PICO extraction (0.0-1.0)
- **Error Rate**: Percentage of cases that failed
- **Average Latency**: Mean request latency
- **P50/P95 Latency**: Percentile latencies
- **Total Cases**: Number of cases evaluated

### Results Storage

Evaluation results are stored in `agent_evaluations` table:

```sql
-- View evaluation history
SELECT 
    agent_version,
    created_at,
    pico_avg_recall,
    avg_latency_ms,
    error_rate,
    total_cases
FROM "OncoTrials".agent_evaluations
ORDER BY created_at DESC;
```

## Pre-Deployment Checklist

Before deploying a new version:

1. **Run Evaluation Suite**:
   ```bash
   python -m agent_app.evaluation --config eval_configs/production.yaml --save-results
   ```

2. **Check Thresholds**:
   - Verify all thresholds are met
   - Review error rate
   - Check latency metrics

3. **Review Logs**:
   - Check recent errors in `agent_logs`
   - Review tool usage patterns
   - Monitor cost estimates

4. **Deploy**:
   - Set `ENV=prod` in production
   - Ensure `ENABLE_OBSERVABILITY=true`
   - Verify metrics are being logged

## Monitoring Queries

### Request Volume
```sql
SELECT 
    DATE(timestamp) as date,
    COUNT(*) as request_count
FROM "OncoTrials".agent_logs
WHERE event_type = 'request_completed'
GROUP BY DATE(timestamp)
ORDER BY date DESC;
```

### Error Rate
```sql
SELECT 
    DATE(timestamp) as date,
    COUNT(*) FILTER (WHERE status = 'error') * 100.0 / COUNT(*) as error_rate_pct
FROM "OncoTrials".agent_logs
WHERE event_type = 'request_completed'
GROUP BY DATE(timestamp)
ORDER BY date DESC;
```

### Average Latency
```sql
SELECT 
    DATE(timestamp) as date,
    AVG((payload->>'latency_ms')::float) as avg_latency_ms
FROM "OncoTrials".agent_logs
WHERE event_type = 'request_completed'
GROUP BY DATE(timestamp)
ORDER BY date DESC;
```

### Cost Tracking
```sql
SELECT 
    DATE(timestamp) as date,
    SUM((payload->>'cost_estimate')::float) as total_cost_usd
FROM "OncoTrials".agent_logs
WHERE event_type = 'gemini_call'
GROUP BY DATE(timestamp)
ORDER BY date DESC;
```

## Configuration

### Environment Variables

```bash
# Enable observability (required for production)
ENABLE_OBSERVABILITY=true
SAVE_LOGS_TO_DB=true

# Agent version (for evaluation tracking)
AGENT_VERSION=production

# Evaluation dataset
EVAL_DATASET_PATH=data/eval_cases.jsonl
```

### Settings

In `config/settings.py`:

- `ENABLE_OBSERVABILITY`: Enable/disable observability
- `SAVE_LOGS_TO_DB`: Save logs to Supabase
- `AGENT_VERSION`: Version identifier for tracking

## Best Practices

1. **Always run evaluation before deploying**
   - Use production config
   - Check all thresholds are met
   - Save results to database

2. **Monitor production metrics**
   - Set up alerts for error rate spikes
   - Track cost trends
   - Monitor latency percentiles

3. **Review logs regularly**
   - Check for recurring errors
   - Identify performance bottlenecks
   - Review tool usage patterns

4. **Version tracking**
   - Update `AGENT_VERSION` for each deployment
   - Link versions to evaluations
   - Track performance over time

