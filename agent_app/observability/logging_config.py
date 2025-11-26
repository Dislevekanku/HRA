"""
Structured logging utility for observability (Phase 5).
Provides JSON-formatted logs and optional Supabase storage.
"""
import logging
import json
import sys
import os
from datetime import datetime
from uuid import uuid4
from typing import Dict, Any, Optional

# Configure logger
LOGGER = logging.getLogger("clinical_agent")
LOGGER.setLevel(logging.INFO)

# Remove existing handlers to avoid duplicates
LOGGER.handlers.clear()

# Console handler with JSON formatting
handler = logging.StreamHandler(sys.stdout)
formatter = logging.Formatter('%(message)s')  # raw JSON string
handler.setFormatter(formatter)
LOGGER.addHandler(handler)

# Optional Supabase integration for log storage
SUPABASE_AVAILABLE = False
try:
    from agent_app.tools.supabase_client import supabase, SCHEMA_NAME
    SUPABASE_AVAILABLE = True
except ImportError:
    pass


def log_event(
    event_type: str,
    request_id: Optional[str] = None,
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
    save_to_db: bool = True,
    **kwargs
) -> Dict[str, Any]:
    """
    Log a structured event with JSON formatting.
    
    Args:
        event_type: Type of event (e.g., "request_received", "gemini_call", "tool_call")
        request_id: Optional request identifier
        session_id: Optional session identifier
        user_id: Optional user identifier
        save_to_db: Whether to save to Supabase (default: True)
        **kwargs: Additional event-specific fields
        
    Returns:
        Dict containing the logged event payload
    """
    event_id = str(uuid4())
    timestamp = datetime.utcnow().isoformat() + "Z"
    
    payload = {
        "event_id": event_id,
        "event_type": event_type,
        "timestamp": timestamp,
        **kwargs
    }
    
    if request_id:
        payload["request_id"] = request_id
    if session_id:
        payload["session_id"] = session_id
    if user_id:
        payload["user_id"] = user_id
    
    # Log to stdout as JSON
    LOGGER.info(json.dumps(payload))
    
    # Optionally write to Supabase
    if SUPABASE_AVAILABLE and save_to_db:
        try:
            supabase.table("agent_logs").insert({
                "event_id": event_id,
                "event_type": event_type,
                "request_id": request_id,
                "session_id": session_id,
                "user_id": user_id,
                "timestamp": timestamp,
                "payload": payload
            }).execute()
        except Exception as e:
            # Don't crash the app if logging fails
            print(f"[WARN] Failed to write log to Supabase: {e}", file=sys.stderr)
    
    return payload


def log_request_start(
    request_id: str,
    session_id: str,
    user_id: Optional[str],
    input_type: str,
    prompt_preview: str
) -> None:
    """Log the start of a request."""
    log_event(
        "request_received",
        request_id=request_id,
        session_id=session_id,
        user_id=user_id,
        input_type=input_type,
        prompt_preview=prompt_preview[:120] if prompt_preview else "",
        timestamp_start=datetime.utcnow().isoformat() + "Z"
    )


def log_request_end(
    request_id: str,
    session_id: str,
    status: str,
    latency_ms: float,
    error_message: Optional[str] = None
) -> None:
    """Log the end of a request."""
    log_event(
        "request_completed",
        request_id=request_id,
        session_id=session_id,
        status=status,
        latency_ms=latency_ms,
        timestamp_end=datetime.utcnow().isoformat() + "Z",
        error_message=error_message
    )


def log_gemini_call(
    request_id: str,
    model_name: str,
    latency_ms: float,
    prompt_tokens: Optional[int] = None,
    completion_tokens: Optional[int] = None,
    status: str = "success",
    error_message: Optional[str] = None,
    cost_estimate: Optional[float] = None
) -> None:
    """Log a Gemini API call."""
    log_event(
        "gemini_call",
        request_id=request_id,
        model_name=model_name,
        latency_ms=latency_ms,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        status=status,
        error_message=error_message,
        cost_estimate=cost_estimate
    )


def log_tool_call(
    request_id: str,
    tool_name: str,
    latency_ms: float,
    status: str = "success",
    args: Optional[Dict[str, Any]] = None,
    error_message: Optional[str] = None
) -> None:
    """Log a tool call."""
    # Sanitize args (remove sensitive data, limit size)
    sanitized_args = None
    if args:
        sanitized_args = {}
        for k, v in args.items():
            if k.lower() in ["password", "api_key", "token", "secret"]:
                sanitized_args[k] = "[REDACTED]"
            elif isinstance(v, str) and len(v) > 200:
                sanitized_args[k] = v[:200] + "..."
            else:
                sanitized_args[k] = v
    
    log_event(
        "tool_call",
        request_id=request_id,
        tool_name=tool_name,
        latency_ms=latency_ms,
        status=status,
        args=sanitized_args,
        error_message=error_message
    )

