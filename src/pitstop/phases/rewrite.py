"""Phase 4: Rewrite & Verification."""

from __future__ import annotations

from pitstop.phases.base import BasePhase


class RewritePhase(BasePhase):
    """Executes modular rewrites and verification gates."""

    async def execute(self) -> None:
        await self.run_agents()
