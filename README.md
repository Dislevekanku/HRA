# Healthcare Research Agent

A multi-agent system for healthcare literature research using Gemini, PubMed, and Supabase.

## IMPORTANT: Research Only - No PHI

**This agent is for literature and research workflows ONLY.**
- **DO NOT** paste patient-identifiable information (PHI)
- **DO NOT** include names, dates of birth, medical record numbers, or any patient data
- **ONLY** use for general research questions and literature review

See `SECURITY.md` for complete security documentation.

## Problem and motivation

Clinical researchers drown in papers and fragmented tools. This project automates the literature triage loop: turn a research question into structured PICO, search PubMed, extract evidence, and synthesize a brief with citations. Supabase stores sessions and evidence so you can resume work, review provenance, and run evaluations. Gemini powers language-heavy steps; PubMed provides recall; Supabase keeps state and observability.

## Architecture at a glance

Textual diagram:
```
User -> FastAPI -> Orchestrator -> QueryAgent -> SearchAgent -> EvidenceExtractorAgent -> SummarizerAgent -> Response
                                       |             |                  |
                                       |             |                  +-> Gemini (LLM)
                                       |             +-> PubMed tool
                                       +-> Supabase (sessions, logs)
```

- **Multi-agent**: QueryAgent (PICO + search query), SearchAgent (PubMed fetch), EvidenceExtractorAgent (LLM extraction), SummarizerAgent (LLM synthesis).
- **Tools**: PubMed search/fetch; Supabase for persistence; Gemini for reasoning and extraction.
- **State**: Sessions and histories in Supabase `OncoTrials` schema; optional logs/metrics also persisted.

## Setup

1) Install dependencies
```bash
pip install -r requirements.txt
```

2) Configure environment
```bash
cp config/config.example.env .env
```
Required keys in `.env`:
- `GEMINI_API_KEY`
- `SUPABASE_URL`
- `SUPABASE_ANON_KEY` (or `SUPABASE_SERVICE_KEY`)
- `API_KEY` (required in prod, optional locally)
- `SUPABASE_SCHEMA` (defaults to `OncoTrials`)
- `ENV` (`dev`, `staging`, or `prod`)

3) Run Supabase migrations
- Apply schema in `supabase_schema.sql`, RLS in `supabase_rls_policies.sql`, and RPC/functions as needed.
- Ensure the `OncoTrials` schema is exposed in Supabase API settings (see `supabase_schema.sql` notes).

## Run locally

Backend (FastAPI):
```bash
python run.py  # defaults to port 8000
```

Frontend (Vite/React):
```bash
cd frontend
VITE_API_URL=http://localhost:8000 npm run dev -- --host 0.0.0.0 --port 3000
```

## Example usage

Health check:
```bash
curl http://localhost:8000/health
```

Start a session:
```bash
curl -X POST http://localhost:8000/api/session/start \
  -H "Content-Type: application/json" \
  -d '{"user_id": "demo_user", "goal": "glioblastoma literature scan"}'
```

Chat in a session:
```bash
curl -X POST http://localhost:8000/api/session/<SESSION_ID>/message \
  -H "Content-Type: application/json" \
  -d '{"message": "What adjuvant therapies improve OS in GBM?", "mode": "literature_review"}'
```

Python snippet:
```python
import requests

session = requests.post(
    "http://localhost:8000/api/session/start",
    json={"user_id": "demo_user"}
).json()["session_id"]

resp = requests.post(
    f"http://localhost:8000/api/session/{session}/message",
    json={"message": "Evidence for metformin in T2D", "mode": "literature_review"}
)
print(resp.json()["reply"])
```

## API docs

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project structure

```
oncotrials/
  agent_app/           # Main application code
  agents/              # Agent implementations
  tools/               # External integrations (PubMed, Supabase)
  sessions/            # Session and memory management
  observability/       # Logging, tracing, metrics
  evaluation/          # Evaluation framework
  api/                 # FastAPI application
  config/              # Configuration
  infra/               # Deployment helpers
  frontend/            # Vite/React dashboard
  tests/               # Test suite
  data/                # Evaluation cases and fixtures
```

## Deployment

Quick Cloud Run (see `DEPLOYMENT_GUIDE.md` for details):
```bash
python infra/deploy_cloudrun.py --project-id <project-id>
python test_deployment.py https://your-service-url.run.app <api-key>
```

Local Docker:
```bash
docker build -t health-research-agent:local .
docker run -p 8000:8000 --env-file .env health-research-agent:local
curl http://localhost:8000/health
```

## Documentation

- Architecture: `ARCHITECTURE.md`
- Security: `SECURITY.md`
- Phase setup guides: `PHASE*_SETUP.md`
- Deployment: `DEPLOYMENT_GUIDE.md`
