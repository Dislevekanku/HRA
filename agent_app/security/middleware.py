"""
Security middleware for FastAPI application.
"""
from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from config.settings import settings
from agent_app.security.phi_detection import validate_query_for_phi


class HTTPSEnforcementMiddleware(BaseHTTPMiddleware):
    """
    Middleware to enforce HTTPS in production environments.
    """
    
    async def dispatch(self, request: Request, call_next):
        # Skip HTTPS check in development
        if settings.ENV == "dev":
            return await call_next(request)
        
        # Check for HTTPS in production
        forwarded_proto = request.headers.get("X-Forwarded-Proto", "")
        if forwarded_proto != "https" and request.url.scheme != "https":
            return JSONResponse(
                status_code=status.HTTP_426_UPGRADE_REQUIRED,
                content={
                    "error": "HTTPS required",
                    "message": "This API requires HTTPS. Please use https:// instead of http://"
                }
            )
        
        return await call_next(request)


class PHIValidationMiddleware(BaseHTTPMiddleware):
    """
    Middleware to validate requests for PHI in query parameters and body.
    """
    
    # Endpoints that should be checked for PHI
    PROTECTED_PATHS = [
        "/api/session/start",
        "/api/session/{session_id}/message",
        "/research",
    ]
    
    async def dispatch(self, request: Request, call_next):
        # Only check POST/PUT/PATCH requests to protected endpoints
        if request.method not in ["POST", "PUT", "PATCH"]:
            return await call_next(request)
        
        # Check if path is protected
        path_matches = any(
            request.url.path.startswith(path.replace("{session_id}", "").rstrip("/"))
            or path.replace("{session_id}", "").rstrip("/") in request.url.path
            for path in self.PROTECTED_PATHS
        )
        
        if not path_matches:
            return await call_next(request)
        
        # Get request body (JSON content only)
        try:
            # Check content type
            content_type = request.headers.get("content-type", "")
            if "application/json" in content_type:
                # Read body
                body = await request.body()
                body_str = body.decode("utf-8") if body else ""
                
                # Validate body content
                is_valid, error_msg = validate_query_for_phi(body_str)
                if not is_valid:
                    return JSONResponse(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        content={
                            "error": "PHI detected",
                            "message": error_msg
                        }
                    )
        except Exception:
            # If we can't read the body, let the request proceed
            # The endpoint will do its own validation via Pydantic validators
            pass
        
        # Also check query parameters
        query_str = str(request.url.query)
        if query_str:
            is_valid, error_msg = validate_query_for_phi(query_str)
            if not is_valid:
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={
                        "error": "PHI detected",
                        "message": error_msg
                    }
                )
        
        return await call_next(request)

