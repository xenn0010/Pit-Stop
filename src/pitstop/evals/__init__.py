"""
PitStop Evaluation Framework

Measures quality of AI-powered code migrations across multiple dimensions:
- Functional correctness
- Code quality
- Performance
- Security
- Maintainability
"""

from .metrics import EvalMetrics, EvalResult
from .runner import EvalRunner
from .judges import AIJudge, CompositeJudge

__all__ = [
    "EvalMetrics",
    "EvalResult",
    "EvalRunner",
    "AIJudge",
    "CompositeJudge",
]
