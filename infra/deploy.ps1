# PowerShell deployment script for Google Cloud Run
# Usage: .\infra\deploy.ps1 [-ProjectId PROJECT_ID] [-SkipBuild]

param(
    [string]$ProjectId = "",
    [string]$ServiceName = "health-research-agent",
    [string]$Region = "us-central1",
    [switch]$SkipBuild = $false
)

$ErrorActionPreference = "Stop"

# Get project ID if not provided
if ([string]::IsNullOrEmpty($ProjectId)) {
    $ProjectId = gcloud config get-value project 2>$null
    if ([string]::IsNullOrEmpty($ProjectId)) {
        Write-Host "Error: GCP project ID not found." -ForegroundColor Red
        Write-Host "Set it with: -ProjectId PROJECT_ID"
        Write-Host "Or configure gcloud: gcloud config set project PROJECT_ID"
        exit 1
    }
}

Write-Host "Using GCP Project: $ProjectId" -ForegroundColor Green

# Set project
gcloud config set project $ProjectId

# Build and push image
if (-not $SkipBuild) {
    $ImageTag = "gcr.io/$ProjectId/$ServiceName"
    Write-Host "Building and pushing image: $ImageTag" -ForegroundColor Yellow
    gcloud builds submit --tag $ImageTag .
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Error building image" -ForegroundColor Red
        exit 1
    }
}

# Deploy to Cloud Run
$ImageTag = "gcr.io/$ProjectId/$ServiceName"
Write-Host "Deploying to Cloud Run..." -ForegroundColor Yellow

# Load environment variables from .env
$EnvVars = @()
if (Test-Path ".env") {
    Get-Content ".env" | ForEach-Object {
        $line = $_.Trim()
        if ($line -and -not $line.StartsWith("#") -and $line.Contains("=")) {
            $parts = $line.Split("=", 2)
            $key = $parts[0].Trim()
            $value = $parts[1].Trim().Trim('"').Trim("'")
            if ($key -and $value) {
                $EnvVars += "$key=$value"
            }
        }
    }
}

$DeployCmd = @(
    "gcloud", "run", "deploy", $ServiceName,
    "--image", $ImageTag,
    "--platform", "managed",
    "--region", $Region,
    "--memory", "2Gi",
    "--cpu", "2",
    "--timeout", "300",
    "--max-instances", "10",
    "--allow-unauthenticated"
)

if ($EnvVars.Count -gt 0) {
    $EnvVarsString = $EnvVars -join ","
    $DeployCmd += "--set-env-vars", $EnvVarsString
}

& $DeployCmd[0] $DeployCmd[1..($DeployCmd.Length-1)]

if ($LASTEXITCODE -ne 0) {
    Write-Host "Error deploying to Cloud Run" -ForegroundColor Red
    exit 1
}

# Get service URL
$ServiceUrl = gcloud run services describe $ServiceName `
    --platform managed `
    --region $Region `
    --format 'value(status.url)'

Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "Deployment successful!" -ForegroundColor Green
Write-Host "Service URL: $ServiceUrl" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Test the API:" -ForegroundColor Yellow
Write-Host "  curl $ServiceUrl/health"
Write-Host "  curl -X POST $ServiceUrl/research \"
Write-Host "    -H 'Content-Type: application/json' \"
Write-Host "    -d '{\"question\": \"What is the evidence for metformin?\"}'"

