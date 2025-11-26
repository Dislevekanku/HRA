"""
Tools for managing conversation sessions (short-term state).
"""
import sys
from pathlib import Path
from typing import Dict, Any, Optional, List
import uuid
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from agent_app.tools.supabase_client import supabase, SCHEMA_NAME


def create_session(user_id: Optional[str] = None) -> str:
    """
    Create a new conversation session.
    
    Args:
        user_id: Optional user identifier
        
    Returns:
        Session ID (UUID as string)
    """
    try:
        data = {
            "history": [],
            "current_task": None
        }
        
        if user_id:
            data["user_id"] = user_id
        
        # Use table name directly - PostgREST searches all exposed schemas
        result = supabase.table("sessions").insert(data).execute()
        
        if result.data:
            return result.data[0]["id"]
        else:
            raise ValueError("No data returned from session creation")
            
    except Exception as e:
        error_msg = str(e)
        if "PGRST205" in error_msg or "schema cache" in error_msg:
            raise RuntimeError(
                f"Failed to create session: {e}\n"
                "This usually means the 'OncoTrials' schema is not exposed in Supabase.\n"
                "Please go to Supabase Dashboard → Settings → API → Exposed schemas → Add 'OncoTrials'"
            )
        raise RuntimeError(f"Failed to create session: {e}")


def append_to_session(
    session_id: str,
    role: str,
    content: str,
    metadata: Optional[Dict[str, Any]] = None
) -> None:
    """
    Append a message to the session history.
    
    Args:
        session_id: Session UUID
        role: Message role ('user', 'assistant', 'system')
        content: Message content
        metadata: Optional metadata (tool calls, timestamps, etc.)
    """
    try:
        # Get current session
        result = supabase.table("sessions").select("*").eq("id", session_id).execute()
        
        if not result.data:
            raise ValueError(f"Session {session_id} not found")
        
        session = result.data[0]
        history = session.get("history", [])
        
        # Create message entry
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if metadata:
            message["metadata"] = metadata
        
        history.append(message)
        
        # Update session
        supabase.table("sessions").update({
            "history": history,
            "updated_at": datetime.utcnow().isoformat()
        }).eq("id", session_id).execute()
        
    except Exception as e:
        raise RuntimeError(f"Failed to append to session: {e}")


def get_session_history(session_id: str) -> List[Dict[str, Any]]:
    """
    Retrieve the full conversation history for a session.
    
    Args:
        session_id: Session UUID
        
    Returns:
        List of message dictionaries with role, content, timestamp
    """
    try:
        result = supabase.table("sessions").select("history").eq("id", session_id).execute()
        
        if result.data and result.data[0]:
            return result.data[0].get("history", [])
        else:
            raise ValueError(f"Session {session_id} not found")
            
    except Exception as e:
        raise RuntimeError(f"Failed to retrieve session history: {e}")


def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    """
    Get full session record.
    
    Args:
        session_id: Session UUID
        
    Returns:
        Session dictionary or None if not found
    """
    try:
        result = supabase.table("sessions").select("*").eq("id", session_id).execute()
        
        if result.data:
            return result.data[0]
        return None
        
    except Exception as e:
        raise RuntimeError(f"Failed to retrieve session: {e}")


def update_session_task(session_id: str, task: str) -> None:
    """
    Update the current task for a session.
    
    Args:
        session_id: Session UUID
        task: Current task description
    """
    try:
        supabase.table("sessions").update({
            "current_task": task,
            "updated_at": datetime.utcnow().isoformat()
        }).eq("id", session_id).execute()
        
    except Exception as e:
        raise RuntimeError(f"Failed to update session task: {e}")

