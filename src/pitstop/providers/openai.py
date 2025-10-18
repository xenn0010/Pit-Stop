"""OpenAI provider with real API integration."""

from __future__ import annotations

from typing import Any

from pitstop.providers.base import LLMProvider, ProviderError
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


class OpenAIProvider(LLMProvider):
    provider_name = "openai"

    async def complete(self, prompt: str, **kwargs: Any) -> str:
        """Call OpenAI API for completion."""
        try:
            import openai

            # Get API key
            if not self.api_key:
                raise ProviderError("OpenAI API key not configured")

            # Create client
            client = openai.AsyncOpenAI(api_key=self.api_key)

            # Get parameters
            temperature = kwargs.get("temperature", self.options.get("temperature", 0.7))
            max_tokens = kwargs.get("max_tokens", self.options.get("max_tokens", 2000))

            logger.info(
                "openai_request",
                model=self.config.model,
                prompt_length=len(prompt),
                temperature=temperature,
            )

            # Make API call
            response = await client.chat.completions.create(
                model=self.config.model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )

            result = response.choices[0].message.content

            logger.info(
                "openai_response",
                model=self.config.model,
                response_length=len(result) if result else 0,
                usage=response.usage.total_tokens if response.usage else 0,
            )

            return result or ""

        except ImportError:
            raise ProviderError(
                "OpenAI package not installed. Install with: pip install openai"
            )
        except Exception as e:
            logger.error("openai_error", error=str(e))
            raise ProviderError(f"OpenAI API error: {str(e)}")
