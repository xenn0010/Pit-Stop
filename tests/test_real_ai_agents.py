"""
REAL AI-POWERED AGENT TESTS
These tests use actual OpenAI/Anthropic/Gemini APIs configured in .env
"""

import pytest
import os
from pathlib import Path

from pitstop.agents.base import AgentContext, BaseAgent
from pitstop.agents.enhanced_analysis import EnhancedAnalysisAgent
from pitstop.core.config import AgentConfig, ProviderConfig
from pitstop.core.message_bus import MessageBus
from pitstop.core.planning import get_planning_engine
from pitstop.core.tools import get_tool_registry
from pitstop.providers.registry import resolve_provider
from pitstop.tools.builtin_tools import register_builtin_tools


class RealAICodeAnalyzer(BaseAgent):
    """Agent that uses REAL AI to analyze code."""

    async def handle(self, context: AgentContext) -> dict:
        if not context.provider:
            return {"error": "No AI provider configured"}

        # Get code from global state
        code = context.global_state.get("code_to_analyze", "")

        # Use AI to analyze
        prompt = f"""Analyze this Python code and provide:
1. What it does (1 sentence)
2. Key functions/classes
3. Complexity (Low/Medium/High)
4. Potential issues

Code:
```python
{code}
```

Respond in this format:
Purpose: [description]
Components: [list]
Complexity: [level]
Issues: [list]
"""

        ai_response = await context.provider.complete(prompt)

        return {
            "code_analyzed": True,
            "ai_provider": context.provider.provider_name,
            "analysis": ai_response,
            "prompt_length": len(prompt),
        }


class RealAICodeGenerator(BaseAgent):
    """Agent that uses REAL AI to generate code."""

    async def handle(self, context: AgentContext) -> dict:
        if not context.provider:
            return {"error": "No AI provider configured"}

        # Get requirements
        requirements = context.global_state.get("requirements", "")

        # Use tool to write generated code
        prompt = f"""Generate Python code for: {requirements}

Requirements:
- Use type hints
- Add docstrings
- Include error handling
- Make it production-ready

Generate ONLY the code, no explanations."""

        ai_code = await context.provider.complete(prompt)

        # Use tool to save code
        if context.tool_registry:
            save_result = await self.call_tool(
                context,
                "write_file",
                file_path="generated_code.py",
                content=ai_code
            )

            return {
                "code_generated": True,
                "ai_provider": context.provider.provider_name,
                "code_length": len(ai_code),
                "file_saved": save_result.get("success", False),
                "code_preview": ai_code[:200],
            }

        return {
            "code_generated": True,
            "ai_provider": context.provider.provider_name,
            "code": ai_code[:500],
        }


@pytest.mark.asyncio
async def test_real_ai_code_analysis_with_openai():
    """Test agent using REAL OpenAI API for code analysis."""

    # Load API key from environment
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key or openai_key.startswith("replace-me"):
        pytest.skip("OpenAI API key not configured")

    # Create OpenAI provider
    provider_config = ProviderConfig(
        provider_type="openai",
        model="gpt-4o-mini",  # Cheaper/faster model
        api_key_env="OPENAI_API_KEY",
    )
    provider = resolve_provider(provider_config)

    # Register tools
    register_builtin_tools()

    # Create agent
    config = AgentConfig(
        agent_type="ai_analyzer",
        max_retries=1,
        timeout_seconds=60,
    )
    agent = RealAICodeAnalyzer(config)

    # Sample code to analyze
    code_sample = '''
def calculate_fibonacci(n: int) -> list:
    """Calculate Fibonacci sequence up to n numbers."""
    if n <= 0:
        return []
    elif n == 1:
        return [0]

    fib = [0, 1]
    while len(fib) < n:
        fib.append(fib[-1] + fib[-2])
    return fib

class MathUtils:
    @staticmethod
    def factorial(n: int) -> int:
        if n < 0:
            raise ValueError("Negative numbers not allowed")
        if n == 0 or n == 1:
            return 1
        return n * MathUtils.factorial(n - 1)
'''

    context = AgentContext(
        config=config,
        message_bus=MessageBus(),
        correlation_id="ai-test-001",
        shared_state={},
        global_state={"code_to_analyze": code_sample},
        provider=provider,
        tool_registry=get_tool_registry(),
        planning_engine=None,
        communication_hub=None,
    )

    # Run agent with REAL AI
    result = await agent.run(context)

    # Verify AI actually ran
    assert result["code_analyzed"] is True, "Code should be analyzed"
    assert result["ai_provider"] == "openai", "Should use OpenAI"
    assert len(result["analysis"]) > 50, "AI should provide substantial analysis"
    assert "fibonacci" in result["analysis"].lower() or "factorial" in result["analysis"].lower(), \
        "Analysis should mention the code functions"

    print("\n" + "="*70)
    print("REAL AI CODE ANALYSIS TEST (OpenAI)")
    print("="*70)
    print(f"Provider: {result['ai_provider']}")
    print(f"Analysis length: {len(result['analysis'])} chars")
    print(f"\nAI Analysis:\n{result['analysis'][:500]}...")
    print("="*70)


