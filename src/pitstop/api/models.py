"""
API data models (Request/Response schemas).
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, field_validator


class MigrationStatus(str, Enum):
    """Migration job status."""
    PENDING = "pending"
    ANALYZING = "analyzing"
    PLANNING = "planning"
    GENERATING = "generating"
    TESTING = "testing"
    COMPLETED = "completed"
    FAILED = "failed"


class SourceLanguage(str, Enum):
    """Supported source languages."""
    COBOL = "cobol"
    FORTRAN = "fortran"
    RPG = "rpg"
    PL1 = "pl1"


class TargetLanguage(str, Enum):
    """Supported target languages."""
    PYTHON = "python"
    JAVA = "java"
    CSHARP = "csharp"
    JAVASCRIPT = "javascript"


class AIProvider(str, Enum):
    """AI providers."""
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GEMINI = "gemini"


# Request Models

class MigrationCreateRequest(BaseModel):
    """Request to create a new migration job."""

    source_code: str = Field(..., min_length=1, description="Legacy source code")
    source_language: SourceLanguage = Field(..., description="Source language")
    target_language: TargetLanguage = Field(..., description="Target language")

    provider: Optional[AIProvider] = Field(None, description="Preferred AI provider")
    model: Optional[str] = Field(None, description="Specific model to use")

    run_tests: bool = Field(True, description="Run automated tests")
    run_evals: bool = Field(True, description="Run quality evaluations")
    use_sandbox: bool = Field(True, description="Use Daytona sandboxes")

    metadata: Dict[str, Any] = Field(default_factory=dict, description="Custom metadata")

    @field_validator("source_code")
    @classmethod
    def validate_source_code(cls, v):
        if len(v) > 1_000_000:  # 1MB limit
            raise ValueError("Source code too large (max 1MB)")
        return v


class EvalRunRequest(BaseModel):
    """Request to run evaluations."""

    migration_id: Optional[str] = Field(None, description="Migration to evaluate")
    test_suite: str = Field("cobol_to_python", description="Test suite name")
    use_multi_judge: bool = Field(True, description="Use multiple AI judges")


# Response Models

class MigrationStatusResponse(BaseModel):
    """Current status of a migration."""

    migration_id: str
    status: MigrationStatus
    progress: float = Field(ge=0.0, le=1.0, description="Progress 0-1")

    current_phase: Optional[str] = None
    message: Optional[str] = None

    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None

    error: Optional[str] = None


class MigrationResultResponse(BaseModel):
    """Complete migration result."""

    migration_id: str
    status: MigrationStatus

    source_language: SourceLanguage
    target_language: TargetLanguage
    provider_used: str
    model_used: str

    source_code: str
    generated_code: Optional[str] = None

    analysis: Optional[Dict[str, Any]] = None
    eval_results: Optional[Dict[str, Any]] = None

    duration_seconds: float
    created_at: datetime
    completed_at: Optional[datetime] = None

    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class EvalResultResponse(BaseModel):
    """Evaluation result."""

    eval_id: str
    migration_id: Optional[str] = None

    overall_score: float = Field(ge=0.0, le=1.0)
    passed: bool

    category_scores: Dict[str, Any]

    duration_seconds: float
    timestamp: datetime


class HealthResponse(BaseModel):
    """API health status."""

    status: str = "healthy"
    version: str
    timestamp: datetime

    services: Dict[str, bool] = Field(default_factory=dict)

    providers: Dict[str, bool] = Field(
        default_factory=lambda: {
            "anthropic": False,
            "openai": False,
            "gemini": False,
        }
    )


class ErrorResponse(BaseModel):
    """Error response."""

    error: str
    detail: Optional[str] = None
    code: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PaginatedResponse(BaseModel):
    """Paginated list response."""

    items: List[Any]
    total: int
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)
    has_next: bool
    has_prev: bool


class StatsResponse(BaseModel):
    """System statistics."""

    total_migrations: int
    successful_migrations: int
    failed_migrations: int

    avg_duration_seconds: float
    avg_eval_score: float

    migrations_by_language: Dict[str, int]
    migrations_by_provider: Dict[str, int]

    timestamp: datetime


# WebSocket Models

class WSMessage(BaseModel):
    """WebSocket message."""

    type: str
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class WSProgressUpdate(BaseModel):
    """Progress update via WebSocket."""

    migration_id: str
    status: MigrationStatus
    progress: float
    phase: str
    message: Optional[str] = None
