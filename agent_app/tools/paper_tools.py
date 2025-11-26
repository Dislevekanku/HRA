"""
Tools for managing papers and linking them to research questions in Supabase.
"""
from typing import List, Dict, Any, Optional
from agent_app.tools.supabase_client import supabase, SCHEMA_NAME


def upsert_papers_for_question(
    question_id: str,
    papers: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Upsert papers into `papers` table and link them to a question in `question_papers`.
    
    Expected paper fields: pubmed_id, title, abstract, year, journal, metadata, relevance_score.
    
    Args:
        question_id: UUID of the research question
        papers: List of paper dictionaries with required fields
        
    Returns:
        List of linked question_paper records
    """
    linked_records = []
    
    for paper in papers:
        try:
            # 1) Upsert into papers table
            paper_payload = {
                "pubmed_id": paper.get("pubmed_id") or paper.get("paper_id", ""),
                "title": paper.get("title", ""),
                "abstract": paper.get("abstract", ""),
                "year": paper.get("year"),
                "journal": paper.get("journal"),
                "metadata": paper.get("metadata", {})
            }
            
            # Remove None values
            paper_payload = {k: v for k, v in paper_payload.items() if v is not None}
            
            upsert_res = (
                supabase.table("papers")
                .upsert(paper_payload, on_conflict="pubmed_id")
                .execute()
            )
            
            if not upsert_res.data:
                print(f"[WARN] Failed to upsert paper: {paper.get('pubmed_id', 'unknown')}")
                continue
                
            paper_row = upsert_res.data[0]
            
            # 2) Link in question_papers table
            qp_payload = {
                "question_id": question_id,
                "paper_id": paper_row["id"],
                "relevance_score": paper.get("relevance_score"),
                "status": paper.get("status", "candidate"),
            }
            
            # Remove None values
            qp_payload = {k: v for k, v in qp_payload.items() if v is not None}
            
            # Use upsert to avoid duplicates
            qp_res = (
                supabase.table("question_papers")
                .upsert(qp_payload, on_conflict="question_id,paper_id")
                .execute()
            )
            
            if qp_res.data:
                linked_records.append(qp_res.data[0])
                
        except Exception as e:
            print(f"[ERROR] Failed to process paper {paper.get('pubmed_id', 'unknown')}: {e}")
            continue
    
    return linked_records


def get_papers_for_question(
    question_id: str,
    min_score: float = 0.0,
    status_filter: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Retrieve linked papers for a given question with optional score/status filters.
    
    Args:
        question_id: UUID of the research question
        min_score: Minimum relevance score (0.0 to 1.0 or 0 to 100)
        status_filter: Optional status filter (e.g., 'candidate', 'included', 'excluded')
        
    Returns:
        List of question_paper records with nested paper data
    """
    try:
        query = (
            supabase.table("question_papers")
            .select("*, papers(*)")
            .eq("question_id", question_id)
            .gte("relevance_score", min_score)
        )
        
        if status_filter:
            query = query.eq("status", status_filter)
        
        result = query.execute()
        return result.data if result.data else []
        
    except Exception as e:
        raise RuntimeError(f"Failed to retrieve papers for question: {e}")


def update_paper_status(
    question_id: str,
    paper_id: str,
    status: str,
    notes: Optional[str] = None
) -> Dict[str, Any]:
    """
    Update the status and/or notes for a question-paper link.
    
    Args:
        question_id: UUID of the research question
        paper_id: UUID of the paper
        status: New status (e.g., 'included', 'excluded')
        notes: Optional notes
        
    Returns:
        Updated question_paper record
    """
    try:
        update_data = {"status": status}
        if notes is not None:
            update_data["notes"] = notes
        
        result = (
            supabase.table("question_papers")
            .update(update_data)
            .eq("question_id", question_id)
            .eq("paper_id", paper_id)
            .execute()
        )
        
        if result.data:
            return result.data[0]
        else:
            raise ValueError("No record found to update")
            
    except Exception as e:
        raise RuntimeError(f"Failed to update paper status: {e}")

