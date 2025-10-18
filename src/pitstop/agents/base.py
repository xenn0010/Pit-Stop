"""Abstract base class for all agents."""

from __future__ import annotations

import asyncio
import os
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from pitstop.core.config import AgentConfig
from pitstop.core.events import Event, EventType
from pitstop.core.message_bus import MessageBus
from pitstop.providers import LLMProvider
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)

_PROVIDER_LABELS = {
    "openai": "OpenAI",
    "anthropic": "Anthropic",
    "gemini": "Gemini",
}


class AgentContext:
    """Runtime context passed into agent executions."""

    def __init__(
        self,
        config: AgentConfig,
        message_bus: MessageBus,
        correlation_id: Optional[str],
        shared_state: Dict[str, Any],
        global_state: Dict[str, Any],
        provider: Optional[LLMProvider],
        tool_registry: Optional[Any] = None,
        planning_engine: Optional[Any] = None,
        communication_hub: Optional[Any] = None,
        sandbox: Optional[Any] = None,
    ) -> None:
        self.config = config
        self.message_bus = message_bus
        self.correlation_id = correlation_id
        self.shared_state = shared_state
        self.global_state = global_state
        self.provider = provider
        self.tool_registry = tool_registry
        self.planning_engine = planning_engine
        self.communication_hub = communication_hub
        self.sandbox = sandbox
        self.agent_id = config.agent_type


