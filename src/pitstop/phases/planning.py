"""Phase 3: Target Blueprint & Planning."""

from __future__ import annotations

from pitstop.phases.base import BasePhase


class PlanningPhase(BasePhase):
    """Produces modernization blueprints and work orders."""

    async def execute(self) -> None:
        await self.run_agents()
