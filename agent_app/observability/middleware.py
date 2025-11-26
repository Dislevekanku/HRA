"""
Observability middleware for FastAPI.
Automatically tracks all requests in production mode.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
import time
import uuid
from config.settings import settings
from agent_app.observability.request_tracker import RequestTracker


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """Middleware to automatically track all FastAPI requests."""
    
    async def dispatch(self, request: Request, call_next):
        # Only track in production mode or when observability is enabled
        if settings.ENV != "prod" and not settings.ENABLE_OBSERVABILITY:
            return await call_next(request)
        
        # Extract IDs from request
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        
        # Try to get session_id and user_id from request
        session_id = None
        user_id = None
        
        # Check path parameters for session_id
        if "session_id" in request.path_params:
            session_id = request.path_params["session_id"]
        
        # Check query parameters
        if not session_id:
            session_id = request.query_params.get("session_id")
        
        # Try to extract from request body (async - we'll need to handle this)
        # For now, we'll set defaults and update from endpoint if needed
        
        # Start tracking
        RequestTracker.start_request(
            request_id=request_id,
            session_id=session_id,
            user_id=user_id or "anonymous"
        )
        
        # Log request start
        if settings.ENABLE_OBSERVABILITY:
            from agent_app.observability.logging_config import log_request_start
            
            # Get input preview (first 120 chars of path or body)
            input_preview = request.url.path
            if request.method in ["POST", "PUT", "PATCH"]:
                try:
                    # Read body for preview (will be consumed, so we'll need to restore)
                    body = await request.body()
                    if body:
                        body_str = body.decode("utf-8")[:120]
                        input_preview = f"{request.url.path} - {body_str}"
                    
                    # Restore body for actual processing
                    async def receive():
                        return {"type": "http.request", "body": body}
                    request._receive = receive
                except Exception:
                    pass
            
            log_request_start(
                request_id=request_id,
                session_id=session_id or request_id,
                user_id=user_id or "anonymous",
                input_type=request.method.lower(),
                prompt_preview=input_preview[:120]
            )
        
        # Track start time
        start_time = time.time()
        status = "success"
        error_message = None
        
        try:
            # Process request
            response = await call_next(request)
            
            # Check response status
            if response.status_code >= 400:
                status = "error"
                error_message = f"HTTP {response.status_code}"
            
            return response
            
        except Exception as e:
            status = "error"
            error_message = str(e)
            
            # Record error
            RequestTracker.record_error(
                error_type=type(e).__name__,
                error_message=str(e)
            )
            raise
        
        finally:
            # End tracking and log metrics
            RequestTracker.end_request(status=status, error_message=error_message)

