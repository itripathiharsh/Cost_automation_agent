"""ClaudeProvider — Anthropic Claude LLM backend implementation.

Wraps the ``anthropic`` SDK. If the SDK is not installed, raises
``LLMSDKNotInstalledError`` with a clear installation message instead
of an ImportError.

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

_SDK_INSTALL_HINT = "Install the Anthropic SDK with: pip install anthropic"


class ClaudeProvider(LLMProvider):
    """LLM provider backed by Anthropic Claude.

    Implements exponential-backoff retry logic (up to ``max_retries`` attempts)
    and a configurable request timeout. All SDK interaction is contained here;
    no other framework module imports ``anthropic`` directly.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "claude-3-5-sonnet-20241022",
        max_tokens: int = 2048,
        timeout_seconds: int = 30,
        max_retries: int = 3,
    ) -> None:
        """Initialise the Claude provider.

        Args:
            api_key: Anthropic API key.
            model: Claude model identifier.
            max_tokens: Default maximum tokens for completions.
            timeout_seconds: Request timeout in seconds.
            max_retries: Maximum number of retry attempts on transient failures.

        Raises:
            LLMSDKNotInstalledError: If the ``anthropic`` package is not installed.
        """
        try:
            import anthropic  # noqa: F401  # SDK availability check only

            self._anthropic = anthropic
        except ImportError as exc:
            raise LLMSDKNotInstalledError(
                f"anthropic SDK not installed. {_SDK_INSTALL_HINT}"
            ) from exc

        self._api_key = api_key
        self._model = model
        self._max_tokens = max_tokens
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._client: Optional[Any] = None
        logger.debug("ClaudeProvider initialised with model=%s", model)

    def _get_client(self) -> Any:
        """Lazily create and return the Anthropic client.

        Returns:
            Anthropic client instance.
        """
        if self._client is None:
            self._client = self._anthropic.Anthropic(api_key=self._api_key)
        return self._client

    def complete(self, prompt: str, max_tokens: int = 1024) -> ProviderResponse:
        """Send a prompt to Claude and return a typed response.

        Args:
            prompt: Fully assembled prompt string.
            max_tokens: Maximum completion tokens (overrides instance default).

        Returns:
            ProviderResponse with content and usage metrics.

        Raises:
            LLMProviderError: On API or network failure after retries.
            LLMTimeoutError: When the request exceeds ``timeout_seconds``.
            LLMTokenLimitError: When the prompt is too large for the model.
        """
        effective_max = max_tokens or self._max_tokens
        for attempt in range(self._max_retries):
            try:
                start = time.monotonic()
                client = self._get_client()
                message = client.messages.create(
                    model=self._model,
                    max_tokens=effective_max,
                    messages=[{"role": "user", "content": prompt}],
                    timeout=self._timeout,
                )
                elapsed_ms = (time.monotonic() - start) * 1000
                content = message.content[0].text if message.content else ""
                usage = message.usage
                return ProviderResponse(
                    content=content,
                    prompt_tokens=usage.input_tokens,
                    completion_tokens=usage.output_tokens,
                    total_tokens=usage.input_tokens + usage.output_tokens,
                    latency_ms=elapsed_ms,
                    provider=self.provider_name,
                    model=self._model,
                )
            except Exception as exc:
                err_str = str(exc).lower()
                if "timeout" in err_str:
                    raise LLMTimeoutError(
                        f"Claude request timed out after {self._timeout}s"
                    ) from exc
                if "token" in err_str and "limit" in err_str:
                    raise LLMTokenLimitError(
                        "Prompt exceeds Claude context window"
                    ) from exc
                if attempt == self._max_retries - 1:
                    raise LLMProviderError(
                        f"Claude API error after {self._max_retries} attempts: {exc}"
                    ) from exc
                wait = 2**attempt
                logger.warning(
                    "ClaudeProvider: attempt %d failed, retrying in %ds — %s",
                    attempt + 1,
                    wait,
                    exc,
                )
                time.sleep(wait)
        raise LLMProviderError("Claude API failed: exhausted retries")

    def count_tokens(self, text: str) -> int:
        """Estimate token count using a conservative character ratio.

        Args:
            text: Text to count tokens for.

        Returns:
            Estimated token count.
        """
        return max(1, len(text) // 3)

    @property
    def provider_name(self) -> str:
        """Return provider name.

        Returns:
            ``"Claude"``
        """
        return "Claude"

    @property
    def model_name(self) -> str:
        """Return the model identifier.

        Returns:
            The Claude model string set at construction.
        """
        return self._model
