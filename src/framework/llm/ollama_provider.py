"""OllamaProvider — local Ollama LLM backend implementation.

Wraps the ``ollama`` Python client. If the package is not installed,
raises ``LLMSDKNotInstalledError`` with a clear installation message.

Part of the LLM Abstraction Layer (Sprint 3).
"""

import time
from framework.exceptions import (
    LLMProviderError,
    LLMSDKNotInstalledError,
    LLMTimeoutError,
)
from framework.llm.provider import LLMProvider, ProviderResponse
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

_SDK_INSTALL_HINT = "Install the Ollama client with: pip install ollama"


class OllamaProvider(LLMProvider):
    """LLM provider backed by a locally-running Ollama server.

    Connects to the Ollama REST API via the ``ollama`` Python client.
    Suitable for offline, privacy-sensitive, or cost-free deployments.
    """

    def __init__(
        self,
        model: str = "llama3",
        host: str = "http://localhost:11434",
        max_tokens: int = 2048,
        timeout_seconds: int = 60,
        max_retries: int = 2,
    ) -> None:
        """Initialise the Ollama provider.

        Args:
            model: Ollama model tag (e.g. ``"llama3"``, ``"mistral"``).
            host: Base URL of the running Ollama server.
            max_tokens: Default maximum completion tokens.
            timeout_seconds: Request timeout in seconds.
            max_retries: Maximum retry attempts on transient failures.

        Raises:
            LLMSDKNotInstalledError: If the ``ollama`` package is not installed.
        """
        try:
            import ollama  # noqa: F401

            self._ollama = ollama
        except ImportError as exc:
            raise LLMSDKNotInstalledError(
                f"ollama SDK not installed. {_SDK_INSTALL_HINT}"
            ) from exc

        self._model = model
        self._host = host
        self._max_tokens = max_tokens
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        logger.debug("OllamaProvider initialised with model=%s host=%s", model, host)

    def complete(self, prompt: str, max_tokens: int = 1024) -> ProviderResponse:
        """Send a prompt to the local Ollama server and return a typed response.

        Args:
            prompt: Fully assembled prompt string.
            max_tokens: Maximum completion tokens.

        Returns:
            ProviderResponse with content and usage metrics.

        Raises:
            LLMProviderError: On connection or API failure after retries.
            LLMTimeoutError: When the request times out.
        """
        effective_max = max_tokens or self._max_tokens
        for attempt in range(self._max_retries):
            try:
                start = time.monotonic()
                response = self._ollama.chat(
                    model=self._model,
                    messages=[{"role": "user", "content": prompt}],
                    options={"num_predict": effective_max},
                )
                elapsed_ms = (time.monotonic() - start) * 1000
                content = (
                    response["message"]["content"]
                    if isinstance(response, dict)
                    else str(response)
                )
                return ProviderResponse(
                    content=content,
                    prompt_tokens=0,  # Ollama does not always expose token counts
                    completion_tokens=0,
                    total_tokens=0,
                    latency_ms=elapsed_ms,
                    provider=self.provider_name,
                    model=self._model,
                )
            except Exception as exc:
                err_str = str(exc).lower()
                if "timeout" in err_str or "timed out" in err_str:
                    raise LLMTimeoutError(
                        f"Ollama request timed out after {self._timeout}s"
                    ) from exc
                if attempt == self._max_retries - 1:
                    raise LLMProviderError(
                        f"Ollama error after {self._max_retries} attempts: {exc}"
                    ) from exc
                wait = 2**attempt
                logger.warning(
                    "OllamaProvider: attempt %d failed, retrying in %ds — %s",
                    attempt + 1,
                    wait,
                    exc,
                )
                time.sleep(wait)
        raise LLMProviderError("Ollama API failed: exhausted retries")

    def count_tokens(self, text: str) -> int:
        """Estimate token count.

        Args:
            text: Text to estimate.

        Returns:
            Rough token estimate (characters // 3).
        """
        return max(1, len(text) // 3)

    @property
    def provider_name(self) -> str:
        """Return provider name.

        Returns:
            ``"Ollama"``
        """
        return "Ollama"

    @property
    def model_name(self) -> str:
        """Return model identifier.

        Returns:
            The Ollama model tag set at construction.
        """
        return self._model
