# PitStop Backend Architecture

## Phase Pipeline

1. **Intake & Snapshot**  
   - `SnapshotAgent` connects to legacy SCM/DB endpoints and stores signed tarballs and manifests inside the Daytona workspace object store.  
   - Artifacts are published to the orchestrator state under `artifacts` for downstream phases.

2. **Analysis & Knowledge Graph**  
   - `StaticAnalysisAgent` and `RuntimeProbeAgent` populate `analysis.static` and `analysis.runtime` maps.  
   - Outputs feed prompt grounding, risk scoring, and knowledge graph export jobs.

3. **Target Blueprint & Planning**  
   - `ArchitecturePlannerAgent` synthesizes modernization blueprints (service decomposition, stack selection, migration strategy).  
   - `TaskAllocatorAgent` converts blueprints into granular work orders for coding agents.

4. **Rewrite & Verification**  
   - `ModernizationCoderAgent` drafts modern code modules, attaches generated test scaffolding, and publishes artifacts under `rewrite.drafts`.  
   - `VerificationAgent` runs lint, unit, and integration suites; results gate promotion to parallel validation.

5. **Parallel Deployment & Feedback**  
   - `DeploymentAgent` provisions dual environments (legacy + modern) in Daytona; toggles feature flags for shadow mode.  
   - `DifferentialTesterAgent` replays traffic and records performance deltas, feeding telemetry into the orchestrator's shared state.

## Core Components

- **Orchestrator (`pitstop.core.orchestrator`)**  
  Loads `OrchestratorConfig`, wires configured phases, and emits lifecycle events through an in-memory async message bus.

- **Runtime Context (`pitstop.core.runtime`)**  
  Maintains shared state across phases, exposes a message bus for agent communication, and handles telemetry emission.

- **Agent Registry (`pitstop.agents.registry`)**  
  Maps logical agent identifiers (e.g., `analysis.static`) to concrete implementations. Supports dotted-path overrides for custom agents.

- **Configuration (`pitstop.core.config`)**  
  Pydantic models describing workspace parameters, phases, agent options, and provider bindings. Ships with `sample_config.yaml` as a starting point.

- **Provider Abstraction (`pitstop.providers`)**  
  Normalizes LLM access across OpenAI, Anthropic, Gemini (and custom dotted-path providers). `ProviderConfig` pulls API keys from env vars and hands agents a typed `LLMProvider`.

- **CLI (`pitstop.core.cli`)**  
  Provides `python -m pitstop.core.cli run --config <path>` entry point to execute the pipeline end-to-end inside a Daytona workspace.

## Testing Strategy

- `tests/test_orchestrator.py` validates that the sample configuration traverses all phases and produces rewrite artifacts.  
- Future work: add contract-test fixtures, fuzz harness stubs (`src/pitstop/testing/`), and integration tests that mock SCM connectors.

## Next Steps

1. Implement real connectors for legacy SCM/DB exports and wire them into `SnapshotAgent`.  
2. Replace placeholder analysis/coding logic with LLM-backed agents, backed by prompt templates and retrieval sources.  
3. Expand `testing` module with unit test generation utilities, traffic replay harness, and Daytona CI integration.  
4. Add persistence layer (SQLModel + SQLite/PostgreSQL) for knowledge graph exports and telemetry auditing.  
5. Introduce REST/gRPC interface (FastAPI) for triggering orchestrations and monitoring progress.  
6. Harden message bus and agent execution model to support configurable concurrency and failure isolation.
