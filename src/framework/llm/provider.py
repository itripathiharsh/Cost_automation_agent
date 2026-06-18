"""LLMProvider — abstract base class and response model for LLM backends.

The framework never calls LLM SDKs directly. All interactions go through
the LLMProvider interface, enabling provider substitution, mocking in
tests, and uniform retry/timeout behaviour.

Part of the LLM Abstraction Layer (Sprint 3).
"""

from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID, uuid4
from pydantic import BaseModel, Field
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class ProviderResponse(BaseModel):
    """Typed response returned by every LLMProvider.complete() call.

    Attributes:
        response_id: Unique identifier for this response.
        content: The generated text content.
        prompt_tokens: Number of tokens consumed by the prompt.
        completion_tokens: Number of tokens in the generated completion.
        total_tokens: Sum of prompt and completion tokens.
        latency_ms: Round-trip wall-clock time in milliseconds.
        provider: Name of the LLM provider that generated this response.
        model: Model identifier used for this call.
        cached: True if the response was served from a cache.
    """

    response_id: UUID = Field(default_factory=uuid4)
    content: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0
    provider: str = ""
    model: str = ""
    cached: bool = False
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class LLMProvider(ABC):
    """Abstract interface for all LLM provider backends.

    Concrete implementations (ClaudeProvider, OpenAIProvider, etc.)
    wrap the respective SDK calls and implement retry logic, timeout,
    and token counting.

    The framework should never import or call an LLM SDK directly —
    always use a registered LLMProvider instance.
    """

    @abstractmethod
    def complete(self, prompt: str, max_tokens: int = 1024) -> ProviderResponse:
        """Send a prompt to the LLM and return a typed response.

        Args:
            prompt: The fully-assembled prompt string.
            max_tokens: Maximum number of tokens to generate.

        Returns:
            A ProviderResponse with content and usage metrics.

        Raises:
            LLMProviderError: On network or SDK failure.
            LLMTimeoutError: When the request exceeds the configured timeout.
            LLMTokenLimitError: When the prompt exceeds the model's context window.
        """

    @abstractmethod
    def count_tokens(self, text: str) -> int:
        """Estimate the number of tokens in the given text string.

        Args:
            text: The text to tokenise.

        Returns:
            Integer token count estimate.
        """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable name of the LLM provider.

        Returns:
            Provider name string (e.g. ``"Claude"``, ``"OpenAI"``).
        """

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Model identifier string used for this provider instance.

        Returns:
            Model name string (e.g. ``"claude-3-5-sonnet-20241022"``).
        """
