"""
Orchestrator for Phase 6 multi-agent system.
Coordinates agent-to-agent communication and workflow execution.
"""
import sys
import time
from pathlib import Path
from typing import Dict, Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from agent_app.agents.base_agent import BaseAgent
from agent_app.agents.agent_messages import AgentMessage, MessageType
from config.settings import settings

try:
    from agent_app.observability.logging_config import log_event
except ImportError:
    def log_event(*args, **kwargs):
        pass


class Orchestrator:
    """
    Coordinates multiple agents using message-passing protocol.
    """
    
    def __init__(self, agents: Dict[str, BaseAgent]):
        """
        Initialize orchestrator with a set of agents.
        
        Args:
            agents: Dictionary mapping agent names to BaseAgent instances
        """
        self.agents = agents
    
    def route(self, msg: AgentMessage) -> AgentMessage:
        """
        Send message to the appropriate agent and return its reply.
        
        Args:
            msg: Message to route
            
        Returns:
            Response message from the target agent
            
        Raises:
            ValueError: If target agent is not found
        """
        target = msg.receiver
        if target not in self.agents:
            raise ValueError(f"Unknown agent: {target}")
        
        agent = self.agents[target]
        
        # Log message routing
        try:
            log_event(
                "agent_message",
                event_type="message_routed",
                conversation_id=msg.conversation_id,
                sender=msg.sender,
                receiver=msg.receiver,
                message_type=msg.type.value,
                correlation_id=msg.correlation_id
            )
        except:
            pass
        
        return agent.handle(msg)
    
    def run_research_workflow(
        self,
        conversation_id: str,
        user_query: str,
        num_results: int = 10,
        top_k_extract: int = 5
    ) -> Dict:
        """
        Execute the full research workflow:
        1) QueryAgent: interpret user question
        2) SearchAgent: fetch papers
        3) EvidenceExtractorAgent: extract evidence (optional)
        4) SummarizerAgent: synthesize evidence
        
        Args:
            conversation_id: Session/conversation identifier
            user_query: User's research question
            num_results: Number of papers to retrieve
            top_k_extract: Number of top papers to extract evidence from
            
        Returns:
            Dictionary with search_query, papers, evidence_items, and summary
        """
        result = {
            "conversation_id": conversation_id,
            "user_query": user_query,
            "error": None
        }
        
        try:
            # Step 1: QueryAgent - interpret user question
            q_task = AgentMessage.new_task(
                conversation_id=conversation_id,
                sender="Supervisor",
                receiver="QueryAgent",
                content={"user_query": user_query},
            )
            q_result = self.route(q_task)
            
            if q_result.type == MessageType.ERROR:
                result["error"] = q_result.content.get("error", "QueryAgent failed")
                return result
            
            structured_question = q_result.content.get("structured_question", {})
            search_query = q_result.content.get("search_query", user_query)
            result["search_query"] = search_query
            result["structured_question"] = structured_question
            
            # No delay needed before PubMed search (it's a separate API)
            
            # Step 2: SearchAgent - fetch papers
            s_task = AgentMessage.new_task(
                conversation_id=conversation_id,
                sender="Supervisor",
                receiver="SearchAgent",
                content={"query": search_query, "num_results": num_results},
            )
            s_result = self.route(s_task)
            
            if s_result.type == MessageType.ERROR:
                result["error"] = s_result.content.get("error", "SearchAgent failed")
                return result
            
            papers = s_result.content.get("papers", [])
            result["papers"] = papers
            
            if not papers:
                # Include the search query in the error message for debugging
                result["error"] = f"No papers found for query: '{search_query}'. Try rephrasing your question or checking for typos in drug/condition names."
                return result
            
            # Small delay before evidence extraction (will be parallelized anyway)
            time.sleep(0.5)
            
            # Step 3: EvidenceExtractorAgent - extract evidence from top K papers
            top_papers = papers[:top_k_extract]
            e_task = AgentMessage.new_task(
                conversation_id=conversation_id,
                sender="Supervisor",
                receiver="EvidenceExtractorAgent",
                content={
                    "papers": top_papers,
                    "structured_question": structured_question,
                },
            )
            e_result = self.route(e_task)
            
            evidence_items = []
            if e_result.type == MessageType.RESULT:
                evidence_items = e_result.content.get("evidence_items", [])
                print(f"[Orchestrator] Extracted {len(evidence_items)} evidence items")
            elif e_result.type == MessageType.ERROR:
                error_msg = e_result.content.get("error", "Unknown error")
                print(f"[WARN] EvidenceExtractorAgent error: {error_msg}")
                # Continue with empty evidence items rather than failing
            result["evidence_items"] = evidence_items
            
            # Minimal delay before final synthesis (previous step already had delays)
            time.sleep(0.5)
            
            # Step 4: SummarizerAgent - synthesize evidence
            sum_task = AgentMessage.new_task(
                conversation_id=conversation_id,
                sender="Supervisor",
                receiver="SummarizerAgent",
                content={
                    "user_query": user_query,
                    "evidence_items": evidence_items if evidence_items else [],
                    "structured_question": structured_question,
                    "papers": papers[:top_k_extract],  # Pass paper information for citation references
                },
            )
            sum_result = self.route(sum_task)
            
            if sum_result.type == MessageType.ERROR:
                result["error"] = sum_result.content.get("error", "SummarizerAgent failed")
                return result
            
            summary = sum_result.content.get("summary", "")
            key_points = sum_result.content.get("key_points", [])
            result["summary"] = summary
            result["key_points"] = key_points
            
        except Exception as e:
            result["error"] = f"Workflow error: {str(e)}"
        
        return result

