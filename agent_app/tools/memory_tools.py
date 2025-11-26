"""
Tools for managing long-term research memory with vector embeddings.
"""
from typing import List, Dict, Any, Optional
from agent_app.tools.supabase_client import supabase, SCHEMA_NAME
import google.generativeai as genai
import os


# Configure Gemini for embeddings
api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    raise RuntimeError("Set GEMINI_API_KEY env var first.")

genai.configure(api_key=api_key)

# Embedding model (Gemini text-embedding-004 uses 768 dimensions)
EMBEDDING_MODEL = "models/text-embedding-004"


def _get_embedding(content: str, task_type: str = "retrieval_document") -> List[float]:
    """
    Generate embedding for content using Gemini.
    
    Args:
        content: Text content to embed
        task_type: "retrieval_document" or "retrieval_query"
        
    Returns:
        List of floats representing the embedding vector
    """
    try:
        result = genai.embed_content(
            model=EMBEDDING_MODEL,
            content=content,
            task_type=task_type
        )
        return result["embedding"]
    except Exception as e:
        raise RuntimeError(f"Failed to generate embedding: {e}")


def store_memory(
    user_id: str,
    category: str,
    content: str
) -> Dict[str, Any]:
    """
    Store a memory item with embedding.
    
    Args:
        user_id: User identifier
        category: Memory category (e.g., "extracted_finding", "hypothesis", "dataset_meta")
        content: Memory content text
        
    Returns:
        Dict containing the stored memory record
    """
    try:
        # Generate embedding
        embedding = _get_embedding(content, task_type="retrieval_document")
        
        # Store in database
        data = {
            "user_id": user_id,
            "category": category,
            "content": content,
            "embedding": embedding
        }
        
        result = supabase.table("memories").insert(data).execute()
        
        if result.data:
            return result.data[0]
        else:
            raise ValueError("No data returned from memory insert")
            
    except Exception as e:
        raise RuntimeError(f"Failed to store memory: {e}")


def retrieve_relevant_memories(
    user_id: str,
    query: str,
    limit: int = 5,
    match_threshold: float = 0.7,
    category_filter: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Retrieve relevant memories using vector similarity search.
    
    Args:
        user_id: User identifier
        query: Query text to find similar memories
        limit: Maximum number of memories to return
        match_threshold: Minimum similarity threshold (0.0 to 1.0)
        category_filter: Optional category to filter by
        
    Returns:
        List of memory dictionaries with content, category, similarity
    """
    try:
        # Generate query embedding
        query_embedding = _get_embedding(query, task_type="retrieval_query")
        
        # Call RPC function for similarity search
        # Note: RPC functions need to be called with schema prefix if in custom schema
        try:
            response = supabase.rpc(
                "match_memories",
                {
                    "query_embedding": query_embedding,
                    "user_filter": user_id,
                    "match_threshold": match_threshold,
                    "match_count": limit
                }
            ).execute()
        except Exception as e:
            # If RPC fails (might need schema qualification), try alternative
            print(f"[WARN] RPC call failed: {e}. Trying alternative approach...")
            raise  # Will be caught by fallback below
        
        memories = []
        if response.data:
            for item in response.data:
                # Apply category filter if specified
                if category_filter is None or item.get("category") == category_filter:
                    memories.append({
                        "id": item.get("id"),
                        "content": item.get("content"),
                        "category": item.get("category"),
                        "similarity": item.get("similarity")
                    })
        
        return memories
        
    except Exception as e:
        # If RPC fails, fall back to simple text search
        print(f"[WARN] Vector search failed: {e}. Falling back to text search.")
        try:
            query_lower = query.lower()
            result = supabase.table("memories").select("*").eq("user_id", user_id).limit(limit).execute()
            
            if result.data:
                # Simple text matching
                memories = []
                for item in result.data:
                    if category_filter is None or item.get("category") == category_filter:
                        content = item.get("content", "").lower()
                        if query_lower in content or any(word in content for word in query_lower.split()):
                            memories.append({
                                "id": item.get("id"),
                                "content": item.get("content"),
                                "category": item.get("category"),
                                "similarity": 0.5  # Default similarity for text match
                            })
                return memories[:limit]
        except Exception as e2:
            print(f"[ERROR] Fallback search also failed: {e2}")
        
        return []


def get_memories_by_category(
    user_id: str,
    category: str,
    limit: int = 20
) -> List[Dict[str, Any]]:
    """
    Retrieve memories filtered by category.
    
    Args:
        user_id: User identifier
        category: Memory category
        limit: Maximum number of memories to return
        
    Returns:
        List of memory dictionaries
    """
    try:
        result = (
            supabase.table("memories")
            .select("id, content, category, created_at")
            .eq("user_id", user_id)
            .eq("category", category)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        
        if result.data:
            return result.data
        return []
        
    except Exception as e:
        raise RuntimeError(f"Failed to retrieve memories by category: {e}")


def delete_memory(memory_id: str) -> bool:
    """
    Delete a memory by ID.
    
    Args:
        memory_id: Memory UUID
        
    Returns:
        True if deleted, False otherwise
    """
    try:
        result = supabase.table("memories").delete().eq("id", memory_id).execute()
        return True
    except Exception as e:
        print(f"[ERROR] Failed to delete memory: {e}")
        return False

