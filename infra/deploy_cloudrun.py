"""
Deployment script for Google Cloud Run.
Handles project ID detection, image building, and deployment.
"""
import subprocess
import sys
import os
from pathlib import Path
from typing import Optional

def run_command(cmd, check: bool = True, stream_output: bool = False) -> tuple[int, str, str]:
    """Run a shell command and return exit code, stdout, stderr.
    
    If stream_output=True, output is printed in real-time instead of captured.
    This is useful for long-running commands like gcloud builds submit.
    """
    import platform
    import sys
    
    # On Windows, use shell=True to find commands in PATH
    use_shell = platform.system() == "Windows"
    
    if stream_output:
        # Stream output in real-time (for long-running commands)
        try:
            if use_shell:
                # For Windows, convert list to string
                if isinstance(cmd, list):
                    cmd_str = " ".join(str(c) for c in cmd)
                else:
                    cmd_str = cmd
                process = subprocess.Popen(
                    cmd_str,
                    shell=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    universal_newlines=True
                )
            else:
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    universal_newlines=True
                )
            
            # Stream output in real-time
            output_lines = []
            for line in process.stdout:
                print(line, end='')  # Print immediately
                output_lines.append(line)
                sys.stdout.flush()
            
            process.wait()
            output = ''.join(output_lines)
            return process.returncode, output, ""
        except Exception as e:
            return 1, "", str(e)
    else:
        # Original behavior: capture all output
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=check,
                shell=use_shell
            )
            return result.returncode, result.stdout, result.stderr
        except subprocess.CalledProcessError as e:
            return e.returncode, e.stdout, e.stderr
        except FileNotFoundError as e:
            return 1, "", f"Command not found: {cmd[0]}. Make sure it's in your PATH."

def get_gcp_project() -> Optional[str]:
    """Get GCP project ID from gcloud config or environment."""
    # Try gcloud config
    exit_code, stdout, _ = run_command(["gcloud", "config", "get-value", "project"], check=False)
    if exit_code == 0 and stdout.strip():
        return stdout.strip()
    
    # Try environment variable
    return os.getenv("GOOGLE_CLOUD_PROJECT") or os.getenv("GCP_PROJECT")

def set_gcp_project(project_id: str) -> bool:
    """Set GCP project ID."""
    import platform
    print(f"Setting GCP project to: {project_id}")
    if platform.system() == "Windows":
        cmd = f"gcloud config set project {project_id}"
    else:
        cmd = ["gcloud", "config", "set", "project", project_id]
    exit_code, stdout, stderr = run_command(cmd, check=False)
    if exit_code != 0:
        print(f"Error setting project: {stderr}")
        return False
    return True

def enable_required_apis(project_id: str) -> bool:
    """Enable required GCP APIs for the project."""
    import platform
    print(f"\nEnabling required APIs for project: {project_id}")
    
    apis = [
        "run.googleapis.com",
        "cloudbuild.googleapis.com",
        "containerregistry.googleapis.com",
        "artifactregistry.googleapis.com"
    ]
    
    for api in apis:
        if platform.system() == "Windows":
            cmd = f'gcloud services enable {api} --project {project_id}'
        else:
            cmd = ["gcloud", "services", "enable", api, "--project", project_id]
        
        exit_code, stdout, stderr = run_command(cmd, check=False)
        if exit_code == 0:
            print(f"  [OK] Enabled {api}")
        else:
            # API might already be enabled or need billing
            if "already enabled" in stderr.lower() or "already enabled" in stdout.lower():
                print(f"  [OK] {api} already enabled")
            else:
                print(f"  [WARN] Could not enable {api}: {stderr}")
    
    return True

def build_and_push_image(project_id: str, image_name: str = "health-research-agent", region: str = "us-central1") -> bool:
    """Build Docker image and push to Google Container Registry."""
    import platform
    image_tag = f"gcr.io/{project_id}/{image_name}"
    
    print(f"\nBuilding and pushing image: {image_tag}")
    print(f"Using project: {project_id}")
    
    # Ensure project is set
    set_gcp_project(project_id)
    
    # Enable required APIs
    enable_required_apis(project_id)
    
    # Build and submit with explicit project
    # Note: This can take 5-10 minutes. We stream output to show progress.
    print("\n⚠️  This may take 5-10 minutes. Building and pushing Docker image...")
    print("📦 Image will be built in Google Cloud Build (not locally)")
    print("💡 You can monitor progress in: https://console.cloud.google.com/cloud-build/builds")
    print("💡 Tip: The build process may appear slow - this is normal!\n")
    
    if platform.system() == "Windows":
        # On Windows, pass as string for shell execution
        cmd_str = f'gcloud builds submit --project {project_id} --tag {image_tag} .'
        cmd = cmd_str
    else:
        cmd = ["gcloud", "builds", "submit", "--project", project_id, "--tag", image_tag, "."]
    
    # Stream output in real-time so user sees progress
    exit_code, stdout, stderr = run_command(cmd, check=False, stream_output=True)
    
    if exit_code != 0:
        print(f"Error building image: {stderr}")
        if "SERVICE_DISABLED" in stderr or "API" in stderr:
            print("\nNote: You may need to enable APIs manually or enable billing.")
            print(f"Visit: https://console.cloud.google.com/apis/library?project={project_id}")
        return False
    
    print(f"Successfully built and pushed: {image_tag}")
    return True

