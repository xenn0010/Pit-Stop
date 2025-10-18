"""Runtime facilities shared across orchestrator components."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, Dict

from pitstop.core.config import OrchestratorConfig
from pitstop.core.events import Event, EventType
from pitstop.core.message_bus import MessageBus
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class RuntimeState:
    """Mutable state bag shared by agents and phases."""

    artifacts: Dict[str, Any] = field(default_factory=dict)
    metrics: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


class RuntimeContext:
    """Top-level context for orchestrator execution."""

    def __init__(self, config: OrchestratorConfig) -> None:
        self.config = config
        self.message_bus = MessageBus()
        self.state = RuntimeState()

    async def emit(self, event: Event) -> None:
        if self.config.telemetry_enabled:
            logger.info(
                "orchestrator_event",
                event_type=event.event_type.value,
                payload=event.payload,
                correlation_id=event.correlation_id,
            )
        await self.message_bus.publish(event)

    @asynccontextmanager
    async def phase_scope(self, phase_name: str):
        """Emit lifecycle events around a phase run."""
        event = Event(event_type=EventType.PHASE_STARTED, payload={"phase": phase_name})
        await self.emit(event)
        try:
            yield
        finally:
            await self.emit(
                Event(event_type=EventType.PHASE_COMPLETED, payload={"phase": phase_name})
            )

    def create_correlation_id(self, phase_name: str) -> str:
        loop = asyncio.get_running_loop()
        return f"{phase_name}-{loop.time():.6f}"
