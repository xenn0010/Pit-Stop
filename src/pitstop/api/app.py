"""
FastAPI application for PitStop.
"""

import os
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Dict, List
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from pitstop.api.models import (
    MigrationCreateRequest,
    MigrationStatusResponse,
    MigrationResultResponse,
    EvalRunRequest,
    EvalResultResponse,
    HealthResponse,
    ErrorResponse,
    StatsResponse,
    PaginatedResponse,
    MigrationStatus,
)
from pitstop.api.dependencies import get_current_user, get_db
from pitstop.api.services import MigrationService, EvalService, StatsService
from pitstop.api.websocket import WSConnectionManager
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)

# Global state
migration_service: MigrationService = None
eval_service: EvalService = None
stats_service: StatsService = None
ws_manager: WSConnectionManager = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global migration_service, eval_service, stats_service, ws_manager

    logger.info("api_starting")

    # Initialize services
    migration_service = MigrationService()
    eval_service = EvalService()
    stats_service = StatsService()
    ws_manager = WSConnectionManager()

    logger.info("api_started")

    yield

    # Cleanup
    logger.info("api_stopping")
    # Close any open connections
    logger.info("api_stopped")


def create_app() -> FastAPI:
    """Create FastAPI application."""

    app = FastAPI(
        title="PitStop API",
        description="AI-powered legacy code migration service",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Exception handlers
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request, exc):
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                error=exc.detail,
                code=str(exc.status_code),
            ).model_dump(mode="json"),
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request, exc):
        logger.error("unhandled_exception", error=str(exc), exc_info=True)
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                error="Internal server error",
                detail=str(exc) if os.getenv("DEBUG") else None,
                code="500",
            ).model_dump(mode="json"),
        )

    # Routes
    @app.get("/", tags=["health"])
    async def root():
        """Root endpoint."""
        return {"message": "PitStop API", "version": "1.0.0", "docs": "/docs"}

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    async def health_check():
        """Health check endpoint."""
        # Check AI providers
        providers = {}
        for provider in ["anthropic", "openai", "gemini"]:
            key = os.getenv(f"{provider.upper()}_API_KEY")
            providers[provider] = bool(key)

        # Check services
        services = {
            "migrations": migration_service is not None,
            "evals": eval_service is not None,
            "stats": stats_service is not None,
        }

        return HealthResponse(
            status="healthy" if all(services.values()) else "degraded",
            version="1.0.0",
            timestamp=datetime.utcnow(),
            services=services,
            providers=providers,
        )

    # Migration endpoints
    @app.post(
        "/migrations",
        response_model=MigrationStatusResponse,
        status_code=202,
        tags=["migrations"],
    )
    async def create_migration(
        request: MigrationCreateRequest,
        user=Depends(get_current_user),
    ):
        """Create a new migration job."""
        logger.info("migration_create_request", user=user)

        migration = await migration_service.create_migration(
            source_code=request.source_code,
            source_language=request.source_language.value,
            target_language=request.target_language.value,
            provider=request.provider.value if request.provider else None,
            model=request.model,
            run_tests=request.run_tests,
            run_evals=request.run_evals,
            use_sandbox=request.use_sandbox,
            user_id=user,
            metadata=request.metadata,
        )

        return MigrationStatusResponse(
            migration_id=migration["id"],
            status=MigrationStatus(migration["status"]),
            progress=migration.get("progress", 0.0),
            current_phase=migration.get("phase"),
            message="Migration job created",
            created_at=migration["created_at"],
            updated_at=migration["updated_at"],
        )

    @app.get(
        "/migrations/{migration_id}",
        response_model=MigrationResultResponse,
        tags=["migrations"],
    )
    async def get_migration(
        migration_id: str,
        user=Depends(get_current_user),
    ):
        """Get migration result."""
        migration = await migration_service.get_migration(migration_id, user)

        if not migration:
            raise HTTPException(status_code=404, detail="Migration not found")

        return MigrationResultResponse(**migration)

    @app.get(
        "/migrations/{migration_id}/status",
        response_model=MigrationStatusResponse,
        tags=["migrations"],
    )
    async def get_migration_status(
        migration_id: str,
        user=Depends(get_current_user),
    ):
        """Get migration status."""
        status = await migration_service.get_migration_status(migration_id, user)

        if not status:
            raise HTTPException(status_code=404, detail="Migration not found")

        return MigrationStatusResponse(**status)

    @app.get(
        "/migrations",
        response_model=PaginatedResponse,
        tags=["migrations"],
    )
    async def list_migrations(
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
        status: MigrationStatus = None,
        user=Depends(get_current_user),
    ):
        """List user's migrations."""
        result = await migration_service.list_migrations(
            user=user,
            page=page,
            page_size=page_size,
            status=status.value if status else None,
        )

        return PaginatedResponse(**result)

    @app.delete(
        "/migrations/{migration_id}",
        status_code=204,
        tags=["migrations"],
    )
    async def delete_migration(
        migration_id: str,
        user=Depends(get_current_user),
    ):
        """Delete a migration."""
        await migration_service.delete_migration(migration_id, user)
        return None

    # Evaluation endpoints
    @app.post(
        "/evals",
        response_model=EvalResultResponse,
        status_code=202,
        tags=["evals"],
    )
    async def run_eval(
        request: EvalRunRequest,
        user=Depends(get_current_user),
    ):
        """Run evaluation."""
        result = await eval_service.run_eval(
            migration_id=request.migration_id,
            test_suite=request.test_suite,
            use_multi_judge=request.use_multi_judge,
            user_id=user,
        )

        return EvalResultResponse(**result)

    @app.get(
        "/evals/{eval_id}",
        response_model=EvalResultResponse,
        tags=["evals"],
    )
    async def get_eval(
        eval_id: str,
        user=Depends(get_current_user),
    ):
        """Get evaluation result."""
        result = await eval_service.get_eval(eval_id, user)

        if not result:
            raise HTTPException(status_code=404, detail="Eval not found")

        return EvalResultResponse(**result)

    # Stats endpoints
    @app.get(
        "/stats",
        response_model=StatsResponse,
        tags=["stats"],
    )
    async def get_stats(user=Depends(get_current_user)):
        """Get system statistics."""
        stats = await stats_service.get_stats(user)
        return StatsResponse(**stats)

    # WebSocket endpoint
    @app.websocket("/ws/{migration_id}")
    async def websocket_endpoint(
        websocket: WebSocket,
        migration_id: str,
    ):
        """WebSocket for real-time migration updates."""
        await ws_manager.connect(websocket, migration_id)

        try:
            while True:
                # Keep connection alive and receive any client messages
                data = await websocket.receive_text()
                # Echo back for now (can add commands later)
                await websocket.send_text(f"Received: {data}")

        except WebSocketDisconnect:
            ws_manager.disconnect(websocket, migration_id)
            logger.info("ws_disconnected", migration_id=migration_id)

    return app


# Create app instance
app = create_app()
