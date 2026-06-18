"""LLMClient — middleware wrapper for LLM providers.

Implements retries with backoff, rate limiting, provider failover, token counting,
cost telemetry, and request logging.
"""

import logging
import time
from typing import Optional
from framework.exceptions import LLMProviderError, LLMTimeoutError
from framework.llm.provider import LLMProvider, ProviderResponse
from framework.llm.cost_manager import CostManager
from framework.config.config import LLMClientConfig

logger = logging.getLogger(__name__)


class LLMClient:
    """LLM client wrapping providers with robust retry, rate-limiting, and failover middleware."""

    def __init__(
        self,
        primary_provider: LLMProvider,
        failover_provider: Optional[LLMProvider] = None,
        config: Optional[LLMClientConfig] = None,
        cost_manager: Optional[CostManager] = None,
    ) -> None:
        """Initialise the client with middleware configurations.

        Args:
            primary_provider: The main LLM provider.
            failover_provider: Optional backup provider if primary fails.
            config: LLMClientConfig instance; uses defaults if not provided.
            cost_manager: Optional CostManager for cost telemetry.
        """
        self.primary_provider = primary_provider
        self.failover_provider = failover_provider
        self.config = config or LLMClientConfig()
        self.cost_manager = cost_manager

        # Simple spacing rate-limiting helper
        self._last_request_time: float = 0.0
        self._request_interval: float = 0.0
        if self.config.rate_limit_rpm > 0:
            self._request_interval = 60.0 / self.config.rate_limit_rpm

        logger.debug(
            "LLMClient initialised (primary=%s, failover=%s, rpm=%d)",
            primary_provider.provider_name,
            failover_provider.provider_name if failover_provider else "None",
            self.config.rate_limit_rpm,
        )

    def complete(self, prompt: str, max_tokens: int = 1024) -> ProviderResponse:
        """Execute complete through the retry, rate-limiting, and failover middleware chain.

        Args:
            prompt: The full prompt text to send.
            max_tokens: Limit on response tokens.

        Returns:
            ProviderResponse from the LLM.
        """
        # 1. Telemetry / Token Count Pre-call
        prompt_tokens = self.count_tokens(prompt)
        logger.debug("LLMClient: prompt estimated tokens=%d", prompt_tokens)

        # 2. Rate Limiting Middleware
        self._apply_rate_limiting()

        # 3. Call Provider (with Retry & Failover Middleware)
        try:
            response = self._execute_with_retry(
                self.primary_provider, prompt, max_tokens
            )
        except (LLMProviderError, LLMTimeoutError) as exc:
            if self.failover_provider:
                logger.warning(
                    "Primary provider %s failed critically. Initiating failover to %s. Error: %s",
                    self.primary_provider.provider_name,
                    self.failover_provider.provider_name,
                    exc,
                )
                response = self._execute_with_retry(
                    self.failover_provider, prompt, max_tokens
                )
            else:
                raise

        # 4. Telemetry / Recording Post-call
        if self.cost_manager:
            self.cost_manager.record_call(response)

        # Logging
        logger.info(
            "[COST][SUCCESS] LLM Client call successful: provider=%s, tokens=%d, latency=%.1fms",
            response.provider,
            response.total_tokens,
            response.latency_ms,
        )
        return response

    def count_tokens(self, text: str) -> int:
        """Count tokens using the primary provider.

        Args:
            text: Text to evaluate.

        Returns:
            Estimated token count.
        """
        return self.primary_provider.count_tokens(text)

    def _apply_rate_limiting(self) -> None:
        """Block if rate limit interval has not passed since the last request."""
        if self._request_interval > 0:
            now = time.monotonic()
            elapsed = now - self._last_request_time
            sleep_time = self._request_interval - elapsed
            if sleep_time > 0:
                logger.debug("LLMClient rate-limiter: sleeping for %.2fs", sleep_time)
                time.sleep(sleep_time)
            self._last_request_time = time.monotonic()

    def _execute_with_retry(
        self, provider: LLMProvider, prompt: str, max_tokens: int
    ) -> ProviderResponse:
        """Retry wrapper with exponential backoff.

        Args:
            provider: LLMProvider instance.
            prompt: Prompt text.
            max_tokens: Max tokens.

        Returns:
            ProviderResponse.
        """
        max_retries = self.config.max_retries
        backoff = self.config.retry_backoff_factor

        for attempt in range(max_retries):
            try:
                return provider.complete(prompt, max_tokens)
            except (LLMProviderError, LLMTimeoutError) as exc:
                if attempt == max_retries - 1:
                    raise
                wait_time = backoff**attempt
                logger.warning(
                    "LLMClient attempt %d failed on provider %s. Retrying in %.1fs. Error: %s",
                    attempt + 1,
                    provider.provider_name,
                    wait_time,
                    exc,
                )
                time.sleep(wait_time)

        raise LLMProviderError("LLM Provider call failed: retries exhausted")
