"""
Base agent interface for Phase 6 multi-agent architecture.
"""
from abc import ABC, abstractmethod
from typing import Optional
from agent_app.agents.agent_messages import AgentMessage


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the system.
    
    All agents must implement the handle() method to process messages.
    """
    
    def __init__(self, name: str):
        """
        Initialize the agent.
        
        Args:
            name: Unique name identifier for this agent
        """
        self.name = name

    @abstractmethod
    def handle(self, message: AgentMessage) -> AgentMessage:
        """
        Process an incoming AgentMessage and return a RESULT or ERROR.
        
        Args:
            message: The incoming message to process
            
        Returns:
            AgentMessage with type=RESULT (on success) or type=ERROR (on failure)
            
        Raises:
            NotImplementedError: Must be implemented by subclasses
        """
        raise NotImplementedError("Subclasses must implement handle()")

    def validate_message(self, message: AgentMessage) -> bool:
        """
        Validate that a message is intended for this agent.
        
        Args:
            message: Message to validate
            
        Returns:
            True if message is valid, False otherwise
        """
        return message.receiver == self.name

