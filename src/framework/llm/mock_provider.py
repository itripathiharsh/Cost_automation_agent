"""MockLLMProvider — deterministic test double for the LLM abstraction layer.

Always available without any SDK dependency. Returns configurable static
ProviderResponse instances. Tracks all calls for assertion in tests.

Part of the LLM Abstraction Layer (Sprint 3).
"""

from typing import Dict, List
from framework.llm.provider import LLMProvider, ProviderResponse
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class MockLLMProvider(LLMProvider):
    """Test double LLM provider that returns preconfigured responses.

    Designed for use in all unit and integration tests — never calls a
    real LLM API. Supports configuring static response content and
    recording all received prompts for assertion.

    Usage::

        mock = MockLLMProvider(default_content='{"feature_name": "question_generation_ai"}')
        response = mock.complete("describe this function...")
        assert mock.call_count == 1
        assert "feature_name" in mock.received_prompts[0]
    """

    def __init__(
        self,
        default_content: str = '{"feature_name": "mock_feature", "use_case": "mock_use_case"}',
        prompt_tokens: int = 100,
        completion_tokens: int = 50,
        latency_ms: float = 10.0,
    ) -> None:
        """Initialise the mock provider with a default static response.

        Args:
            default_content: JSON or text string returned as ``content``.
            prompt_tokens: Simulated prompt token count.
            completion_tokens: Simulated completion token count.
            latency_ms: Simulated round-trip latency in milliseconds.
        """
        self._default_content = default_content
        self._prompt_tokens = prompt_tokens
        self._completion_tokens = completion_tokens
        self._latency_ms = latency_ms
        self.call_count: int = 0
        self.received_prompts: List[str] = []
        self._responses: Dict[int, ProviderResponse] = {}  # index → override
        logger.debug("MockLLMProvider initialised")

    # ------------------------------------------------------------------
    # LLMProvider interface
    # ------------------------------------------------------------------

    def complete(self, prompt: str, max_tokens: int = 1024) -> ProviderResponse:
        """Return a deterministic mock response.

        Args:
            prompt: The prompt sent (recorded for inspection).
            max_tokens: Ignored by the mock.

        Returns:
            A ProviderResponse with preconfigured content and token counts.
        """
        self.received_prompts.append(prompt)
        idx = self.call_count
        self.call_count += 1

        # Allow per-call response overrides (set via configure_response)
        if idx in self._responses:
            return self._responses[idx]

        response = ProviderResponse(
            content=self._default_content,
            prompt_tokens=self._prompt_tokens,
            completion_tokens=self._completion_tokens,
            total_tokens=self._prompt_tokens + self._completion_tokens,
            latency_ms=self._latency_ms,
            provider=self.provider_name,
            model=self.model_name,
            cached=False,
        )
        logger.debug("MockLLMProvider.complete: call #%d", idx)
        return response

    def count_tokens(self, text: str) -> int:
        """Estimate tokens as character_count // 3.

        Args:
            text: The text to estimate.

        Returns:
            Rough token estimate.
        """
        return max(1, len(text) // 3)

    @property
    def provider_name(self) -> str:
        """Return the mock provider name.

        Returns:
            ``"Mock"``
        """
        return "Mock"

    @property
    def model_name(self) -> str:
        """Return the mock model name.

        Returns:
            ``"mock-model-v1"``
        """
        return "mock-model-v1"

    # ------------------------------------------------------------------
    # Test helpers
    # ------------------------------------------------------------------

    def configure_response(self, call_index: int, response: ProviderResponse) -> None:
        """Override the response for a specific call index.

        Args:
            call_index: Zero-based index of the call to override.
            response: The ProviderResponse to return for that call.
        """
        self._responses[call_index] = response

    def reset(self) -> None:
        """Reset all recorded state for reuse between test cases."""
        self.call_count = 0
        self.received_prompts.clear()
        self._responses.clear()
        logger.debug("MockLLMProvider reset")
