"""
Test that providers work correctly with orchestrator configuration.
"""

import os
import pytest
from pathlib import Path
from dotenv import load_dotenv

from pitstop.core.config import ProviderConfig
from pitstop.providers.openai import OpenAIProvider
from pitstop.providers.anthropic import AnthropicProvider
from pitstop.providers.gemini import GeminiProvider

# Load environment variables at module level
load_dotenv()


@pytest.mark.asyncio
async def test_provider_config_resolution():
    """Test that ProviderConfig correctly resolves API keys from environment."""

    # Verify env vars are set
    assert os.getenv("OPENAI_API_KEY"), "OPENAI_API_KEY must be set"
    assert os.getenv("ANTHROPIC_API_KEY"), "ANTHROPIC_API_KEY must be set"
    assert os.getenv("GEMINI_API_KEY"), "GEMINI_API_KEY must be set"

    # Test OpenAI
    openai_config = ProviderConfig(
        provider_type="openai",
        model="gpt-3.5-turbo",
        api_key_env="OPENAI_API_KEY"
    )
    assert openai_config.resolve_api_key(), "OpenAI API key should resolve"

    openai_provider = OpenAIProvider(openai_config)
    assert openai_provider.api_key, "OpenAI provider should have API key"

    result = await openai_provider.complete("Say 'test' and nothing else", max_tokens=10)
    assert "test" in result.lower(), f"Expected 'test' in response, got: {result}"

    print(f"\n[PASS] OpenAI: {result}")

    # Test Anthropic
    anthropic_config = ProviderConfig(
        provider_type="anthropic",
        model="claude-3-5-sonnet-20241022",
        api_key_env="ANTHROPIC_API_KEY"
    )
    assert anthropic_config.resolve_api_key(), "Anthropic API key should resolve"

    anthropic_provider = AnthropicProvider(anthropic_config)
    assert anthropic_provider.api_key, "Anthropic provider should have API key"

    result = await anthropic_provider.complete("Say 'test' and nothing else", max_tokens=10)
    assert "test" in result.lower(), f"Expected 'test' in response, got: {result}"

    print(f"[PASS] Anthropic: {result}")

    # Test Gemini
    gemini_config = ProviderConfig(
        provider_type="gemini",
        model="gemini-2.0-flash-exp",
        api_key_env="GEMINI_API_KEY"
    )
    assert gemini_config.resolve_api_key(), "Gemini API key should resolve"

    gemini_provider = GeminiProvider(gemini_config)
    assert gemini_provider.api_key, "Gemini provider should have API key"

    result = await gemini_provider.complete("Say 'test' and nothing else", max_tokens=10)
    assert "test" in result.lower(), f"Expected 'test' in response, got: {result}"

    print(f"[PASS] Gemini: {result}")

    print("\n[SUCCESS] All providers configured and working!")
