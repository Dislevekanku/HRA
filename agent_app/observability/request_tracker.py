"""
Request tracking middleware for FastAPI.
Tracks all requests with metrics, costs, and timing in production mode.
"""
import time
import uuid
from typing import Dict, Any, Optional, List
from contextvars import ContextVar
from config.settings import settings
from agent_app.observability.logging_config import (
    log_request_start,
    log_request_end,
    log_tool_call,
    log_gemini_call
)

# Context variables for request tracking (thread-safe)
_request_id: ContextVar[Optional[str]] = ContextVar('request_id', default=None)
_session_id: ContextVar[Optional[str]] = ContextVar('session_id', default=None)
_user_id: ContextVar[Optional[str]] = ContextVar('user_id', default=None)
_request_start_time: ContextVar[Optional[float]] = ContextVar('request_start_time', default=None)
_tools_invoked: ContextVar[Optional[List[Dict[str, Any]]]] = ContextVar('tools_invoked', default=None)
_errors: ContextVar[Optional[List[Dict[str, Any]]]] = ContextVar('errors', default=None)
_costs: ContextVar[Optional[Dict[str, float]]] = ContextVar('costs', default=None)
_token_usage: ContextVar[Optional[Dict[str, int]]] = ContextVar('token_usage', default=None)


class RequestTracker:
    """Track request metrics, tools, costs, and errors."""
    
    @staticmethod
    def start_request(
        request_id: Optional[str] = None,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> str:
        """Start tracking a new request."""
        if not request_id:
            request_id = str(uuid.uuid4())
        
        _request_id.set(request_id)
        _session_id.set(session_id)
        _user_id.set(user_id)
        _request_start_time.set(time.time())
        _tools_invoked.set([])
        _errors.set([])
        _costs.set({})
        _token_usage.set({"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0})
        
        return request_id
    
    @staticmethod
    def get_request_id() -> Optional[str]:
        """Get current request ID."""
        return _request_id.get()
    
    @staticmethod
    def get_session_id() -> Optional[str]:
        """Get current session ID."""
        return _session_id.get()
    
    @staticmethod
    def get_user_id() -> Optional[str]:
        """Get current user ID."""
        return _user_id.get()
    
    @staticmethod
    def record_tool_call(
        tool_name: str,
        latency_ms: float,
        status: str = "success",
        args: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None
    ):
        """Record a tool call."""
        request_id = _request_id.get()
        if not request_id:
            return
        
        tool_info = {
            "tool_name": tool_name,
            "latency_ms": latency_ms,
            "status": status,
            "timestamp": time.time(),
            "args": args or {},
            "error_message": error_message
        }
        
        tools = _tools_invoked.get() or []
        tools.append(tool_info)
        _tools_invoked.set(tools)
        
        # Log to observability system
        if settings.ENABLE_OBSERVABILITY:
            log_tool_call(
                request_id=request_id,
                tool_name=tool_name,
                latency_ms=latency_ms,
                status=status,
                args=args,
                error_message=error_message
            )
    
    @staticmethod
    def record_gemini_call(
        model_name: str,
        latency_ms: float,
        prompt_tokens: Optional[int] = None,
        completion_tokens: Optional[int] = None,
        status: str = "success",
        error_message: Optional[str] = None,
        cost_estimate: Optional[float] = None
    ):
        """Record a Gemini API call with token usage and cost."""
        request_id = _request_id.get()
        if not request_id:
            return
        
        # Update token usage
        token_usage = _token_usage.get() or {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        if prompt_tokens:
            token_usage["prompt_tokens"] = token_usage.get("prompt_tokens", 0) + prompt_tokens
        if completion_tokens:
            token_usage["completion_tokens"] = token_usage.get("completion_tokens", 0) + completion_tokens
        if prompt_tokens and completion_tokens:
            token_usage["total_tokens"] = token_usage.get("total_tokens", 0) + prompt_tokens + completion_tokens
        _token_usage.set(token_usage)
        
        # Update costs
        if cost_estimate:
            costs = _costs.get() or {}
            costs["gemini_api"] = costs.get("gemini_api", 0.0) + cost_estimate
            _costs.set(costs)
        
        # Log to observability system
        if settings.ENABLE_OBSERVABILITY:
            log_gemini_call(
                request_id=request_id,
                model_name=model_name,
                latency_ms=latency_ms,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                status=status,
                error_message=error_message,
                cost_estimate=cost_estimate
            )
    
    @staticmethod
    def record_error(
        error_type: str,
        error_message: str,
        error_details: Optional[Dict[str, Any]] = None
    ):
        """Record an error."""
        request_id = _request_id.get()
        if not request_id:
            return
        
        error_info = {
            "error_type": error_type,
            "error_message": error_message,
            "timestamp": time.time(),
            "details": error_details or {}
        }
        
        errors = _errors.get() or []
        errors.append(error_info)
        _errors.set(errors)
    
    @staticmethod
    def end_request(status: str = "success", error_message: Optional[str] = None) -> Dict[str, Any]:
        """End request tracking and return metrics."""
        request_id = _request_id.get()
        session_id = _session_id.get()
        user_id = _user_id.get()
        start_time = _request_start_time.get()
        
        if not request_id or not start_time:
            return {}
        
        # Calculate latency
        latency_ms = (time.time() - start_time) * 1000
        
        # Get collected data
        tools_invoked = _tools_invoked.get() or []
        errors = _errors.get() or []
        costs = _costs.get() or {}
        token_usage = _token_usage.get() or {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        
        # Build metrics summary
        metrics = {
            "request_id": request_id,
            "session_id": session_id,
            "user_id": user_id,
            "status": status,
            "latency_ms": latency_ms,
            "tools_invoked": tools_invoked,
            "errors": errors,
            "costs": costs,
            "token_usage": token_usage,
            "tool_count": len(tools_invoked),
            "error_count": len(errors)
        }
        
        # Log request end
        if settings.ENABLE_OBSERVABILITY:
            log_request_end(
                request_id=request_id,
                session_id=session_id or request_id,
                status=status,
                latency_ms=latency_ms,
                error_message=error_message
            )
            
            # Log detailed metrics
            if settings.ENV == "prod" and settings.SAVE_LOGS_TO_DB:
                try:
                    from agent_app.observability.logging_config import log_event
                    log_event(
                        "request_metrics",
                        request_id=request_id,
                        session_id=session_id,
                        user_id=user_id,
                        tools_invoked=tools_invoked,
                        errors=errors,
                        costs=costs,
                        token_usage=token_usage,
                        tool_count=len(tools_invoked),
                        error_count=len(errors)
                    )
                except Exception as e:
                    print(f"[WARN] Failed to log metrics: {e}")
        
        # Clear context
        _request_id.set(None)
        _session_id.set(None)
        _user_id.set(None)
        _request_start_time.set(None)
        _tools_invoked.set([])
        _errors.set([])
        _costs.set({})
        _token_usage.set({})
        
        return metrics

