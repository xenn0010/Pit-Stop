"""Configuration models for the migration orchestrator."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class WorkspaceConfig(BaseModel):
    """Settings describing the Daytona workspace environment."""

    name: str = Field(..., description="Human-friendly workspace identifier.")
    root_path: Path = Field(..., description="Root filesystem path mounted inside the sandbox.")
    storage_bucket: Path = Field(
        ...,
        description="Location for storing large ingestion artifacts, hashed snapshots, and telemetry.",
    )
    secrets_path: Optional[Path] = Field(
        None, description="Optional path to vault-mounted secrets within the sandbox."
    )

    @field_validator("root_path", "storage_bucket", "secrets_path", mode="before")
    @classmethod
    def _coerce_path(cls, value: Optional[str | Path]) -> Optional[Path]:
        if value is None or isinstance(value, Path):
            return value
        return Path(value)


class ProviderConfig(BaseModel):
    """Settings for LLM or tool providers used by agents."""

    provider_type: str = Field(..., description="Identifier for the provider implementation.")
    model: str = Field(..., description="Requested model name or capability profile.")
    api_key_env: Optional[str] = Field(
        None, description="Environment variable name storing the API key or token."
    )
    endpoint: Optional[str] = Field(
        None, description="Optional override for the provider API endpoint."
    )
    options: Dict[str, Any] = Field(
        default_factory=dict, description="Arbitrary provider-specific configuration."
    )

    def resolve_api_key(self) -> Optional[str]:
        if not self.api_key_env:
            return None
        return os.environ.get(self.api_key_env)


class AgentConfig(BaseModel):
    """Generic toggles for a single agent instance."""

    agent_type: str = Field(..., description="Unique key mapping to the agent implementation.")
    enabled: bool = Field(True, description="Master switch for enabling or disabling the agent.")
    max_retries: int = Field(3, ge=0, description="Retry budget for transient agent errors.")
    timeout_seconds: int = Field(
        900, ge=1, description="Maximum time the agent may run for a single work order."
    )
    metadata: Dict[str, str] = Field(default_factory=dict, description="Arbitrary agent metadata.")
    provider: Optional[ProviderConfig] = Field(
        default=None,
        description="Optional provider configuration enabling LLM-backed agent behavior.",
    )


class PhaseConfig(BaseModel):
    """Configuration for a migration phase handler."""

    phase_name: str
    agents: List[AgentConfig] = Field(default_factory=list)
    guardrails: Dict[str, str] = Field(
        default_factory=dict, description="Phase-specific guardrails and execution hints."
    )


class OrchestratorConfig(BaseModel):
    """Top-level orchestrator configuration."""

    workspace: WorkspaceConfig
    phases: List[PhaseConfig]
    telemetry_enabled: bool = True
    max_parallel_agents: int = Field(
        4,
        ge=1,
        description="Concurrency level for agent execution inside the Daytona sandbox.",
    )
    knowledge_store_url: Optional[str] = Field(
        None,
        description="Connection string for the knowledge graph or vector store containing system analysis.",
    )

    @classmethod
    def from_dict(cls, data: Dict) -> "OrchestratorConfig":
        """Instantiate configuration from a raw dictionary (e.g., parsed YAML/JSON)."""
        return cls.model_validate(data)
