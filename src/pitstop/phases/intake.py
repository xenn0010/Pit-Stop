"""Phase 1: Intake & Snapshot."""

from __future__ import annotations

from pitstop.phases.base import BasePhase


class IntakePhase(BasePhase):
    """Coordinates ingestion of legacy artifacts into the workspace."""

    async def execute(self) -> None:
        await self.run_agents()
