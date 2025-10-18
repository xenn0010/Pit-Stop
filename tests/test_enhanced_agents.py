"""Test enhanced agent capabilities with tools, planning, and communication."""

import pytest
from pathlib import Path

from pitstop.agents.base import AgentContext
from pitstop.agents.enhanced_analysis import EnhancedAnalysisAgent
from pitstop.core.agent_comm import get_communication_hub
from pitstop.core.config import AgentConfig
from pitstop.core.message_bus import MessageBus
from pitstop.core.planning import get_planning_engine
from pitstop.core.tools import get_tool_registry
from pitstop.tools.builtin_tools import register_builtin_tools


@pytest.mark.asyncio
async def test_enhanced_agent_with_tools():
    """Test agent using tool calling capabilities."""

    # Setup
    message_bus = MessageBus()
    tool_registry = get_tool_registry()
    planning_engine = get_planning_engine()
    communication_hub = get_communication_hub()

    # Register built-in tools
    register_builtin_tools()

    # Create agent
    config = AgentConfig(
        agent_type="enhanced_analysis",
        max_retries=1,
        timeout_seconds=30,
    )
    agent = EnhancedAnalysisAgent(config)

    # Create context with sample code
    legacy_code = '''
def calculate_interest(principal, rate, time):
    """Calculate simple interest."""
    interest = principal * rate * time / 100
    return interest

class BankAccount:
    def __init__(self, balance=0):
        self.balance = balance

    def deposit(self, amount):
        self.balance += amount
        return self.balance
    '''

    global_state = {
        "rewrite": {
            "legacy_files": {
                "bank.py": legacy_code,
            }
        }
    }

    context = AgentContext(
        config=config,
        message_bus=message_bus,
        correlation_id="test-001",
        shared_state={},
        global_state=global_state,
        provider=None,
        tool_registry=tool_registry,
        planning_engine=planning_engine,
        communication_hub=communication_hub,
    )

    # Run agent
    result = await agent.run(context)

    # Assertions
    assert result is not None
    assert "manifest" in result
    assert result["manifest"]["total_files"] == 1
    assert result["manifest"]["total_lines"] > 0

    print("\n" + "="*60)
    print("ENHANCED AGENT TEST RESULTS")
    print("="*60)
    print(f"Analysis type: {result.get('analysis_type')}")
    print(f"Files analyzed: {result['manifest']['total_files']}")
    print(f"Total lines: {result['manifest']['total_lines']}")
    if "plan_steps_executed" in result:
        print(f"Plan steps executed: {result['plan_steps_executed']}")
    print("="*60)


@pytest.mark.asyncio
async def test_tool_calling():
    """Test direct tool calling."""

    tool_registry = get_tool_registry()
    register_builtin_tools()

    # Test read_file tool
    from pitstop.core.tools import ToolCall

    # Create a temp file
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.py') as f:
        f.write("print('Hello from tool test')")
        temp_path = f.name

    # Call tool
    tool_call = ToolCall(
        tool_name="read_file",
        arguments={"file_path": temp_path}
    )

    result = await tool_registry.execute(tool_call)

    assert result.success is True
    assert result.result["success"] is True
    assert "Hello from tool test" in result.result["content"]

    # Cleanup
    import os
    os.unlink(temp_path)

    print("\n[OK] Tool calling test passed")


@pytest.mark.asyncio
async def test_agent_communication():
    """Test agent-to-agent communication."""

    from pitstop.core.agent_comm import AgentMessage, MessageType

    hub = get_communication_hub()

    # Register two agents
    mailbox1 = await hub.register_agent("agent_1")
    mailbox2 = await hub.register_agent("agent_2")

    # Send message from agent_1 to agent_2
    message = AgentMessage(
        from_agent="agent_1",
        to_agent="agent_2",
        message_type=MessageType.REQUEST,
        subject="Test Message",
        payload={"data": "Hello from agent_1"},
    )

    await hub.send_message(message)

    # Check agent_2 received the message
    messages = await mailbox2.get_messages()

    assert len(messages) > 0
    assert messages[0].from_agent == "agent_1"
    assert messages[0].payload["data"] == "Hello from agent_1"

    print("\n[OK] Agent communication test passed")


@pytest.mark.asyncio
async def test_multi_step_planning():
    """Test multi-step planning system."""

    from pitstop.core.planning import StepType, PlanStep

    engine = get_planning_engine()

    # Create a plan
    plan = engine.create_plan(
        plan_id="test_plan_001",
        goal="Test multi-step execution",
        agent_type="test_agent",
    )

    # Add steps
    plan.add_step(PlanStep(
        step_id="step_1",
        name="Initial Analysis",
        description="Analyze the codebase",
        step_type=StepType.ANALYSIS,
    ))

    plan.add_step(PlanStep(
        step_id="step_2",
        name="Code Generation",
        description="Generate new code",
        step_type=StepType.ACTION,
        dependencies=["step_1"],
    ))

    plan.add_step(PlanStep(
        step_id="step_3",
        name="Validation",
        description="Validate the results",
        step_type=StepType.VALIDATION,
        dependencies=["step_2"],
    ))

    assert len(plan.steps) == 3
    assert plan.is_complete() is False

    # Mark steps as completed
    plan.mark_step_completed("step_1", output={"analyzed": True})
    plan.mark_step_completed("step_2", output={"generated": True})
    plan.mark_step_completed("step_3", output={"valid": True})

    assert plan.is_complete() is True

    progress = plan.get_progress()
    assert progress["completed"] == 3
    assert progress["percentage"] == 100

    print("\n[OK] Multi-step planning test passed")
    print(f"Progress: {progress}")


@pytest.mark.asyncio
async def test_tool_registry():
    """Test tool registry functionality."""

    registry = get_tool_registry()
    register_builtin_tools()

    # List all tools
    tools = registry.list_tools()
    assert len(tools) > 0

    # List by category
    fs_tools = registry.list_tools(category="filesystem")
    assert len(fs_tools) > 0

    # Get schema for LLM
    schema = registry.to_llm_schema(category="filesystem")
    assert len(schema) > 0
    assert "name" in schema[0]
    assert "description" in schema[0]
    assert "parameters" in schema[0]

    print("\n[OK] Tool registry test passed")
    print(f"Total tools: {len(tools)}")
    print(f"Filesystem tools: {len(fs_tools)}")
    print(f"Tool names: {[t.name for t in tools]}")


if __name__ == "__main__":
    import asyncio

    print("\nRunning Enhanced Agent Tests\n")

    asyncio.run(test_tool_calling())
    asyncio.run(test_agent_communication())
    asyncio.run(test_multi_step_planning())
    asyncio.run(test_tool_registry())
    asyncio.run(test_enhanced_agent_with_tools())

    print("\n[SUCCESS] All enhanced agent tests passed!\n")
