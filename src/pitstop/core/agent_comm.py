"""Agent-to-agent communication protocol."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4

from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


class MessageType(str, Enum):
    """Types of inter-agent messages."""

    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    QUERY = "query"
    COMMAND = "command"
    STATUS_UPDATE = "status_update"


class MessagePriority(str, Enum):
    """Message priority levels."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


@dataclass
class AgentMessage:
    """Message sent between agents."""

    message_id: str = field(default_factory=lambda: str(uuid4()))
    from_agent: str = ""
    to_agent: str = ""
    message_type: MessageType = MessageType.REQUEST
    priority: MessagePriority = MessagePriority.NORMAL
    subject: str = ""
    payload: Dict[str, Any] = field(default_factory=dict)
    correlation_id: Optional[str] = None
    reply_to: Optional[str] = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    ttl_seconds: int = 300  # Time to live
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MessageResponse:
    """Response to an agent message."""

    original_message_id: str
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class AgentMailbox:
    """Mailbox for storing agent messages."""

    def __init__(self, agent_id: str) -> None:
        self.agent_id = agent_id
        self._inbox: List[AgentMessage] = []
        self._outbox: List[AgentMessage] = []
        self._pending_responses: Dict[str, asyncio.Future] = {}
        self._lock = asyncio.Lock()
        logger.info("mailbox_created", agent=agent_id)

    async def send(self, message: AgentMessage) -> None:
        """Send a message from this agent."""
        async with self._lock:
            message.from_agent = self.agent_id
            self._outbox.append(message)
        logger.info(
            "message_sent",
            from_agent=message.from_agent,
            to_agent=message.to_agent,
            message_id=message.message_id,
            type=message.message_type,
        )

    async def receive(self, message: AgentMessage) -> None:
        """Receive a message into this agent's inbox."""
        async with self._lock:
            self._inbox.append(message)
        logger.info(
            "message_received",
            agent=self.agent_id,
            from_agent=message.from_agent,
            message_id=message.message_id,
            type=message.message_type,
        )

    async def get_messages(
        self, message_type: Optional[MessageType] = None, unread_only: bool = True
    ) -> List[AgentMessage]:
        """Get messages from inbox."""
        async with self._lock:
            if message_type:
                messages = [m for m in self._inbox if m.message_type == message_type]
            else:
                messages = list(self._inbox)
            return messages

    async def mark_processed(self, message_id: str) -> None:
        """Mark a message as processed and remove from inbox."""
        async with self._lock:
            self._inbox = [m for m in self._inbox if m.message_id != message_id]

    async def wait_for_response(
        self, message_id: str, timeout: float = 30.0
    ) -> MessageResponse:
        """Wait for a response to a sent message."""
        future: asyncio.Future = asyncio.Future()
        self._pending_responses[message_id] = future

        try:
            response = await asyncio.wait_for(future, timeout=timeout)
            return response
        except asyncio.TimeoutError:
            logger.warning("message_response_timeout", message_id=message_id)
            return MessageResponse(
                original_message_id=message_id,
                success=False,
                error=f"Response timeout after {timeout}s",
            )
        finally:
            del self._pending_responses[message_id]

    async def deliver_response(self, message_id: str, response: MessageResponse) -> None:
        """Deliver a response to a waiting sender."""
        if message_id in self._pending_responses:
            self._pending_responses[message_id].set_result(response)
            logger.info("response_delivered", message_id=message_id)


