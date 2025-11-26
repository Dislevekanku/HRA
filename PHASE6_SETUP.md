# Phase 6: Multi-Agent Architecture & FastAPI Service

This guide covers setting up the formalized multi-agent system with message passing and FastAPI deployment.

## Overview

Phase 6 formalizes the agent architecture with:
1. **Agent-to-Agent Message Protocol**: Standardized communication via `AgentMessage`
2. **BaseAgent Interface**: Common interface for all agents
3. **Orchestrator**: Coordinates agent communication
4. **FastAPI Service**: REST API for deployment
5. **Docker Containerization**: Ready for cloud deployment

## Architecture

### Agents

- **QueryAgent**: Interprets user questions, formulates structured queries
- **SearchAgent**: Searches PubMed for relevant papers
- **EvidenceExtractorAgent**: Extracts structured evidence from papers
- **SummarizerAgent**: Synthesizes evidence into research briefs

### Message Flow

```
User Query
    ↓
Supervisor (Orchestrator)
    ↓
QueryAgent → structured question + search query
    ↓
SearchAgent → papers
    ↓
EvidenceExtractorAgent → evidence items
    ↓
SummarizerAgent → summary
    ↓
Response to User
```

## Local Development

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Environment Variables

Ensure `.env` file contains:
```
GEMINI_API_KEY=your_key
SUPABASE_URL=your_url
SUPABASE_ANON_KEY=your_key
```

### 3. Run FastAPI Service

```bash
# Development mode with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8080

# Or use Python directly
python -m app.main
```

### 4. Test the API

```bash
# Health check
curl http://localhost:8080/health

# Research query
curl -X POST http://localhost:8080/research \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test_user",
    "question": "What is the evidence for metformin in diabetes prevention?",
    "num_results": 5,
    "top_k_extract": 3
  }'
```

## Docker Deployment

### 1. Build Docker Image

```bash
docker build -t health-research-agent .
```

### 2. Run Container Locally

```bash
docker run -p 8080:8080 \
  -e GEMINI_API_KEY=your_key \
  -e SUPABASE_URL=your_url \
  -e SUPABASE_ANON_KEY=your_key \
  health-research-agent
```

### 3. Test Container

```bash
curl http://localhost:8080/health
```

## Cloud Deployment (Google Cloud Run)

### 1. Build and Push Image

```bash
# Set your project ID
export PROJECT_ID=your-project-id

# Build and push
gcloud builds submit --tag gcr.io/${PROJECT_ID}/health-research-agent
```

### 2. Deploy to Cloud Run

```bash
gcloud run deploy health-research-agent \
  --image gcr.io/${PROJECT_ID}/health-research-agent \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY=${GEMINI_API_KEY} \
  --set-env-vars SUPABASE_URL=${SUPABASE_URL} \
  --set-env-vars SUPABASE_ANON_KEY=${SUPABASE_ANON_KEY} \
  --memory 2Gi \
  --cpu 2 \
  --timeout 300 \
  --max-instances 10
```

### 3. Get Service URL

```bash
gcloud run services describe health-research-agent \
  --platform managed \
  --region us-central1 \
  --format 'value(status.url)'
```

## Alternative Deployments

### Railway

1. Connect GitHub repository
2. Set environment variables in Railway dashboard
3. Deploy automatically on push

### Render

1. Create new Web Service
2. Connect repository
3. Set environment variables
4. Deploy

### AWS ECS / Fargate

1. Build and push to ECR
2. Create ECS task definition
3. Deploy to Fargate cluster

## API Endpoints

### `GET /health`

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "agents": ["QueryAgent", "SearchAgent", "EvidenceExtractorAgent", "SummarizerAgent"]
}
```

### `POST /research`

Main research endpoint.

**Request:**
```json
{
  "user_id": "user123",
  "question": "What is the evidence for metformin?",
  "num_results": 10,
  "top_k_extract": 5
}
```

**Response:**
```json
{
  "conversation_id": "uuid",
  "user_query": "...",
  "search_query": "...",
  "structured_question": {...},
  "papers": [...],
  "evidence_items": [...],
  "summary": "...",
  "key_points": [...],
  "error": null
}
```

### `GET /sessions/{conversation_id}`

Retrieve session information (placeholder).

### `POST /feedback`

Submit feedback on results (placeholder).

## Monitoring

### Cloud Run Logs

```bash
gcloud logging read "resource.type=cloud_run_revision" \
  --limit 50 \
  --format json
```

### Supabase Logs

Query `agent_logs` table for observability data:

```sql
SELECT * FROM "OncoTrials".agent_logs
WHERE conversation_id = 'your-id'
ORDER BY timestamp DESC;
```

## Testing

### Unit Tests (Future)

Create `tests/` directory with:
- `test_agents.py`: Test individual agents
- `test_orchestrator.py`: Test orchestrator workflow
- `test_api.py`: Test FastAPI endpoints

### Integration Tests

Run evaluation harness against deployed endpoint:

```python
# Modify evaluate_agent.py to call API instead of direct functions
import requests

response = requests.post(
    "https://your-service.run.app/research",
    json={"question": "test query"}
)
```

## Troubleshooting

### Agents Not Found

Ensure all agents are registered in `orchestrator.agents` dictionary in `app/main.py`.

### Import Errors

Check that all modules are in the Python path. The Dockerfile copies everything to `/app`.

### Environment Variables

Verify all required env vars are set:
- `GEMINI_API_KEY`
- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`

### Port Conflicts

Change port in `Dockerfile` CMD or use `--port` flag with uvicorn.

## Next Steps

1. Add authentication (API keys, OAuth)
2. Implement session retrieval from Supabase
3. Add rate limiting
4. Implement feedback storage
5. Add comprehensive error handling
6. Create API documentation with Swagger/OpenAPI
7. Add unit and integration tests
8. Set up CI/CD pipeline

