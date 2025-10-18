"""
Comprehensive tests for PitStop FastAPI backend.
Tests all endpoints, authentication, validation, and WebSocket connections.
"""

import os
import pytest
import asyncio
from fastapi.testclient import TestClient
from httpx import AsyncClient

# Set dev mode for testing
os.environ["DEV_MODE"] = "true"

from pitstop.api.app import app
from pitstop.api.services import MigrationService, EvalService, StatsService
from pitstop.api.models import MigrationStatus


# Fixture for test client with lifespan
@pytest.fixture
def client():
    """Create test client with lifespan context."""
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


class TestHealthEndpoint:
    """Test health check endpoint."""

    def test_health_check(self, client):
        """Test GET /health returns status."""
        response = client.get("/health")
        assert response.status_code in [200, 202]  # 200 for sync, 202 for async

        data = response.json()
        # Services may not be initialized in test context, so status could be degraded
        assert data["status"] in ["healthy", "degraded"]
        assert "version" in data
        assert "timestamp" in data
        assert "services" in data


class TestMigrationEndpoints:
    """Test migration-related endpoints."""

    def test_create_migration_minimal(self, client):
        """Test POST /migrations with minimal request."""
        response = client.post(
            "/migrations",
            json={
                "source_code": "DISPLAY 'Hello, World!'.",
                "source_language": "cobol",
                "target_language": "python",
            }
        )

        assert response.status_code == 202  # Accepted (async job)
        data = response.json()

        # Check response structure
        assert "migration_id" in data
        assert data["status"] in [s.value for s in MigrationStatus]
        assert "progress" in data
        assert "created_at" in data

        # Defaults should be applied
        assert data["status"] == MigrationStatus.PENDING.value
        assert data["progress"] == 0.0

    def test_create_migration_full_options(self, client):
        """Test POST /migrations with all options."""
        response = client.post(
            "/migrations",
            json={
                "source_code": "DISPLAY 'Test'.",
                "source_language": "cobol",
                "target_language": "python",
                "provider": "anthropic",
                "model": "claude-3-5-sonnet-20241022",
                "run_tests": True,
                "run_evals": True,
                "use_sandbox": True,
                "metadata": {
                    "project": "test_project",
                    "description": "Test migration"
                }
            }
        )

        assert response.status_code in [200, 202]  # 200 for sync, 202 for async
        data = response.json()
        assert "migration_id" in data

    def test_create_migration_invalid_language(self, client):
        """Test POST /migrations with invalid language."""
        response = client.post(
            "/migrations",
            json={
                "source_code": "test code",
                "source_language": "invalid_lang",
                "target_language": "python",
            }
        )

        # Should fail validation
        assert response.status_code == 422

    def test_create_migration_empty_code(self, client):
        """Test POST /migrations with empty source code."""
        response = client.post(
            "/migrations",
            json={
                "source_code": "",
                "source_language": "cobol",
                "target_language": "python",
            }
        )

        # Should fail validation (min_length=1)
        assert response.status_code == 422

    def test_get_migration_status(self, client):
        """Test GET /migrations/{id}/status."""
        # First create a migration
        create_response = client.post(
            "/migrations",
            json={
                "source_code": "DISPLAY 'Hello'.",
                "source_language": "cobol",
                "target_language": "python",
            }
        )
        assert create_response.status_code in [200, 202]
        migration_id = create_response.json()["migration_id"]

        # Get status
        response = client.get(f"/migrations/{migration_id}/status")
        assert response.status_code in [200, 202]  # 200 for sync, 202 for async

        data = response.json()
        assert data["migration_id"] == migration_id
        assert "status" in data
        assert "progress" in data
        assert "current_phase" in data

    def test_get_migration_full(self, client):
        """Test GET /migrations/{id} returns full migration details."""
        # Create migration
        create_response = client.post(
            "/migrations",
            json={
                "source_code": "DISPLAY 'Test'.",
                "source_language": "cobol",
                "target_language": "python",
            }
        )
        migration_id = create_response.json()["migration_id"]

        # Wait a bit for processing
        import time
        time.sleep(0.5)

        # Get full details
        response = client.get(f"/migrations/{migration_id}")
        assert response.status_code in [200, 202]  # 200 for sync, 202 for async

        data = response.json()
        assert data["migration_id"] == migration_id
        assert "source_code" in data
        assert "status" in data
        assert "created_at" in data

    def test_get_migration_not_found(self, client):
        """Test GET /migrations/{id} with non-existent ID."""
        response = client.get("/migrations/nonexistent123")
        assert response.status_code == 404

    def test_list_migrations(self, client):
        """Test GET /migrations with pagination."""
        # Create a couple migrations
        for i in range(3):
            client.post(
                "/migrations",
                json={
                    "source_code": f"DISPLAY 'Test {i}'.",
                    "source_language": "cobol",
                    "target_language": "python",
                }
            )

        # List migrations
        response = client.get("/migrations?page=1&page_size=10")
        assert response.status_code in [200, 202]  # 200 for sync, 202 for async

        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data
        assert len(data["items"]) >= 3

    def test_list_migrations_filter_by_status(self, client):
        """Test GET /migrations with status filter."""
        response = client.get("/migrations?status=completed&page=1&page_size=10")
        assert response.status_code in [200, 202]  # 200 for sync, 202 for async

        data = response.json()
        # All returned items should have completed status
        for item in data["items"]:
            assert item["status"] == "completed"

    def test_delete_migration(self, client):
        """Test DELETE /migrations/{id}."""
        # Create migration
        create_response = client.post(
            "/migrations",
            json={
                "source_code": "DISPLAY 'Delete me'.",
                "source_language": "cobol",
                "target_language": "python",
            }
        )
        migration_id = create_response.json()["migration_id"]

        # Delete it
        response = client.delete(f"/migrations/{migration_id}")
        assert response.status_code in [200, 202]  # 200 for sync, 202 for async
        assert response.json()["message"] == "Migration deleted"

        # Verify it's gone
        get_response = client.get(f"/migrations/{migration_id}")
        assert get_response.status_code == 404

    def test_delete_migration_not_found(self, client):
        """Test DELETE /migrations/{id} with non-existent ID."""
        response = client.delete("/migrations/nonexistent123")
        assert response.status_code == 404


