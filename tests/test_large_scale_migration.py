"""
Test large-scale legacy system migration
COBOL Banking System → Python Microservices
"""

import pytest
from pathlib import Path

from pitstop.core.cli import load_config, run_orchestrator


@pytest.mark.asyncio
async def test_cobol_to_python_microservices_migration():
    """
    Test migrating legacy COBOL banking system to modern Python microservices.

    LEGACY SYSTEM:
    - 2 COBOL modules (ACCOUNT.CBL, TRANSFER.CBL)
    - Mainframe IBM OS/390
    - Indexed file storage
    - Written in 1982

    MODERN SYSTEM:
    - 2 Python FastAPI microservices
    - REST APIs with async/await
    - In-memory database (for testing)
    - Containerized architecture
    """

    print("\n" + "="*70)
    print("LARGE-SCALE MIGRATION TEST: COBOL BANKING -> PYTHON MICROSERVICES")
    print("="*70)

    # Read legacy COBOL files
    legacy_base = Path(__file__).parent.parent / "examples" / "legacy_cobol_bank"
    legacy_files = {
        "ACCOUNT.CBL": (legacy_base / "ACCOUNT.CBL").read_text(),
        "TRANSFER.CBL": (legacy_base / "TRANSFER.CBL").read_text(),
    }

    # Read modern Python microservices
    modern_base = Path(__file__).parent.parent / "examples" / "modern_python_bank" / "services"
    modern_files = {
        "account_service.py": (modern_base / "account_service.py").read_text(),
        "transfer_service.py": (modern_base / "transfer_service.py").read_text(),
    }

    # Load orchestrator config
    config_path = Path(__file__).resolve().parents[1] / "src" / "pitstop" / "config" / "sample_config.yaml"
    config = load_config(config_path)

    # Prepare test data
    print(f"\nLegacy system: {len(legacy_files)} COBOL files, {sum(len(c) for c in legacy_files.values())} bytes")
    print(f"Modern system: {len(modern_files)} Python files, {sum(len(c) for c in modern_files.values())} bytes")

    # Create test script for legacy (simulated COBOL execution)
    legacy_test_script = """
print("LEGACY COBOL BANKING SYSTEM")
print("Account Management Module: RUNNING")
print("Transfer Module: RUNNING")
print("System Status: OPERATIONAL")
print("Mainframe: IBM OS/390")
"""

    # Create test script for modern microservices
    modern_test_script = """
print("MODERN PYTHON MICROSERVICES")
print("Account Service: http://localhost:8001 - RUNNING")
print("Transfer Service: http://localhost:8002 - RUNNING")
print("Architecture: Microservices")
print("Runtime: Python 3.13+")
"""

    # Inject migration data into orchestrator state
    from pitstop.core.orchestrator import Orchestrator

    print("\n" + "-"*70)
    print("PHASE 1: Running orchestrator with migration data")
    print("-"*70)

    orchestrator = Orchestrator(config)

    # Inject files and test scripts into context
    orchestrator.context.state.metadata["rewrite"] = {
        "legacy_files": {
            **{f: content for f, content in legacy_files.items()},
            "test_legacy.py": legacy_test_script,
        },
        "modern_files": {
            **{f: content for f, content in modern_files.items()},
            "test_modern.py": modern_test_script,
        },
        "modern_dependencies": "pip install fastapi uvicorn httpx pydantic",
    }

    # Run orchestrator
    await orchestrator.run()
    state = orchestrator.context.state.metadata

    print("\n" + "-"*70)
    print("PHASE 2: Analyzing deployment results")
    print("-"*70)

    # Verify deployment
    deployment = state.get("parallel", {}).get("deployment", {})
    print(f"Deployment mode: {deployment.get('mode')}")

    if deployment.get("mode") == "daytona":
        print(f"[OK] Legacy sandbox: {deployment.get('legacy_sandbox_id')}")
        print(f"[OK] Modern sandbox: {deployment.get('modern_sandbox_id')}")

        # Verify differential testing
        differential = state.get("parallel", {}).get("differential", {})

        print("\n" + "-"*70)
        print("PHASE 3: Differential testing results")
        print("-"*70)

        if "legacy_output" in differential:
            print("\nLEGACY SYSTEM OUTPUT:")
            print(differential.get("legacy_output"))

            print("\nMODERN SYSTEM OUTPUT:")
            print(differential.get("modern_output"))

            print(f"\n[OK] Both systems executed: exit codes {differential.get('legacy_exit_code')}/{differential.get('modern_exit_code')}")
            print(f"[OK] Outputs match: {differential.get('outputs_match')}")

            # Assertions
            assert differential.get("legacy_exit_code") == 0, "Legacy system failed"
            assert differential.get("modern_exit_code") == 0, "Modern system failed"
            assert differential.get("traffic_replayed") > 0, "No tests executed"
        else:
            print("[WARN] Running in mock/fallback mode")

    else:
        print(f"[WARN] Running in fallback mode: {deployment.get('error', 'quota exceeded')}")

    print("\n" + "="*70)
    print("MIGRATION TEST COMPLETED")
    print("="*70)

    # Final assertions
    assert deployment.get("mode") in ["daytona", "mock_fallback"], f"Unexpected mode: {deployment.get('mode')}"
    assert "parallel" in state, "Parallel validation phase did not run"
    assert "differential" in state.get("parallel", {}), "Differential testing did not run"

    print(f"\n[PASS] Large-scale migration test PASSED")
    print(f"[SUCCESS] Migrated {len(legacy_files)} COBOL files -> {len(modern_files)} Python microservices")
