"""
Business logic services for API.
"""

import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any
from uuid import uuid4

from pitstop.api.models import MigrationStatus
from pitstop.evals.runner import EvalRunner
from pitstop.evals.test_cases import get_test_suite
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


class MigrationService:
    """Service for managing migrations."""

    def __init__(self):
        # In-memory storage (replace with database in production)
        self.migrations: Dict[str, Dict[str, Any]] = {}
        logger.info("migration_service_initialized")

    async def create_migration(
        self,
        source_code: str,
        source_language: str,
        target_language: str,
        provider: Optional[str],
        model: Optional[str],
        run_tests: bool,
        run_evals: bool,
        use_sandbox: bool,
        user_id: str,
        metadata: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Create a new migration job."""
        migration_id = str(uuid4())[:8]

        migration = {
            "id": migration_id,
            "user_id": user_id,
            "status": MigrationStatus.PENDING.value,
            "progress": 0.0,
            "phase": None,
            "source_code": source_code,
            "source_language": source_language,
            "target_language": target_language,
            "provider": provider or "anthropic",
            "model": model or "claude-3-5-sonnet-20241022",
            "run_tests": run_tests,
            "run_evals": run_evals,
            "use_sandbox": use_sandbox,
            "metadata": metadata,
            "generated_code": None,
            "analysis": None,
            "eval_results": None,
            "errors": [],
            "warnings": [],
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "completed_at": None,
            "duration_seconds": 0.0,
        }

        self.migrations[migration_id] = migration

        # Start migration in background
        asyncio.create_task(self._run_migration(migration_id))

        logger.info("migration_created", migration_id=migration_id, user=user_id)

        return migration

    async def _run_migration(self, migration_id: str):
        """Run migration (background task)."""
        import time

        migration = self.migrations[migration_id]
        start_time = time.time()

        try:
            # Update status
            migration["status"] = MigrationStatus.ANALYZING.value
            migration["progress"] = 0.2
            migration["phase"] = "analysis"
            migration["updated_at"] = datetime.utcnow()

            await asyncio.sleep(1)  # Simulate analysis

            # Update status
            migration["status"] = MigrationStatus.PLANNING.value
            migration["progress"] = 0.4
            migration["phase"] = "planning"
            migration["updated_at"] = datetime.utcnow()

            await asyncio.sleep(1)  # Simulate planning

            # Update status
            migration["status"] = MigrationStatus.GENERATING.value
            migration["progress"] = 0.6
            migration["phase"] = "generation"
            migration["updated_at"] = datetime.utcnow()

            # Run actual migration using AI
            from pitstop.core.config import ProviderConfig

            provider_type = migration["provider"]
            model = migration["model"]

            config = ProviderConfig(
                provider_type=provider_type,
                model=model,
                api_key_env=f"{provider_type.upper()}_API_KEY",
            )

            if provider_type == "anthropic":
                from pitstop.providers.anthropic import AnthropicProvider
                provider = AnthropicProvider(config)
            elif provider_type == "openai":
                from pitstop.providers.openai import OpenAIProvider
                provider = OpenAIProvider(config)
            elif provider_type == "gemini":
                from pitstop.providers.gemini import GeminiProvider
                provider = GeminiProvider(config)
            else:
                raise ValueError(f"Unknown provider: {provider_type}")

            prompt = f"""Transform this {migration['source_language'].upper()} code to {migration['target_language'].capitalize()}:

{migration['source_code']}

Provide ONLY the {migration['target_language']} code, no explanations."""

            generated_code = await provider.complete(prompt, temperature=0.0, max_tokens=2000)
            migration["generated_code"] = generated_code

            # Update status
            migration["status"] = MigrationStatus.TESTING.value
            migration["progress"] = 0.8
            migration["phase"] = "testing"
            migration["updated_at"] = datetime.utcnow()

            await asyncio.sleep(0.5)  # Simulate testing

            # Run evals if requested
            if migration["run_evals"]:
                migration["progress"] = 0.9
                migration["phase"] = "evaluation"
                # Note: Eval results stored separately
                logger.info("migration_evals_skipped", migration_id=migration_id)

            # Complete
            migration["status"] = MigrationStatus.COMPLETED.value
            migration["progress"] = 1.0
            migration["phase"] = "completed"
            migration["updated_at"] = datetime.utcnow()
            migration["completed_at"] = datetime.utcnow()
            migration["duration_seconds"] = time.time() - start_time

            logger.info(
                "migration_completed",
                migration_id=migration_id,
                duration=migration["duration_seconds"],
            )

        except Exception as e:
            migration["status"] = MigrationStatus.FAILED.value
            migration["errors"].append(str(e))
            migration["updated_at"] = datetime.utcnow()
            migration["completed_at"] = datetime.utcnow()
            migration["duration_seconds"] = time.time() - start_time

            logger.error("migration_failed", migration_id=migration_id, error=str(e))

    async def get_migration(self, migration_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get migration by ID."""
        migration = self.migrations.get(migration_id)

        if not migration or migration["user_id"] != user_id:
            return None

        return migration

    async def get_migration_status(
        self, migration_id: str, user_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get migration status."""
        migration = await self.get_migration(migration_id, user_id)

        if not migration:
            return None

        return {
            "migration_id": migration["id"],
            "status": migration["status"],
            "progress": migration["progress"],
            "current_phase": migration["phase"],
            "message": None,
            "created_at": migration["created_at"],
            "updated_at": migration["updated_at"],
            "completed_at": migration.get("completed_at"),
            "error": migration["errors"][0] if migration["errors"] else None,
        }

    async def list_migrations(
        self,
        user: str,
        page: int,
        page_size: int,
        status: Optional[str] = None,
    ) -> Dict[str, Any]:
        """List user's migrations."""
        # Filter by user
        user_migrations = [m for m in self.migrations.values() if m["user_id"] == user]

        # Filter by status
        if status:
            user_migrations = [m for m in user_migrations if m["status"] == status]

        # Sort by created_at desc
        user_migrations.sort(key=lambda x: x["created_at"], reverse=True)

        # Paginate
        total = len(user_migrations)
        start = (page - 1) * page_size
        end = start + page_size

        items = user_migrations[start:end]

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "has_next": end < total,
            "has_prev": page > 1,
        }

    async def delete_migration(self, migration_id: str, user_id: str):
        """Delete a migration."""
        migration = self.migrations.get(migration_id)

        if not migration or migration["user_id"] != user_id:
            raise ValueError("Migration not found")

        del self.migrations[migration_id]
        logger.info("migration_deleted", migration_id=migration_id)


class EvalService:
    """Service for managing evaluations."""

    def __init__(self):
        self.evals: Dict[str, Dict[str, Any]] = {}
        logger.info("eval_service_initialized")

    async def run_eval(
        self,
        migration_id: Optional[str],
        test_suite: str,
        use_multi_judge: bool,
        user_id: str,
    ) -> Dict[str, Any]:
        """Run evaluation."""
        eval_id = str(uuid4())[:8]

        # Create eval record
        eval_record = {
            "eval_id": eval_id,
            "migration_id": migration_id,
            "user_id": user_id,
            "overall_score": 0.0,
            "passed": False,
            "category_scores": {},
            "duration_seconds": 0.0,
            "timestamp": datetime.utcnow(),
        }

        self.evals[eval_id] = eval_record

        # Run eval in background
        asyncio.create_task(self._run_eval(eval_id, test_suite, use_multi_judge))

        logger.info("eval_created", eval_id=eval_id, user=user_id)

        return eval_record

    async def _run_eval(self, eval_id: str, test_suite: str, use_multi_judge: bool):
        """Run evaluation (background task)."""
        # Mock for now - would integrate with actual eval system
        import time

        start = time.time()

        try:
            # Simulate eval
            await asyncio.sleep(3)

            # Update with results
            self.evals[eval_id]["overall_score"] = 0.85
            self.evals[eval_id]["passed"] = True
            self.evals[eval_id]["category_scores"] = {
                "functional": 0.90,
                "quality": 0.85,
                "performance": 0.95,
                "security": 1.0,
                "maintainability": 0.75,
            }
            self.evals[eval_id]["duration_seconds"] = time.time() - start

            logger.info("eval_completed", eval_id=eval_id)

        except Exception as e:
            logger.error("eval_failed", eval_id=eval_id, error=str(e))

    async def get_eval(self, eval_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get eval by ID."""
        eval_record = self.evals.get(eval_id)

        if not eval_record or eval_record["user_id"] != user_id:
            return None

        return eval_record


class StatsService:
    """Service for system statistics."""

    def __init__(self):
        logger.info("stats_service_initialized")

    async def get_stats(self, user_id: str) -> Dict[str, Any]:
        """Get user statistics."""
        # Mock stats for now
        return {
            "total_migrations": 10,
            "successful_migrations": 8,
            "failed_migrations": 2,
            "avg_duration_seconds": 15.5,
            "avg_eval_score": 0.87,
            "migrations_by_language": {
                "cobol_to_python": 7,
                "fortran_to_python": 3,
            },
            "migrations_by_provider": {
                "anthropic": 6,
                "openai": 3,
                "gemini": 1,
            },
            "timestamp": datetime.utcnow(),
        }
