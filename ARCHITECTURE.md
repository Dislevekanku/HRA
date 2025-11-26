# Architecture

## Agents and their roles

- **QueryAgent**: Interprets the user question, structures it with PICO, and proposes a PubMed-ready search query. Uses Gemini for reformulation and constraint checking.
- **SearchAgent**: Executes PubMed queries (E-utilities) to retrieve candidate papers and metadata (titles, abstracts, PMIDs).
- **EvidenceExtractorAgent**: Pulls full abstracts (and optionally full text) and extracts structured evidence (interventions, comparators, outcomes, effect sizes). Uses Gemini for extraction.
- **SummarizerAgent**: Synthesizes extracted evidence into a concise research brief with bullet key points and inline citations.

Agents exchange `AgentMessage` objects (id, conversation_id, sender, receiver, type, content, correlation_id) coordinated by the `Orchestrator`.

## Tools and how they are used

- **PubMed tool**: NCBI E-utilities search + fetch for abstracts/metadata. Used by SearchAgent to populate candidate papers.
- **Gemini**: LLM for PICO structuring, evidence extraction, and summarization (used by QueryAgent, EvidenceExtractorAgent, SummarizerAgent).
- **Supabase client**: Persists sessions, histories, and optional logs/metrics. Also hosts RPC/functions if enabled.

## Session and memory scheme (Supabase)

Schema defaults to `OncoTrials` (configurable via `SUPABASE_SCHEMA`):
- `sessions`: `{id, user_id, history[], current_task, created_at, updated_at}`. History stores role/content/timestamps/metadata for chat continuity.
- `agent_logs` (optional): Request/response logs for observability.
- `agent_evaluations` (optional): Stores eval run results/metrics.
- Other tables (e.g., `memories`, `papers`) can be enabled for longer-term storage or caching.

RLS policies and schema definitions live in `supabase_schema.sql` and `supabase_rls_policies.sql`. Ensure the schema is exposed in Supabase API settings.

## Observability and evaluation

- **ObservabilityMiddleware**: Wraps FastAPI requests to record timing, status, and errors; can emit to Supabase when `ENABLE_OBSERVABILITY`/`SAVE_LOGS_TO_DB` are true.
- **RequestTracker**: Tracks per-request lifecycle for correlation across agents/tools.
- Logging: Structured JSON to stdout; optional persistence to Supabase `agent_logs`.
- Evaluation: `agent_app/evaluation/` provides runners and fixtures; metrics (accuracy/recall/latency/error rates) can be stored in `agent_evaluations`.

## Deployment overview

- **Container**: Dockerfile runs FastAPI with Uvicorn on configurable port (default 8000).
- **Environment**: Config via `config/settings.py` with `.env` overrides (Gemini keys, Supabase URL/keys, schema, API key, ENV).
- **Cloud Run**: `infra/deploy_cloudrun.py` and `DEPLOYMENT_GUIDE.md` for build/deploy; `test_deployment.py` for smoke tests.
- **Frontend**: Vite/React dashboard (`frontend/`) consuming the API; set `VITE_API_URL` to point at the deployed backend.
