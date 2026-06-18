"""GeminiProvider — Google Gemini LLM backend implementation.

Wraps ``google.generativeai``. If the SDK is not installed, raises
``LLMSDKNotInstalledError`` with a clear installation message.

Part of the LLM Abstraction Layer (Sprint 3).
"""

import time
from framework.exceptions import (
    LLMProviderError,
    LLMSDKNotInstalledError,
    LLMTimeoutError,
    LLMTokenLimitError,
)
from framework.llm.provider import LLMProvider, ProviderResponse
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

_SDK_INSTALL_HINT = (
    "Install the Google Generative AI SDK with: pip install google-generativeai"
)


class GeminiProvider(LLMProvider):
    """LLM provider backed by Google Gemini models.

    Wraps ``google.generativeai`` with retry logic and timeout handling.
    No other framework module imports the Google SDK directly.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-1.5-pro",
        max_tokens: int = 2048,
        timeout_seconds: int = 30,
        max_retries: int = 3,
    ) -> None:
        """Initialise the Gemini provider.

        Args:
            api_key: Google AI Studio API key.
            model: Gemini model identifier.
            max_tokens: Default maximum completion tokens.
            timeout_seconds: Request timeout in seconds.
            max_retries: Maximum retry attempts.

        Raises:
            LLMSDKNotInstalledError: If ``google-generativeai`` is not installed.
        """
        try:
            import google.generativeai as genai  # noqa: F401

            self._genai = genai
        except ImportError as exc:
            raise LLMSDKNotInstalledError(
                f"google-generativeai SDK not installed. {_SDK_INSTALL_HINT}"
            ) from exc

        self._api_key = api_key
        self._model_name_str = model
        self._max_tokens = max_tokens
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._genai.configure(api_key=api_key)
        logger.debug("GeminiProvider initialised with model=%s", model)

    def complete(self, prompt: str, max_tokens: int = 1024) -> ProviderResponse:
        """Send a prompt to Gemini and return a typed response.

        Args:
            prompt: Fully assembled prompt string.
            max_tokens: Maximum completion tokens.

        Returns:
            ProviderResponse with content and usage metrics.

        Raises:
            LLMProviderError: On API or network failure after retries.
            LLMTimeoutError: When the request times out.
            LLMTokenLimitError: When the prompt is too large.
        """
        effective_max = max_tokens or self._max_tokens
        for attempt in range(self._max_retries):
            try:
                start = time.monotonic()
                model = self._genai.GenerativeModel(self._model_name_str)
                response = model.generate_content(
                    prompt,
                    generation_config={"max_output_tokens": effective_max},
                )
                elapsed_ms = (time.monotonic() - start) * 1000
                content = response.text if hasattr(response, "text") else ""
                usage = getattr(response, "usage_metadata", None)
                prompt_tokens = getattr(usage, "prompt_token_count", 0) if usage else 0
                completion_tokens = (
                    getattr(usage, "candidates_token_count", 0) if usage else 0
                )
                return ProviderResponse(
                    content=content,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=prompt_tokens + completion_tokens,
                    latency_ms=elapsed_ms,
                    provider=self.provider_name,
                    model=self._model_name_str,
                )
            except Exception as exc:
                err_str = str(exc).lower()
                if "timeout" in err_str:
                    raise LLMTimeoutError(
                        f"Gemini request timed out after {self._timeout}s"
                    ) from exc
                if "token" in err_str and "limit" in err_str:
                    raise LLMTokenLimitError("Prompt exceeds Gemini context") from exc
                if attempt == self._max_retries - 1:
                    raise LLMProviderError(
                        f"Gemini API error after {self._max_retries} attempts: {exc}"
                    ) from exc
                wait = 2**attempt
                logger.warning(
                    "GeminiProvider: attempt %d failed, retrying in %ds — %s",
                    attempt + 1,
                    wait,
                    exc,
                )
                time.sleep(wait)
        raise LLMProviderError("Gemini API failed: exhausted retries")

    def count_tokens(self, text: str) -> int:
        """Estimate token count.

        Args:
            text: Text to estimate.

        Returns:
            Token estimate (characters // 3).
        """
        return max(1, len(text) // 3)

    @property
    def provider_name(self) -> str:
        """Return provider name.

        Returns:
            ``"Gemini"``
        """
        return "Gemini"

    @property
    def model_name(self) -> str:
        """Return model identifier.

        Returns:
            The Gemini model string set at construction.
        """
        return self._model_name_str
