# Quick Deployment Script for Windows PowerShell
# This script helps you deploy to Cloud Run with minimal steps

param(
    [string]$ProjectId = "gen-lang-client-0300080273",
    [string]$ServiceName = "health-research-agent",
    [string]$Region = "us-central1",
    [switch]$SkipBuild = $false
)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Healthcare Research Agent Deployment" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check prerequisites
Write-Host "[1/5] Checking prerequisites..." -ForegroundColor Yellow

# Check if .env exists
if (-not (Test-Path .env)) {
    Write-Host "ERROR: .env file not found!" -ForegroundColor Red
    Write-Host "Please create .env file with required variables." -ForegroundColor Red
    exit 1
}

# Check if required env vars are set
$envContent = Get-Content .env
$requiredVars = @("GEMINI_API_KEY", "SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY", "SUPABASE_SERVICE_KEY")

foreach ($var in $requiredVars) {
    if (-not ($envContent | Select-String -Pattern "^$var=")) {
        Write-Host "WARNING: $var not found in .env file" -ForegroundColor Yellow
    }
}

# Check if ENV is set for staging/production
$envLine = $envContent | Select-String -Pattern "^ENV="
if ($envLine -and ($envLine -match "ENV=(staging|prod)")) {
    Write-Host "  ✓ ENV set to: $($envLine -replace 'ENV=', '')" -ForegroundColor Green
} else {
    Write-Host "  ⚠ ENV not set to staging/prod, will use dev (not recommended for deployment)" -ForegroundColor Yellow
    Write-Host "  Consider setting ENV=staging in .env file" -ForegroundColor Yellow
}

Write-Host "[2/5] Verifying GCP project..." -ForegroundColor Yellow
Write-Host "  Project ID: $ProjectId" -ForegroundColor Cyan

# Verify gcloud authentication
Write-Host "[3/5] Checking gcloud authentication..." -ForegroundColor Yellow
$currentProject = gcloud config get-value project 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: gcloud not authenticated or not configured!" -ForegroundColor Red
    Write-Host "Run: gcloud auth login" -ForegroundColor Yellow
    exit 1
}

Write-Host "  ✓ gcloud authenticated" -ForegroundColor Green
Write-Host "  Current project: $currentProject" -ForegroundColor Cyan

# Set project if needed
if ($currentProject -ne $ProjectId) {
    Write-Host "  Setting project to $ProjectId..." -ForegroundColor Yellow
    gcloud config set project $ProjectId
}

Write-Host "[4/5] Starting deployment..." -ForegroundColor Yellow
Write-Host "  Service: $ServiceName" -ForegroundColor Cyan
Write-Host "  Region: $Region" -ForegroundColor Cyan
Write-Host ""

# Build deployment command
$deployCmd = "python infra/deploy_cloudrun.py --project-id $ProjectId --service-name $ServiceName --region $Region"

if ($SkipBuild) {
    $deployCmd += " --skip-build"
    Write-Host "  ⚠ Skipping build (using existing image)" -ForegroundColor Yellow
}

Write-Host "Running deployment command..." -ForegroundColor Yellow
Write-Host "  $deployCmd" -ForegroundColor Gray
Write-Host ""

# Run deployment
Invoke-Expression $deployCmd

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "Deployment completed!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  1. Get service URL:" -ForegroundColor White
    Write-Host "     gcloud run services describe $ServiceName --platform managed --region $Region --format 'value(status.url)'" -ForegroundColor Gray
    Write-Host ""
    Write-Host "  2. Test deployment:" -ForegroundColor White
    Write-Host "     python test_deployment.py <SERVICE_URL> <API_KEY>" -ForegroundColor Gray
    Write-Host ""
} else {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "Deployment failed!" -ForegroundColor Red
    Write-Host "========================================" -ForegroundColor Red
    Write-Host ""
    Write-Host "Check the error messages above." -ForegroundColor Yellow
    Write-Host "Common issues:" -ForegroundColor Yellow
    Write-Host "  - Billing not enabled" -ForegroundColor White
    Write-Host "  - APIs not enabled" -ForegroundColor White
    Write-Host "  - Docker build errors" -ForegroundColor White
    Write-Host "  - Missing environment variables" -ForegroundColor White
    exit 1
}