class CommunicationHub:
    """Central hub for routing messages between agents."""

    def __init__(self) -> None:
        self._mailboxes: Dict[str, AgentMailbox] = {}
        self._message_handlers: Dict[str, List[Callable]] = {}
        self._lock = asyncio.Lock()
        logger.info("communication_hub_initialized")

    async def register_agent(self, agent_id: str) -> AgentMailbox:
        """Register an agent and create its mailbox."""
        async with self._lock:
            if agent_id not in self._mailboxes:
                self._mailboxes[agent_id] = AgentMailbox(agent_id)
                logger.info("agent_registered", agent=agent_id)
            return self._mailboxes[agent_id]

    async def unregister_agent(self, agent_id: str) -> None:
        """Unregister an agent and cleanup its mailbox."""
        async with self._lock:
            if agent_id in self._mailboxes:
                del self._mailboxes[agent_id]
                logger.info("agent_unregistered", agent=agent_id)

    def get_mailbox(self, agent_id: str) -> Optional[AgentMailbox]:
        """Get an agent's mailbox."""
        return self._mailboxes.get(agent_id)

    async def send_message(self, message: AgentMessage) -> None:
        """Route a message from one agent to another."""
        from_mailbox = self._mailboxes.get(message.from_agent)
        to_mailbox = self._mailboxes.get(message.to_agent)

        if not from_mailbox:
            logger.error("sender_mailbox_not_found", agent=message.from_agent)
            return

        if not to_mailbox:
            logger.error("recipient_mailbox_not_found", agent=message.to_agent)
            return

        # Send message
        await from_mailbox.send(message)
        await to_mailbox.receive(message)

        # Notify handlers
        await self._notify_handlers(message)

        logger.info(
            "message_routed",
            from_agent=message.from_agent,
            to_agent=message.to_agent,
            message_id=message.message_id,
        )

    async def send_request(
        self, from_agent: str, to_agent: str, subject: str, payload: Dict[str, Any], timeout: float = 30.0
    ) -> MessageResponse:
        """Send a request and wait for response."""
        message = AgentMessage(
            from_agent=from_agent,
            to_agent=to_agent,
            message_type=MessageType.REQUEST,
            subject=subject,
            payload=payload,
        )

        from_mailbox = self._mailboxes.get(from_agent)
        if not from_mailbox:
            logger.error("sender_mailbox_not_found", agent=from_agent)
            return MessageResponse(
                original_message_id=message.message_id,
                success=False,
                error=f"Sender mailbox not found: {from_agent}",
            )

        # Send message
        await self.send_message(message)

        # Wait for response
        response = await from_mailbox.wait_for_response(message.message_id, timeout=timeout)
        return response

    async def send_response(
        self, original_message: AgentMessage, success: bool, result: Any = None, error: Optional[str] = None
    ) -> None:
        """Send a response to a received message."""
        response = MessageResponse(
            original_message_id=original_message.message_id,
            success=success,
            result=result,
            error=error,
        )

        # Deliver response to original sender
        from_mailbox = self._mailboxes.get(original_message.from_agent)
        if from_mailbox:
            await from_mailbox.deliver_response(original_message.message_id, response)

    async def broadcast(
        self, from_agent: str, message_type: MessageType, subject: str, payload: Dict[str, Any]
    ) -> None:
        """Broadcast a message to all registered agents."""
        for agent_id in list(self._mailboxes.keys()):
            if agent_id != from_agent:
                message = AgentMessage(
                    from_agent=from_agent,
                    to_agent=agent_id,
                    message_type=message_type,
                    subject=subject,
                    payload=payload,
                )
                await self.send_message(message)

        logger.info("message_broadcast", from_agent=from_agent, recipient_count=len(self._mailboxes) - 1)

    async def register_handler(
        self, agent_id: str, handler: Callable[[AgentMessage], None]
    ) -> None:
        """Register a message handler for an agent."""
        async with self._lock:
            if agent_id not in self._message_handlers:
                self._message_handlers[agent_id] = []
            self._message_handlers[agent_id].append(handler)
            logger.info("message_handler_registered", agent=agent_id)

    async def _notify_handlers(self, message: AgentMessage) -> None:
        """Notify registered handlers about a message."""
        handlers = self._message_handlers.get(message.to_agent, [])
        for handler in handlers:
            try:
                await handler(message)
            except Exception as e:
                logger.error(
                    "message_handler_error",
                    agent=message.to_agent,
                    message_id=message.message_id,
                    error=str(e),
                )

    def get_agent_status(self) -> Dict[str, Any]:
        """Get status of all registered agents."""
        return {
            "total_agents": len(self._mailboxes),
            "agents": list(self._mailboxes.keys()),
        }


# Global communication hub instance
_global_hub: Optional[CommunicationHub] = None


def get_communication_hub() -> CommunicationHub:
    """Get the global communication hub instance."""
    global _global_hub
    if _global_hub is None:
        _global_hub = CommunicationHub()
    return _global_hub
