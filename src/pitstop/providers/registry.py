"""Registry for provider implementations."""

from __future__ import annotations

from typing import Dict, Type

from pitstop.core.config import ProviderConfig
from pitstop.utils.imports import load_symbol

from .base import LLMProvider
from .anthropic import AnthropicProvider
from .gemini import GeminiProvider
from .openai import OpenAIProvider

REGISTRY: Dict[str, Type[LLMProvider]] = {
    OpenAIProvider.provider_name: OpenAIProvider,
    AnthropicProvider.provider_name: AnthropicProvider,
    GeminiProvider.provider_name: GeminiProvider,
}


def resolve_provider(config: ProviderConfig) -> LLMProvider:
    provider_cls = REGISTRY.get(config.provider_type)
    if not provider_cls:
        provider_cls = load_symbol(config.provider_type)
    return provider_cls(config)
