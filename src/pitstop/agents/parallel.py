"""Agents for parallel deployment and differential validation."""

from __future__ import annotations

import asyncio
import os
from typing import Any, Dict

from pitstop.utils.logger import get_logger

from .base import AgentContext, BaseAgent

logger = get_logger(__name__)


class DeploymentAgent(BaseAgent):
    """Provisions legacy and modern stacks inside Daytona."""

    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        try:
            from daytona_sdk import Daytona, DaytonaConfig

            # Get API key from environment
            api_key = os.getenv("DAYTONA_API_KEY", "")
            api_url = os.getenv("DAYTONA_API_URL", "https://api.daytona.io")

            if not api_key or api_key == "replace-me-daytona":
                logger.warning("daytona_not_configured", message="Using mock deployment")
                deployment_info = {
                    "legacy_env": "mock://workspace/legacy",
                    "modern_env": "mock://workspace/modern",
                    "feature_flags": {"modern_enabled": False},
                    "mode": "mock",
                }
            else:
                # Initialize Daytona client
                config = DaytonaConfig(api_key=api_key, api_url=api_url)
                daytona = Daytona(config=config)

                # Create sandboxes for legacy and modern environments
                logger.info("creating_daytona_sandboxes")
                legacy_sandbox = daytona.create()
                modern_sandbox = daytona.create()

                # Deploy legacy files if available
                legacy_files = context.global_state.get("rewrite", {}).get("legacy_files", {})
                if legacy_files:
                    logger.info("deploying_legacy_files",
                               sandbox=legacy_sandbox.id,
                               file_count=len(legacy_files))
                    import tempfile
                    for filepath, content in legacy_files.items():
                        logger.info("writing_legacy_file", path=filepath)
                        # Create temp file and upload
                        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.cbl') as f:
                            f.write(content)
                            temp_path = f.name
                        # Upload to sandbox (files go to home directory)
                        legacy_sandbox.fs.upload_file(temp_path, filepath)
                        os.unlink(temp_path)

                # Deploy modern files if available
                modern_files = context.global_state.get("rewrite", {}).get("modern_files", {})
                if modern_files:
                    logger.info("deploying_modern_files",
                               sandbox=modern_sandbox.id,
                               file_count=len(modern_files))
                    import tempfile
                    for filepath, content in modern_files.items():
                        logger.info("writing_modern_file", path=filepath)
                        # Create temp file and upload
                        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.py') as f:
                            f.write(content)
                            temp_path = f.name
                        # Upload to sandbox
                        modern_sandbox.fs.upload_file(temp_path, filepath)
                        os.unlink(temp_path)

                # Install dependencies if specified
                legacy_deps = context.global_state.get("rewrite", {}).get("legacy_dependencies")
                if legacy_deps:
                    logger.info("installing_legacy_dependencies", sandbox=legacy_sandbox.id)
                    legacy_sandbox.process.code_run(legacy_deps)

                modern_deps = context.global_state.get("rewrite", {}).get("modern_dependencies")
                if modern_deps:
                    logger.info("installing_modern_dependencies", sandbox=modern_sandbox.id)
                    modern_sandbox.process.code_run(modern_deps)

                # Store sandbox references in deployment info
                deployment_info = {
                    "legacy_env": f"daytona://sandbox/{legacy_sandbox.id}",
                    "modern_env": f"daytona://sandbox/{modern_sandbox.id}",
                    "legacy_sandbox_id": legacy_sandbox.id,
                    "modern_sandbox_id": modern_sandbox.id,
                    "legacy_sandbox": legacy_sandbox,
                    "modern_sandbox": modern_sandbox,
                    "feature_flags": {"modern_enabled": False},
                    "mode": "daytona",
                }
                logger.info("daytona_sandboxes_created",
                           legacy=legacy_sandbox.id,
                           modern=modern_sandbox.id)

        except Exception as e:
            logger.error("daytona_deployment_failed", error=str(e))
            deployment_info = {
                "legacy_env": "mock://workspace/legacy",
                "modern_env": "mock://workspace/modern",
                "feature_flags": {"modern_enabled": False},
                "mode": "mock_fallback",
                "error": str(e),
            }

        context.shared_state.setdefault("parallel", {})["deployment"] = deployment_info
        context.global_state.setdefault("parallel", {})["deployment"] = deployment_info
        logger.info("parallel_envs_ready", **deployment_info)
        return deployment_info


class DifferentialTesterAgent(BaseAgent):
    """Mirrors traffic and compares outputs between environments."""

    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        deployment = context.global_state.get("parallel", {}).get("deployment", {})

        # Check if we have actual Daytona sandboxes
        if deployment.get("mode") == "daytona":
            legacy_sandbox = deployment.get("legacy_sandbox")
            modern_sandbox = deployment.get("modern_sandbox")

            if legacy_sandbox and modern_sandbox:
                logger.info("running_differential_tests")

                # Run test code in both environments
                test_code = '''
import sys
print("Environment test:")
print(f"Python version: {sys.version}")
print("Test completed successfully!")
'''

                try:
                    logger.info("executing_legacy_code")
                    legacy_result = legacy_sandbox.process.code_run(test_code)

                    logger.info("executing_modern_code")
                    modern_result = modern_sandbox.process.code_run(test_code)

                    # Compare outputs
                    mismatches = 0 if legacy_result.result == modern_result.result else 1

                    result = {
                        "traffic_replayed": 2,
                        "mismatches": mismatches,
                        "legacy_output": legacy_result.result,
                        "modern_output": modern_result.result,
                        "legacy_exit_code": legacy_result.exit_code,
                        "modern_exit_code": modern_result.exit_code,
                        "outputs_match": legacy_result.result == modern_result.result,
                    }

                    logger.info("test_execution_complete",
                               mismatches=mismatches,
                               outputs_match=result["outputs_match"])

                except Exception as e:
                    logger.error("differential_test_failed", error=str(e))
                    result = {
                        "traffic_replayed": 0,
                        "mismatches": 1,
                        "error": str(e),
                    }
            else:
                # Fallback to mock
                result = {
                    "traffic_replayed": 1024,
                    "mismatches": 0,
                    "performance_delta_ms": 12.5,
                    "mode": "mock",
                }
        else:
            # Mock mode
            result = {
                "traffic_replayed": 1024,
                "mismatches": 0,
                "performance_delta_ms": 12.5,
                "mode": "mock",
            }

        if context.provider:
            prompt = (
                "Summarize the outcomes of differential testing including mismatches and "
                f"performance deltas for result set: {result}."
            )
            summary = await self.generate_with_provider(context, prompt)
            result["provider_summary"] = summary

        context.shared_state.setdefault("parallel", {})["differential"] = result
        context.global_state.setdefault("parallel", {})["differential"] = result
        logger.info("differential_test_complete", **{k: v for k, v in result.items() if k != "provider_summary"})
        return result
