"""Phase 5: Parallel Deployment & Feedback."""

from __future__ import annotations

from pitstop.phases.base import BasePhase


class ParallelValidationPhase(BasePhase):
    """Stands up dual environments and runs differential tests."""

    async def execute(self) -> None:
        await self.run_agents()
