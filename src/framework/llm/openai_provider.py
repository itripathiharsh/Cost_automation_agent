"""OpenAIProvider — OpenAI GPT LLM backend implementation.

Wraps the ``openai`` SDK. If the SDK is not installed, raises
``LLMSDKNotInstalledError`` with a clear installation message.

Part of the LLM Abstraction Layer (Sprint 3).
"""

import time
from typing import Any, Optional
from framework.exceptions import (
    LLMProviderError,
    LLMSDKNotInstalledError,
    LLMTimeoutError,
    LLMTokenLimitError,
)
from framework.llm.provider import LLMProvider, ProviderResponse
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

_SDK_INSTALL_HINT = "Install the OpenAI SDK with: pip install openai"


class OpenAIProvider(LLMProvider):
    """LLM provider backed by OpenAI GPT models.

    Implements exponential-backoff retry and configurable timeout.
    All SDK interaction is contained here; no other module imports
    ``openai`` directly.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o",
        max_tokens: int = 2048,
        timeout_seconds: int = 30,
        max_retries: int = 3,
    ) -> None:
        """Initialise the OpenAI provider.

        Args:
            api_key: OpenAI API key.
            model: OpenAI model identifier.
            max_tokens: Default maximum completion tokens.
            timeout_seconds: Request timeout in seconds.
            max_retries: Maximum retry attempts on transient failures.

        Raises:
            LLMSDKNotInstalledError: If the ``openai`` package is not installed.
        """
        try:
            import openai  # noqa: F401

            self._openai = openai
        except ImportError as exc:
            raise LLMSDKNotInstalledError(
                f"openai SDK not installed. {_SDK_INSTALL_HINT}"
            ) from exc

        self._api_key = api_key
        self._model = model
        self._max_tokens = max_tokens
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._client: Optional[Any] = None
        logger.debug("OpenAIProvider initialised with model=%s", model)

    def _get_client(self) -> Any:
        """Lazily create and return the OpenAI client.

        Returns:
            OpenAI client instance.
        """
        if self._client is None:
            self._client = self._openai.OpenAI(api_key=self._api_key)
        return self._client

    def complete(self, prompt: str, max_tokens: int = 1024) -> ProviderResponse:
        """Send a prompt to OpenAI and return a typed response.

        Args:
            prompt: Fully assembled prompt string.
            max_tokens: Maximum completion tokens.

        Returns:
            ProviderResponse with content and usage metrics.

        Raises:
            LLMProviderError: On API or network failure after retries.
            LLMTimeoutError: When the request times out.
            LLMTokenLimitError: When the prompt exceeds the context window.
        """
        effective_max = max_tokens or self._max_tokens
        for attempt in range(self._max_retries):
            try:
                start = time.monotonic()
                client = self._get_client()
                response = client.chat.completions.create(
                    model=self._model,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=effective_max,
                    timeout=self._timeout,
                )
                elapsed_ms = (time.monotonic() - start) * 1000
                content = response.choices[0].message.content or ""
                usage = response.usage
                return ProviderResponse(
                    content=content,
                    prompt_tokens=usage.prompt_tokens if usage else 0,
                    completion_tokens=usage.completion_tokens if usage else 0,
                    total_tokens=usage.total_tokens if usage else 0,
                    latency_ms=elapsed_ms,
                    provider=self.provider_name,
                    model=self._model,
                )
            except Exception as exc:
                err_str = str(exc).lower()
                if "timeout" in err_str:
                    raise LLMTimeoutError(
                        f"OpenAI request timed out after {self._timeout}s"
                    ) from exc
                if "token" in err_str and ("limit" in err_str or "length" in err_str):
                    raise LLMTokenLimitError(
                        "Prompt exceeds OpenAI context window"
                    ) from exc
                if attempt == self._max_retries - 1:
                    raise LLMProviderError(
                        f"OpenAI API error after {self._max_retries} attempts: {exc}"
                    ) from exc
                wait = 2**attempt
                logger.warning(
                    "OpenAIProvider: attempt %d failed, retrying in %ds — %s",
                    attempt + 1,
                    wait,
                    exc,
                )
                time.sleep(wait)
        raise LLMProviderError("OpenAI API failed: exhausted retries")

    def count_tokens(self, text: str) -> int:
        """Estimate token count (character / 3 approximation).

        Args:
            text: Text to count.

        Returns:
            Token estimate.
        """
        return max(1, len(text) // 3)

    @property
    def provider_name(self) -> str:
        """Return provider name.

        Returns:
            ``"OpenAI"``
        """
        return "OpenAI"

    @property
    def model_name(self) -> str:
        """Return model identifier.

        Returns:
            The OpenAI model string set at construction.
        """
        return self._model
