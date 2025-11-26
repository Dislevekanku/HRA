#!/bin/bash
# Deployment script for Google Cloud Run
# Usage: ./infra/deploy.sh [--project-id PROJECT_ID] [--skip-build]

set -e

PROJECT_ID=""
SERVICE_NAME="health-research-agent"
REGION="us-central1"
SKIP_BUILD=false

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --project-id)
            PROJECT_ID="$2"
            shift 2
            ;;
        --skip-build)
            SKIP_BUILD=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Get project ID if not provided
if [ -z "$PROJECT_ID" ]; then
    PROJECT_ID=$(gcloud config get-value project 2>/dev/null)
    if [ -z "$PROJECT_ID" ]; then
        echo "Error: GCP project ID not found."
        echo "Set it with: --project-id PROJECT_ID"
        echo "Or configure gcloud: gcloud config set project PROJECT_ID"
        exit 1
    fi
fi

echo "Using GCP Project: $PROJECT_ID"

# Set project
gcloud config set project "$PROJECT_ID"

# Build and push image
if [ "$SKIP_BUILD" = false ]; then
    IMAGE_TAG="gcr.io/$PROJECT_ID/$SERVICE_NAME"
    echo "Building and pushing image: $IMAGE_TAG"
    gcloud builds submit --tag "$IMAGE_TAG" .
fi

# Deploy to Cloud Run
IMAGE_TAG="gcr.io/$PROJECT_ID/$SERVICE_NAME"
echo "Deploying to Cloud Run..."

# Load environment variables from .env
ENV_VARS=""
if [ -f .env ]; then
    while IFS='=' read -r key value; do
        # Skip comments and empty lines
        [[ "$key" =~ ^#.*$ ]] && continue
        [ -z "$key" ] && continue
        # Remove quotes from value
        value=$(echo "$value" | sed 's/^"\(.*\)"$/\1/' | sed "s/^'\(.*\)'$/\1/")
        ENV_VARS="$ENV_VARS$key=$value,"
    done < .env
    ENV_VARS="${ENV_VARS%,}"  # Remove trailing comma
fi

gcloud run deploy "$SERVICE_NAME" \
    --image "$IMAGE_TAG" \
    --platform managed \
    --region "$REGION" \
    --memory 2Gi \
    --cpu 2 \
    --timeout 300 \
    --max-instances 10 \
    --allow-unauthenticated \
    ${ENV_VARS:+--set-env-vars "$ENV_VARS"}

# Get service URL
SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" \
    --platform managed \
    --region "$REGION" \
    --format 'value(status.url)')

echo ""
echo "=========================================="
echo "Deployment successful!"
echo "Service URL: $SERVICE_URL"
echo "=========================================="
echo ""
echo "Test the API:"
echo "  curl $SERVICE_URL/health"
echo "  curl -X POST $SERVICE_URL/research \\"
echo "    -H 'Content-Type: application/json' \\"
echo "    -d '{\"question\": \"What is the evidence for metformin?\"}'"

