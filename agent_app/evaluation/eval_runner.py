"""
Evaluation harness for the healthcare research agent (Phase 5).
Tests the agent on a fixed set of cases and computes metrics.
Supports config files for different evaluation scenarios.
"""
import json
import time
import os
import re
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

load_dotenv()

from agent_app.evaluation.config_loader import load_eval_config, EvalConfig
from agent_app.agents.orchestrator import Orchestrator
from agent_app.agents.phase6_agents import QueryAgent, SearchAgent, EvidenceExtractorAgent, SummarizerAgent
from agent_app.agents.agent_messages import AgentMessage


def load_eval_cases(dataset_path: str, max_cases: Optional[int] = None) -> List[Dict[str, Any]]:
    """Load evaluation cases from JSONL file."""
    cases = []
    eval_file = Path(dataset_path)
    
    if not eval_file.exists():
        print(f"[WARN] Evaluation file not found: {eval_file}")
        return cases
    
    with open(eval_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                cases.append(json.loads(line))
    
    if max_cases:
        cases = cases[:max_cases]
    
    return cases


def normalize_text(text: str) -> set:
    """Normalize text to token set for comparison."""
    if not text:
        return set()
    # Convert to lowercase and extract words
    tokens = set(re.findall(r"\w+", text.lower()))
    return tokens


def score_pico(pred: Dict[str, str], gold: Dict[str, str]) -> float:
    """Score PICO extraction: token overlap per field, averaged."""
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


def run_evaluation_from_config(
    config_path: str,
    save_results: bool = False,
    output_path: Optional[str] = None,
    dry_run: bool = False
) -> Optional[Dict[str, Any]]:
    """
    Run evaluation from a config file.
    
    Args:
        config_path: Path to YAML config file
        save_results: Whether to save results to Supabase
        output_path: Optional path to save results JSON
        dry_run: If True, don't actually run agents
        
    Returns:
        Dictionary with evaluation metrics
    """
    # Load config
    config = load_eval_config(config_path)
    
    print("="*80)
    print(f"AGENT EVALUATION SUITE: {config.name}")
    print("="*80)
    print(f"Description: {config.description}")
    print(f"Agent Version: {config.agent_version}")
    print(f"Dataset: {config.dataset_path}")
    if config.max_cases:
        print(f"Max Cases: {config.max_cases}")
    print("="*80)
    
    # Load cases
    cases = load_eval_cases(config.dataset_path, config.max_cases)
    
    if not cases:
        print("[ERROR] No evaluation cases found")
        return None
    
    print(f"\nLoaded {len(cases)} evaluation cases")
    
    if dry_run:
        print("[DRY RUN] Configuration validated. Not running actual evaluation.")
        return {"dry_run": True, "cases_loaded": len(cases)}
    
    # Initialize orchestrator
    query_agent = QueryAgent()
    search_agent = SearchAgent()
    evidence_agent = EvidenceExtractorAgent()
    summarizer_agent = SummarizerAgent()
    
    orchestrator = Orchestrator({
        "QueryAgent": query_agent,
        "SearchAgent": search_agent,
        "EvidenceExtractorAgent": evidence_agent,
        "SummarizerAgent": summarizer_agent,
    })
    
    # Run evaluation
    pico_scores = []
    latencies = []
    errors = []
    
    for i, case in enumerate(cases, 1):
        case_id = case.get("id", f"case_{i}")
        input_text = case.get("input_text", case.get("question", ""))
        
        print(f"\n[Case {i}/{len(cases)}] {case_id}")
        print(f"  Input: {input_text[:80]}...")
        
        start = time.time()
        
        try:
            # Run query agent to get structured question
            conversation_id = f"eval_{case_id}"
            result = orchestrator.run_research_workflow(
                conversation_id=conversation_id,
                user_query=input_text,
                num_results=5,  # Reduced for faster evaluation
                top_k_extract=3
            )
            
            # Extract PICO if available
            structured_question = result.get("structured_question", {})
            if structured_question:
                pred_pico = {
                    "population": structured_question.get("population", ""),
                    "intervention": structured_question.get("intervention", ""),
                    "comparator": structured_question.get("comparator", ""),
                    "outcome": structured_question.get("outcome", "")
                }
                gold_pico = case.get("gold_pico", {})
                
                if gold_pico:
                    score = score_pico(pred_pico, gold_pico)
                    pico_scores.append(score)
                    print(f"  PICO Score: {score:.2f}")
            
            latency_ms = (time.time() - start) * 1000
            latencies.append(latency_ms)
            print(f"  Latency: {latency_ms:.0f}ms")
            
        except Exception as e:
            latency_ms = (time.time() - start) * 1000
            latencies.append(latency_ms)
            errors.append(case_id)
            
            if not config.skip_errors:
                raise
            
            print(f"  [ERROR] {e}")
    
    # Calculate metrics
    metrics = {
        "config_name": config.name,
        "agent_version": config.agent_version,
        "total_cases": len(cases),
        "error_count": len(errors),
        "error_rate": len(errors) / len(cases) if cases else 0.0,
    }
    
    if pico_scores:
        metrics["pico_avg_recall"] = sum(pico_scores) / len(pico_scores)
        metrics["pico_cases"] = len(pico_scores)
    
    if latencies:
        sorted_latencies = sorted(latencies)
        metrics["avg_latency_ms"] = sum(latencies) / len(latencies)
        metrics["p50_latency_ms"] = sorted_latencies[len(latencies) // 2]
        metrics["p95_latency_ms"] = sorted_latencies[int(len(latencies) * 0.95)]
    
    # Save results
    if save_results:
        save_eval_result(config.agent_version, metrics)
    
    if output_path:
        with open(output_path, "w") as f:
            json.dump(metrics, f, indent=2)
        print(f"\n[OK] Results saved to {output_path}")
    
    # Display results
    print("\n" + "="*80)
    print("EVALUATION RESULTS")
    print("="*80)
    print(json.dumps(metrics, indent=2))
    
    # Check thresholds
    if config.thresholds:
        print("\n" + "="*80)
        print("THRESHOLD CHECKS")
        print("="*80)
        warnings = []
        
        if "pico_avg_recall" in config.thresholds:
            threshold = config.thresholds["pico_avg_recall"]
            actual = metrics.get("pico_avg_recall", 0)
            if actual < threshold:
                warnings.append(f"PICO recall below threshold ({actual:.2f} < {threshold})")
        
        if "error_rate" in config.thresholds:
            threshold = config.thresholds["error_rate"]
            actual = metrics.get("error_rate", 1.0)
            if actual > threshold:
                warnings.append(f"Error rate above threshold ({actual:.2f} > {threshold})")
        
        if warnings:
            for warning in warnings:
                print(f"[WARNING] {warning}")
        else:
            print("[OK] All thresholds met")
    
    print("="*80)
    
    return metrics


def save_eval_result(agent_version: str, metrics: Dict[str, Any]) -> None:
    """Save evaluation results to Supabase."""
    try:
        from agent_app.tools.supabase_client import supabase, SCHEMA_NAME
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
        
        supabase.table(f"{SCHEMA_NAME}.agent_evaluations").insert(row).execute()
        print(f"[OK] Saved evaluation results to database")
        
    except Exception as e:
        print(f"[WARN] Failed to save evaluation results: {e}")


def main():
    """Run evaluation with default config."""
    default_config = "eval_configs/baseline.yaml"
    
    if not Path(default_config).exists():
        print(f"[ERROR] Default config not found: {default_config}")
        print("Create a config file or use: python -m agent_app.evaluation --config <path>")
        return
    
    run_evaluation_from_config(default_config, save_results=True)


if __name__ == "__main__":
    main()
