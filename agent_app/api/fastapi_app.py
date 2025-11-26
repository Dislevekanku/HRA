"""
FastAPI service for Healthcare Research Agent.
Provides REST API endpoints for the multi-agent research system.
"""
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from fastapi import FastAPI, HTTPException, Path as PathParam, Depends, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel, field_validator
from typing import List, Dict, Any, Optional
import uuid
import time
import traceback

from config.settings import settings
from agent_app.security.auth import require_api_key, verify_api_key
from agent_app.security.phi_detection import validate_query_for_phi
from agent_app.security.middleware import HTTPSEnforcementMiddleware, PHIValidationMiddleware
from agent_app.observability.middleware import ObservabilityMiddleware
from agent_app.observability.request_tracker import RequestTracker
from agent_app.agents.phase6_agents import QueryAgent, SearchAgent, EvidenceExtractorAgent, SummarizerAgent
from agent_app.agents.orchestrator import Orchestrator
from agent_app.sessions.session_tools import (
    create_session, append_to_session, get_session_history, get_session, update_session_task
)

# Initialize agents
query_agent = QueryAgent()
search_agent = SearchAgent()
evidence_agent = EvidenceExtractorAgent()
summarizer_agent = SummarizerAgent()

# Create orchestrator
orchestrator = Orchestrator({
    "QueryAgent": query_agent,
    "SearchAgent": search_agent,
    "EvidenceExtractorAgent": evidence_agent,
    "SummarizerAgent": summarizer_agent,
})

# Initialize FastAPI app
app = FastAPI(
    title="Healthcare Research Agent API",
    description="Multi-agent system for healthcare literature research (LITERATURE REVIEW ONLY - NO PHI)",
    version="1.0.0"
)

# Security middleware - enforce HTTPS in production
if settings.ENV == "prod":
    app.add_middleware(HTTPSEnforcementMiddleware)

# PHI validation middleware - validate requests for PHI
app.add_middleware(PHIValidationMiddleware)

# Observability middleware - track all requests in production mode
if settings.ENV == "prod" or settings.ENABLE_OBSERVABILITY:
    app.add_middleware(ObservabilityMiddleware)

# CORS middleware (adjust origins for production)
app.add_middleware(
    CORSMiddleware,
    # Allow local dev origins when not in dev env (staging/local docker)
    allow_origins=["*"] if settings.ENV == "dev" else [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://localhost:3000",
        "https://127.0.0.1:3000",
        "https://your-domain.com"
    ],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Serve static files in production (optional)
# In development, Vite dev server handles this
if settings.ENV != "dev":
    try:
        from pathlib import Path
        frontend_dist = Path(__file__).parent.parent.parent / "frontend" / "dist"
        if frontend_dist.exists():
            app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="static")
    except Exception as e:
        print(f"[WARN] Could not mount static files: {e}")


# Request/Response models
class QueryRequest(BaseModel):
    """Request model for research query."""
    user_id: Optional[str] = "default_user"
    question: str
    num_results: int = settings.MAX_RESULTS
    top_k_extract: int = settings.TOP_K_EXTRACT
    
    @field_validator('question')
    @classmethod
    def validate_question_no_phi(cls, v: str) -> str:
        """Validate that question does not contain PHI."""
        is_valid, error_msg = validate_query_for_phi(v)
        if not is_valid:
            raise ValueError(error_msg)
        return v


class QueryResponse(BaseModel):
    """Response model for research query."""
    conversation_id: str
    user_query: str
    search_query: Optional[str] = None
    structured_question: Optional[Dict[str, Any]] = None
    papers: List[Dict[str, Any]] = []
    evidence_items: List[Dict[str, Any]] = []
    summary: Optional[str] = None
    key_points: List[str] = []
    error: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    agents: List[str]
    version: str
    env: str


# Session API Models
class SessionStartRequest(BaseModel):
    """Request to start a new session."""
    user_id: Optional[str] = "default_user"
    project_id: Optional[str] = None
    goal: Optional[str] = None


