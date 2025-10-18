"""Agents for Phase 1: Intake & Snapshot."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Dict

from pitstop.core.config import AgentConfig
from pitstop.utils.logger import get_logger

from .base import AgentContext, BaseAgent

logger = get_logger(__name__)


class SnapshotAgent(BaseAgent):
    """Pulls code/config artifacts from configured connectors into the workspace."""

    def __init__(self, config: AgentConfig) -> None:
        super().__init__(config)

    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        await asyncio.sleep(0)  # placeholder for async workloads
        workspace_root = context.global_state.setdefault("workspace_root", "/workspace")
        target_dir = Path(workspace_root)
        snapshot_id = context.global_state.setdefault("snapshot_id", "snapshot-001")
        logger.info("snapshot_agent", target_dir=str(target_dir), snapshot_id=snapshot_id)

        artifacts = {
            "code_archive": target_dir / f"{snapshot_id}.tar.gz",
            "manifest": target_dir / f"{snapshot_id}.json",
        }
        context.global_state.setdefault("artifacts", {}).update(
            {key: str(value) for key, value in artifacts.items()}
        )
        context.shared_state.setdefault("artifacts", {}).update(artifacts)
        return {"artifacts": {k: str(v) for k, v in artifacts.items()}}
