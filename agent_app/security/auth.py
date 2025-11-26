"""
Authentication and authorization utilities for FastAPI endpoints.
"""
import os
from typing import Optional
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader
from config.settings import settings

# API Key header name
API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


def get_api_key() -> Optional[str]:
    """
    Get API key from environment variables.
    
    Returns:
        API key string or None if not set
    """
    return os.getenv("API_KEY") or os.getenv("FASTAPI_API_KEY")


def verify_api_key(api_key: Optional[str] = Security(API_KEY_HEADER)) -> str:
    """
    Verify API key from request header.
    
    Args:
        api_key: API key from request header
        
    Returns:
        Verified API key
        
    Raises:
        HTTPException: If API key is missing or invalid
    """
    expected_key = get_api_key()
    
    # If no API key is configured, allow all requests (dev mode)
    # In production, API key should ALWAYS be required
    if not expected_key:
        if settings.ENV == "prod":
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="API key authentication is required but not configured. This is a server configuration error."
            )
        # In dev mode, allow requests without API key
        return "dev-mode"
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key is required. Provide it in the X-API-Key header.",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    
    if api_key != expected_key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key.",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    
    return api_key


def require_api_key():
    """
    Dependency function for FastAPI routes that require API key authentication.
    
    Usage:
        @app.get("/protected")
        async def protected_endpoint(api_key: str = Depends(require_api_key)):
            return {"message": "Authenticated"}
    """
    return Security(verify_api_key)

