# Phase 5: Observability & Evaluation Setup

This guide covers setting up observability (logging, metrics) and evaluation (testing) for the healthcare research agent.

## Overview

Phase 5 adds two major capabilities:

1. **Observability (5A)**: Structured logging of all agent operations (requests, Gemini calls, tool calls) with metrics tracking
2. **Evaluation (5B)**: Automated testing harness for regression detection

## Prerequisites

- Phase 1-4 completed
- Supabase project configured with `OncoTrials` schema exposed
- `.env` file with Supabase credentials

## Step 1: Update Supabase Schema

Run the updated `supabase_schema.sql` in your Supabase SQL Editor to create the observability tables:

```sql
-- This adds:
-- 1. agent_logs table (for structured event logging)
-- 2. agent_evaluations table (for evaluation metrics)
```

The schema includes:
- `agent_logs`: Stores all events (requests, Gemini calls, tool calls)
- `agent_evaluations`: Stores evaluation run results and metrics

## Step 2: Verify Logging Infrastructure

The logging system is automatically integrated into:
- `call_gemini()` - Logs all Gemini API calls with tokens, latency, cost
- `run_question_formulator()` - Logs question formulation tool calls
- `run_evidence_extractor()` - Logs evidence extraction tool calls
- `run_synthesizer()` - Logs synthesis operations
- `search_pubmed()` - Logs PubMed search operations
- `run_full_pipeline()` - Logs request start/end with total latency

All logs are:
1. Written to stdout as JSON (for local log files)
2. Optionally stored in Supabase `agent_logs` table

## Step 3: Test Observability

Run a test query to verify logging:

```bash
python main.py
```

You should see JSON log entries in the console, and they should be stored in Supabase.

### View Logs in Supabase

Query the logs table:

```sql
SELECT 
    event_type,
    request_id,
    session_id,
    timestamp,
    payload->>'latency_ms' as latency_ms,
    payload->>'model_name' as model_name
FROM "OncoTrials".agent_logs
ORDER BY timestamp DESC
LIMIT 20;
```

## Step 4: Set Up Evaluation Dataset

The evaluation dataset is in `data/eval_cases.jsonl`. It contains:

- **Triage cases**: Test paper inclusion/exclusion decisions
- **Extraction cases**: Test PICO field extraction

You can add more cases by appending JSON lines to this file.

### Evaluation Dataset Format

```json
{"id": "case_001", "task": "triage", "input_text": "...", "gold_label": "include"}
{"id": "case_101", "task": "extraction", "input_text": "...", "gold_pico": {"population": "...", "intervention": "...", "comparator": "...", "outcome": "..."}}
```

## Step 5: Run Evaluation

Run the evaluation harness:

```bash
python evaluate_agent.py
```

This will:
1. Load test cases from `data/eval_cases.jsonl`
2. Run the agent on each case
3. Compute metrics (accuracy, recall, latency, error rate)
4. Save results to Supabase `agent_evaluations` table
5. Display summary metrics

### Metrics Computed

- **Triage Accuracy**: Exact match on include/exclude labels
- **PICO Recall**: Token overlap between predicted and gold PICO fields
- **Average Latency**: Mean response time per case
- **Error Rate**: Fraction of cases that fail

## Step 6: Track Evaluation History

View evaluation results over time:

```sql
SELECT 
    agent_version,
    created_at,
    triage_accuracy,
    pico_avg_recall,
    avg_latency_ms,
    error_rate,
    total_cases
FROM "OncoTrials".agent_evaluations
ORDER BY created_at DESC;
```

## Step 7: Set Up CI/CD Integration (Optional)

Add evaluation to your CI pipeline:

```yaml
# Example GitHub Actions
- name: Run Agent Evaluation
  run: python evaluate_agent.py
  env:
    GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
    SUPABASE_URL: ${{ secrets.SUPABASE_URL }}
    SUPABASE_ANON_KEY: ${{ secrets.SUPABASE_ANON_KEY }}
    AGENT_VERSION: ${{ github.sha }}
```

## Logging Configuration

### Disable Supabase Logging

If you want to log only to stdout (not Supabase), modify `logging_utils.py`:

```python
def log_event(..., save_to_db: bool = False):
    # Set default to False
```

### Custom Log Levels

The logger uses `logging.INFO` by default. To change:

```python
LOGGER.setLevel(logging.DEBUG)  # More verbose
```

## Evaluation Thresholds

The evaluation script checks thresholds and warns if:
- Triage accuracy < 0.85
- PICO recall < 0.70
- Error rate > 0.10

Adjust these in `evaluate_agent.py`:

```python
if metrics.get("triage_accuracy", 0) < 0.85:
    print("[WARNING] Triage accuracy below threshold")
```

## Troubleshooting

### Logs Not Appearing in Supabase

1. Check that `agent_logs` table exists:
   ```sql
   SELECT * FROM "OncoTrials".agent_logs LIMIT 1;
   ```

2. Verify schema is exposed in Supabase Settings → API → Exposed schemas

3. Check Supabase credentials in `.env`

### Evaluation Fails

1. Ensure `data/eval_cases.jsonl` exists and is valid JSONL
2. Check that agent functions are working (run `python main.py` first)
3. Verify Gemini API key is set

### High Latency in Logs

Check `agent_logs` for bottlenecks:

```sql
SELECT 
    event_type,
    AVG((payload->>'latency_ms')::numeric) as avg_latency_ms,
    COUNT(*) as count
FROM "OncoTrials".agent_logs
WHERE event_type IN ('gemini_call', 'tool_call')
GROUP BY event_type;
```

## Next Steps

- Add more evaluation cases to `data/eval_cases.jsonl`
- Build dashboards in Supabase or connect Metabase/Superset
- Set up alerts for high error rates or latency
- Add custom metrics for your specific use case

