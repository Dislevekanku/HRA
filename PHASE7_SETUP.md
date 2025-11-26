# Phase 7: Productization & Launch Setup

This guide covers the productized codebase structure and deployment.

## New Project Structure

```
oncotrials/
├── agent_app/              # Main application
│   ├── agents/            # Agent implementations
│   │   ├── base_agent.py
│   │   ├── agent_messages.py
│   │   ├── phase6_agents.py
│   │   ├── orchestrator.py
│   │   └── schemas.py
│   ├── tools/             # External integrations
│   │   ├── pubmed_tools.py
│   │   ├── supabase_client.py
│   │   └── ...
│   ├── sessions/          # Session & memory
│   ├── observability/     # Logging & metrics
│   ├── evaluation/        # Testing framework
│   └── api/               # FastAPI app
│       └── fastapi_app.py
├── config/                # Configuration
│   ├── settings.py
│   └── config.example.env
├── infra/                 # Infrastructure
│   ├── Dockerfile
│   └── deployment/
├── tests/                 # Test suite
├── data/                  # Data files
├── run.py                 # Entrypoint
├── README.md
└── ARCHITECTURE.md
```

## Configuration

### Settings System

All configuration is managed through `config/settings.py` using Pydantic Settings:

```python
from config.settings import settings

# Access settings
model_name = settings.MODEL_NAME
max_results = settings.MAX_RESULTS
```

### Environment Variables

Copy `config/config.example.env` to `.env` and configure:

```bash
cp config/config.example.env .env
```

Required variables:
- `GEMINI_API_KEY`: Your Gemini API key
- `SUPABASE_URL`: Your Supabase project URL
- `SUPABASE_ANON_KEY`: Your Supabase anon key

Optional variables:
- `ENV`: Environment (dev/stage/prod)
- `LOG_LEVEL`: Logging level
- `MODEL_NAME`: Gemini model to use
- `MAX_RESULTS`: Default max papers
- `TOP_K_EXTRACT`: Default papers to extract evidence from

## Running the Application

### Development

```bash
# Using the entrypoint script
python run.py

# Or directly with uvicorn
uvicorn agent_app.api.fastapi_app:app --host 0.0.0.0 --port 8000 --reload
```

### Production

```bash
# Using uvicorn with workers
uvicorn agent_app.api.fastapi_app:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 4 \
  --log-level info
```

## Docker Deployment

### Build

```bash
docker build -t health-research-agent .
```

### Run

```bash
docker run -p 8000:8000 \
  --env-file .env \
  health-research-agent
```

### Docker Compose (Optional)

Create `infra/docker-compose.yml`:

```yaml
version: '3.8'
services:
  api:
    build: ..
    ports:
      - "8000:8000"
    env_file:
      - ../.env
    environment:
      - ENV=prod
```

## Cloud Deployment

### Google Cloud Run

```bash
# Build and push
gcloud builds submit --tag gcr.io/PROJECT_ID/health-research-agent

# Deploy
gcloud run deploy health-research-agent \
  --image gcr.io/PROJECT_ID/health-research-agent \
  --platform managed \
  --region us-central1 \
  --set-env-vars GEMINI_API_KEY=${GEMINI_API_KEY} \
  --set-env-vars SUPABASE_URL=${SUPABASE_URL} \
  --set-env-vars SUPABASE_ANON_KEY=${SUPABASE_ANON_KEY} \
  --memory 2Gi \
  --cpu 2 \
  --timeout 300
```

### Railway

1. Connect GitHub repository
2. Set environment variables in dashboard
3. Deploy automatically

### Render

1. Create new Web Service
2. Connect repository
3. Set environment variables
4. Deploy

## Testing

### Run Evaluation

```bash
python agent_app/evaluation/eval_runner.py
```

### Run Tests

```bash
# Unit tests (when created)
pytest tests/

# Integration tests
python -m pytest tests/integration/
```

## Migration from Old Structure

If you have existing code using the old structure:

1. **Update imports**: Change from `from agents import ...` to `from agent_app.agents.phase6_agents import ...`
2. **Update config**: Use `from config.settings import settings` instead of `os.getenv()`
3. **Update entrypoint**: Use `python run.py` or `uvicorn agent_app.api.fastapi_app:app`

## Troubleshooting

### Import Errors

If you see import errors:
1. Ensure you're running from project root
2. Check that `__init__.py` files exist in all packages
3. Verify Python path includes project root

### Configuration Errors

If settings fail to load:
1. Check `.env` file exists and has required variables
2. Verify `config/settings.py` can import `pydantic_settings`
3. Check environment variable names match exactly

### Port Conflicts

Change port in:
- `config/settings.py` (PORT setting)
- `.env` file (PORT variable)
- Dockerfile (EXPOSE and CMD)

## Next Steps

1. **Add Authentication**: API keys, OAuth, etc.
2. **Add Rate Limiting**: Protect API endpoints
3. **Add Monitoring**: Prometheus, Grafana, etc.
4. **Add CI/CD**: GitHub Actions, GitLab CI, etc.
5. **Add Tests**: Unit, integration, e2e tests
6. **Add Documentation**: API docs, user guides