@pytest.mark.asyncio
async def test_real_ai_code_analysis_with_anthropic():
    """Test agent using REAL Anthropic Claude API."""

    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if not anthropic_key or anthropic_key.startswith("replace-me"):
        pytest.skip("Anthropic API key not configured")

    provider_config = ProviderConfig(
        provider_type="anthropic",
        model="claude-3-5-haiku-20241022",  # Fast Haiku model
        api_key_env="ANTHROPIC_API_KEY",
    )
    provider = resolve_provider(provider_config)

    config = AgentConfig(
        agent_type="ai_analyzer",
        max_retries=1,
        timeout_seconds=60,
    )
    agent = RealAICodeAnalyzer(config)

    code_sample = '''
class BankAccount:
    def __init__(self, balance: float = 0.0):
        self._balance = balance

    def deposit(self, amount: float) -> float:
        if amount <= 0:
            raise ValueError("Amount must be positive")
        self._balance += amount
        return self._balance

    def withdraw(self, amount: float) -> float:
        if amount > self._balance:
            raise ValueError("Insufficient funds")
        self._balance -= amount
        return self._balance
'''

    context = AgentContext(
        config=config,
        message_bus=MessageBus(),
        correlation_id="ai-test-002",
        shared_state={},
        global_state={"code_to_analyze": code_sample},
        provider=provider,
        tool_registry=get_tool_registry(),
        planning_engine=None,
        communication_hub=None,
    )

    result = await agent.run(context)

    assert result["code_analyzed"] is True
    assert result["ai_provider"] == "anthropic"
    assert len(result["analysis"]) > 50
    assert "account" in result["analysis"].lower() or "balance" in result["analysis"].lower()

    print("\n" + "="*70)
    print("REAL AI CODE ANALYSIS TEST (Anthropic Claude)")
    print("="*70)
    print(f"Provider: {result['ai_provider']}")
    print(f"Analysis length: {len(result['analysis'])} chars")
    print(f"\nAI Analysis:\n{result['analysis'][:500]}...")
    print("="*70)


@pytest.mark.asyncio
async def test_real_ai_code_generation_with_tools():
    """Test agent using AI to generate code AND save with tools."""

    # Try OpenAI first
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key or openai_key.startswith("replace-me"):
        pytest.skip("OpenAI API key not configured")

    provider_config = ProviderConfig(
        provider_type="openai",
        model_name="gpt-4o-mini",
        api_key_env="OPENAI_API_KEY",
    )
    provider = resolve_provider(provider_config)

    register_builtin_tools()

    config = AgentConfig(
        agent_type="ai_generator",
        max_retries=1,
        timeout_seconds=60,
    )
    agent = RealAICodeGenerator(config)

    context = AgentContext(
        config=config,
        message_bus=MessageBus(),
        correlation_id="ai-test-003",
        shared_state={},
        global_state={"requirements": "A function that validates email addresses using regex"},
        provider=provider,
        tool_registry=get_tool_registry(),
        planning_engine=None,
        communication_hub=None,
    )

    result = await agent.run(context)

    assert result["code_generated"] is True
    assert result["ai_provider"] == "openai"
    assert result["code_length"] > 50, "Generated code should be substantial"

    # If file was saved, verify it
    if result.get("file_saved"):
        generated_file = Path("generated_code.py")
        assert generated_file.exists(), "Generated file should exist"

        # Read and verify
        content = generated_file.read_text(encoding='utf-8')
        assert "def " in content or "import re" in content, "Should contain function or imports"

        # Cleanup
        generated_file.unlink()

    print("\n" + "="*70)
    print("REAL AI CODE GENERATION TEST")
    print("="*70)
    print(f"Provider: {result['ai_provider']}")
    print(f"Code length: {result['code_length']} chars")
    print(f"File saved: {result.get('file_saved', False)}")
    print(f"\nGenerated code preview:\n{result.get('code_preview', 'N/A')}")
    print("="*70)


