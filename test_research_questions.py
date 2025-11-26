"""
Test script to test different research questions and verify paper relevance.
"""
import json
import requests
from typing import Dict, Any

BASE_URL = "http://localhost:8000"

def test_research_question(question: str, num_results: int = 5) -> Dict[str, Any]:
    """Test a research question and return the results."""
    print(f"\n{'='*80}")
    print(f"Testing: {question}")
    print(f"{'='*80}")
    
    payload = {
        "question": question,
        "num_results": num_results,
        "top_k_extract": 3
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/research",
            json=payload,
            timeout=120  # Longer timeout for evidence extraction
        )
        response.raise_for_status()
        result = response.json()
        
        print(f"\n[SUCCESS] Query processed")
        print(f"Conversation ID: {result.get('conversation_id')}")
        print(f"Search Query: {result.get('search_query')}")
        
        papers = result.get('papers', [])
        print(f"\nPapers Found: {len(papers)}")
        
        # Review paper relevance
        print("\nPaper Relevance Review:")
        for i, paper in enumerate(papers[:5], 1):
            print(f"\n  {i}. {paper.get('title', 'No title')[:80]}...")
            print(f"     Year: {paper.get('year', 'N/A')}")
            print(f"     Authors: {', '.join(paper.get('authors', [])[:3])}")
            print(f"     Link: {paper.get('link', 'N/A')}")
            # Check if title/abstract contains key terms
            title_lower = paper.get('title', '').lower()
            abstract_lower = paper.get('abstract', '').lower()
            relevance_score = 0
            if 'metformin' in title_lower or 'metformin' in abstract_lower:
                relevance_score += 2
            if 'diabetes' in title_lower or 'diabetes' in abstract_lower:
                relevance_score += 2
            if 'glycemic' in title_lower or 'glycemic' in abstract_lower:
                relevance_score += 1
            print(f"     Relevance Score: {relevance_score}/5")
        
        evidence_items = result.get('evidence_items', [])
        print(f"\nEvidence Items Extracted: {len(evidence_items)}")
        for i, evidence in enumerate(evidence_items[:3], 1):
            print(f"\n  Evidence {i}:")
            print(f"    Study Type: {evidence.get('study_type')}")
            print(f"    Sample Size: {evidence.get('sample_size', 'N/A')}")
            print(f"    Key Results: {evidence.get('key_results', '')[:150]}...")
        
        summary = result.get('summary', '')
        print(f"\nSummary (first 200 chars):")
        print(f"  {summary[:200]}...")
        
        if result.get('error'):
            print(f"\n[WARNING] Error in result: {result.get('error')}")
        
        return result
        
    except requests.exceptions.RequestException as e:
        print(f"\n[ERROR] Request failed: {e}")
        return {}
    except Exception as e:
        print(f"\n[ERROR] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return {}


def main():
    """Test multiple research questions."""
    questions = [
        "What is the evidence for metformin in diabetes?",
        "What are the cardiovascular benefits of statins?",
        "How effective is aspirin for preventing heart attacks?",
        "What is the evidence for exercise in depression treatment?",
    ]
    
    results = []
    for question in questions:
        result = test_research_question(question, num_results=5)
        results.append({
            "question": question,
            "success": bool(result and not result.get('error')),
            "papers_found": len(result.get('papers', [])),
            "evidence_extracted": len(result.get('evidence_items', []))
        })
        # Wait between requests to avoid rate limiting
        import time
        time.sleep(2)
    
    # Summary
    print(f"\n{'='*80}")
    print("TEST SUMMARY")
    print(f"{'='*80}")
    for r in results:
        status = "✓" if r['success'] else "✗"
        print(f"{status} {r['question'][:60]}...")
        print(f"    Papers: {r['papers_found']}, Evidence: {r['evidence_extracted']}")


if __name__ == "__main__":
    main()

