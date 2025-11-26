# Pilot Deployment Guide

This is a simplified, step-by-step guide for your first pilot deployment to Google Cloud Run.

## Prerequisites Checklist

- [ ] Google Cloud account with billing enabled
- [ ] GCP project created
- [ ] `gcloud` CLI installed and authenticated
- [ ] Docker installed (optional, for local testing)

## Step 1: Configure Environment Variables

Create `.env` file in project root:

```bash
# Required API Keys
GEMINI_API_KEY=your_gemini_api_key_here
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key_here

# Application Configuration
ENV=staging
API_KEY=88L2tvT4Ow_rexDdM2KYK7gxroy-hDS_AWXjw1bxWOI
PORT=8000

# Model Configuration
MODEL_NAME=gemini-pro-latest
MAX_RESULTS=10
TOP_K_EXTRACT=3

# Observability
ENABLE_OBSERVABILITY=true
SAVE_LOGS_TO_DB=true
AGENT_VERSION=pilot-v1.0.0

# Optional
LOG_LEVEL=INFO
HOST=0.0.0.0
```

## Step 2: Enable GCP APIs

```bash
# Set your project ID
gcloud config set project YOUR_PROJECT_ID

# Enable required APIs
gcloud services enable run.googleapis.com \
  cloudbuild.googleapis.com \
  containerregistry.googleapis.com
```

## Step 3: Test Docker Build Locally (Optional)

```bash
# Build image
docker build -t health-research-agent:local .

# Test locally (will fail without proper env vars, but tests Dockerfile)
docker run -p 8000:8000 --env-file .env health-research-agent:local
```

## Step 4: Deploy to Cloud Run

### Option A: Using Deployment Script (Recommended)

```bash
python infra/deploy_cloudrun.py --project-id YOUR_PROJECT_ID
```

This will:
1. ✅ Build Docker image
2. ✅ Push to Google Container Registry
3. ✅ Load environment variables from `.env`
4. ✅ Deploy to Cloud Run
5. ✅ Return service URL

### Option B: Manual Deployment

```bash
# 1. Build and push image
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/health-research-agent .

# 2. Deploy to Cloud Run (with env vars from .env)
gcloud run deploy health-research-agent \
  --image gcr.io/YOUR_PROJECT_ID/health-research-agent \
  --platform managed \
  --region us-central1 \
  --memory 2Gi \
  --cpu 2 \
  --timeout 300 \
  --max-instances 10 \
  --allow-unauthenticated \
  --set-env-vars "$(cat .env | grep -v '^#' | grep '=' | tr '\n' ',' | sed 's/,$//')"
```

## Step 5: Test Deployment

### Get Service URL

```bash
SERVICE_URL=$(gcloud run services describe health-research-agent \
  --platform managed \
  --region us-central1 \
  --format 'value(status.url)')

echo "Service URL: $SERVICE_URL"
```

### Test Health Endpoint

```bash
curl $SERVICE_URL/health
```

Expected:
```json
{
  "status": "healthy",
  "agents": ["QueryAgent", "SearchAgent", "EvidenceExtractorAgent", "SummarizerAgent"],
  "version": "1.0.0",
  "env": "staging"
}
```

### Test Research Endpoint (with API Key)

```bash
curl -H "X-API-Key: 88L2tvT4Ow_rexDdM2KYK7gxroy-hDS_AWXjw1bxWOI" \
     -X POST $SERVICE_URL/research \
     -H "Content-Type: application/json" \
     -d '{"question": "What is metformin?", "num_results": 3}'
```

### Run Full Test Suite

```bash
python test_deployment.py $SERVICE_URL 88L2tvT4Ow_rexDdM2KYK7gxroy-hDS_AWXjw1bxWOI
```

## Step 6: Monitor Deployment

### View Logs

```bash
# Stream logs
gcloud run services logs read health-research-agent \
  --platform managed \
  --region us-central1 \
  --follow

# Recent logs
gcloud run services logs read health-research-agent \
  --platform managed \
  --region us-central1 \
  --limit 50
```

### Check Metrics

1. **Cloud Console**: https://console.cloud.google.com/run
2. **Supabase**: Check `agent_logs` table for observability data
3. **Service Status**: `gcloud run services describe health-research-agent`

## Step 7: Run Evaluation

After deployment is stable, run evaluation:

```bash
# Update evaluation config to point to deployed service (if needed)
python -m agent_app.evaluation --config eval_configs/baseline.yaml --save-results
```

## Troubleshooting

### Build Fails

- Check Dockerfile syntax: `docker build -t test .`
- Verify requirements.txt is correct
- Check for missing dependencies

### Deployment Fails

- Verify APIs are enabled: `gcloud services list --enabled`
- Check billing is enabled: `gcloud billing accounts list`
- Verify project permissions

### Service Won't Start

- Check logs: `gcloud run services logs read ...`
- Verify environment variables are set correctly
- Check PORT environment variable (Cloud Run sets it automatically)

### Health Check Fails

- Ensure `/health` endpoint is accessible
- Check application is listening on correct port
- Review startup logs for errors

## Environment Variables in Cloud Run

You can update environment variables after deployment:

```bash
# Update a single variable
gcloud run services update health-research-agent \
  --set-env-vars API_KEY=new-key-here \
  --platform managed \
  --region us-central1

# Update multiple variables
gcloud run services update health-research-agent \
  --set-env-vars ENV=prod,API_KEY=new-key,ENABLE_OBSERVABILITY=true \
  --platform managed \
  --region us-central1
```

## Quick Reference

### Service URL
```bash
gcloud run services describe health-research-agent \
  --platform managed \
  --region us-central1 \
  --format 'value(status.url)'
```

### View Environment Variables
```bash
gcloud run services describe health-research-agent \
  --platform managed \
  --region us-central1 \
  --format='value(spec.template.spec.containers[0].env)'
```

### Rollback to Previous Revision
```bash
# List revisions
gcloud run revisions list \
  --service health-research-agent \
  --platform managed \
  --region us-central1

# Rollback
gcloud run services update-traffic health-research-agent \
  --platform managed \
  --region us-central1 \
  --to-revisions PREVIOUS_REVISION_NAME=100
```

## Next Steps After Successful Deployment

1. ✅ Test all endpoints
2. ✅ Monitor logs for 1 hour
3. ✅ Check observability data in Supabase
4. ✅ Run evaluation suite
5. ✅ Document service URL and API key for team
6. ✅ Set up Cloud Monitoring alerts

## Support

- **Full Guide**: See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)
- **Quick Deploy**: See [infra/QUICK_DEPLOY.md](infra/QUICK_DEPLOY.md)
- **Checklist**: See [DEPLOYMENT_CHECKLIST.md](DEPLOYMENT_CHECKLIST.md)

