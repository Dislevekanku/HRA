"""
Tools for logging agent events and observability.
"""
from typing import Dict, Any, Optional, List
from agent_app.tools.supabase_client import supabase, SCHEMA_NAME
import uuid


def log_event(
    session_id: str,
    event_type: str,
    payload: Dict[str, Any],
    event_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Log a structured event in Supabase for observability.
    
    Args:
        session_id: Unique identifier for the session/run
        event_type: Type of event (e.g., 'PROMPT', 'TOOL_CALL', 'TOOL_RESULT', 'AGENT_RESPONSE')
        payload: Structured data about the event
        event_id: Optional custom event ID (defaults to UUID)
        
    Returns:
        Dict containing the logged event record
    """
    try:
        data = {
            "session_id": session_id,
            "event_type": event_type,
            "payload": payload
        }
        
        if event_id:
            data["id"] = event_id
        
        result = supabase.table("session_logs").insert(data).execute()
        
        if result.data:
            return result.data[0]
        else:
            raise ValueError("No data returned from Supabase insert")
            
    except Exception as e:
        # Logging failures shouldn't break the main flow
        print(f"[WARN] Failed to log event: {e}")
        return {"error": str(e)}


def get_session_logs(session_id: str, event_type: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Retrieve all logs for a given session.
    
    Args:
        session_id: Session identifier
        event_type: Optional filter by event type
        
    Returns:
        List of log records
    """
    try:
        query = (
            supabase.table("session_logs")
            .select("*")
            .eq("session_id", session_id)
            .order("created_at")
        )
        
        if event_type:
            query = query.eq("event_type", event_type)
        
        result = query.execute()
        return result.data if result.data else []
        
    except Exception as e:
        raise RuntimeError(f"Failed to retrieve session logs: {e}")

