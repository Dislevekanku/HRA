"""
Main entrypoint for the Healthcare Research Agent API.
"""
import uvicorn
import os
import socket
from config.settings import settings
from agent_app.api.fastapi_app import app


def is_port_available(port: int, host: str = "0.0.0.0") -> bool:
    """Check if a port is available for binding."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((host, port))
            return True
        except OSError:
            return False


def find_available_port(start_port: int, max_attempts: int = 10, host: str = "0.0.0.0") -> int:
    """Find an available port starting from start_port."""
    for i in range(max_attempts):
        port = start_port + i
        if is_port_available(port, host):
            return port
    raise RuntimeError(f"Could not find an available port starting from {start_port}")


if __name__ == "__main__":
    # Cloud Run sets PORT env var, use it if available, otherwise use settings
    # For local dev, default to 8000 to avoid conflicts
    requested_port = int(os.getenv("PORT", 8000))
    
    # Check if requested port is available, try alternatives if not
    if not is_port_available(requested_port, settings.HOST):
        if os.getenv("PORT"):
            # If PORT is explicitly set (e.g., Cloud Run), fail fast
            raise RuntimeError(
                f"Port {requested_port} is already in use. "
                f"Another process is likely running on this port. "
                f"On Windows, you can find and kill it with: "
                f'netstat -ano | findstr :{requested_port} then taskkill /PID <pid> /F'
            )
        else:
            # For local dev, try to find an alternative port
            print(f"Port {requested_port} is already in use. Searching for alternative port...")
            port = find_available_port(requested_port)
            print(f"Using port {port} instead of {requested_port}")
    else:
        port = requested_port
    
    # Verify routes are loaded before starting
    routes = [r.path for r in app.routes if hasattr(r, 'path')]
    session_routes = [r for r in routes if '/api/session' in r]
    print(f"Starting server with {len(routes)} total routes")
    print(f"Session routes: {len(session_routes)}")
    if session_routes:
        for route in session_routes:
            print(f"  - {route}")
    
    uvicorn.run(
        app,  # Import directly instead of string path to avoid caching issues
        host=settings.HOST,
        port=port,
        reload=False,  # Disable reload to avoid caching issues
        log_level="info"
    )

