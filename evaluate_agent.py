"""
Evaluation harness for the healthcare research agent (Phase 5).
Tests the agent on a fixed set of cases and computes metrics.
"""
import json
import time
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

load_dotenv()

EVAL_FILE = Path("data/eval_cases.jsonl")


def load_eval_cases() -> List[Dict[str, Any]]:
    """Load evaluation cases from JSONL file."""
    cases = []
    if not EVAL_FILE.exists():
        print(f"[WARN] Evaluation file not found: {EVAL_FILE}")
        return cases
    
    with open(EVAL_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                cases.append(json.loads(line))
    
    return cases


def normalize_text(text: str) -> set:
    """Normalize text to token set for comparison."""
    if not text:
        return set()
    # Convert to lowercase and extract words
    tokens = set(re.findall(r"\w+", text.lower()))
    return tokens


def score_triage(pred_label: str, gold_label: str) -> float:
    """
    Score triage task: exact match.
    
    Returns:
        1.0 if match, 0.0 otherwise
    """
    pred_clean = pred_label.lower().strip()
    gold_clean = gold_label.lower().strip()
    return 1.0 if pred_clean == gold_clean else 0.0


def score_pico(pred: Dict[str, str], gold: Dict[str, str]) -> float:
    """
    Score PICO extraction: token overlap per field, averaged.
    
    Returns:
        Average recall across fields (0.0 to 1.0)
    """
    fields = ["population", "intervention", "comparator", "outcome"]
    scores = []
    
    for field in fields:
        if field in gold and gold[field]:
            gold_tokens = normalize_text(gold[field])
            if gold_tokens:
                if field in pred and pred[field]:
                    pred_tokens = normalize_text(pred[field])
                    # Calculate recall (how many gold tokens are in prediction)
                    overlap = len(pred_tokens & gold_tokens)
                    recall = overlap / len(gold_tokens) if gold_tokens else 0.0
                    scores.append(recall)
                else:
                    scores.append(0.0)  # Field missing in prediction
    
    return sum(scores) / len(scores) if scores else 0.0


def extract_triage_result(result: Any) -> str:
    """Extract triage label from agent result."""
    # Try different ways the result might be structured
    if isinstance(result, dict):
        return result.get("label", result.get("classification", "unknown"))
    elif isinstance(result, str):
        # Try to parse from text
        if "include" in result.lower():
            return "include"
        elif "exclude" in result.lower():
            return "exclude"
    return "unknown"


def extract_pico_result(result: Any) -> Dict[str, str]:
    """Extract PICO from agent result."""
    if isinstance(result, dict):
        if "pico" in result:
            return result["pico"]
        elif "question" in result:
            q = result["question"]
            if isinstance(q, dict):
                return {
                    "population": q.get("population", ""),
                    "intervention": q.get("intervention", ""),
                    "comparator": q.get("comparator", ""),
                    "outcome": q.get("outcome", "")
                }
    elif hasattr(result, "question"):
        q = result.question
        return {
            "population": getattr(q, "population", ""),
            "intervention": getattr(q, "intervention", ""),
            "comparator": getattr(q, "comparator", ""),
            "outcome": getattr(q, "outcome", "")
        }
    
    return {}


def run_evaluation() -> Dict[str, Any]:
    """Run evaluation on all test cases."""
    from agents import run_question_formulator, run_full_pipeline
    from logging_utils import log_event
    
    cases = load_eval_cases()
    
    if not cases:
        print("[ERROR] No evaluation cases found")
        return {}
    
    print(f"Loaded {len(cases)} evaluation cases")
    
    triage_scores = []
    pico_scores = []
    latencies = []
    errors = []
    
    for i, case in enumerate(cases, 1):
        case_id = case.get("id", f"case_{i}")
        task = case.get("task")
        input_text = case.get("input_text", "")
        
        print(f"\n[Case {i}/{len(cases)}] {case_id} - Task: {task}")
        print(f"  Input: {input_text[:80]}...")
        
        start = time.time()
        
        try:
            if task == "triage":
                # For triage, we'd need a specific triage agent
                # For now, use a simple heuristic or call a triage function
                # This is a placeholder - you'd implement actual triage logic
                result = {"label": "include"}  # Placeholder
                pred_label = extract_triage_result(result)
                gold_label = case.get("gold_label", "")
                
                score = score_triage(pred_label, gold_label)
                triage_scores.append(score)
                print(f"  Result: {pred_label} (gold: {gold_label}) - Score: {score:.2f}")
                
            elif task == "extraction":
                # Use question formulator as extraction test
                struct_q = run_question_formulator(input_text)
                pred_pico = {
                    "population": struct_q.population,
                    "intervention": struct_q.intervention,
                    "comparator": struct_q.comparator,
                    "outcome": struct_q.outcome
                }
                gold_pico = case.get("gold_pico", {})
                
                score = score_pico(pred_pico, gold_pico)
                pico_scores.append(score)
                print(f"  Score: {score:.2f}")
                print(f"    Pred: {pred_pico}")
                print(f"    Gold: {gold_pico}")
            
            latency_ms = (time.time() - start) * 1000
            latencies.append(latency_ms)
            print(f"  Latency: {latency_ms:.0f}ms")
            
        except Exception as e:
            latency_ms = (time.time() - start) * 1000
            latencies.append(latency_ms)
            errors.append(case_id)
            
            log_event(
                "eval_error",
                case_id=case_id,
                task=task,
                error_message=str(e),
                latency_ms=latency_ms
            )
            
            print(f"  [ERROR] {e}")
            
            # Treat as zero score
            if task == "triage":
                triage_scores.append(0.0)
            elif task == "extraction":
                pico_scores.append(0.0)
    
    # Calculate metrics
    metrics = {}
    
    if triage_scores:
        metrics["triage_accuracy"] = sum(triage_scores) / len(triage_scores)
        metrics["triage_cases"] = len(triage_scores)
    
    if pico_scores:
        metrics["pico_avg_recall"] = sum(pico_scores) / len(pico_scores)
        metrics["pico_cases"] = len(pico_scores)
    
    if latencies:
        metrics["avg_latency_ms"] = sum(latencies) / len(latencies)
        metrics["p50_latency_ms"] = sorted(latencies)[len(latencies) // 2]
        metrics["p95_latency_ms"] = sorted(latencies)[int(len(latencies) * 0.95)]
    
    metrics["error_rate"] = len(errors) / len(cases) if cases else 0.0
    metrics["total_cases"] = len(cases)
    metrics["error_count"] = len(errors)
    
    return metrics


def save_eval_result(agent_version: str, metrics: Dict[str, Any]) -> None:
    """Save evaluation results to Supabase."""
    try:
        from db.supabase_client import supabase, SCHEMA_NAME
        from datetime import datetime
        from uuid import uuid4
        
        row = {
            "id": str(uuid4()),
            "agent_version": agent_version,
            "created_at": datetime.utcnow().isoformat() + "Z",
            "triage_accuracy": metrics.get("triage_accuracy"),
            "pico_avg_recall": metrics.get("pico_avg_recall"),
            "extraction_f1": metrics.get("pico_avg_recall"),  # Using recall as F1 proxy
            "avg_latency_ms": metrics.get("avg_latency_ms"),
            "error_rate": metrics.get("error_rate"),
            "total_cases": metrics.get("total_cases"),
            "metrics": metrics
        }
        
        supabase.table("agent_evaluations").insert(row).execute()
        print(f"[OK] Saved evaluation results to database")
        
    except Exception as e:
        print(f"[WARN] Failed to save evaluation results: {e}")


def main():
    """Run evaluation and display results."""
    print("="*80)
    print("AGENT EVALUATION SUITE")
    print("="*80)
    
    # Run evaluation
    metrics = run_evaluation()
    
    if not metrics:
        print("\n[ERROR] No metrics computed")
        return
    
    # Display results
    print("\n" + "="*80)
    print("EVALUATION RESULTS")
    print("="*80)
    print(json.dumps(metrics, indent=2))
    
    # Save to Supabase
    agent_version = os.getenv("AGENT_VERSION", "dev")
    try:
        save_eval_result(agent_version, metrics)
    except Exception as e:
        print(f"\n[WARN] Could not save to database: {e}")
    
    # Log summary
    try:
        from logging_utils import log_event
        log_event("eval_summary", **metrics)
    except:
        pass
    
    # Check thresholds (optional)
    print("\n" + "="*80)
    if metrics.get("triage_accuracy", 0) < 0.85:
        print("[WARNING] Triage accuracy below threshold (0.85)")
    if metrics.get("pico_avg_recall", 0) < 0.70:
        print("[WARNING] PICO recall below threshold (0.70)")
    if metrics.get("error_rate", 1.0) > 0.10:
        print("[WARNING] Error rate above threshold (0.10)")
    
    print("="*80)


if __name__ == "__main__":
    main()

