# Deployment Guide - Google Cloud Run

This guide walks you through deploying the Healthcare Research Agent to Google Cloud Run.

## Prerequisites

1. **Google Cloud Account** with billing enabled
2. **GCP Project** created
3. **gcloud CLI** installed and configured
4. **Docker** installed (for local testing)

## Pre-Deployment Checklist

- [ ] All environment variables configured
- [ ] API key generated and set
- [ ] Supabase RLS policies applied
- [ ] Evaluation suite passes
- [ ] Local testing completed

## Step 1: Environment Variables

### Required Variables

Create a `.env.production` file (or use Cloud Run secrets):

```bash
# API Keys
GEMINI_API_KEY=your_gemini_api_key_here
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key_here

# Application
ENV=staging  # or prod for production
LOG_LEVEL=INFO
PORT=8000

# Model Configuration
MODEL_NAME=gemini-pro-latest
MAX_RESULTS=10
TOP_K_EXTRACT=3

# API Authentication (REQUIRED in production)
API_KEY=your-generated-api-key-here

# Observability
ENABLE_OBSERVABILITY=true
SAVE_LOGS_TO_DB=true

# Agent Version
AGENT_VERSION=staging-v1.0.0
```

### Security Notes

- **Never commit `.env` files to git**
- Use Cloud Run secrets manager for sensitive values
- Rotate API keys regularly

## Step 2: Build Docker Image

### Test Build Locally

```bash
# Build the image
docker build -t health-research-agent:local .

# Test locally
docker run -p 8000:8000 --env-file .env.production health-research-agent:local

# Test health endpoint
curl http://localhost:8000/health
```

### Build for Cloud Run

The deployment script will handle building and pushing to Google Container Registry.

## Step 3: Deploy to Cloud Run

### Option 1: Using Python Deployment Script

```bash
# Deploy with auto-detected project
python infra/deploy_cloudrun.py

# Or specify project ID
python infra/deploy_cloudrun.py --project-id your-project-id

# Customize deployment
python infra/deploy_cloudrun.py \
  --project-id your-project-id \
  --service-name health-research-agent \
  --region us-central1 \
  --memory 2Gi \
  --cpu 2 \
  --timeout 300
```

### Option 2: Using PowerShell Script (Windows)

```powershell
.\infra\deploy.ps1 -ProjectId your-project-id
```

### Option 3: Using Bash Script (Linux/Mac)

```bash
./infra/deploy.sh --project-id your-project-id
```

### Option 4: Manual Deployment

```bash
# Set project
gcloud config set project your-project-id

# Enable required APIs
gcloud services enable run.googleapis.com \
  cloudbuild.googleapis.com \
  containerregistry.googleapis.com

# Build and push image
gcloud builds submit --tag gcr.io/your-project-id/health-research-agent .

# Deploy to Cloud Run
gcloud run deploy health-research-agent \
  --image gcr.io/your-project-id/health-research-agent \
  --platform managed \
  --region us-central1 \
  --memory 2Gi \
  --cpu 2 \
  --timeout 300 \
  --max-instances 10 \
  --allow-unauthenticated \
  --set-env-vars ENV=staging,GEMINI_API_KEY=your-key,SUPABASE_URL=your-url,SUPABASE_SERVICE_ROLE_KEY=your-key,API_KEY=your-key,ENABLE_OBSERVABILITY=true,SAVE_LOGS_TO_DB=true
```

## Step 4: Post-Deployment Testing

### 1. Health Check

```bash
# Get service URL
SERVICE_URL=$(gcloud run services describe health-research-agent \
  --platform managed \
  --region us-central1 \
  --format 'value(status.url)')

# Test health endpoint
curl $SERVICE_URL/health
```

Expected response:
```json
{
  "status": "healthy",
  "agents": ["QueryAgent", "SearchAgent", "EvidenceExtractorAgent", "SummarizerAgent"],
  "version": "1.0.0",
  "env": "staging"
}
```

### 2. Test Research Endpoint

```bash
# Test with API key
curl -H "X-API-Key: your-api-key-here" \
     -X POST $SERVICE_URL/research \
     -H "Content-Type: application/json" \
     -d '{"question": "What is the evidence for metformin?", "num_results": 3}'
```

### 3. Test Session API

