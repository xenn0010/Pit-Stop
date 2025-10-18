"""
Evaluation runner for automated testing of migrations.
"""

from __future__ import annotations

import asyncio
import time
from pathlib import Path
from typing import Dict, List, Any, Optional
from uuid import uuid4
from pydantic import BaseModel, Field

from pitstop.evals.metrics import EvalMetrics, EvalResult, EvalCategory
from pitstop.evals.judges import Judge, AIJudge, CompositeJudge
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


class EvalTestCase(BaseModel):
    """Single test case for evaluation."""

    name: str
    legacy_code: str
    expected_output: Optional[str] = None
    test_inputs: List[Dict[str, Any]] = Field(default_factory=list)
    min_score_threshold: float = 0.7


class EvalRunner:
    """Runs evaluations on code migrations."""

    def __init__(
        self,
        judge: Optional[Judge] = None,
        use_multi_judge: bool = True,
    ):
        """Initialize eval runner.

        Args:
            judge: Custom judge (creates default if None)
            use_multi_judge: Whether to use multiple AI judges for consensus
        """
        if judge is None:
            if use_multi_judge:
                # Use all 3 providers for consensus
                judges = [
                    AIJudge("anthropic", "claude-3-5-sonnet-20241022"),
                    AIJudge("openai", "gpt-4o"),
                    AIJudge("gemini", "gemini-2.0-flash-exp"),
                ]
                self.judge = CompositeJudge(judges)
                logger.info("eval_runner_multi_judge", judge_count=3)
            else:
                # Single judge (faster, cheaper)
                self.judge = AIJudge("anthropic")
                logger.info("eval_runner_single_judge")
        else:
            self.judge = judge

    async def evaluate_migration(
        self,
        source_file: str,
        source_language: str,
        target_language: str,
        legacy_code: str,
        modern_code: str,
        provider_used: str,
        model_used: str,
        migration_time: float,
        legacy_output: Optional[str] = None,
        modern_output: Optional[str] = None,
        test_results: Optional[Dict[str, Any]] = None,
    ) -> EvalResult:
        """Evaluate a single migration.

        Args:
            source_file: Source file name
            source_language: Source language (e.g., "COBOL")
            target_language: Target language (e.g., "Python")
            legacy_code: Original legacy code
            modern_code: Generated modern code
            provider_used: AI provider (e.g., "anthropic")
            model_used: Model name (e.g., "claude-3-5-sonnet")
            migration_time: Time taken for migration (seconds)
            legacy_output: Output from legacy code execution
            modern_output: Output from modern code execution
            test_results: Test execution results

        Returns:
            EvalResult with all metrics
        """
        eval_id = str(uuid4())[:8]
        logger.info("eval_started", eval_id=eval_id, source=source_file)

        start_time = time.time()

        # Initialize metrics
        metrics = EvalMetrics()

        # 1. Test results (if provided)
        if test_results:
            metrics.tests_passed = test_results.get("passed", 0)
            metrics.tests_failed = test_results.get("failed", 0)
            metrics.tests_total = metrics.tests_passed + metrics.tests_failed

        # 2. Output equivalence
        if legacy_output and modern_output:
            # Simple string match for now
            metrics.output_match_rate = 1.0 if legacy_output == modern_output else 0.0
        else:
            metrics.output_match_rate = 0.5  # Unknown

        # 3. Static code analysis (simplified)
        metrics.complexity_score = await self._analyze_complexity(modern_code, target_language)
        metrics.code_smell_count = await self._detect_code_smells(modern_code)

        # 4. Maintainability (simplified)
        metrics.maintainability_index = await self._calculate_maintainability(modern_code)
        metrics.documentation_coverage = await self._check_documentation(modern_code)

        # 5. AI judge evaluations
        logger.info("eval_ai_judging", eval_id=eval_id)

        try:
            # Functional correctness
            test_data = test_results or {"passed": 0, "failed": 0}
            metrics.ai_functional_score = await self.judge.judge_functional(
                legacy_code, modern_code, test_data
            )

            # Code quality
            metrics.ai_quality_score = await self.judge.judge_quality(
                modern_code, target_language
            )

            # Logical equivalence
            if legacy_output and modern_output:
                metrics.ai_equivalence_score = await self.judge.judge_equivalence(
                    legacy_code, modern_code, legacy_output, modern_output
                )

        except Exception as e:
            logger.error("eval_ai_judge_failed", error=str(e))

        # Create result
        result = EvalResult(
            eval_id=eval_id,
            source_file=source_file,
            source_language=source_language,
            target_language=target_language,
            provider_used=provider_used,
            model_used=model_used,
            migration_time_seconds=migration_time,
            metrics=metrics,
        )

        eval_duration = time.time() - start_time
        logger.info(
            "eval_completed",
            eval_id=eval_id,
            overall_score=result.overall_score,
            passed=result.passed,
            duration_seconds=eval_duration,
        )

        return result

    async def _analyze_complexity(self, code: str, language: str) -> float:
        """Analyze code complexity (0-1, higher is better = less complex)."""
        # Simplified: count lines, functions, nesting depth
        lines = code.split("\n")
        line_count = len([l for l in lines if l.strip()])

        # Penalize longer code
        if line_count < 50:
            complexity = 1.0
        elif line_count < 200:
            complexity = 0.8
        elif line_count < 500:
            complexity = 0.6
        else:
            complexity = 0.4

        return complexity

    async def _detect_code_smells(self, code: str) -> int:
        """Detect basic code smells."""
        smell_count = 0

        # Very long lines
        for line in code.split("\n"):
            if len(line) > 120:
                smell_count += 1

        # TODO comments
        smell_count += code.count("TODO")
        smell_count += code.count("FIXME")
        smell_count += code.count("HACK")

        # Bare except
        smell_count += code.count("except:")

        return smell_count

    async def _calculate_maintainability(self, code: str) -> float:
        """Calculate maintainability index (0-100)."""
        # Simplified MI calculation
        lines = code.split("\n")
        line_count = max(1, len([l for l in lines if l.strip()]))

        # Base score
        mi = 100.0

        # Penalize long code
        if line_count > 1000:
            mi -= 30
        elif line_count > 500:
            mi -= 20
        elif line_count > 200:
            mi -= 10

        # Bonus for comments
        comment_count = sum(1 for l in lines if l.strip().startswith("#"))
        comment_ratio = comment_count / line_count
        mi += min(20, comment_ratio * 100)

        return max(0.0, min(100.0, mi))

    async def _check_documentation(self, code: str) -> float:
        """Check documentation coverage (0-1)."""
        lines = code.split("\n")

        # Count docstrings and comments
        doc_lines = sum(
            1 for l in lines
            if '"""' in l or "'''" in l or l.strip().startswith("#")
        )

        total_lines = max(1, len([l for l in lines if l.strip()]))
        return min(1.0, doc_lines / total_lines * 2)  # Expect ~50% docs

    async def run_eval_suite(
        self,
        test_cases: List[Dict[str, Any]],
        provider: str = "anthropic",
        model: str = "claude-3-5-sonnet-20241022",
    ) -> List[EvalResult]:
        """Run evaluation on multiple test cases.

        Args:
            test_cases: List of test case dicts
            provider: AI provider to use for migrations
            model: Model to use

        Returns:
            List of evaluation results
        """
        results = []

        logger.info("eval_suite_started", test_count=len(test_cases))

        for i, test_case in enumerate(test_cases, 1):
            logger.info("eval_test_case", number=i, name=test_case.get("name"))

            # Run migration (simplified - would call actual migration pipeline)
            start = time.time()
            modern_code = await self._run_migration(
                test_case["legacy_code"],
                test_case.get("source_language", "COBOL"),
                test_case.get("target_language", "Python"),
                provider,
                model,
            )
            migration_time = time.time() - start

            # Evaluate
            result = await self.evaluate_migration(
                source_file=test_case.get("name", f"test_{i}"),
                source_language=test_case.get("source_language", "COBOL"),
                target_language=test_case.get("target_language", "Python"),
                legacy_code=test_case["legacy_code"],
                modern_code=modern_code,
                provider_used=provider,
                model_used=model,
                migration_time=migration_time,
                legacy_output=test_case.get("expected_output"),
                modern_output=None,  # Would run code to get this
            )

            results.append(result)

        logger.info("eval_suite_completed", total=len(results))
        return results

    async def _run_migration(
        self, legacy_code: str, source_lang: str, target_lang: str, provider: str, model: str
    ) -> str:
        """Run actual migration (placeholder - integrate with PitStop pipeline)."""
        # This would integrate with the real migration pipeline
        # For now, return a mock
        from pitstop.core.config import ProviderConfig

        if provider == "anthropic":
            from pitstop.providers.anthropic import AnthropicProvider
            config = ProviderConfig(
                provider_type="anthropic",
                model=model,
                api_key_env="ANTHROPIC_API_KEY"
            )
            llm = AnthropicProvider(config)
        else:
            # Add other providers as needed
            raise ValueError(f"Provider {provider} not supported in evals yet")

        prompt = f"""Transform this {source_lang} code to {target_lang}:

{legacy_code}

Provide ONLY the {target_lang} code, no explanations."""

        return await llm.complete(prompt, temperature=0.0, max_tokens=2000)
