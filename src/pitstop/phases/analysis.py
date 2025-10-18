"""Phase 2: Analysis & Knowledge Graph."""

from __future__ import annotations

from pitstop.phases.base import BasePhase


class AnalysisPhase(BasePhase):
    """Runs static and runtime analysis agents."""

    async def execute(self) -> None:
        await self.run_agents()
