# Quick Deployment Guide

## Prerequisites

1. **Billing Enabled**: Your GCP project must have billing enabled
2. **APIs Enabled**: Cloud Run, Cloud Build, Container Registry APIs
3. **Environment Variables**: Set all required variables (see below)
4. **API Key**: Generate and configure API key for authentication

## Enable Billing

If you see a billing error:

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Select your project: `blueprint-sales-8388`
3. Navigate to **Billing** → **Link a billing account**
4. Link a billing account to your project

## Enable Required APIs

```bash
gcloud services enable run.googleapis.com \
  cloudbuild.googleapis.com \
  containerregistry.googleapis.com \
  artifactregistry.googleapis.com
```

## Deploy

### Option 1: Auto-detect project

```bash
python infra/deploy_cloudrun.py
```

### Option 2: Specify project ID

```bash
python infra/deploy_cloudrun.py --project-id blueprint-sales-8388
```

### Option 3: Full build and deploy

```bash
# This will build the image and deploy
python infra/deploy_cloudrun.py --project-id blueprint-sales-8388
```

### Option 4: Deploy without rebuilding

```bash
# Use existing image (faster)
python infra/deploy_cloudrun.py --project-id blueprint-sales-8388 --skip-build
```

## What the Script Does

1. ✅ Detects or sets GCP project ID
2. ✅ Builds Docker image (unless `--skip-build`)
3. ✅ Pushes to Google Container Registry
4. ✅ Loads environment variables from `.env`
5. ✅ Deploys to Cloud Run
6. ✅ Returns service URL

## Environment Variables

The script automatically loads from `.env` file. **Required variables:**

```bash
# API Keys (Required)
GEMINI_API_KEY=your_gemini_api_key_here
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key_here

# Application (Required)
ENV=staging  # or prod
API_KEY=your-generated-api-key-here  # REQUIRED in production

# Optional but Recommended
ENABLE_OBSERVABILITY=true
SAVE_LOGS_TO_DB=true
AGENT_VERSION=staging-v1.0.0
```

**Important**: 
- Never commit `.env` to version control
- See [PRODUCTION_SETUP.md](../PRODUCTION_SETUP.md) for API key setup
- See [DEPLOYMENT_GUIDE.md](../DEPLOYMENT_GUIDE.md) for complete deployment guide

## Customization

```bash
# Custom service name
python infra/deploy_cloudrun.py --service-name my-research-agent

# Different region
python infra/deploy_cloudrun.py --region europe-west1

# More memory/CPU
python infra/deploy_cloudrun.py --memory 4Gi --cpu 4

# Longer timeout
python infra/deploy_cloudrun.py --timeout 600
```

## After Deployment

Once deployed, you'll get a service URL like:
```
https://health-research-agent-xxxxx-uc.a.run.app
```

Test it:
```bash
curl https://your-service-url.run.app/health
```

