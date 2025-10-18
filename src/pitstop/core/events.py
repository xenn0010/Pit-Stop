"""Domain events flowing through the migration orchestrator."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional


class EventType(str, Enum):
    """High-level categories for orchestrator events."""

    PHASE_STARTED = "phase.started"
    PHASE_COMPLETED = "phase.completed"
    AGENT_ASSIGNED = "agent.assigned"
    AGENT_SUCCEEDED = "agent.succeeded"
    AGENT_FAILED = "agent.failed"
    ARTIFACT_EMITTED = "artifact.emitted"
    TELEMETRY_RECORDED = "telemetry.recorded"


@dataclass(slots=True)
class Event:
    """Lightweight event envelope for the in-memory message bus."""

    event_type: EventType
    payload: Dict[str, Any] = field(default_factory=dict)
    correlation_id: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def with_payload(self, **kwargs: Any) -> "Event":
        merged = dict(self.payload)
        merged.update(kwargs)
        return Event(
            event_type=self.event_type,
            payload=merged,
            correlation_id=self.correlation_id,
            created_at=self.created_at,
        )
