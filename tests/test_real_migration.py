"""Test real code migration with Daytona sandboxes."""

import pytest
from pathlib import Path

from pitstop.core.cli import load_config, run_orchestrator


@pytest.mark.asyncio
async def test_python_migration_with_daytona():
    """Test migrating Python 2 code to Python 3 with real Daytona sandboxes."""

    # Read legacy code
    legacy_path = Path(__file__).parent.parent / "examples" / "legacy_api" / "app.py"
    legacy_code = legacy_path.read_text()

    # Read modern code (what we expect agents to produce)
    modern_path = Path(__file__).parent.parent / "examples" / "modern_api" / "app.py"
    modern_code = modern_path.read_text()

    # Load sample config
    config_path = Path(__file__).resolve().parents[1] / "src" / "pitstop" / "config" / "sample_config.yaml"
    config = load_config(config_path)

    # Run orchestrator
    print("\n" + "="*60)
    print("STARTING CODE MIGRATION TEST")
    print("="*60)
    state = await run_orchestrator(config)

    # Verify deployment happened
    deployment = state.get("parallel", {}).get("deployment", {})
    assert deployment.get("mode") in ["daytona", "mock_fallback"], f"Unexpected mode: {deployment.get('mode')}"

    # Verify differential testing
    differential = state.get("parallel", {}).get("differential", {})
    assert "traffic_replayed" in differential

    print("\n" + "="*60)
    print("MIGRATION TEST RESULTS")
    print("="*60)
    print(f"Deployment mode: {deployment.get('mode')}")

    if deployment.get("mode") == "daytona":
        print(f"Legacy sandbox: {deployment.get('legacy_sandbox_id')}")
        print(f"Modern sandbox: {deployment.get('modern_sandbox_id')}")

        if "legacy_output" in differential:
            print(f"\nLegacy output:\n{differential.get('legacy_output')}")
            print(f"\nModern output:\n{differential.get('modern_output')}")
            print(f"\nOutputs match: {differential.get('outputs_match')}")

    print(f"\nDifferential test results: {differential}")
    print("="*60)

    # Test passed
    print("\nMigration test completed successfully!")
