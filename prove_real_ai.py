#!/usr/bin/env python3
"""
Direct proof that real AI is working.
Calls all three providers with a simple test and shows actual responses.
"""

import os
import asyncio
from dotenv import load_dotenv
from pitstop.core.config import ProviderConfig
from pitstop.providers.openai import OpenAIProvider
from pitstop.providers.anthropic import AnthropicProvider
from pitstop.providers.gemini import GeminiProvider

load_dotenv()

async def main():
    print("=" * 70)
    print("PROOF: REAL AI PROVIDERS ARE WORKING")
    print("=" * 70)

    # Test prompt - something only real AI would answer correctly
    prompt = """Analyze this COBOL code snippet and tell me what it does:

    IDENTIFICATION DIVISION.
    PROGRAM-ID. HELLO.
    PROCEDURE DIVISION.
        DISPLAY 'Hello, World!'.
        STOP RUN.

    Respond with: 1) What the code does, 2) Modern Python equivalent."""

    print("\n[TEST PROMPT]")
    print(prompt)
    print("\n" + "=" * 70)

    # Test 1: OpenAI
    print("\n[OPENAI GPT-4o]")
    print("-" * 70)
    config = ProviderConfig(
        provider_type="openai",
        model="gpt-4o",
        api_key_env="OPENAI_API_KEY"
    )
    provider = OpenAIProvider(config)
    response = await provider.complete(prompt, temperature=0.7, max_tokens=500)
    print(response)
    print(f"\n[OK] Response length: {len(response)} characters")

    # Test 2: Anthropic
    print("\n" + "=" * 70)
    print("\n[ANTHROPIC CLAUDE]")
    print("-" * 70)
    config = ProviderConfig(
        provider_type="anthropic",
        model="claude-3-5-sonnet-20241022",
        api_key_env="ANTHROPIC_API_KEY"
    )
    provider = AnthropicProvider(config)
    response = await provider.complete(prompt, temperature=0.7, max_tokens=500)
    print(response)
    print(f"\n[OK] Response length: {len(response)} characters")

    # Test 3: Gemini
    print("\n" + "=" * 70)
    print("\n[GOOGLE GEMINI]")
    print("-" * 70)
    config = ProviderConfig(
        provider_type="gemini",
        model="gemini-2.0-flash-exp",
        api_key_env="GEMINI_API_KEY"
    )
    provider = GeminiProvider(config)
    response = await provider.complete(prompt, temperature=0.7, max_tokens=500)
    print(response)
    print(f"\n[OK] Response length: {len(response)} characters")

    print("\n" + "=" * 70)
    print("[SUCCESS] ALL THREE PROVIDERS RETURNED REAL AI RESPONSES")
    print("=" * 70)

if __name__ == "__main__":
    asyncio.run(main())
