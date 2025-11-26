"""
Agent-to-Agent message schemas and data structures for the healthcare research agent.
"""
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class AgentMessage:
    """Core message envelope for agent-to-agent communication."""
    task_id: str
    sender: str
    receiver: str
    payload: Dict[str, Any]
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class StructuredQuestion:
    """Structured research question using PICO framework."""
    original_query: str
    population: str
    intervention: str
    comparator: str
    outcome: str
    keywords: List[str]


@dataclass
class Paper:
    """Paper metadata structure."""
    paper_id: str  # DOI, PubMed ID, or internal
    title: str
    abstract: str
    year: int
    link: Optional[str] = None
    authors: Optional[List[str]] = None


@dataclass
class EvidenceItem:
    """Extracted evidence from a single paper."""
    paper_id: str
    study_type: str
    sample_size: Optional[int]
    population: str
    intervention: str
    comparator: str
    outcomes: List[str]
    key_results: str  # short text summary
    limitations: str  # short text summary


@dataclass
class SynthesisResult:
    """Final synthesis result from the pipeline."""
    question: StructuredQuestion
    summary: str
    key_points: List[str]
    evidence_table: List[EvidenceItem]
    gaps_and_future_work: str