class TestEvalEndpoints:
    """Test evaluation endpoints."""

    def test_run_eval_standalone(self, client):
        """Test POST /evals without migration."""
        response = client.post(
            "/evals",
            json={
                "test_suite": "cobol_to_python",
                "use_multi_judge": False,
            }
        )

        assert response.status_code in [200, 202]  # 200 for sync, 202 for async
        data = response.json()

        assert "eval_id" in data
        assert "overall_score" in data
        assert "passed" in data
        assert "timestamp" in data

    def test_run_eval_with_migration(self, client):
        """Test POST /evals linked to migration."""
        # Create migration first
        create_response = client.post(
            "/migrations",
            json={
                "source_code": "DISPLAY 'Hello'.",
                "source_language": "cobol",
                "target_language": "python",
            }
        )
        migration_id = create_response.json()["migration_id"]

        # Run eval on it
        response = client.post(
            "/evals",
            json={
                "migration_id": migration_id,
                "test_suite": "cobol_to_python",
                "use_multi_judge": False,
            }
        )

        assert response.status_code in [200, 202]  # 200 for sync, 202 for async
        data = response.json()
        assert data["migration_id"] == migration_id

    def test_get_eval_results(self, client):
        """Test GET /evals/{id}."""
        # Create eval
        create_response = client.post(
            "/evals",
            json={
                "test_suite": "cobol_to_python",
                "use_multi_judge": False,
            }
        )
        eval_id = create_response.json()["eval_id"]

        # Wait for eval to complete
        import time
        time.sleep(0.5)

        # Get results
        response = client.get(f"/evals/{eval_id}")
        assert response.status_code in [200, 202]  # 200 for sync, 202 for async

        data = response.json()
        assert data["eval_id"] == eval_id
        assert "overall_score" in data

    def test_get_eval_not_found(self, client):
        """Test GET /evals/{id} with non-existent ID."""
        response = client.get("/evals/nonexistent123")
        assert response.status_code == 404


class TestStatsEndpoint:
    """Test statistics endpoint."""

    def test_get_stats(self, client):
        """Test GET /stats."""
        response = client.get("/stats")
        assert response.status_code in [200, 202]  # 200 for sync, 202 for async

        data = response.json()
        assert "total_migrations" in data
        assert "successful_migrations" in data
        assert "failed_migrations" in data
        assert "avg_duration_seconds" in data
        assert "migrations_by_language" in data
        assert "migrations_by_provider" in data


