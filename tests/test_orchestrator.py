import asyncio
from pathlib import Path

import pytest

from pitstop.core.cli import load_config, run_orchestrator


@pytest.mark.asyncio
async def test_sample_config_execution(tmp_path: Path):
    config_path = Path(__file__).resolve().parents[1] / "src" / "pitstop" / "config" / "sample_config.yaml"
    config = load_config(config_path)
    state = await run_orchestrator(config)
    assert "IntakePhase" in state
    assert "AnalysisPhase" in state
    assert "rewrite" in state and "drafts" in state["rewrite"]
    blueprint = state["planning"]["blueprint"]
    assert "provider_note" in blueprint and "[OpenAI:" in blueprint["provider_note"]
    drafts = state["rewrite"]["drafts"]
    assert drafts and "llm_guidance" in drafts[0] and "[Anthropic:" in drafts[0]["llm_guidance"]
    differential = state["parallel"]["differential"]
    assert "provider_summary" in differential and "[Gemini:" in differential["provider_summary"]
