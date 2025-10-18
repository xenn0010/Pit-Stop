"""Base class for migration phases."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, List

from pitstop.core.config import AgentConfig, PhaseConfig
from pitstop.core.events import Event, EventType
from pitstop.core.runtime import RuntimeContext
from pitstop.agents.base import AgentContext
from pitstop.agents.registry import resolve_agent
from pitstop.providers import resolve_provider
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


class BasePhase(ABC):
    """Shared functionality for orchestrated phases."""

    def __init__(self, phase_config: PhaseConfig, context: RuntimeContext) -> None:
        self.phase_config = phase_config
        self.context = context

    @property
    def phase_name(self) -> str:
        return self.__class__.__name__

    @abstractmethod
    async def execute(self) -> None:
        """Run the phase logic."""

    async def run_agents(self) -> None:
        """Run configured agents sequentially with a shared state bag."""
        correlation_id = self._build_correlation_id()
        shared_state = self.context.state.metadata.setdefault(self.phase_name, {})
        for agent_config in self.agent_configs():
            if not agent_config.enabled:
                logger.info(
                    "agent_disabled",
                    phase=self.phase_name,
                    agent=agent_config.agent_type,
                )
                continue

            agent = resolve_agent(agent_config)
            provider_instance = None
            if agent_config.provider:
                try:
                    provider_instance = resolve_provider(agent_config.provider)
                    logger.info(
                        "agent_provider_attached",
                        phase=self.phase_name,
                        agent=agent_config.agent_type,
                        provider=agent_config.provider.provider_type,
                        model=agent_config.provider.model,
                    )
                except Exception:  # pragma: no cover - defensive logging
                    logger.exception(
                        "agent_provider_resolution_failed",
                        phase=self.phase_name,
                        agent=agent_config.agent_type,
                        provider=agent_config.provider.provider_type,
                    )
                    raise
            await self.context.emit(
                Event(
                    event_type=EventType.AGENT_ASSIGNED,
                    payload={"phase": self.phase_name, "agent": agent_config.agent_type},
                    correlation_id=correlation_id,
                )
            )
            agent_context = AgentContext(
                config=agent_config,
                message_bus=self.context.message_bus,
                correlation_id=correlation_id,
                shared_state=shared_state,
                global_state=self.context.state.metadata,
                provider=provider_instance,
            )
            await agent.run(agent_context)

    async def _emit(self, event_type: EventType, payload: Dict) -> None:
        await self.context.emit(Event(event_type=event_type, payload=payload))

    def _build_correlation_id(self) -> str:
        return self.context.create_correlation_id(self.phase_name)

    def agent_configs(self) -> List[AgentConfig]:
        return self.phase_config.agents
