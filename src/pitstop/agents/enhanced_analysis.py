"""Enhanced analysis agent with tool calling and multi-step planning."""

from __future__ import annotations

from typing import Any, Dict

from pitstop.utils.logger import get_logger

from .base import AgentContext, BaseAgent

logger = get_logger(__name__)


class EnhancedAnalysisAgent(BaseAgent):
    """
    Enhanced AI-powered static code analyzer with:
    - Tool calling for file operations
    - Multi-step planning
    - Agent-to-agent communication
    """

    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        """Analyze code using enhanced capabilities."""
        logger.info("enhanced_analysis_started", agent=self.config.agent_type)

        # Create a multi-step plan for analysis
        plan = await self.create_plan(
            context, goal="Perform comprehensive code analysis with tool support"
        )

        if not plan:
            # Fallback to basic analysis
            return await self._basic_analysis(context)

        # Execute plan steps
        results = {}
        for step in plan.steps:
            step_result = await self.execute_plan_step(context, step)
            results[step.step_id] = step_result

        # Combine results
        final_result = await self._combine_results(context, results)

        return final_result

    async def _basic_analysis(self, context: AgentContext) -> Dict[str, Any]:
        """Fallback basic analysis without planning."""
        legacy_files = context.global_state.get("rewrite", {}).get("legacy_files", {})

        if not legacy_files:
            logger.warning("no_legacy_files")
            return {
                "modules": 0,
                "analysis_type": "basic_fallback",
            }

        file_analyses = {}

        for filepath, content in legacy_files.items():
            # Use tool to analyze file if available
            if context.tool_registry:
                # Search for patterns
                search_result = await self.call_tool(
                    context, "search_code", query="def ", file_pattern="*.py"
                )

                file_analyses[filepath] = {
                    "size": len(content),
                    "lines": content.count("\n") + 1,
                    "functions_found": (
                        search_result.get("count", 0) if search_result.get("success") else 0
                    ),
                }
            else:
                file_analyses[filepath] = {
                    "size": len(content),
                    "lines": content.count("\n") + 1,
                }

        result = {
            "manifest": {
                "total_files": len(legacy_files),
                "total_lines": sum(a.get("lines", 0) for a in file_analyses.values()),
                "file_analyses": file_analyses,
            },
            "analysis_type": "basic",
        }

        context.shared_state.setdefault("analysis", {})["static"] = result
        context.global_state.setdefault("analysis", {})["static"] = result

        return result

    async def _combine_results(
        self, context: AgentContext, step_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Combine results from all plan steps."""
        legacy_files = context.global_state.get("rewrite", {}).get("legacy_files", {})

        # Collect file analysis data
        file_analyses = {}
        for filepath, content in legacy_files.items():
            file_analyses[filepath] = {
                "size": len(content),
                "lines": content.count("\n") + 1,
                "analyzed_with_plan": True,
            }

        # Add AI analysis if available
        for filepath, content in legacy_files.items():
            if context.provider:
                analysis_prompt = f"""Analyze this code file and provide:
1. Language and technology stack
2. Main purpose and functionality
3. Key components (functions/classes)
4. Dependencies
5. Complexity assessment
6. Migration recommendations

File: {filepath}
```
{content[:2000]}
```

Respond in JSON format."""

                ai_result = await self.generate_with_provider(context, analysis_prompt)
                file_analyses[filepath]["ai_analysis"] = ai_result

        result = {
            "manifest": {
                "total_files": len(legacy_files),
                "total_lines": sum(a.get("lines", 0) for a in file_analyses.values()),
                "file_analyses": file_analyses,
            },
            "plan_steps_executed": len(step_results),
            "step_results": step_results,
            "analysis_type": "enhanced_with_planning",
        }

        context.shared_state.setdefault("analysis", {})["static"] = result
        context.global_state.setdefault("analysis", {})["static"] = result

        logger.info(
            "enhanced_analysis_complete",
            files=len(legacy_files),
            steps=len(step_results),
        )

        return result

    async def analyze(self, context: AgentContext, step: Any) -> Dict[str, Any]:
        """Custom analysis step implementation."""
        logger.info("custom_analysis_step", step=step.step_id)

        legacy_files = context.global_state.get("rewrite", {}).get("legacy_files", {})

        # Use tools to gather information
        analysis_data = {}

        if context.tool_registry:
            # List files
            list_result = await self.call_tool(context, "list_files", directory=".")
            analysis_data["files_scanned"] = (
                list_result.get("count", 0) if list_result.get("success") else 0
            )

            # Search for patterns
            search_result = await self.call_tool(context, "search_code", query="class ")
            analysis_data["classes_found"] = (
                search_result.get("count", 0) if search_result.get("success") else 0
            )

        analysis_data["files_analyzed"] = len(legacy_files)
        analysis_data["step_type"] = "custom_analysis"

        return analysis_data

    async def validate(self, context: AgentContext, step: Any) -> Dict[str, Any]:
        """Validate analysis results."""
        logger.info("validating_analysis", step=step.step_id)

        analysis_result = context.shared_state.get("analysis", {}).get("static", {})
        manifest = analysis_result.get("manifest", {})

        validation = {
            "is_valid": manifest.get("total_files", 0) > 0,
            "total_files": manifest.get("total_files", 0),
            "has_ai_analysis": any(
                "ai_analysis" in fa
                for fa in manifest.get("file_analyses", {}).values()
            ),
            "step_type": "validation",
        }

        return validation
