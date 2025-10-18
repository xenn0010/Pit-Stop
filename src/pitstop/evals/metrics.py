"""
Evaluation metrics for code migration quality.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field


class EvalCategory(str, Enum):
    """Categories of evaluation metrics."""
    FUNCTIONAL = "functional"  # Does it work?
    QUALITY = "quality"  # Is it well-written?
    PERFORMANCE = "performance"  # Is it fast?
    SECURITY = "security"  # Is it safe?
    MAINTAINABILITY = "maintainability"  # Is it easy to maintain?


class MetricScore(BaseModel):
    """Score for a single metric."""
    name: str
    score: float = Field(ge=0.0, le=1.0, description="Score from 0 to 1")
    weight: float = Field(default=1.0, ge=0.0, description="Weight for aggregation")
    details: Optional[str] = None
    passed: bool = Field(description="Whether metric passed threshold")

    @property
    def weighted_score(self) -> float:
        """Get weighted score."""
        return self.score * self.weight


class EvalMetrics(BaseModel):
    """Collection of evaluation metrics."""

    # Functional correctness
    tests_passed: int = 0
    tests_failed: int = 0
    tests_total: int = 0

    # Output equivalence
    output_match_rate: float = Field(0.0, ge=0.0, le=1.0)

    # Code quality (from static analysis)
    complexity_score: float = Field(0.0, ge=0.0, le=1.0)
    code_smell_count: int = 0

    # Performance
    execution_time_ratio: Optional[float] = None  # modern/legacy
    memory_usage_ratio: Optional[float] = None

    # Security
    security_issues_count: int = 0
    security_critical_count: int = 0

    # Maintainability
    maintainability_index: float = Field(0.0, ge=0.0, le=100.0)
    documentation_coverage: float = Field(0.0, ge=0.0, le=1.0)

    # AI judge scores
    ai_functional_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    ai_quality_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    ai_equivalence_score: Optional[float] = Field(None, ge=0.0, le=1.0)

    def calculate_category_scores(self) -> Dict[EvalCategory, MetricScore]:
        """Calculate aggregate scores per category."""
        scores = {}

        # Functional correctness
        functional_score = 0.0
        if self.tests_total > 0:
            functional_score = self.tests_passed / self.tests_total
        functional_score = (functional_score + self.output_match_rate) / 2
        if self.ai_functional_score:
            functional_score = (functional_score + self.ai_functional_score) / 2

        scores[EvalCategory.FUNCTIONAL] = MetricScore(
            name="Functional Correctness",
            score=functional_score,
            weight=2.0,  # Most important
            passed=functional_score >= 0.9,
            details=f"{self.tests_passed}/{self.tests_total} tests passed, {self.output_match_rate*100:.1f}% output match"
        )

        # Code quality
        quality_score = self.complexity_score
        if self.ai_quality_score:
            quality_score = (quality_score + self.ai_quality_score) / 2
        smell_penalty = min(self.code_smell_count * 0.05, 0.5)
        quality_score = max(0.0, quality_score - smell_penalty)

        scores[EvalCategory.QUALITY] = MetricScore(
            name="Code Quality",
            score=quality_score,
            weight=1.5,
            passed=quality_score >= 0.7,
            details=f"Complexity: {self.complexity_score:.2f}, Smells: {self.code_smell_count}"
        )

        # Performance
        perf_score = 1.0
        if self.execution_time_ratio:
            # Penalize if modern is more than 2x slower
            if self.execution_time_ratio > 2.0:
                perf_score = max(0.0, 1.0 - (self.execution_time_ratio - 2.0) * 0.2)
            # Bonus if modern is faster
            elif self.execution_time_ratio < 1.0:
                perf_score = min(1.0, 1.0 + (1.0 - self.execution_time_ratio) * 0.1)

        scores[EvalCategory.PERFORMANCE] = MetricScore(
            name="Performance",
            score=perf_score,
            weight=1.0,
            passed=perf_score >= 0.7,
            details=f"Speed ratio: {self.execution_time_ratio:.2f}x" if self.execution_time_ratio else "Not measured"
        )

        # Security
        sec_score = 1.0
        if self.security_critical_count > 0:
            sec_score = 0.0  # Any critical issue = fail
        elif self.security_issues_count > 0:
            sec_score = max(0.0, 1.0 - self.security_issues_count * 0.1)

        scores[EvalCategory.SECURITY] = MetricScore(
            name="Security",
            score=sec_score,
            weight=1.5,
            passed=sec_score >= 0.9,
            details=f"{self.security_issues_count} issues ({self.security_critical_count} critical)"
        )

        # Maintainability
        maint_score = self.maintainability_index / 100.0
        maint_score = (maint_score + self.documentation_coverage) / 2

        scores[EvalCategory.MAINTAINABILITY] = MetricScore(
            name="Maintainability",
            score=maint_score,
            weight=1.0,
            passed=maint_score >= 0.7,
            details=f"MI: {self.maintainability_index:.1f}, Docs: {self.documentation_coverage*100:.1f}%"
        )

        return scores

    def calculate_overall_score(self) -> float:
        """Calculate weighted overall score (0-1)."""
        category_scores = self.calculate_category_scores()
        total_weight = sum(s.weight for s in category_scores.values())
        weighted_sum = sum(s.weighted_score for s in category_scores.values())
        return weighted_sum / total_weight if total_weight > 0 else 0.0


class EvalResult(BaseModel):
    """Complete evaluation result for a migration."""

    eval_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    # Input
    source_file: str
    source_language: str
    target_language: str

    # Migration info
    provider_used: str
    model_used: str
    migration_time_seconds: float

    # Metrics
    metrics: EvalMetrics

    # Category scores
    category_scores: Dict[EvalCategory, MetricScore] = Field(default_factory=dict)

    # Overall
    overall_score: float = Field(0.0, ge=0.0, le=1.0)
    passed: bool = False

    # Errors/warnings
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)

    def model_post_init(self, __context: Any) -> None:
        """Calculate scores after initialization."""
        self.category_scores = self.metrics.calculate_category_scores()
        self.overall_score = self.metrics.calculate_overall_score()
        self.passed = all(s.passed for s in self.category_scores.values())

    def to_summary(self) -> Dict[str, Any]:
        """Get summary dict for display."""
        return {
            "eval_id": self.eval_id,
            "source": f"{self.source_file} ({self.source_language} → {self.target_language})",
            "provider": f"{self.provider_used}/{self.model_used}",
            "overall_score": f"{self.overall_score:.2%}",
            "passed": "✅ PASS" if self.passed else "❌ FAIL",
            "scores": {
                cat.value: f"{score.score:.2%} {'✅' if score.passed else '❌'}"
                for cat, score in self.category_scores.items()
            },
            "duration": f"{self.migration_time_seconds:.1f}s",
            "errors": len(self.errors),
            "warnings": len(self.warnings),
        }
