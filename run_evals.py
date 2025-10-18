#!/usr/bin/env python3
"""
Run PitStop evaluations.

Usage:
    python run_evals.py                     # Run all tests with multi-judge
    python run_evals.py --single-judge      # Faster, single judge
    python run_evals.py --test simple       # Run only simple tests
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from dotenv import load_dotenv
load_dotenv()

from pitstop.evals.runner import EvalRunner
from pitstop.evals.test_cases import get_test_suite, COBOL_TO_PYTHON_TEST_CASES
from pitstop.evals.metrics import EvalCategory


async def main():
    print("=" * 70)
    print("PITSTOP EVALUATION SYSTEM")
    print("=" * 70)
    print(f"\nTimestamp: {datetime.now().isoformat()}")

    # Parse args
    use_multi_judge = "--single-judge" not in sys.argv
    test_filter = None
    if "--test" in sys.argv:
        idx = sys.argv.index("--test")
        if idx + 1 < len(sys.argv):
            test_filter = sys.argv[idx + 1]

    # Initialize runner
    print(f"\n[CONFIG] Judge mode: {'Multi-judge (3 AI judges)' if use_multi_judge else 'Single judge'}")
    runner = EvalRunner(use_multi_judge=use_multi_judge)

    # Get test cases
    test_cases = COBOL_TO_PYTHON_TEST_CASES
    if test_filter:
        test_cases = [tc for tc in test_cases if test_filter.lower() in tc["name"].lower()]

    print(f"[CONFIG] Test cases: {len(test_cases)}")
    for tc in test_cases:
        print(f"  - {tc['name']}")

    print("\n" + "=" * 70)
    print("RUNNING EVALUATIONS")
    print("=" * 70)

    # Run evaluations
    results = await runner.run_eval_suite(
        test_cases,
        provider="anthropic",
        model="claude-3-5-sonnet-20241022",
    )

    # Print results
    print("\n" + "=" * 70)
    print("EVALUATION RESULTS")
    print("=" * 70)

    passed_count = 0
    failed_count = 0

    for i, result in enumerate(results, 1):
        print(f"\n[{i}/{len(results)}] {result.source_file}")
        print(f"      Overall: {result.overall_score:.1%} {'[PASS]' if result.passed else '[FAIL]'}")
        print(f"      Duration: {result.migration_time_seconds:.1f}s")

        # Category scores
        print("      Scores:")
        for category, score in result.category_scores.items():
            status = "[OK]" if score.passed else "[X]"
            print(f"        {status} {score.name}: {score.score:.1%}")
            if score.details:
                print(f"            {score.details}")

        if result.passed:
            passed_count += 1
        else:
            failed_count += 1

        # Errors/warnings
        if result.errors:
            print(f"      Errors: {len(result.errors)}")
            for err in result.errors[:3]:
                print(f"        - {err}")

    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"\nTotal tests: {len(results)}")
    print(f"Passed: {passed_count} ({passed_count/len(results)*100:.1f}%)")
    print(f"Failed: {failed_count} ({failed_count/len(results)*100:.1f}%)")

    # Average scores by category
    print("\nAverage scores by category:")
    category_avgs = {}
    for category in EvalCategory:
        scores = [
            r.category_scores[category].score
            for r in results
            if category in r.category_scores
        ]
        if scores:
            avg = sum(scores) / len(scores)
            category_avgs[category] = avg
            status = "[OK]" if avg >= 0.7 else "[X]"
            print(f"  {status} {category.value.capitalize()}: {avg:.1%}")

    # Overall average
    overall_avg = sum(r.overall_score for r in results) / len(results)
    print(f"\nOverall average: {overall_avg:.1%}")

    # Save results
    results_dir = Path("eval_results")
    results_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = results_dir / f"eval_results_{timestamp}.json"

    import json
    with open(results_file, "w") as f:
        json.dump(
            [r.model_dump(mode="json") for r in results],
            f,
            indent=2,
            default=str,
        )

    print(f"\nResults saved to: {results_file}")

    print("\n" + "=" * 70)
    if passed_count == len(results):
        print("[SUCCESS] ALL TESTS PASSED!")
    elif passed_count > failed_count:
        print("[WARNING] SOME TESTS FAILED")
    else:
        print("[FAILURE] MOST TESTS FAILED")
    print("=" * 70)

    return 0 if passed_count == len(results) else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
