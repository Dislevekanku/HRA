"""
Tools for managing research questions in Supabase.
"""
from typing import Dict, Any, Optional
from agent_app.tools.supabase_client import supabase, SCHEMA_NAME


def save_research_question(
    question_text: str,
    pico_json: Optional[Dict[str, Any]] = None,
    user_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Store a new clinical/research question and return its record.
    
    Args:
        question_text: The natural language research question
        pico_json: Structured PICO representation (optional)
        user_id: Optional user identifier
        
    Returns:
        Dict containing the saved question record with id, question_text, pico_json, created_at
    """
    data = {
        "question_text": question_text,
        "pico_json": pico_json or {},
    }
    
    if user_id:
        data["user_id"] = user_id
    
    try:
        result = supabase.table("research_questions").insert(data).execute()
        if result.data:
            return result.data[0]
        else:
            raise ValueError("No data returned from Supabase insert")
    except Exception as e:
        raise RuntimeError(f"Failed to save research question: {e}")


def get_research_question(question_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve a research question by ID.
    
    Args:
        question_id: UUID of the question
        
    Returns:
        Dict containing the question record, or None if not found
    """
    try:
        result = supabase.table("research_questions").select("*").eq("id", question_id).execute()
        if result.data:
            return result.data[0]
        return None
    except Exception as e:
        raise RuntimeError(f"Failed to retrieve research question: {e}")

