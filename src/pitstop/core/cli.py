"""Command-line entry points for orchestrator operations."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any, Dict

import yaml

from pitstop.core.config import OrchestratorConfig
from pitstop.core.orchestrator import build_orchestrator
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)

try:  # Optional dependency - keep CLI usable without dotenv installed.
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - fallback if python-dotenv is missing
    load_dotenv = None  # type: ignore[assignment]

_ENV_LOADED = False


def _ensure_env_loaded() -> None:
    """Load environment variables from a .env file once per process."""
    global _ENV_LOADED
    if _ENV_LOADED:
        return

    if not load_dotenv:
        logger.debug("dotenv_not_installed", message="python-dotenv not available; skipping .env load")
        _ENV_LOADED = True
        return

    loaded = load_dotenv()
    _ENV_LOADED = True
    if loaded:
        logger.debug("dotenv_loaded", source=".env")
    else:
        logger.debug("dotenv_missing", message="No .env file found; relying on existing environment")


def load_config(config_path: Path) -> OrchestratorConfig:
    """Load orchestrator configuration from YAML or JSON."""
    _ensure_env_loaded()
    with config_path.open("r", encoding="utf-8") as file:
        if config_path.suffix.lower() in {".yaml", ".yml"}:
            data = yaml.safe_load(file)
        else:
            data = json.load(file)
    return OrchestratorConfig.from_dict(data)


async def run_orchestrator(config: OrchestratorConfig) -> Dict[str, Any]:
    """Run the orchestrator and return final shared state."""
    orchestrator = build_orchestrator(config)
    await orchestrator.run()
    return orchestrator.context.state.metadata


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Migration AI Orchestrator")
    parser.add_argument(
        "command",
        choices=["run"],
        help="Command to execute.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "config" / "sample_config.yaml",
        help="Path to orchestrator configuration file.",
    )
    parser.add_argument(
        "--dump-state",
        action="store_true",
        help="Print final orchestrator shared state as JSON.",
    )
    args = parser.parse_args(argv)

    if args.command == "run":
        config = load_config(args.config)
        state = asyncio.run(run_orchestrator(config))
        if args.dump_state:
            logger.info("orchestrator_final_state", state=state)


if __name__ == "__main__":
    main()
