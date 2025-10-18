"""Agents responsible for modernization planning."""

from __future__ import annotations

import asyncio
from typing import Any, Dict

from pitstop.utils.logger import get_logger

from .base import AgentContext, BaseAgent

logger = get_logger(__name__)


class ArchitecturePlannerAgent(BaseAgent):
    """Synthesizes the target architecture blueprint."""

    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        await asyncio.sleep(0)
        analysis_global = context.global_state.get("analysis", {})
        static_summary = analysis_global.get("static", {})
        blueprint = {
            "services": [
                {"name": "orders-api", "stack": "FastAPI + PostgreSQL"},
                {"name": "inventory-service", "stack": "FastAPI + Redis"},
            ],
            "migration_strategy": "strangler",
            "domain_entities": static_summary.get("modules", 0),
        }
        if context.provider:
            prompt = (
                "Create a modernization rationale for transitioning the legacy system to the target "
                f"blueprint with {len(blueprint['services'])} services and strategy "
                f"{blueprint['migration_strategy']}."
            )
            provider_note = await self.generate_with_provider(context, prompt)
            blueprint["provider_note"] = provider_note
        logger.info("architecture_blueprint_created", services=len(blueprint["services"]))
        context.global_state.setdefault("planning", {})["blueprint"] = blueprint
        context.shared_state.setdefault("planning", {})["blueprint"] = blueprint
        return blueprint


class TaskAllocatorAgent(BaseAgent):
    """Breaks the blueprint into actionable work orders."""

    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        await asyncio.sleep(0)
        blueprint = context.global_state.get("planning", {}).get("blueprint", {})
        work_orders = [
            {"id": "WO-001", "component": "orders-api", "tasks": ["model", "api", "tests"]},
            {"id": "WO-002", "component": "inventory-service", "tasks": ["cache", "api", "tests"]},
        ]
        if context.provider:
            prompt = (
                "Produce a concise execution summary for the following work orders: "
                f"{work_orders}."
            )
            allocation_note = await self.generate_with_provider(context, prompt)
            context.shared_state.setdefault("planning", {})["allocator_note"] = allocation_note
            context.global_state.setdefault("planning", {})["allocator_note"] = allocation_note
        context.shared_state.setdefault("planning", {})["work_orders"] = work_orders
        context.global_state.setdefault("planning", {})["work_orders"] = work_orders
        logger.info("task_allocation_complete", orders=len(work_orders))
        return {"work_orders": work_orders, "depends_on_blueprint": bool(blueprint)}
