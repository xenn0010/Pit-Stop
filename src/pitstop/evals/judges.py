"""
AI judges for evaluating code migration quality.
"""

from __future__ import annotations

import os
from typing import Dict, Any, List, Optional
from abc import ABC, abstractmethod

from pitstop.core.config import ProviderConfig
from pitstop.providers.openai import OpenAIProvider
from pitstop.providers.anthropic import AnthropicProvider
from pitstop.providers.gemini import GeminiProvider
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


class Judge(ABC):
    """Base class for evaluation judges."""

    @abstractmethod
    async def judge_functional(
        self, legacy_code: str, modern_code: str, test_results: Dict[str, Any]
    ) -> float:
        """Judge functional correctness (0-1)."""

    @abstractmethod
    async def judge_quality(self, modern_code: str, language: str) -> float:
        """Judge code quality (0-1)."""

    @abstractmethod
    async def judge_equivalence(
        self, legacy_code: str, modern_code: str, legacy_output: str, modern_output: str
    ) -> float:
        """Judge logical equivalence (0-1)."""


class AIJudge(Judge):
    """AI-powered judge using LLM to evaluate code."""

    def __init__(self, provider_type: str = "anthropic", model: str = None):
        """Initialize AI judge.

        Args:
            provider_type: "openai", "anthropic", or "gemini"
            model: Model name (uses defaults if not specified)
        """
        self.provider_type = provider_type

        # Default models
        if model is None:
            model = {
                "openai": "gpt-4o",
                "anthropic": "claude-3-5-sonnet-20241022",
                "gemini": "gemini-2.0-flash-exp",
            }.get(provider_type, "gpt-4o")

        # Create provider
        config = ProviderConfig(
            provider_type=provider_type,
            model=model,
            api_key_env=f"{provider_type.upper()}_API_KEY",
        )

        if provider_type == "openai":
            self.provider = OpenAIProvider(config)
        elif provider_type == "anthropic":
            self.provider = AnthropicProvider(config)
        elif provider_type == "gemini":
            self.provider = GeminiProvider(config)
        else:
            raise ValueError(f"Unknown provider: {provider_type}")

        logger.info("ai_judge_initialized", provider=provider_type, model=model)

    async def judge_functional(
        self, legacy_code: str, modern_code: str, test_results: Dict[str, Any]
    ) -> float:
        """Judge functional correctness using AI."""
        prompt = f"""You are an expert code reviewer. Evaluate the functional correctness of this code migration.

LEGACY CODE:
```
{legacy_code[:1000]}...
```

MODERN CODE:
```
{modern_code[:1000]}...
```

TEST RESULTS:
- Tests passed: {test_results.get('passed', 0)}
- Tests failed: {test_results.get('failed', 0)}
- Output match: {test_results.get('output_match', 'unknown')}

Rate the functional correctness from 0.0 to 1.0:
- 1.0 = Perfect functionality, all tests pass, outputs match
- 0.7-0.9 = Good, minor issues
- 0.4-0.6 = Fair, some functionality missing
- 0.0-0.3 = Poor, major issues

Respond with ONLY a number between 0.0 and 1.0."""

        try:
            response = await self.provider.complete(prompt, temperature=0.1, max_tokens=10)
            score = float(response.strip())
            return max(0.0, min(1.0, score))
        except Exception as e:
            logger.error("ai_judge_error", error=str(e))
            return 0.5  # Default to neutral

    async def judge_quality(self, modern_code: str, language: str) -> float:
        """Judge code quality using AI."""
        prompt = f"""You are an expert code reviewer. Evaluate the quality of this {language} code.

CODE:
```{language.lower()}
{modern_code[:2000]}...
```

Rate the code quality from 0.0 to 1.0 based on:
- Readability and clarity
- Proper use of language idioms
- Error handling
- Code organization
- Naming conventions
- Comments and documentation

Scoring guide:
- 1.0 = Excellent, production-ready
- 0.7-0.9 = Good, minor improvements needed
- 0.4-0.6 = Fair, needs refactoring
- 0.0-0.3 = Poor, major issues

Respond with ONLY a number between 0.0 and 1.0."""

        try:
            response = await self.provider.complete(prompt, temperature=0.1, max_tokens=10)
            score = float(response.strip())
            return max(0.0, min(1.0, score))
        except Exception as e:
            logger.error("ai_judge_error", error=str(e))
            return 0.5

    async def judge_equivalence(
        self, legacy_code: str, modern_code: str, legacy_output: str, modern_output: str
    ) -> float:
        """Judge logical equivalence using AI."""
        prompt = f"""You are an expert code reviewer. Determine if these two code snippets are logically equivalent.

LEGACY CODE:
```
{legacy_code[:800]}...
```

MODERN CODE:
```
{modern_code[:800]}...
```

LEGACY OUTPUT:
```
{legacy_output[:200]}
```

MODERN OUTPUT:
```
{modern_output[:200]}
```

Rate the logical equivalence from 0.0 to 1.0:
- 1.0 = Completely equivalent, same behavior
- 0.8-0.9 = Mostly equivalent, minor differences
- 0.5-0.7 = Partially equivalent, some logic differs
- 0.0-0.4 = Not equivalent, different behavior

Respond with ONLY a number between 0.0 and 1.0."""

        try:
            response = await self.provider.complete(prompt, temperature=0.1, max_tokens=10)
            score = float(response.strip())
            return max(0.0, min(1.0, score))
        except Exception as e:
            logger.error("ai_judge_error", error=str(e))
            return 0.5


class CompositeJudge(Judge):
    """Combines multiple judges for consensus scoring."""

    def __init__(self, judges: List[Judge]):
        """Initialize composite judge.

        Args:
            judges: List of judges to combine
        """
        self.judges = judges
        logger.info("composite_judge_initialized", judge_count=len(judges))

    async def judge_functional(
        self, legacy_code: str, modern_code: str, test_results: Dict[str, Any]
    ) -> float:
        """Average scores from all judges."""
        scores = []
        for judge in self.judges:
            score = await judge.judge_functional(legacy_code, modern_code, test_results)
            scores.append(score)

        avg_score = sum(scores) / len(scores) if scores else 0.0
        logger.info("composite_functional_score", scores=scores, average=avg_score)
        return avg_score

    async def judge_quality(self, modern_code: str, language: str) -> float:
        """Average scores from all judges."""
        scores = []
        for judge in self.judges:
            score = await judge.judge_quality(modern_code, language)
            scores.append(score)

        avg_score = sum(scores) / len(scores) if scores else 0.0
        logger.info("composite_quality_score", scores=scores, average=avg_score)
        return avg_score

    async def judge_equivalence(
        self, legacy_code: str, modern_code: str, legacy_output: str, modern_output: str
    ) -> float:
        """Average scores from all judges."""
        scores = []
        for judge in self.judges:
            score = await judge.judge_equivalence(
                legacy_code, modern_code, legacy_output, modern_output
            )
            scores.append(score)

        avg_score = sum(scores) / len(scores) if scores else 0.0
        logger.info("composite_equivalence_score", scores=scores, average=avg_score)
        return avg_score