class BaseAgent(ABC):
    """Common behavior for agents executing discrete work orders."""

    def __init__(self, config: AgentConfig) -> None:
        self.config = config
        self._execution_plan: Optional[Any] = None
        self._mailbox: Optional[Any] = None

    @abstractmethod
    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        """Perform the agent's work and return a results dictionary."""

    async def generate_with_provider(
        self,
        context: AgentContext,
        prompt: str,
        *,
        label: Optional[str] = None,
        **kwargs: Any,
    ) -> str:
        """Call the attached provider and fall back to a simulated response on failure."""
        provider = context.provider
        provider_name = getattr(provider, "provider_name", None) if provider else None
        computed_label = None
        if provider_name:
            computed_label = _PROVIDER_LABELS.get(provider_name, provider_name.title())

        provider_label = label or computed_label or "LLM"

        prompt_summary = " ".join(prompt.split())
        if len(prompt_summary) > 140:
            prompt_summary = f"{prompt_summary[:137]}..."

        if not provider:
            logger.warning(
                "provider_unavailable",
                agent=self.config.agent_type,
                provider=provider_label,
            )
            return f"[{provider_label}: provider unavailable for '{prompt_summary}']"

        metadata_flag = context.config.metadata.get("use_real_llm", "").lower() == "true"
        env_flag = os.getenv("PITSTOP_FORCE_REAL_APIS", "").lower() in {"1", "true", "yes"}
        use_real_api = metadata_flag or env_flag

        if not use_real_api:
            logger.debug(
                "provider_simulated_mode",
                agent=self.config.agent_type,
                provider=provider_label,
            )
            return f"[{provider_label}: simulated response for '{prompt_summary}']"

        try:
            result = await provider.complete(prompt, **kwargs)
            if isinstance(result, str):
                stripped = result.strip()
            else:
                stripped = str(result)

            if not stripped:
                logger.warning(
                    "provider_empty_response",
                    agent=self.config.agent_type,
                    provider=provider_label,
                )
                return f"[{provider_label}: (no content returned)]"

            if not stripped.startswith(f"[{provider_label}:"):
                return f"[{provider_label}: {stripped}]"

            return stripped
        except Exception as exc:  # pragma: no cover - safety net for third-party SDKs
            logger.warning(
                "provider_generation_failed",
                agent=self.config.agent_type,
                provider=provider_label,
                error=str(exc),
            )
            return f"[{provider_label}: simulated response for '{prompt_summary}']"

    async def call_tool(self, context: AgentContext, tool_name: str, **kwargs: Any) -> Any:
        """Call a tool by name with arguments."""
        if not context.tool_registry:
            logger.warning("tool_registry_not_available", agent=self.config.agent_type)
            return {"success": False, "error": "Tool registry not available"}

        from pitstop.core.tools import ToolCall

        tool_call = ToolCall(tool_name=tool_name, arguments=kwargs)
        result = await context.tool_registry.execute(tool_call, context)

        logger.info(
            "tool_called",
            agent=self.config.agent_type,
            tool=tool_name,
            success=result.success,
        )

        return result.result if result.success else {"success": False, "error": result.error}

    async def send_message(
        self, context: AgentContext, to_agent: str, subject: str, payload: Dict[str, Any]
    ) -> Any:
        """Send a message to another agent."""
        if not context.communication_hub:
            logger.warning("communication_hub_not_available", agent=self.config.agent_type)
            return {"success": False, "error": "Communication hub not available"}

        response = await context.communication_hub.send_request(
            from_agent=context.agent_id, to_agent=to_agent, subject=subject, payload=payload
        )

        logger.info(
            "message_sent",
            from_agent=context.agent_id,
            to_agent=to_agent,
            success=response.success,
        )

        return response.result if response.success else {"success": False, "error": response.error}

    async def create_plan(self, context: AgentContext, goal: str) -> Optional[Any]:
        """Create a multi-step execution plan."""
        if not context.planning_engine:
            logger.warning("planning_engine_not_available", agent=self.config.agent_type)
            return None

        plan_id = f"{context.agent_id}_{context.correlation_id}"
        plan = context.planning_engine.generate_plan_from_goal(
            plan_id=plan_id,
            goal=goal,
            agent_type=context.agent_id,
            context={"shared": context.shared_state, "global": context.global_state},
        )

        self._execution_plan = plan
        logger.info("plan_created", agent=self.config.agent_type, steps=len(plan.steps))

        return plan

    async def execute_plan_step(self, context: AgentContext, step: Any) -> Dict[str, Any]:
        """Execute a single plan step."""
        from pitstop.core.planning import StepType

        logger.info("executing_plan_step", agent=self.config.agent_type, step=step.step_id)

        step.status = "in_progress"
        result = {}

        try:
            if step.step_type == StepType.ACTION:
                # Execute tool calls
                for tool_name in step.tool_calls:
                    tool_result = await self.call_tool(context, tool_name)
                    result[tool_name] = tool_result

            elif step.step_type == StepType.COMMUNICATION:
                # Send messages to other agents
                for agent_id in step.agent_communications:
                    msg_result = await self.send_message(
                        context,
                        to_agent=agent_id,
                        subject=f"Request from {step.name}",
                        payload={"step_id": step.step_id},
                    )
                    result[agent_id] = msg_result

            elif step.step_type == StepType.ANALYSIS:
                # Perform analysis (can be customized by subclasses)
                result = await self.analyze(context, step)

            elif step.step_type == StepType.DECISION:
                # Make a decision (can be customized by subclasses)
                result = await self.decide(context, step)

            elif step.step_type == StepType.VALIDATION:
                # Validate results (can be customized by subclasses)
                result = await self.validate(context, step)

            step.actual_output = result
            step.status = "completed"
            logger.info("plan_step_completed", agent=self.config.agent_type, step=step.step_id)

            return result

        except Exception as e:
            step.status = "failed"
            step.error = str(e)
            logger.error(
                "plan_step_failed",
                agent=self.config.agent_type,
                step=step.step_id,
                error=str(e),
            )
            return {"success": False, "error": str(e)}

    async def analyze(self, context: AgentContext, step: Any) -> Dict[str, Any]:
        """Override in subclasses for custom analysis logic."""
        return {"type": "analysis", "step": step.step_id}

    async def decide(self, context: AgentContext, step: Any) -> Dict[str, Any]:
        """Override in subclasses for custom decision logic."""
        return {"type": "decision", "step": step.step_id}

    async def validate(self, context: AgentContext, step: Any) -> Dict[str, Any]:
        """Override in subclasses for custom validation logic."""
        return {"type": "validation", "step": step.step_id}

    async def run(self, context: AgentContext) -> Dict[str, Any]:
        """Wrap handle with telemetry and retry support."""
        # Register with communication hub if available
        if context.communication_hub:
            self._mailbox = await context.communication_hub.register_agent(context.agent_id)

        attempt = 0
        last_error: Optional[Exception] = None
        while attempt <= self.config.max_retries:
            attempt += 1
            try:
                logger.info("agent_run_started", agent=self.config.agent_type, attempt=attempt)
                result = await asyncio.wait_for(
                    self.handle(context), timeout=self.config.timeout_seconds
                )
                await context.message_bus.publish(
                    Event(
                        event_type=EventType.AGENT_SUCCEEDED,
                        payload={"agent": self.config.agent_type, "result": result},
                        correlation_id=context.correlation_id,
                    )
                )
                return result
            except asyncio.TimeoutError as exc:
                last_error = exc
                logger.error(
                    "agent_timeout",
                    agent=self.config.agent_type,
                    attempt=attempt,
                    timeout=self.config.timeout_seconds,
                )
            except Exception as exc:  # pragma: no cover - catch-all for resilience
                last_error = exc
                logger.exception("agent_run_failed", agent=self.config.agent_type, attempt=attempt)

        # Unregister from communication hub
        if context.communication_hub:
            await context.communication_hub.unregister_agent(context.agent_id)

        await context.message_bus.publish(
            Event(
                event_type=EventType.AGENT_FAILED,
                payload={
                    "agent": self.config.agent_type,
                    "error": repr(last_error) if last_error else "unknown error",
                },
                correlation_id=context.correlation_id,
            )
        )
        raise RuntimeError(
            f"Agent {self.config.agent_type} failed after {self.config.max_retries + 1} attempts"
        ) from last_error
