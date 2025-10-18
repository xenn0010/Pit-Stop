"""Anthropic Claude provider with real API integration."""

from __future__ import annotations

from typing import Any

from pitstop.providers.base import LLMProvider, ProviderError
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


class AnthropicProvider(LLMProvider):
    provider_name = "anthropic"

    async def complete(self, prompt: str, **kwargs: Any) -> str:
        """Call Anthropic Claude API for completion."""
        try:
            import anthropic

            # Get API key
            if not self.api_key:
                raise ProviderError("Anthropic API key not configured")

            # Create client
            client = anthropic.AsyncAnthropic(api_key=self.api_key)

            # Get parameters
            temperature = kwargs.get("temperature", self.options.get("temperature", 0.7))
            max_tokens = kwargs.get("max_tokens", self.options.get("max_tokens", 2000))

            logger.info(
                "anthropic_request",
                model=self.config.model,
                prompt_length=len(prompt),
                temperature=temperature,
            )

            # Make API call
            response = await client.messages.create(
                model=self.config.model,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[
                    {"role": "user", "content": prompt}
                ],
            )

            # Extract text from response
            result = ""
            for block in response.content:
                if block.type == "text":
                    result += block.text

            logger.info(
                "anthropic_response",
                model=self.config.model,
                response_length=len(result),
                input_tokens=response.usage.input_tokens if response.usage else 0,
                output_tokens=response.usage.output_tokens if response.usage else 0,
            )

            return result

        except ImportError:
            raise ProviderError(
                "Anthropic package not installed. Install with: pip install anthropic"
            )
        except Exception as e:
            logger.error("anthropic_error", error=str(e))
            raise ProviderError(f"Anthropic API error: {str(e)}")