```bash
# Start session
SESSION_RESPONSE=$(curl -H "X-API-Key: your-api-key-here" \
  -X POST $SERVICE_URL/api/session/start \
  -H "Content-Type: application/json" \
  -d '{"user_id": "test_user", "goal": "Test deployment"}')

SESSION_ID=$(echo $SESSION_RESPONSE | jq -r '.session_id')

# Send message
curl -H "X-API-Key: your-api-key-here" \
  -X POST $SERVICE_URL/api/session/$SESSION_ID/message \
  -H "Content-Type: application/json" \
  -d '{"message": "What is metformin?"}'
```

## Step 5: Run Evaluation Against Deployed Service

You can run evaluations against the deployed service by creating a test client:

```python
# test_deployed_service.py
import requests

SERVICE_URL = "https://your-service-url.run.app"
API_KEY = "your-api-key"

# Test health
response = requests.get(f"{SERVICE_URL}/health")
print(f"Health: {response.json()}")

# Test research
response = requests.post(
    f"{SERVICE_URL}/research",
    headers={"X-API-Key": API_KEY, "Content-Type": "application/json"},
    json={"question": "What is metformin?", "num_results": 3}
)
print(f"Research: {response.status_code}")
```

## Step 6: Monitor Deployment

### View Logs

```bash
# Stream logs
gcloud run services logs read health-research-agent \
  --platform managed \
  --region us-central1 \
  --follow

# View recent logs
gcloud run services logs read health-research-agent \
  --platform managed \
  --region us-central1 \
  --limit 50
```

### Check Metrics

1. **Cloud Console**: Go to Cloud Run → Your Service → Metrics
2. **Supabase**: Check `agent_logs` table for observability metrics
3. **Cloud Logging**: View structured logs in Cloud Logging

### Monitor Costs

- Check Gemini API usage in Google Cloud Console
- Monitor Cloud Run costs in Billing
- Review Supabase usage

## Environment Configuration

### Staging Environment

```bash
ENV=staging
ENABLE_OBSERVABILITY=true
SAVE_LOGS_TO_DB=true
AGENT_VERSION=staging-v1.0.0
API_KEY=staging-api-key  # Different from production
```

### Production Environment

```bash
ENV=prod
ENABLE_OBSERVABILITY=true
SAVE_LOGS_TO_DB=true
AGENT_VERSION=prod-v1.0.0
API_KEY=production-api-key  # Strong, unique key
```

**Important**: In production (`ENV=prod`):
- API key is **REQUIRED** for all endpoints
- HTTPS is **ENFORCED**
- All requests are logged
- RLS policies are active

## Troubleshooting

### Image Build Fails

```bash
# Check Dockerfile syntax
docker build -t test-image .

# Check for missing dependencies
pip install -r requirements.txt
```

### Deployment Fails

```bash
# Check gcloud authentication
gcloud auth list

# Check project permissions
gcloud projects get-iam-policy your-project-id

# Verify APIs are enabled
gcloud services list --enabled
```

### Service Won't Start

```bash
# Check logs
gcloud run services logs read health-research-agent \
  --platform managed \
  --region us-central1

# Verify environment variables
gcloud run services describe health-research-agent \
  --platform managed \
  --region us-central1 \
  --format='value(spec.template.spec.containers[0].env)'
```

### Health Check Fails

- Verify PORT environment variable is set
- Check that `/health` endpoint is accessible
- Review application logs for errors

## Rollback

If deployment has issues:

```bash
# List revisions
gcloud run revisions list \
  --service health-research-agent \
  --platform managed \
  --region us-central1

# Rollback to previous revision
gcloud run services update-traffic health-research-agent \
  --platform managed \
  --region us-central1 \
  --to-revisions REVISION_NAME=100
```

## Cost Optimization

### Cloud Run Settings

- **Memory**: Start with 2Gi, adjust based on usage
- **CPU**: 2 vCPU is usually sufficient
- **Max Instances**: Set to limit costs (default: 10)
- **Timeout**: 300s (5 minutes) for research workflows

### Monitoring

Set up alerts for:
- High error rates
- Unusual latency spikes
- Cost thresholds
- API quota limits

## Next Steps

After successful deployment:

1. ✅ Run evaluation suite against deployed service
2. ✅ Monitor logs and metrics for first 24 hours
3. ✅ Test all endpoints with API key
4. ✅ Verify observability data in Supabase
5. ✅ Set up alerts and monitoring
6. ✅ Document service URL and API key for team

## Support

For deployment issues:
- Check Cloud Run logs
- Review `OBSERVABILITY.md` for metrics
- Check `SECURITY.md` for security requirements

