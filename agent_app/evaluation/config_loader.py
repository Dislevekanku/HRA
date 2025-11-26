"""
Configuration loader for evaluation suite.
Loads YAML config files for evaluation runs.
"""
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class EvalConfig:
    """Evaluation configuration."""
    name: str
    description: str
    dataset_path: str
    agent_version: str
    max_cases: Optional[int] = None
    skip_errors: bool = True
    thresholds: Optional[Dict[str, float]] = None
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EvalConfig":
        """Create config from dictionary."""
        return cls(
            name=data.get("name", "default"),
            description=data.get("description", ""),
            dataset_path=data.get("dataset_path", "data/eval_cases.jsonl"),
            agent_version=data.get("agent_version", "dev"),
            max_cases=data.get("max_cases"),
            skip_errors=data.get("skip_errors", True),
            thresholds=data.get("thresholds", {
                "triage_accuracy": 0.85,
                "pico_avg_recall": 0.70,
                "error_rate": 0.10
            })
        )


def load_eval_config(config_path: str) -> EvalConfig:
    """
    Load evaluation configuration from YAML file.
    
    Args:
        config_path: Path to YAML config file
        
    Returns:
        EvalConfig object
        
    Raises:
        FileNotFoundError: If config file doesn't exist
        ValueError: If config is invalid
    """
    config_file = Path(config_path)
    
    if not config_file.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_file, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    
    if not data:
        raise ValueError(f"Empty or invalid config file: {config_path}")
    
    return EvalConfig.from_dict(data)

