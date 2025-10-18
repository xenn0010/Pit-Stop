"""Base classes for provider integrations."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from typing import Any

from pitstop.core.config import ProviderConfig


class ProviderError(RuntimeError):
    """Raised when a provider is misconfigured or fails."""


class LLMProvider(ABC):
    """Abstract base for LLM-backed providers."""

    provider_name: str = "base"

    def __init__(self, config: ProviderConfig) -> None:
        self.config = config
        self.api_key = config.resolve_api_key()
        self.endpoint = config.endpoint
        self.options = config.options

    async def _simulate_latency(self) -> None:
        """Sleep briefly to mimic I/O without performing real calls."""
        await asyncio.sleep(0)

    @abstractmethod
    async def complete(self, prompt: str, **kwargs: Any) -> str:
        """Produce a completion for the prompt."""

    def _summarize_prompt(self, prompt: str, max_length: int = 120) -> str:
        """Create a short snippet for logging or placeholder output."""
        snippet = " ".join(prompt.strip().split())
        return snippet if len(snippet) <= max_length else f"{snippet[:max_length]}..."
