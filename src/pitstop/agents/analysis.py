"""Agents responsible for static and dynamic analysis of the legacy system."""

from __future__ import annotations

import asyncio
from typing import Any, Dict

from pitstop.utils.logger import get_logger

from .base import AgentContext, BaseAgent

logger = get_logger(__name__)


class StaticAnalysisAgent(BaseAgent):
    """
    AI-powered static code analyzer.
    Uses LLMs to understand code structure, dependencies, and business logic.
    """

    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        """Analyze code structure using AI."""

        # Get code to analyze from context
        legacy_files = context.global_state.get("rewrite", {}).get("legacy_files", {})

        if not legacy_files:
            logger.warning("no_legacy_files", message="No files to analyze, using mock data")
            # Fallback to mock for backward compatibility
            await asyncio.sleep(0)
            snapshot_manifest = context.shared_state.get("artifacts", {}).get("manifest")
            logger.info("static_analysis", manifest=snapshot_manifest)
            analysis_summary = {
                "modules": 128,
                "entrypoints": ["app.main", "worker.dispatch"],
                "datastores": ["db/legacy.db2"],
            }
            context.global_state.setdefault("analysis", {})["static"] = analysis_summary
            context.shared_state.setdefault("analysis", {})["static"] = analysis_summary
            return analysis_summary

        logger.info("analyzing_files_with_ai", file_count=len(legacy_files))

        # Analyze each file with AI
        file_analyses = {}

        for filepath, content in legacy_files.items():
            logger.info("analyzing_file", path=filepath, size=len(content))

            if context.provider:
                # Use AI to analyze the code
                analysis_prompt = f"""Analyze this legacy code file:

File: {filepath}
```
{content[:3000]}
{'' if len(content) <= 3000 else '... (truncated)'}
```

Extract and return as JSON:
1. language: Programming language
2. purpose: What this code does (1 sentence)
3. key_components: List of main functions/classes/modules
4. dependencies: External libraries or systems used
5. data_structures: Main data structures
6. complexity: Low/Medium/High with brief explanation
7. migration_notes: Key challenges for migration

Be concise and specific.
"""

                analysis_result = await self.generate_with_provider(context, analysis_prompt)
                file_analyses[filepath] = {
                    "ai_analysis": analysis_result,
                    "size": len(content),
                    "lines": content.count('\n') + 1,
                }
                logger.info("file_analyzed_with_ai", path=filepath)
            else:
                # Basic analysis without AI
                file_analyses[filepath] = {
                    "size": len(content),
                    "lines": content.count('\n') + 1,
                    "has_functions": "def " in content or "function " in content or "PROCEDURE DIVISION" in content,
                    "has_classes": "class " in content,
                }

        total_lines = sum(a.get("lines", 0) for a in file_analyses.values())

        result = {
            "manifest": {
                "total_files": len(legacy_files),
                "total_lines": total_lines,
                "file_analyses": file_analyses,
            },
        }

        context.shared_state.setdefault("analysis", {})["static"] = result
        context.global_state.setdefault("analysis", {})["static"] = result

        logger.info("static_analysis", total_files=len(legacy_files), total_lines=total_lines)
        return result


class RuntimeProbeAgent(BaseAgent):
    """Replays traces or synthetic workloads to capture runtime metrics."""

    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        await asyncio.sleep(0)
        traces = [
            {"endpoint": "/api/v1/orders", "p95_ms": 180},
            {"endpoint": "/api/v1/inventory", "p95_ms": 210},
        ]
        logger.info("runtime_probe", trace_count=len(traces))
        context.global_state.setdefault("analysis", {})["runtime"] = traces
        context.shared_state.setdefault("analysis", {})["runtime"] = traces
        return {"traces": traces}
