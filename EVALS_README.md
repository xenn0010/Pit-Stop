# PitStop Evaluation System

Comprehensive evaluation framework for measuring AI-powered code migration quality.

## Overview

The PitStop evaluation system measures migrations across **5 key dimensions**:

1. **Functional Correctness** - Does the code work?
2. **Code Quality** - Is it well-written?
3. **Performance** - Is it fast enough?
4. **Security** - Is it safe?
5. **Maintainability** - Is it easy to maintain?

## Quick Start

### Run All Evaluations

```bash
# With multi-judge consensus (3 AI judges)
python run_evals.py

# Single judge (faster, cheaper)
python run_evals.py --single-judge

# Run specific tests only
python run_evals.py --test simple
python run_evals.py --test arithmetic
```

### Expected Output

```
======================================================================
PITSTOP EVALUATION SYSTEM
======================================================================

[CONFIG] Judge mode: Multi-judge (3 AI judges)
[CONFIG] Test cases: 5
  - simple_hello_world
  - simple_arithmetic
  - conditional_logic
  - loop_iteration
  - string_manipulation

======================================================================
RUNNING EVALUATIONS
======================================================================

[1/5] simple_hello_world
      Overall: 95.2% [PASS]
      Duration: 3.4s
      Scores:
        [OK] Functional Correctness: 100.0%
        [OK] Code Quality: 95.0%
        [OK] Performance: 100.0%
        [OK] Security: 100.0%
        [OK] Maintainability: 85.0%

...

======================================================================
SUMMARY
======================================================================

Total tests: 5
Passed: 5 (100.0%)
Failed: 0 (0.0%)

Average scores by category:
  [OK] Functional: 96.4%
  [OK] Quality: 88.6%
  [OK] Performance: 95.2%
  [OK] Security: 100.0%
  [OK] Maintainability: 82.3%

Overall average: 92.5%

Results saved to: eval_results/eval_results_20251018_153045.json

======================================================================
[SUCCESS] ALL TESTS PASSED!
======================================================================
```

## Architecture

### Components

```
pitstop/evals/
├── __init__.py          # Package exports
├── metrics.py           # Evaluation metrics and scoring
├── judges.py            # AI judges for subjective evaluation
├── runner.py            # Evaluation execution engine
└── test_cases.py        # Standard test cases
```

### Evaluation Flow

```
1. Load test case (COBOL code, expected output)
2. Run migration (COBOL → Python using AI)
3. Execute generated code (optional)
4. Collect metrics:
   - Test pass/fail rates
   - Output equivalence
   - Static code analysis
   - Complexity metrics
5. AI judge evaluation:
   - Functional correctness (0-1)
   - Code quality (0-1)
   - Logical equivalence (0-1)
6. Calculate category scores:
   - Functional (weight: 2.0)
   - Quality (weight: 1.5)
   - Performance (weight: 1.0)
   - Security (weight: 1.5)
   - Maintainability (weight: 1.0)
7. Compute weighted overall score
8. Determine PASS/FAIL
```

## Metrics

### Functional Correctness (Weight: 2.0)

**Measures:** Does the migrated code produce correct outputs?

**Metrics:**
- Test pass rate
- Output equivalence (legacy vs modern)
- AI judge functional score

**Threshold:** ≥ 90% to pass

**Example:**
```
Tests: 10/10 passed (100%)
Output match: 95%
AI judge: 0.93

Functional score: 96.0% ✅ PASS
```

### Code Quality (Weight: 1.5)

**Measures:** Is the code well-written and idiomatic?

**Metrics:**
- Cyclomatic complexity
- Code smells count
- AI judge quality score

**Threshold:** ≥ 70% to pass

**Example:**
```
Complexity: 0.85
Code smells: 2
AI judge: 0.90

Quality score: 85.0% ✅ PASS
```

### Performance (Weight: 1.0)

**Measures:** Execution speed and resource usage

**Metrics:**
- Execution time ratio (modern/legacy)
- Memory usage ratio

**Threshold:** ≥ 70% to pass (modern ≤ 2x slower than legacy)

**Example:**
```
Speed ratio: 0.8x (modern is faster!)
Memory ratio: 1.2x

Performance score: 100.0% ✅ PASS
```

### Security (Weight: 1.5)

**Measures:** Security vulnerabilities and risks

**Metrics:**
- Security issues count
- Critical vulnerabilities count

**Threshold:** ≥ 90% to pass (zero critical issues)

**Example:**
```
Issues: 0
Critical: 0

Security score: 100.0% ✅ PASS
```

### Maintainability (Weight: 1.0)

**Measures:** How easy is the code to maintain?

**Metrics:**
- Maintainability Index (0-100)
- Documentation coverage

**Threshold:** ≥ 70% to pass

**Example:**
```
MI: 78.5
Docs coverage: 65%

Maintainability score: 71.8% ✅ PASS
```

## AI Judges

### Single Judge Mode

Uses one AI model (default: Claude 3.5 Sonnet)

**Pros:**
- Fast (~3-5s per eval)
- Cheap (< $0.01 per eval)

**Cons:**
- Single perspective
- Potential bias

**Usage:**
```bash
python run_evals.py --single-judge
```

### Multi-Judge Mode (Recommended)

Uses 3 AI judges for consensus:
- Anthropic Claude 3.5 Sonnet
- OpenAI GPT-4o
- Google Gemini 2.0 Flash

