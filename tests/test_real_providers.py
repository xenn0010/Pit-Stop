"""
Test real API providers with actual API calls.
"""

import os
import pytest
from pathlib import Path
from dotenv import load_dotenv

from pitstop.core.config import ProviderConfig
from pitstop.providers.openai import OpenAIProvider
from pitstop.providers.anthropic import AnthropicProvider
from pitstop.providers.gemini import GeminiProvider

# Load environment variables
load_dotenv()


@pytest.mark.asyncio
async def test_openai_real_api():
    """Test OpenAI provider with real API call."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        pytest.skip("OPENAI_API_KEY not configured")

    config = ProviderConfig(
        provider_type="openai",
        model="gpt-3.5-turbo",
        api_key_env="OPENAI_API_KEY",
    )

    provider = OpenAIProvider(config)

    print("\n" + "="*70)
    print("TESTING: OpenAI Real API")
    print("="*70)

    prompt = "Say 'Hello from OpenAI!' and nothing else."

    print(f"\nPrompt: {prompt}")
    print("\nCalling OpenAI API...")

    result = await provider.complete(prompt, temperature=0.0, max_tokens=50)

    print(f"\nResponse: {result}")
    print(f"Response length: {len(result)} characters")

    # Verify we got a real response, not a placeholder
    assert result, "Should get non-empty response"
    assert "Hello from OpenAI" in result or "hello from openai" in result.lower()
    assert "[OpenAI:" not in result, "Should not contain placeholder text"

    print("\n[PASS] OpenAI provider working with real API!")


@pytest.mark.asyncio
async def test_anthropic_real_api():
    """Test Anthropic provider with real API call."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        pytest.skip("ANTHROPIC_API_KEY not configured")

    config = ProviderConfig(
        provider_type="anthropic",
        model="claude-3-5-sonnet-20241022",
        api_key_env="ANTHROPIC_API_KEY",
    )

    provider = AnthropicProvider(config)

    print("\n" + "="*70)
    print("TESTING: Anthropic Real API")
    print("="*70)

    prompt = "Say 'Hello from Claude!' and nothing else."

    print(f"\nPrompt: {prompt}")
    print("\nCalling Anthropic API...")

    result = await provider.complete(prompt, temperature=0.0, max_tokens=50)

    print(f"\nResponse: {result}")
    print(f"Response length: {len(result)} characters")

    # Verify we got a real response, not a placeholder
    assert result, "Should get non-empty response"
    assert "Hello from Claude" in result or "hello from claude" in result.lower()
    assert "[Anthropic:" not in result, "Should not contain placeholder text"

    print("\n[PASS] Anthropic provider working with real API!")


@pytest.mark.asyncio
async def test_gemini_real_api():
    """Test Gemini provider with real API call."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        pytest.skip("GEMINI_API_KEY not configured")

    config = ProviderConfig(
        provider_type="gemini",
        model="gemini-2.0-flash-exp",
        api_key_env="GEMINI_API_KEY",
    )

    provider = GeminiProvider(config)

    print("\n" + "="*70)
    print("TESTING: Gemini Real API")
    print("="*70)

    prompt = "Say 'Hello from Gemini!' and nothing else."

    print(f"\nPrompt: {prompt}")
    print("\nCalling Gemini API...")

    result = await provider.complete(prompt, temperature=0.0, max_tokens=50)

    print(f"\nResponse: {result}")
    print(f"Response length: {len(result)} characters")

    # Verify we got a real response, not a placeholder
    assert result, "Should get non-empty response"
    assert "Hello from Gemini" in result or "hello from gemini" in result.lower()
    assert "[Gemini:" not in result, "Should not contain placeholder text"

    print("\n[PASS] Gemini provider working with real API!")


@pytest.mark.asyncio
async def test_all_providers_comparison():
    """Test all three providers and compare their responses."""
    openai_key = os.getenv("OPENAI_API_KEY")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")

    available_providers = []
    if openai_key:
        available_providers.append("openai")
    if anthropic_key:
        available_providers.append("anthropic")
    if gemini_key:
        available_providers.append("gemini")

    if len(available_providers) < 2:
        pytest.skip(f"Need at least 2 providers configured, only have: {available_providers}")

    print("\n" + "="*70)
    print("TESTING: All Providers Comparison")
    print("="*70)

    prompt = "What is 2+2? Answer with just the number."
    results = {}

    if openai_key:
        config = ProviderConfig(provider_type="openai", model="gpt-3.5-turbo", api_key_env="OPENAI_API_KEY")
        provider = OpenAIProvider(config)
        results["OpenAI"] = await provider.complete(prompt, temperature=0.0, max_tokens=10)

    if anthropic_key:
        config = ProviderConfig(provider_type="anthropic", model="claude-3-5-sonnet-20241022", api_key_env="ANTHROPIC_API_KEY")
        provider = AnthropicProvider(config)
        results["Anthropic"] = await provider.complete(prompt, temperature=0.0, max_tokens=10)

    if gemini_key:
        config = ProviderConfig(provider_type="gemini", model="gemini-2.0-flash-exp", api_key_env="GEMINI_API_KEY")
        provider = GeminiProvider(config)
        results["Gemini"] = await provider.complete(prompt, temperature=0.0, max_tokens=10)

    print(f"\nPrompt: {prompt}\n")
    print("Responses:")
    for provider_name, response in results.items():
        print(f"  {provider_name}: {response}")

    # All should contain "4"
    for provider_name, response in results.items():
        assert "4" in response, f"{provider_name} should answer correctly"

    print("\n[PASS] All providers working and responding correctly!")
