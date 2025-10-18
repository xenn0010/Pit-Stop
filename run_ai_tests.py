"""
Run REAL AI tests with environment variables loaded from .env
"""

import os
import asyncio
import sys

# Load .env file
print("Loading API keys from .env...")
with open('.env', 'r', encoding='utf-8-sig') as f:
    for line in f:
        if line.strip() and not line.startswith('#'):
            if '=' in line:
                key, value = line.strip().split('=', 1)
                os.environ[key] = value
                if 'API_KEY' in key:
                    print(f"  {key}: {value[:20]}...")

print(f"\nAPI keys loaded:")
print(f"  OpenAI: {'Yes' if os.getenv('OPENAI_API_KEY') else 'No'}")
print(f"  Anthropic: {'Yes' if os.getenv('ANTHROPIC_API_KEY') else 'No'}")
print(f"  Gemini: {'Yes' if os.getenv('GEMINI_API_KEY') else 'No'}")

# Now import and run tests
sys.path.insert(0, "src")

from tests.test_real_ai_agents import (
    test_real_ai_code_analysis_with_openai,
    test_real_ai_code_analysis_with_anthropic,
    test_real_ai_code_generation_with_tools,
    test_enhanced_analysis_agent_with_real_ai,
)

async def main():
    print("\n" + "="*70)
    print("RUNNING REAL AI-POWERED AGENT TESTS")
    print("="*70 + "\n")

    tests = [
        ("OpenAI Code Analysis", test_real_ai_code_analysis_with_openai),
        ("Anthropic Code Analysis", test_real_ai_code_analysis_with_anthropic),
        ("AI Code Generation with Tools", test_real_ai_code_generation_with_tools),
        ("Enhanced Analysis Agent with AI", test_enhanced_analysis_agent_with_real_ai),
    ]

    passed = 0
    failed = 0
    skipped = 0

    for name, test_func in tests:
        print(f"\n{'='*70}")
        print(f"TEST: {name}")
        print('='*70)

        try:
            await test_func()
            print(f"[PASS] {name}")
            passed += 1
        except Exception as e:
            if "skip" in str(e).lower() or "not configured" in str(e).lower():
                print(f"[SKIP] {name}: {e}")
                skipped += 1
            else:
                print(f"[FAIL] {name}: {e}")
                import traceback
                traceback.print_exc()
                failed += 1

    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Skipped: {skipped}")
    print(f"Total: {passed + failed + skipped}")

    if failed == 0:
        print("\n[SUCCESS] All tests passed or skipped!")
    else:
        print(f"\n[WARNING] {failed} test(s) failed")

if __name__ == "__main__":
    asyncio.run(main())