**Pros:**
- Diverse perspectives
- More reliable scores
- Catches edge cases

**Cons:**
- Slower (~10-15s per eval)
- More expensive (~$0.03 per eval)

**Usage:**
```bash
python run_evals.py  # Multi-judge is default
```

### Judge Evaluation Process

Each judge evaluates:

1. **Functional Correctness**
   - Analyzes if modern code implements same logic as legacy
   - Reviews test results
   - Checks output equivalence

2. **Code Quality**
   - Assesses readability
   - Checks for language idioms
   - Evaluates error handling
   - Reviews naming and organization

3. **Logical Equivalence**
   - Compares control flow
   - Verifies data transformations
   - Validates business logic preservation

Judges return scores 0.0-1.0, which are averaged for final score.

## Test Cases

### Standard Test Suite

**`cobol_to_python`** - 5 COBOL → Python migrations:

| Test | Complexity | Focus |
|------|------------|-------|
| `simple_hello_world` | Easy | Basic output |
| `simple_arithmetic` | Easy | Numeric operations |
| `conditional_logic` | Medium | If/else logic |
| `loop_iteration` | Medium | Loop constructs |
| `string_manipulation` | Hard | String operations |

### Creating Custom Test Cases

```python
custom_test = {
    "name": "my_test",
    "source_language": "COBOL",
    "target_language": "Python",
    "legacy_code": """...""",
    "expected_output": "...",
    "min_score": 0.8,
}
```

## Results

### JSON Format

```json
{
  "eval_id": "a1b2c3d4",
  "timestamp": "2025-10-18T20:30:45.123Z",
  "source_file": "simple_hello_world",
  "source_language": "COBOL",
  "target_language": "Python",
  "provider_used": "anthropic",
  "model_used": "claude-3-5-sonnet-20241022",
  "migration_time_seconds": 3.4,
  "overall_score": 0.952,
  "passed": true,
  "category_scores": {
    "functional": {
      "name": "Functional Correctness",
      "score": 1.0,
      "weight": 2.0,
      "passed": true,
      "details": "10/10 tests passed, 100.0% output match"
    },
    ...
  },
  "metrics": {
    "tests_passed": 10,
    "tests_failed": 0,
    "output_match_rate": 1.0,
    "complexity_score": 0.95,
    "ai_functional_score": 0.98,
    ...
  }
}
```

### Stored Location

Results are saved to:
```
eval_results/
  eval_results_20251018_153045.json
  eval_results_20251018_163022.json
  ...
```

## Integration

### Programmatic Usage

```python
from pitstop.evals import EvalRunner, AIJudge

# Create runner
runner = EvalRunner(use_multi_judge=True)

# Evaluate a migration
result = await runner.evaluate_migration(
    source_file="mycode.cbl",
    source_language="COBOL",
    target_language="Python",
    legacy_code=cobol_code,
    modern_code=python_code,
    provider_used="anthropic",
    model_used="claude-3-5-sonnet",
    migration_time=5.2,
)

# Check results
if result.passed:
    print(f"Migration passed! Score: {result.overall_score:.1%}")
else:
    print(f"Migration failed. Score: {result.overall_score:.1%}")
    for cat, score in result.category_scores.items():
        if not score.passed:
            print(f"  Failed: {cat.value} ({score.score:.1%})")
```

### Custom Judges

```python
from pitstop.evals.judges import Judge

class MyCustomJudge(Judge):
    async def judge_functional(self, legacy_code, modern_code, test_results):
        # Your custom logic
        return 0.95

    async def judge_quality(self, modern_code, language):
        # Your custom logic
        return 0.88

    async def judge_equivalence(self, legacy_code, modern_code,
                                legacy_output, modern_output):
        # Your custom logic
        return 0.92

# Use custom judge
runner = EvalRunner(judge=MyCustomJudge())
```

## Benchmarks

### Expected Performance

**Single Judge (Anthropic Claude):**
- 5 tests: ~20 seconds
- Cost: ~$0.05

**Multi-Judge (3 AI judges):**
- 5 tests: ~60 seconds
- Cost: ~$0.15

### Quality Targets

Good PitStop migrations should achieve:
- Functional: ≥ 95%
- Quality: ≥ 85%
- Performance: ≥ 90%
- Security: 100%
- Maintainability: ≥ 80%
- **Overall: ≥ 90%**

## Continuous Evaluation

### CI/CD Integration

```yaml
# .github/workflows/evals.yml
name: Run Evals

on: [push, pull_request]

jobs:
  eval:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
      - run: pip install -r requirements.txt
      - run: python run_evals.py
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
```

### Regression Detection

Compare current results against baseline:

```bash
# Save baseline
python run_evals.py > baseline_results.json

# Compare against baseline
python run_evals.py --compare baseline_results.json
```

## Next Steps

1. **Add more test cases** - Cover edge cases, error handling
2. **Execution testing** - Actually run generated code in sandboxes
3. **Performance benchmarks** - Measure real execution times
4. **Security scanning** - Integrate with Bandit, Safety
5. **Custom metrics** - Domain-specific quality measures

---

**Questions?**
- Evals framework: `src/pitstop/evals/`
- Example usage: `run_evals.py`
- Test cases: `src/pitstop/evals/test_cases.py`