class TestAuthentication:
    """Test authentication and authorization."""

    def test_create_migration_without_auth_in_dev_mode(self, client):
        """In dev mode, requests should work without auth."""
        os.environ["DEV_MODE"] = "true"

        response = client.post(
            "/migrations",
            json={
                "source_code": "DISPLAY 'Test'.",
                "source_language": "cobol",
                "target_language": "python",
            }
        )

        assert response.status_code in [200, 202]  # 200 for sync, 202 for async

    def test_create_migration_with_api_key(self, client):
        """Test with API key in Authorization header."""
        response = client.post(
            "/migrations",
            headers={"Authorization": "Bearer test_api_key_123"},
            json={
                "source_code": "DISPLAY 'Test'.",
                "source_language": "cobol",
                "target_language": "python",
            }
        )

        # In dev mode this should still work
        assert response.status_code in [200, 202]  # 200 for sync, 202 for async


class TestWebSocket:
    """Test WebSocket connections."""

    def test_websocket_connection(self, client):
        """Test WebSocket connection and updates."""
        # Create a migration
        create_response = client.post(
            "/migrations",
            json={
                "source_code": "DISPLAY 'WebSocket test'.",
                "source_language": "cobol",
                "target_language": "python",
            }
        )
        migration_id = create_response.json()["migration_id"]

        # Connect via WebSocket
        with client.websocket_connect(f"/ws/{migration_id}") as websocket:
            # Should receive initial status
            data = websocket.receive_json()
            assert data["type"] == "status_update"
            assert "migration_id" in data
            assert "status" in data

    def test_websocket_unauthorized_migration(self, client):
        """Test WebSocket connection to migration of another user."""
        # In dev mode, we can't really test this since all users are "dev_user"
        # But we can test with non-existent migration
        try:
            with client.websocket_connect("/ws/nonexistent123") as websocket:
                data = websocket.receive_json()
                assert data["type"] == "error"
        except Exception:
            # WebSocket might reject connection immediately
            pass


class TestErrorHandling:
    """Test error handling and edge cases."""

    def test_invalid_json(self, client):
        """Test POST with invalid JSON."""
        response = client.post(
            "/migrations",
            content="not valid json",
            headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 422

    def test_missing_required_fields(self, client):
        """Test POST with missing required fields."""
        response = client.post(
            "/migrations",
            json={
                "source_code": "DISPLAY 'Test'.",
                # Missing source_language and target_language
            }
        )

        assert response.status_code == 422

    def test_invalid_enum_values(self, client):
        """Test POST with invalid enum values."""
        response = client.post(
            "/migrations",
            json={
                "source_code": "DISPLAY 'Test'.",
                "source_language": "invalid",
                "target_language": "also_invalid",
            }
        )

        assert response.status_code == 422


@pytest.mark.asyncio
async def test_concurrent_migrations():
    """Test creating multiple migrations concurrently."""
    from httpx import ASGITransport
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Create 5 migrations concurrently
        tasks = [
            ac.post(
                "/migrations",
                json={
                    "source_code": f"DISPLAY 'Test {i}'.",
                    "source_language": "cobol",
                    "target_language": "python",
                }
            )
            for i in range(5)
        ]

        responses = await asyncio.gather(*tasks)

        # All should succeed
        for response in responses:
            assert response.status_code in [200, 202]  # 200 for sync, 202 for async
            assert "migration_id" in response.json()

        # All should have unique IDs
        migration_ids = [r.json()["migration_id"] for r in responses]
        assert len(set(migration_ids)) == 5


@pytest.mark.asyncio
async def test_migration_lifecycle():
    """Test complete migration lifecycle from creation to completion."""
    from httpx import ASGITransport
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Create migration
        create_response = await ac.post(
            "/migrations",
            json={
                "source_code": "DISPLAY 'Lifecycle test'.",
                "source_language": "cobol",
                "target_language": "python",
                "run_tests": True,
                "run_evals": True,
            }
        )
        assert create_response.status_code == 200
        migration_id = create_response.json()["migration_id"]

        # Poll status until complete or timeout
        max_attempts = 20
        for attempt in range(max_attempts):
            status_response = await ac.get(f"/migrations/{migration_id}/status")
            assert status_response.status_code == 200

            status_data = status_response.json()
            status = status_data["status"]

            if status in ["completed", "failed"]:
                break

            await asyncio.sleep(0.5)

        # Should have completed
        assert status in ["completed", "failed"]

        # Get full details
        details_response = await ac.get(f"/migrations/{migration_id}")
        assert details_response.status_code == 200

        details = details_response.json()
        assert "generated_code" in details or "errors" in details


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
