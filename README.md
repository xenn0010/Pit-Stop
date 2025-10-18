# PitStop - AI-Powered Legacy Migration Platform

PitStop is a multi-agent AI orchestration system that automates legacy code migration. It analyzes legacy codebases, generates modern equivalents, and validates functional parity using isolated Daytona sandboxes.

**Migrate COBOL -> Python | Java Monoliths -> Microservices | Legacy -> Modern**

## Repository Layout

- `src/pitstop/core/` - shared primitives, messaging, runtime context.
- `src/pitstop/agents/` - specialized AI agents (analysis, planner, coder, verifier, deployment).
- `src/pitstop/phases/` - orchestration logic for the five migration phases.
- `src/pitstop/testing/` - automated testing harness builders for unit, integration, edge, and performance suites.
- `src/pitstop/config/` - configuration schemas, environment profiles, and Daytona workspace recipes.
- `src/pitstop/providers/` - LLM provider abstractions (OpenAI, Anthropic, Gemini) and registry.
- `src/pitstop/utils/` - helper utilities for logging, storage, and telemetry.
- `tests/` - initial smoke tests for the orchestrator and phase wiring.
- `docs/` - architecture notes and design roadmaps.

## Quick Start

```bash
# Install PitStop
pip install -e .[dev]

# Configure API keys in .env
OPENAI_API_KEY=your-key
ANTHROPIC_API_KEY=your-key
GEMINI_API_KEY=your-key
DAYTONA_API_KEY=your-key

# Run tests
pytest

# Start a migration
python -m pitstop.core.cli run --config sample_config.yaml
```

## Environment

Populate `.env` with workspace paths and provider credentials (OpenAI, Anthropic, Gemini). The sample configuration expects OpenAI `o3`, Anthropic `claude-haiku-4-5-2025100`, and Gemini `gemini-2.0-flash`; swap models as needed for your tenancy. Load variables with `export $(grep -v '^#' .env | xargs)` before running the orchestrator in the sandbox.

## Roadmap

- Expand agent registry with production LLM integrations and tool augmentation.
- Wire Daytona workspace provisioning, secrets, and storage connectors.
- Implement ingestion connectors for common legacy SCM systems.
- Add regression harness that mirrors traffic between legacy and modern stacks.