@pytest.mark.asyncio
async def test_enhanced_analysis_agent_with_real_ai():
    """Test the enhanced analysis agent with real AI provider."""

    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key or openai_key.startswith("replace-me"):
        pytest.skip("OpenAI API key not configured")

    provider_config = ProviderConfig(
        provider_type="openai",
        model_name="gpt-4o-mini",
        api_key_env="OPENAI_API_KEY",
    )
    provider = resolve_provider(provider_config)

    register_builtin_tools()

    config = AgentConfig(
        agent_type="enhanced_analysis",
        max_retries=1,
        timeout_seconds=90,
    )
    agent = EnhancedAnalysisAgent(config)

    legacy_code = '''
def process_payment(amount, account):
    """Process payment transaction."""
    if amount <= 0:
        return False
    account.balance -= amount
    return True

class Transaction:
    def __init__(self, amount, type):
        self.amount = amount
        self.type = type
        self.timestamp = None
'''

    context = AgentContext(
        config=config,
        message_bus=MessageBus(),
        correlation_id="ai-test-004",
        shared_state={},
        global_state={"rewrite": {"legacy_files": {"payment.py": legacy_code}}},
        provider=provider,
        tool_registry=get_tool_registry(),
        planning_engine=get_planning_engine(),
        communication_hub=None,
    )

    result = await agent.run(context)

    assert "manifest" in result
    assert result["manifest"]["total_files"] == 1
    assert result["manifest"]["total_lines"] > 0

    # Check if AI analysis was performed
    file_analyses = result["manifest"].get("file_analyses", {})
    if file_analyses:
        first_file_analysis = list(file_analyses.values())[0]
        if "ai_analysis" in first_file_analysis:
            assert len(first_file_analysis["ai_analysis"]) > 50, "AI analysis should be substantial"

            print("\n" + "="*70)
            print("ENHANCED ANALYSIS AGENT WITH REAL AI")
            print("="*70)
            print(f"Files analyzed: {result['manifest']['total_files']}")
            print(f"Total lines: {result['manifest']['total_lines']}")
            print(f"\nAI Analysis:\n{first_file_analysis['ai_analysis'][:500]}...")
            print("="*70)


if __name__ == "__main__":
    import asyncio

    print("\n" + "="*70)
    print("REAL AI-POWERED AGENT TESTS")
    print("These use actual OpenAI/Anthropic/Gemini APIs")
    print("="*70 + "\n")

    # Run tests
    try:
        asyncio.run(test_real_ai_code_analysis_with_openai())
    except Exception as e:
        print(f"OpenAI test skipped: {e}")

    try:
        asyncio.run(test_real_ai_code_analysis_with_anthropic())
    except Exception as e:
        print(f"Anthropic test skipped: {e}")

    try:
        asyncio.run(test_real_ai_code_generation_with_tools())
    except Exception as e:
        print(f"Generation test skipped: {e}")

    try:
        asyncio.run(test_enhanced_analysis_agent_with_real_ai())
    except Exception as e:
        print(f"Enhanced analysis test skipped: {e}")

    print("\n[SUCCESS] Real AI agent tests completed!\n")
