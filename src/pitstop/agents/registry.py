"""Registry for agent implementations."""

from __future__ import annotations

from typing import Dict, Type

from pitstop.core.config import AgentConfig
from pitstop.utils.imports import load_symbol

from .base import BaseAgent
from .intake import SnapshotAgent
from .analysis import StaticAnalysisAgent, RuntimeProbeAgent
from .planning import ArchitecturePlannerAgent, TaskAllocatorAgent
from .rewrite import ModernizationCoderAgent, VerificationAgent
from .parallel import DeploymentAgent, DifferentialTesterAgent

REGISTRY: Dict[str, Type[BaseAgent]] = {
    "intake.snapshot": SnapshotAgent,
    "analysis.static": StaticAnalysisAgent,
    "analysis.runtime": RuntimeProbeAgent,
    "planning.architecture": ArchitecturePlannerAgent,
    "planning.task_allocator": TaskAllocatorAgent,
    "rewrite.coder": ModernizationCoderAgent,
    "rewrite.verifier": VerificationAgent,
    "parallel.deployment": DeploymentAgent,
    "parallel.differential": DifferentialTesterAgent,
}


def resolve_agent(config: AgentConfig) -> BaseAgent:
    """Instantiate an agent from the registry or via dotted path."""
    agent_cls = REGISTRY.get(config.agent_type)
    if not agent_cls:
        agent_cls = load_symbol(config.agent_type)
    return agent_cls(config)
