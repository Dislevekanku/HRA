"""
Agent-to-Agent message schema for Phase 6.
Defines the communication protocol between agents.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from enum import Enum
import uuid
from datetime import datetime


class MessageType(str, Enum):
    """Types of messages between agents."""
    TASK = "task"
    RESULT = "result"
    ERROR = "error"


@dataclass
class AgentMessage:
    """
    Standard message format for agent-to-agent communication.
    
    Attributes:
        id: Unique message identifier
        conversation_id: Links messages in the same conversation/session
        sender: Name of the sending agent
        receiver: Name of the receiving agent
        type: Message type (TASK, RESULT, ERROR)
        content: Message payload (dict with task-specific data)
        created_at: Timestamp when message was created
        correlation_id: Links a TASK to its corresponding RESULT
    """
    id: str
    conversation_id: str
    sender: str
    receiver: str
    type: MessageType
    content: Dict[str, Any]
    created_at: datetime = field(default_factory=datetime.utcnow)
    correlation_id: Optional[str] = None

    @staticmethod
    def new_task(
        conversation_id: str,
        sender: str,
        receiver: str,
        content: Dict[str, Any]
    ) -> "AgentMessage":
        """
        Create a new TASK message.
        
        Args:
            conversation_id: Session/conversation identifier
            sender: Name of agent sending the task
            receiver: Name of agent that should handle the task
            content: Task-specific data
            
        Returns:
            AgentMessage with type=TASK
        """
        msg_id = str(uuid.uuid4())
        return AgentMessage(
            id=msg_id,
            conversation_id=conversation_id,
            sender=sender,
            receiver=receiver,
            type=MessageType.TASK,
            content=content,
            correlation_id=msg_id,
        )

    @staticmethod
    def new_result(
        conversation_id: str,
        sender: str,
        receiver: str,
        content: Dict[str, Any],
        correlation_id: str
    ) -> "AgentMessage":
        """
        Create a new RESULT message (response to a TASK).
        
        Args:
            conversation_id: Session/conversation identifier
            sender: Name of agent sending the result
            receiver: Name of agent that requested the task
            content: Result data
            correlation_id: ID of the original TASK message
            
        Returns:
            AgentMessage with type=RESULT
        """
        return AgentMessage(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            sender=sender,
            receiver=receiver,
            type=MessageType.RESULT,
            content=content,
            correlation_id=correlation_id,
        )

    @staticmethod
    def new_error(
        conversation_id: str,
        sender: str,
        receiver: str,
        error_message: str,
        correlation_id: Optional[str] = None
    ) -> "AgentMessage":
        """
        Create a new ERROR message.
        
        Args:
            conversation_id: Session/conversation identifier
            sender: Name of agent reporting the error
            receiver: Name of agent that should receive the error
            error_message: Error description
            correlation_id: Optional ID of the original TASK message
            
        Returns:
            AgentMessage with type=ERROR
        """
        return AgentMessage(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            sender=sender,
            receiver=receiver,
            type=MessageType.ERROR,
            content={"error": error_message},
            correlation_id=correlation_id,
        )

