"""Multi-step planning system for agents."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


class StepStatus(str, Enum):
    """Status of a plan step."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class StepType(str, Enum):
    """Type of plan step."""

    ANALYSIS = "analysis"
    DECISION = "decision"
    ACTION = "action"
    VALIDATION = "validation"
    COMMUNICATION = "communication"


@dataclass
class PlanStep:
    """A single step in a multi-step plan."""

    step_id: str
    name: str
    description: str
    step_type: StepType
    status: StepStatus = StepStatus.PENDING
    dependencies: List[str] = field(default_factory=list)
    tool_calls: List[str] = field(default_factory=list)
    agent_communications: List[str] = field(default_factory=list)
    expected_output: Optional[str] = None
    actual_output: Optional[Any] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionPlan:
    """A complete multi-step execution plan."""

    plan_id: str
    goal: str
    agent_type: str
    steps: List[PlanStep] = field(default_factory=list)
    current_step_index: int = 0
    context: Dict[str, Any] = field(default_factory=dict)
    created_by: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_step(self, step: PlanStep) -> None:
        """Add a step to the plan."""
        self.steps.append(step)
        logger.info("plan_step_added", plan=self.plan_id, step=step.step_id, type=step.step_type)

    def get_current_step(self) -> Optional[PlanStep]:
        """Get the current step being executed."""
        if 0 <= self.current_step_index < len(self.steps):
            return self.steps[self.current_step_index]
        return None

    def get_next_executable_step(self) -> Optional[PlanStep]:
        """Get the next step that can be executed based on dependencies."""
        for i, step in enumerate(self.steps):
            if step.status == StepStatus.PENDING:
                # Check if all dependencies are completed
                if all(
                    self.get_step(dep_id).status == StepStatus.COMPLETED
                    for dep_id in step.dependencies
                    if self.get_step(dep_id)
                ):
                    return step
        return None

    def get_step(self, step_id: str) -> Optional[PlanStep]:
        """Get a step by ID."""
        for step in self.steps:
            if step.step_id == step_id:
                return step
        return None

    def mark_step_completed(self, step_id: str, output: Any = None) -> None:
        """Mark a step as completed."""
        step = self.get_step(step_id)
        if step:
            step.status = StepStatus.COMPLETED
            step.actual_output = output
            logger.info("plan_step_completed", plan=self.plan_id, step=step_id)

    def mark_step_failed(self, step_id: str, error: str) -> None:
        """Mark a step as failed."""
        step = self.get_step(step_id)
        if step:
            step.status = StepStatus.FAILED
            step.error = error
            logger.error("plan_step_failed", plan=self.plan_id, step=step_id, error=error)

    def is_complete(self) -> bool:
        """Check if all steps are completed or skipped."""
        return all(
            step.status in (StepStatus.COMPLETED, StepStatus.SKIPPED) for step in self.steps
        )

    def has_failed_steps(self) -> bool:
        """Check if any steps have failed."""
        return any(step.status == StepStatus.FAILED for step in self.steps)

    def get_progress(self) -> Dict[str, int]:
        """Get plan execution progress."""
        total = len(self.steps)
        completed = sum(1 for s in self.steps if s.status == StepStatus.COMPLETED)
        failed = sum(1 for s in self.steps if s.status == StepStatus.FAILED)
        in_progress = sum(1 for s in self.steps if s.status == StepStatus.IN_PROGRESS)
        pending = sum(1 for s in self.steps if s.status == StepStatus.PENDING)

        return {
            "total": total,
            "completed": completed,
            "failed": failed,
            "in_progress": in_progress,
            "pending": pending,
            "percentage": int((completed / total * 100) if total > 0 else 0),
        }


class PlanningEngine:
    """Engine for creating and managing execution plans."""

    def __init__(self) -> None:
        self._plans: Dict[str, ExecutionPlan] = {}
        logger.info("planning_engine_initialized")

    def create_plan(self, plan_id: str, goal: str, agent_type: str) -> ExecutionPlan:
        """Create a new execution plan."""
        plan = ExecutionPlan(plan_id=plan_id, goal=goal, agent_type=agent_type)
        self._plans[plan_id] = plan
        logger.info("plan_created", plan_id=plan_id, goal=goal, agent=agent_type)
        return plan

    def get_plan(self, plan_id: str) -> Optional[ExecutionPlan]:
        """Get a plan by ID."""
        return self._plans.get(plan_id)

    def decompose_goal(
        self, goal: str, agent_type: str, context: Dict[str, Any]
    ) -> List[PlanStep]:
        """
        Decompose a high-level goal into executable steps.
        This can be enhanced with LLM-based planning.
        """
        logger.info("decomposing_goal", goal=goal, agent=agent_type)

        # Basic decomposition logic (can be enhanced with LLM)
        steps = []

        if agent_type == "analysis":
            steps = [
                PlanStep(
                    step_id="analyze_1",
                    name="Code Structure Analysis",
                    description="Analyze code structure and dependencies",
                    step_type=StepType.ANALYSIS,
                    tool_calls=["read_files", "parse_ast"],
                ),
                PlanStep(
                    step_id="analyze_2",
                    name="Identify Patterns",
                    description="Identify code patterns and anti-patterns",
                    step_type=StepType.ANALYSIS,
                    dependencies=["analyze_1"],
                    tool_calls=["pattern_matcher"],
                ),
                PlanStep(
                    step_id="analyze_3",
                    name="Generate Report",
                    description="Generate comprehensive analysis report",
                    step_type=StepType.ACTION,
                    dependencies=["analyze_1", "analyze_2"],
                ),
            ]
        elif agent_type == "rewrite":
            steps = [
                PlanStep(
                    step_id="rewrite_1",
                    name="Retrieve Analysis",
                    description="Get analysis results from analysis agent",
                    step_type=StepType.COMMUNICATION,
                    agent_communications=["analysis_agent"],
                ),
                PlanStep(
                    step_id="rewrite_2",
                    name="Plan Migration",
                    description="Plan the code migration strategy",
                    step_type=StepType.DECISION,
                    dependencies=["rewrite_1"],
                ),
                PlanStep(
                    step_id="rewrite_3",
                    name="Generate Code",
                    description="Generate modern code equivalent",
                    step_type=StepType.ACTION,
                    dependencies=["rewrite_2"],
                    tool_calls=["code_generator", "syntax_validator"],
                ),
                PlanStep(
                    step_id="rewrite_4",
                    name="Validate Output",
                    description="Validate generated code quality",
                    step_type=StepType.VALIDATION,
                    dependencies=["rewrite_3"],
                    tool_calls=["linter", "test_runner"],
                ),
            ]

        return steps

    def generate_plan_from_goal(
        self, plan_id: str, goal: str, agent_type: str, context: Dict[str, Any]
    ) -> ExecutionPlan:
        """Generate a complete plan from a high-level goal."""
        plan = self.create_plan(plan_id, goal, agent_type)
        steps = self.decompose_goal(goal, agent_type, context)

        for step in steps:
            plan.add_step(step)

        logger.info("plan_generated", plan_id=plan_id, step_count=len(steps))
        return plan


# Global planning engine instance
_global_engine: Optional[PlanningEngine] = None


def get_planning_engine() -> PlanningEngine:
    """Get the global planning engine instance."""
    global _global_engine
    if _global_engine is None:
        _global_engine = PlanningEngine()
    return _global_engine
