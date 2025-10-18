"""Tool calling framework for agents."""

from __future__ import annotations

import inspect
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Type

from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ToolParameter:
    """Definition of a tool parameter."""

    name: str
    type: str
    description: str
    required: bool = True
    default: Any = None


@dataclass
class ToolDefinition:
    """Complete definition of a tool that agents can use."""

    name: str
    description: str
    parameters: List[ToolParameter]
    function: Callable
    category: str = "general"
    requires_context: bool = False


@dataclass
class ToolCall:
    """A request to execute a tool."""

    tool_name: str
    arguments: Dict[str, Any] = field(default_factory=dict)
    call_id: Optional[str] = None


@dataclass
class ToolResult:
    """Result of tool execution."""

    tool_name: str
    success: bool
    result: Any = None
    error: Optional[str] = None
    call_id: Optional[str] = None


class BaseTool(ABC):
    """Base class for tools that agents can use."""

    name: str
    description: str
    category: str = "general"

    @abstractmethod
    async def execute(self, **kwargs: Any) -> Any:
        """Execute the tool with the given parameters."""

    def get_definition(self) -> ToolDefinition:
        """Get the tool definition for LLM function calling."""
        # Extract parameters from execute method signature
        sig = inspect.signature(self.execute)
        parameters = []

        for param_name, param in sig.parameters.items():
            if param_name in ("self", "context"):
                continue

            param_type = "string"
            if param.annotation != inspect.Parameter.empty:
                if param.annotation == int:
                    param_type = "integer"
                elif param.annotation == float:
                    param_type = "number"
                elif param.annotation == bool:
                    param_type = "boolean"
                elif param.annotation == list:
                    param_type = "array"
                elif param.annotation == dict:
                    param_type = "object"

            parameters.append(
                ToolParameter(
                    name=param_name,
                    type=param_type,
                    description=f"Parameter {param_name}",
                    required=param.default == inspect.Parameter.empty,
                    default=param.default if param.default != inspect.Parameter.empty else None,
                )
            )

        return ToolDefinition(
            name=self.name,
            description=self.description,
            parameters=parameters,
            function=self.execute,
            category=self.category,
            requires_context="context" in sig.parameters,
        )


class ToolRegistry:
    """Registry of available tools for agents."""

    def __init__(self) -> None:
        self._tools: Dict[str, BaseTool] = {}
        logger.info("tool_registry_initialized")

    def register(self, tool: BaseTool) -> None:
        """Register a tool in the registry."""
        self._tools[tool.name] = tool
        logger.info("tool_registered", tool=tool.name, category=tool.category)

    def get(self, name: str) -> Optional[BaseTool]:
        """Get a tool by name."""
        return self._tools.get(name)

    def list_tools(self, category: Optional[str] = None) -> List[BaseTool]:
        """List all available tools, optionally filtered by category."""
        if category:
            return [tool for tool in self._tools.values() if tool.category == category]
        return list(self._tools.values())

    def get_definitions(self, category: Optional[str] = None) -> List[ToolDefinition]:
        """Get tool definitions for LLM function calling."""
        tools = self.list_tools(category)
        return [tool.get_definition() for tool in tools]

    def to_llm_schema(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Convert tool definitions to OpenAI/Anthropic function calling schema."""
        definitions = self.get_definitions(category)
        schemas = []

        for defn in definitions:
            schema = {
                "name": defn.name,
                "description": defn.description,
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            }

            for param in defn.parameters:
                schema["parameters"]["properties"][param.name] = {
                    "type": param.type,
                    "description": param.description,
                }
                if param.default is not None:
                    schema["parameters"]["properties"][param.name]["default"] = param.default

                if param.required:
                    schema["parameters"]["required"].append(param.name)

            schemas.append(schema)

        return schemas

    async def execute(self, tool_call: ToolCall, context: Optional[Any] = None) -> ToolResult:
        """Execute a tool call and return the result."""
        logger.info(
            "executing_tool",
            tool=tool_call.tool_name,
            call_id=tool_call.call_id,
            args=tool_call.arguments,
        )

        tool = self.get(tool_call.tool_name)
        if not tool:
            error_msg = f"Tool '{tool_call.tool_name}' not found"
            logger.error("tool_not_found", tool=tool_call.tool_name)
            return ToolResult(
                tool_name=tool_call.tool_name,
                success=False,
                error=error_msg,
                call_id=tool_call.call_id,
            )

        try:
            # Check if tool requires context
            definition = tool.get_definition()
            kwargs = dict(tool_call.arguments)

            if definition.requires_context:
                kwargs["context"] = context

            result = await tool.execute(**kwargs)

            logger.info("tool_executed", tool=tool_call.tool_name, call_id=tool_call.call_id)

            return ToolResult(
                tool_name=tool_call.tool_name,
                success=True,
                result=result,
                call_id=tool_call.call_id,
            )

        except Exception as e:
            error_msg = f"Tool execution failed: {str(e)}"
            logger.error(
                "tool_execution_failed",
                tool=tool_call.tool_name,
                call_id=tool_call.call_id,
                error=str(e),
            )
            return ToolResult(
                tool_name=tool_call.tool_name,
                success=False,
                error=error_msg,
                call_id=tool_call.call_id,
            )


# Global tool registry instance
_global_registry: Optional[ToolRegistry] = None


def get_tool_registry() -> ToolRegistry:
    """Get the global tool registry instance."""
    global _global_registry
    if _global_registry is None:
        _global_registry = ToolRegistry()
    return _global_registry
