"""Google Gemini provider with real API integration."""

from __future__ import annotations

from typing import Any

from pitstop.providers.base import LLMProvider, ProviderError
from pitstop.utils.logger import get_logger

logger = get_logger(__name__)


class GeminiProvider(LLMProvider):
    provider_name = "gemini"

    async def complete(self, prompt: str, **kwargs: Any) -> str:
        """Call Google Gemini API for completion."""
        try:
            import google.generativeai as genai

            # Get API key
            if not self.api_key:
                raise ProviderError("Gemini API key not configured")

            # Configure API
            genai.configure(api_key=self.api_key)

            # Get parameters
            temperature = kwargs.get("temperature", self.options.get("temperature", 0.7))
            max_tokens = kwargs.get("max_tokens", self.options.get("max_tokens", 2000))

            logger.info(
                "gemini_request",
                model=self.config.model,
                prompt_length=len(prompt),
                temperature=temperature,
            )

            # Create model
            model = genai.GenerativeModel(self.config.model)

            # Make API call
            response = await model.generate_content_async(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                ),
            )

            result = response.text

            logger.info(
                "gemini_response",
                model=self.config.model,
                response_length=len(result) if result else 0,
            )

            return result or ""

        except ImportError:
            raise ProviderError(
                "Google Generative AI package not installed. Install with: pip install google-generativeai"
            )
        except Exception as e:
            logger.error("gemini_error", error=str(e))
            raise ProviderError(f"Gemini API error: {str(e)}")
