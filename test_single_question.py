"""
Simple test for a single research question to debug evidence extraction.
"""
import json
import requests

BASE_URL = "http://localhost:8000"

question = "What is the evidence for metformin in diabetes?"

print(f"Testing question: {question}\n")

payload = {
    "question": question,
    "num_results": 5,
    "top_k_extract": 3
}

try:
    print("Sending request to API...")
    response = requests.post(
        f"{BASE_URL}/research",
        json=payload,
        timeout=180
    )
    response.raise_for_status()
    result = response.json()
    
    print(f"\n[SUCCESS]")
    print(f"Conversation ID: {result.get('conversation_id')}")
    print(f"Search Query: {result.get('search_query')}")
    
    papers = result.get('papers', [])
    print(f"\nPapers Found: {len(papers)}")
    
    evidence_items = result.get('evidence_items', [])
    print(f"Evidence Items Extracted: {len(evidence_items)}")
    
    if evidence_items:
        print("\nEvidence Details:")
        for i, evidence in enumerate(evidence_items, 1):
            print(f"\n  {i}. Paper ID: {evidence.get('paper_id')}")
            print(f"     Study Type: {evidence.get('study_type')}")
            print(f"     Sample Size: {evidence.get('sample_size', 'N/A')}")
            print(f"     Population: {evidence.get('population', '')[:80]}...")
            print(f"     Key Results: {evidence.get('key_results', '')[:150]}...")
    else:
        print("\n[WARNING] No evidence items extracted!")
        print("This suggests evidence extraction is failing silently.")
    
    if result.get('error'):
        print(f"\n[ERROR] {result.get('error')}")
    
    # Save full result to file for inspection
    with open('test_result.json', 'w') as f:
        json.dump(result, f, indent=2)
    print("\n[INFO] Full result saved to test_result.json")
    
except Exception as e:
    print(f"\n[ERROR] {e}")
    import traceback
    traceback.print_exc()