class SessionStartResponse(BaseModel):
    """Response for session start."""
    session_id: str
    user_id: Optional[str] = None
    created_at: str


class SessionMessageRequest(BaseModel):
    """Request to send a message in a session."""
    message: str
    mode: Optional[str] = "literature_review"  # literature_review, question_answer, etc.
    
    @field_validator('message')
    @classmethod
    def validate_message_no_phi(cls, v: str) -> str:
        """Validate that message does not contain PHI."""
        is_valid, error_msg = validate_query_for_phi(v)
        if not is_valid:
            raise ValueError(error_msg)
        return v


class SessionMessageResponse(BaseModel):
    """Response for session message."""
    reply: str
    events: List[Dict[str, Any]] = []
    tools_used: List[Dict[str, Any]] = []
    evidence_items: List[Dict[str, Any]] = []
    papers: List[Dict[str, Any]] = []
    citations: List[Dict[str, Any]] = []
    session_id: str


class SessionHistoryResponse(BaseModel):
    """Response for session history."""
    session_id: str
    history: List[Dict[str, Any]]
    current_task: Optional[str] = None


# Endpoints
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint (public, no authentication required)."""
    return HealthResponse(
        status="healthy",
        agents=list(orchestrator.agents.keys()),
        version="1.0.0",
        env=settings.ENV
    )


@app.get("/health/db")
async def health_check_db():
    """
    Database connectivity check endpoint.
    Tests Supabase connection and schema access.
    """
    try:
        from agent_app.tools.supabase_client import supabase
        # Try a simple query to test connection
        result = supabase.table("sessions").select("id").limit(1).execute()
        return {
            "status": "healthy",
            "database": "connected",
            "schema": settings.SUPABASE_SCHEMA,
            "message": "Supabase connection successful"
        }
    except Exception as e:
        error_msg = str(e)
        error_type = type(e).__name__
        
        # Provide helpful diagnostics
        diagnostics = {
            "status": "unhealthy",
            "database": "disconnected",
            "error_type": error_type,
            "error_message": error_msg,
            "schema": settings.SUPABASE_SCHEMA,
            "troubleshooting": []
        }
        
        if not settings.SUPABASE_URL:
            diagnostics["troubleshooting"].append("SUPABASE_URL is not set in .env")
        if not settings.SUPABASE_ANON_KEY and not settings.SUPABASE_SERVICE_ROLE_KEY:
            diagnostics["troubleshooting"].append("Neither SUPABASE_ANON_KEY nor SUPABASE_SERVICE_ROLE_KEY is set")
        if "PGRST205" in error_msg or "schema" in error_msg.lower():
            diagnostics["troubleshooting"].append(
                f"Schema '{settings.SUPABASE_SCHEMA}' may not be exposed. "
                "Go to Supabase Dashboard → Settings → API → Exposed schemas → Add 'OncoTrials'"
            )
        if "table" in error_msg.lower() and "does not exist" in error_msg.lower():
            diagnostics["troubleshooting"].append(
                "The 'sessions' table may not exist. Run the database migration scripts."
            )
        
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=diagnostics
        )


@app.post("/research", response_model=QueryResponse)
async def run_research(
    req: QueryRequest,
    api_key: str = Depends(require_api_key) if settings.ENV == "prod" else None
):
    """
    Main research endpoint.
    
    Executes the full research workflow:
    1. QueryAgent interprets the question
    2. SearchAgent retrieves relevant papers
    3. EvidenceExtractorAgent extracts evidence
    4. SummarizerAgent synthesizes the results
    """
    conversation_id = str(uuid.uuid4())
    
    # Log request (optional, using Phase 5 observability)
    if settings.ENABLE_OBSERVABILITY:
        try:
            from agent_app.observability.logging_config import log_request_start
            log_request_start(
                request_id=conversation_id,
                session_id=conversation_id,
                user_id=req.user_id,
                input_type="research_question",
                prompt_preview=req.question[:120]
            )
        except Exception as e:
            print(f"[WARN] Failed to log request: {e}")
    
    # Execute workflow
    result = orchestrator.run_research_workflow(
        conversation_id=conversation_id,
        user_query=req.question,
        num_results=req.num_results,
        top_k_extract=req.top_k_extract
    )
    
    # Log completion
    if settings.ENABLE_OBSERVABILITY:
        try:
            from agent_app.observability.logging_config import log_request_end
            import time
            log_request_end(
                request_id=conversation_id,
                session_id=conversation_id,
                status="success" if not result.get("error") else "error",
                latency_ms=0  # Could track actual latency
            )
        except Exception as e:
            print(f"[WARN] Failed to log completion: {e}")
    
    # Check for errors
    if result.get("error"):
        raise HTTPException(
            status_code=500,
            detail=result["error"]
        )
    
    return QueryResponse(
        conversation_id=conversation_id,
        user_query=result.get("user_query", req.question),
        search_query=result.get("search_query"),
        structured_question=result.get("structured_question"),
        papers=result.get("papers", []),
        evidence_items=result.get("evidence_items", []),
        summary=result.get("summary"),
        key_points=result.get("key_points", []),
        error=result.get("error")
    )


# Session API Endpoints
@app.post("/api/session/start", response_model=SessionStartResponse)
async def start_session(
    req: SessionStartRequest,
    api_key: str = Depends(require_api_key) if settings.ENV == "prod" else None
):
    """
    Start a new research session.
    
    Creates a new session in Supabase and returns the session ID.
    """
    try:
        session_id = create_session(user_id=req.user_id)
        
        # Update session with goal if provided
        if req.goal:
            try:
                update_session_task(session_id, req.goal)
            except Exception as e:
                print(f"[WARN] Failed to update session task: {e}")
                # Continue even if task update fails
        
        # Log session creation
        if settings.ENABLE_OBSERVABILITY:
            try:
                from agent_app.observability.logging_config import log_event
                log_event(
                    event_type="session_started",
                    request_id=session_id,
                    session_id=session_id,
                    user_id=req.user_id,
                    goal=req.goal
                )
            except Exception as e:
                print(f"[WARN] Failed to log session start: {e}")
        
        session_data = get_session(session_id)
        return SessionStartResponse(
            session_id=session_id,
            user_id=req.user_id,
            created_at=session_data.get("created_at", "") if session_data else ""
        )
    except RuntimeError as e:
        # RuntimeError from create_session usually contains helpful messages
        error_msg = str(e)
        print(f"[ERROR] Session creation failed: {error_msg}")
        print(f"[ERROR] Traceback: {traceback.format_exc()}")
        raise HTTPException(
            status_code=500, 
            detail=f"Failed to create session: {error_msg}"
        )
    except Exception as e:
        error_msg = str(e)
        error_type = type(e).__name__
        print(f"[ERROR] Unexpected error creating session ({error_type}): {error_msg}")
        print(f"[ERROR] Traceback: {traceback.format_exc()}")
        
        # Provide more helpful error messages
        if "Supabase" in error_msg or "PGRST" in error_msg or "schema" in error_msg.lower():
            detail = (
                f"Database connection error: {error_msg}\n\n"
                "Common fixes:\n"
                "1. Check SUPABASE_URL and SUPABASE_ANON_KEY in .env\n"
                "2. Ensure 'OncoTrials' schema is exposed in Supabase Dashboard\n"
                "3. Verify Supabase project is active and accessible"
            )
        else:
            detail = f"Failed to create session: {error_msg}"
        
        raise HTTPException(status_code=500, detail=detail)


@app.post("/api/session/{session_id}/message", response_model=SessionMessageResponse)
async def send_session_message(
    session_id: str = PathParam(..., description="Session ID"),
    req: SessionMessageRequest = None,
    api_key: str = Depends(require_api_key) if settings.ENV == "prod" else None
):
    """
    Send a message in a session and get the agent's response.
    
    Executes the research workflow and returns the response with evidence, tools used, etc.
    """
    if not req:
        raise HTTPException(status_code=400, detail="Request body required")
    
    start_time = time.time()
    
    try:
        # Verify session exists
        session = get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
        
        # Update request tracker with session/user info (middleware already started it)
        user_id = session.get("user_id", "unknown")
        try:
            # Update tracker with correct IDs (middleware already started tracking)
            current_request_id = RequestTracker.get_request_id() or str(uuid.uuid4())
            RequestTracker.start_request(
                request_id=current_request_id,
                session_id=session_id,
                user_id=user_id
            )
        except:
            pass  # Tracker might not be initialized, that's OK
        
        # Append user message to session
        append_to_session(session_id, "user", req.message)
        
        # Execute research workflow
        result = orchestrator.run_research_workflow(
            conversation_id=session_id,
            user_query=req.message,
            num_results=settings.MAX_RESULTS,
            top_k_extract=settings.TOP_K_EXTRACT
        )
        
        # Extract response components
        reply = result.get("summary", "No summary generated.")
        if not reply and result.get("key_points"):
            reply = "\n".join(f"• {point}" for point in result.get("key_points", []))
        
        # Build events list (agent actions)
        events = []
        if result.get("search_query"):
            events.append({
                "type": "search",
                "agent": "SearchAgent",
                "query": result.get("search_query"),
                "papers_found": len(result.get("papers", []))
            })
        if result.get("evidence_items"):
            events.append({
                "type": "extraction",
                "agent": "EvidenceExtractorAgent",
                "items_extracted": len(result.get("evidence_items", []))
            })
        if result.get("summary"):
            events.append({
                "type": "synthesis",
                "agent": "SummarizerAgent",
                "status": "completed"
            })
        
        # Build tools_used list
        tools_used = []
        if result.get("papers"):
            tools_used.append({
                "tool": "search_pubmed",
                "status": "success",
                "results": len(result.get("papers", []))
            })
        if result.get("evidence_items"):
            tools_used.append({
                "tool": "extract_evidence",
                "status": "success",
                "items": len(result.get("evidence_items", []))
            })
        
        # Build citations in the order they appear in evidence_items (matching citation numbers [1], [2], etc.)
        # First, create a map of paper_id to paper data
        papers_map = {paper.get("paper_id", ""): paper for paper in result.get("papers", [])}
        
        citations = []
        # Order citations by evidence_items order to match citation numbers in the summary
        evidence_items = result.get("evidence_items", [])
        for ev_item in evidence_items:
            paper_id = ev_item.get("paper_id", "")
            paper = papers_map.get(paper_id)
            if paper:
                citations.append({
                    "id": paper.get("paper_id", ""),
                    "title": paper.get("title", ""),
                    "authors": paper.get("authors", []),
                    "year": paper.get("year"),
                    "link": paper.get("link", "")
                })
        
        # Add any remaining papers that weren't in evidence_items (if any)
        cited_paper_ids = {ev.get("paper_id", "") for ev in evidence_items}
        for paper in result.get("papers", []):
            if paper.get("paper_id", "") not in cited_paper_ids:
                citations.append({
                    "id": paper.get("paper_id", ""),
                    "title": paper.get("title", ""),
                    "authors": paper.get("authors", []),
                    "year": paper.get("year"),
                    "link": paper.get("link", "")
                })
        
        # Append assistant response to session
        append_to_session(
            session_id,
            "assistant",
            reply,
            metadata={
                "mode": req.mode,
                "papers_count": len(result.get("papers", [])),
                "evidence_count": len(result.get("evidence_items", [])),
                "tools_used": tools_used
            }
        )
        
        # End request tracking (will log metrics automatically)
        status = "success" if not result.get("error") else "error"
        error_msg = result.get("error")
        RequestTracker.end_request(status=status, error_message=error_msg)
        
        # Handle errors gracefully - don't raise 500 for user-facing errors
        error_message = result.get("error")
        if error_message:
            # For "No papers found" or similar search errors, return a helpful message
            if "No papers found" in error_message or "no papers" in error_message.lower():
                reply = f"I couldn't find any papers matching your search. {error_message}\n\nPlease try:\n- Checking for typos in drug or condition names\n- Using more general terms\n- Rephrasing your question"
            elif "quota" in error_message.lower() or "429" in error_message or "Resource has been exhausted" in error_message or "rate limit" in error_message.lower():
                # Distinguish between rate limit and quota limit
                if "rate limit" in error_message.lower():
                    reply = (
                        "⚠️ API Rate Limit Reached\n\n"
                        "You've hit the Gemini API rate limit (requests per minute/hour). This is temporary.\n\n"
                        "**What to do:**\n"
                        "• Wait 10-30 seconds and try again\n"
                        "• The system will automatically retry, but you may need to wait a bit\n"
                        "• Check your rate limits at https://makersuite.google.com/app/apikey\n\n"
                        "This is different from your daily quota - your quota may be fine, but you're making requests too quickly."
                    )
                else:
                    reply = (
                        "⚠️ API Quota or Rate Limit Exceeded\n\n"
                        "The Gemini API has returned a limit error. This could be:\n\n"
                        "**Rate Limit** (temporary):\n"
                        "• Too many requests per minute/hour\n"
                        "• Wait 10-30 seconds and try again\n\n"
                        "**Daily Quota** (resets daily):\n"
                        "• Total daily requests exceeded\n"
                        "• Check usage at https://makersuite.google.com/app/apikey\n"
                        "• Wait for daily reset or upgrade your plan\n\n"
                        f"Technical details: {error_message}"
                    )
            else:
                reply = f"I encountered an issue while processing your request: {error_message}"
            
            # Still return a response, but with the error message
            return SessionMessageResponse(
                reply=reply,
                events=events,
                tools_used=tools_used,
                evidence_items=result.get("evidence_items", []),
                papers=result.get("papers", []),
                citations=citations,
                session_id=session_id
            )
        
        return SessionMessageResponse(
            reply=reply,
            events=events,
            tools_used=tools_used,
            evidence_items=result.get("evidence_items", []),
            papers=result.get("papers", []),
            citations=citations,
            session_id=session_id
        )
        
    except HTTPException:
        # End tracking for HTTP errors
        RequestTracker.end_request(status="error", error_message=str(e))
        raise
    except Exception as e:
        # End tracking for exceptions
        RequestTracker.end_request(status="error", error_message=str(e))
        raise HTTPException(status_code=500, detail=f"Failed to process message: {str(e)}")


@app.get("/api/session/{session_id}/history", response_model=SessionHistoryResponse)
async def get_session_history_endpoint(
    session_id: str = PathParam(..., description="Session ID"),
    api_key: str = Depends(require_api_key) if settings.ENV == "prod" else None
):
    """
    Retrieve the full conversation history for a session.
    """
    try:
        session = get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
        
        history = get_session_history(session_id)
        
        return SessionHistoryResponse(
            session_id=session_id,
            history=history,
            current_task=session.get("current_task")
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve history: {str(e)}")


@app.get("/sessions/{conversation_id}")
async def get_session_legacy(conversation_id: str):
    """
    Legacy endpoint for backward compatibility.
    """
    session = get_session(conversation_id)
    if session:
        return {
            "conversation_id": conversation_id,
            "history": session.get("history", []),
            "current_task": session.get("current_task")
        }
    else:
        raise HTTPException(status_code=404, detail=f"Session {conversation_id} not found")


@app.post("/feedback")
async def submit_feedback(
    conversation_id: str,
    feedback: str,
    rating: Optional[int] = None
):
    """
    Submit feedback on research results (for future improvement).
    """
    # TODO: Store feedback in Supabase
    return {
        "conversation_id": conversation_id,
        "status": "received",
        "message": "Feedback logged (storage not yet implemented)"
    }


if __name__ == "__main__":
    import uvicorn
    import os
    # Cloud Run sets PORT env var, use it if available
    port = int(os.getenv("PORT", settings.PORT))
    uvicorn.run(app, host=settings.HOST, port=port)
