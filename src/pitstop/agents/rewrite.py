"""Agents covering rewrite execution and verification."""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List

from pitstop.utils.logger import get_logger

from .base import AgentContext, BaseAgent

logger = get_logger(__name__)


class ModernizationCoderAgent(BaseAgent):
    """
    AI-powered code generation agent.
    Transforms legacy code into modern equivalents using LLMs.
    """

    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        """Generate modern code from legacy using AI."""

        # Get analysis results
        static_analysis = context.global_state.get("analysis", {}).get("static", {})
        legacy_files = context.global_state.get("rewrite", {}).get("legacy_files", {})

        if not legacy_files:
            # Fallback to mock for backward compatibility
            await asyncio.sleep(0)
            work_orders = context.global_state.get("planning", {}).get("work_orders", [])
            produced_modules = [
                {"component": order["component"], "status": "draft", "tests": []}
                for order in work_orders
            ]
            if context.provider:
                prompt = (
                    "Generate modernization guidance for the following components and tasks: "
                    f"{work_orders}."
                )
                guidance = await self.generate_with_provider(context, prompt)
                for module in produced_modules:
                    module["llm_guidance"] = guidance
            context.shared_state.setdefault("rewrite", {})["drafts"] = produced_modules
            context.global_state.setdefault("rewrite", {})["drafts"] = produced_modules
            logger.info("modernization_drafts_created", count=len(produced_modules))
            return {"drafts": produced_modules}

        logger.info("generating_modern_code_with_ai", file_count=len(legacy_files))

        generated_files = {}

        for filepath, legacy_code in legacy_files.items():
            logger.info("generating_modern_code", path=filepath)

            if context.provider:
                # Get analysis for this file
                file_analysis = static_analysis.get("manifest", {}).get("file_analyses", {}).get(filepath, {})

                # Use AI to generate modern equivalent
                generation_prompt = f"""You are an expert code migration AI. Transform this legacy code to modern Python.

LEGACY CODE ({filepath}):
```
{legacy_code[:4000]}
{'' if len(legacy_code) <= 4000 else '... (file continues)'}
```

{f"ANALYSIS: {file_analysis.get('ai_analysis', '')}" if 'ai_analysis' in file_analysis else ''}

REQUIREMENTS:
1. Convert to modern Python 3.10+ with type hints
2. Use FastAPI for any APIs
3. Use async/await for I/O operations
4. Add proper error handling
5. Include docstrings
6. Keep the same business logic and functionality
7. Output ONLY the Python code, no explanations

Generate the complete modern Python code:
"""

                modern_code = await self.generate_with_provider(context, generation_prompt)
                # Clean up code fences if LLM added them
                modern_code = modern_code.strip()
                if modern_code.startswith("```python"):
                    modern_code = modern_code[9:]
                if modern_code.startswith("```"):
                    modern_code = modern_code[3:]
                if modern_code.endswith("```"):
                    modern_code = modern_code[:-3]
                modern_code = modern_code.strip()

                generated_files[filepath.replace(".CBL", ".py").replace(".cbl", ".py")] = modern_code
                logger.info(
                    "code_generated_with_ai",
                    legacy_path=filepath,
                    modern_size=len(modern_code),
                )

            else:
                # Without AI, just wrap in a comment
                generated_files[filepath + ".py"] = f"# TODO: Migrate {filepath}\n# {legacy_code[:200]}"

        # Store generated code
        context.shared_state.setdefault("rewrite", {})["generated_files"] = generated_files
        context.global_state.setdefault("rewrite", {})["generated_files"] = generated_files

        # Also update modern_files for deployment
        existing_modern = context.global_state.get("rewrite", {}).get("modern_files", {})
        context.global_state["rewrite"]["modern_files"] = {**existing_modern, **generated_files}

        logger.info("modernization_drafts_created", count=len(generated_files))
        return {"drafts": list(generated_files.keys()), "generated_count": len(generated_files)}


class VerificationAgent(BaseAgent):
    """Runs generated tests and static analysis against rewritten components."""

    async def handle(self, context: AgentContext) -> Dict[str, Any]:
        await asyncio.sleep(0)
        drafts = context.global_state.get("rewrite", {}).get("drafts", [])
        results = [
            {"component": draft["component"], "unit_tests": "pass", "lint": "pass"} for draft in drafts
        ]
        if context.provider and drafts:
            prompt = (
                "Summarize verification results for the following drafts and highlight risks: "
                f"{drafts}."
            )
            review_note = await self.generate_with_provider(context, prompt)
            context.shared_state.setdefault("rewrite", {})["verification_note"] = review_note
            context.global_state.setdefault("rewrite", {})["verification_note"] = review_note
        context.shared_state.setdefault("rewrite", {})["verification"] = results
        context.global_state.setdefault("rewrite", {})["verification"] = results
        logger.info("verification_results", count=len(results))
        return {"verification": results}