def deploy_to_cloudrun(
    project_id: str,
    service_name: str = "health-research-agent",
    image_tag: str = None,
    region: str = "us-central1",
    memory: str = "2Gi",
    cpu: str = "2",
    timeout: int = 300,
    max_instances: int = 10,
    allow_unauthenticated: bool = True
) -> Optional[str]:
    """Deploy service to Cloud Run."""
    if not image_tag:
        image_tag = f"gcr.io/{project_id}/{service_name}"
    
    print(f"\nDeploying to Cloud Run: {service_name}")
    print(f"Image: {image_tag}")
    print(f"Region: {region}")
    
    # Get environment variables from .env file
    env_vars = []
    env_file = Path(".env")
    if env_file.exists():
        print("Loading environment variables from .env file...")
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    if key and value:
                        env_vars.append(f"{key}={value}")
    
    # Ensure project is set
    set_gcp_project(project_id)
    
    # Build deploy command
    import platform
    if platform.system() == "Windows":
        # On Windows, build as string for shell execution
        cmd_parts = [
            "gcloud", "run", "deploy", service_name,
            "--project", project_id,
            "--image", image_tag,
            "--platform", "managed",
            "--region", region,
            "--memory", memory,
            "--cpu", cpu,
            "--timeout", str(timeout),
            "--max-instances", str(max_instances),
        ]
        if allow_unauthenticated:
            cmd_parts.append("--allow-unauthenticated")
        if env_vars:
            cmd_parts.extend(["--set-env-vars", ",".join(env_vars)])
        cmd = " ".join(cmd_parts)
    else:
        cmd = [
            "gcloud", "run", "deploy", service_name,
            "--project", project_id,
            "--image", image_tag,
            "--platform", "managed",
            "--region", region,
            "--memory", memory,
            "--cpu", cpu,
            "--timeout", str(timeout),
            "--max-instances", str(max_instances),
        ]
        if allow_unauthenticated:
            cmd.append("--allow-unauthenticated")
        if env_vars:
            cmd.extend(["--set-env-vars", ",".join(env_vars)])
    
    exit_code, stdout, stderr = run_command(cmd, check=False)
    
    if exit_code != 0:
        print(f"Error deploying: {stderr}")
        return None
    
    # Extract service URL from output
    lines = stdout.split("\n")
    for line in lines:
        if "Service URL:" in line or "https://" in line:
            url = line.split()[-1] if "https://" in line else line.split("Service URL:")[-1].strip()
            return url
    
    print("Deployment successful!")
    return None

def main():
    """Main deployment function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Deploy Healthcare Research Agent to Cloud Run")
    parser.add_argument("--project-id", help="GCP Project ID (if not set, will use gcloud config)")
    parser.add_argument("--service-name", default="health-research-agent", help="Cloud Run service name")
    parser.add_argument("--region", default="us-central1", help="Cloud Run region")
    parser.add_argument("--memory", default="2Gi", help="Memory allocation")
    parser.add_argument("--cpu", default="2", help="CPU allocation")
    parser.add_argument("--timeout", type=int, default=300, help="Request timeout in seconds")
    parser.add_argument("--max-instances", type=int, default=10, help="Maximum instances")
    parser.add_argument("--skip-build", action="store_true", help="Skip image build (use existing)")
    parser.add_argument("--image-tag", help="Custom image tag (defaults to gcr.io/PROJECT_ID/SERVICE_NAME)")
    
    args = parser.parse_args()
    
    # Get or set project ID
    project_id = args.project_id or get_gcp_project()
    
    if not project_id:
        print("Error: GCP project ID not found.")
        print("Set it with: --project-id PROJECT_ID")
        print("Or configure gcloud: gcloud config set project PROJECT_ID")
        sys.exit(1)
    
    if args.project_id and project_id != args.project_id:
        if not set_gcp_project(args.project_id):
            sys.exit(1)
        project_id = args.project_id
    
    print(f"Using GCP Project: {project_id}")
    
    # Ensure project is set in gcloud config
    if not set_gcp_project(project_id):
        print("Warning: Could not set project in gcloud config, continuing anyway...")
    
    # Build and push image
    if not args.skip_build:
        if not build_and_push_image(project_id, args.service_name, args.region):
            sys.exit(1)
    
    # Deploy to Cloud Run
    image_tag = args.image_tag or f"gcr.io/{project_id}/{args.service_name}"
    service_url = deploy_to_cloudrun(
        project_id=project_id,
        service_name=args.service_name,
        image_tag=image_tag,
        region=args.region,
        memory=args.memory,
        cpu=args.cpu,
        timeout=args.timeout,
        max_instances=args.max_instances
    )
    
    if service_url:
        print(f"\n{'='*80}")
        print(f"Deployment successful!")
        print(f"Service URL: {service_url}")
        print(f"{'='*80}")
        print(f"\nTest the API:")
        print(f"  curl {service_url}/health")
        print(f"  curl -X POST {service_url}/research \\")
        print(f"    -H 'Content-Type: application/json' \\")
        print(f"    -d '{{\"question\": \"What is the evidence for metformin?\"}}'")
    else:
        print("\nDeployment completed. Check Cloud Run console for service URL.")

if __name__ == "__main__":
    main()

