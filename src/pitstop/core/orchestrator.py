"""Main orchestrator coordinating the five migration phases."""

from __future__ import annotations

import asyncio
from typing import Dict, List, Type

from pitstop.core.config import AgentConfig, OrchestratorConfig, PhaseConfig
from pitstop.core.runtime import RuntimeContext
from pitstop.phases.base import BasePhase
from pitstop.utils.imports import load_symbol
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


class Orchestrator:
    """Coordinates execution of configured phases and their agents."""

    def __init__(
        self,
        config: OrchestratorConfig,
        phase_registry: Dict[str, Type[BasePhase]] | None = None,
    ) -> None:
        self.config = config
        self.context = RuntimeContext(config)
        self.phase_registry = phase_registry or {}

    def register_phase(self, phase_name: str, phase_cls: Type[BasePhase]) -> None:
        self.phase_registry[phase_name] = phase_cls

    def _load_phase(self, phase_config: PhaseConfig) -> BasePhase:
        phase_cls = self.phase_registry.get(phase_config.phase_name)
        if not phase_cls:
            phase_cls = load_symbol(phase_config.phase_name)

        return phase_cls(phase_config, self.context)

    async def run(self) -> None:
        for phase_config in self.config.phases:
            await self._run_phase(phase_config)

    async def _run_phase(self, phase_config: PhaseConfig) -> None:
        async with self.context.phase_scope(phase_config.phase_name):
            phase = self._load_phase(phase_config)
            await phase.execute()

    def get_agent_configs(self, phase_config: PhaseConfig) -> List[AgentConfig]:
        return phase_config.agents


def build_orchestrator(config: OrchestratorConfig) -> Orchestrator:
    """Factory with default phase registry wiring."""
    from pitstop.phases.intake import IntakePhase
    from pitstop.phases.analysis import AnalysisPhase
    from pitstop.phases.planning import PlanningPhase
    from pitstop.phases.rewrite import RewritePhase
    from pitstop.phases.parallel import ParallelValidationPhase

    orchestrator = Orchestrator(
        config=config,
        phase_registry={
            "pitstop.phases.intake.IntakePhase": IntakePhase,
            "pitstop.phases.analysis.AnalysisPhase": AnalysisPhase,
            "pitstop.phases.planning.PlanningPhase": PlanningPhase,
            "pitstop.phases.rewrite.RewritePhase": RewritePhase,
            "pitstop.phases.parallel.ParallelValidationPhase": ParallelValidationPhase,
        },
    )
    return orchestrator
