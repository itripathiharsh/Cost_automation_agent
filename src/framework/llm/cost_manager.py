"""CostManager — tracks and estimates LLM usage costs for framework telemetry.

Records every LLMProvider call, accumulates token counts, estimates USD costs
using per-provider pricing tables, and calculates cache savings.

This is internal framework telemetry — it does NOT instrument user code.

Part of the LLM Abstraction Layer (Sprint 3).
"""

from typing import Dict, List
from framework.llm.provider import ProviderResponse
from framework.models.semantic import CostSummary
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

# USD cost per 1,000 tokens (prompt / completion) — approximate as of 2024
# Format: provider_name → (prompt_per_1k, completion_per_1k)
_PRICING_TABLE: Dict[str, tuple[float, float]] = {
    "Claude": (0.003, 0.015),  # claude-3-5-sonnet
    "OpenAI": (0.005, 0.015),  # gpt-4o
    "Gemini": (0.00125, 0.005),  # gemini-1.5-pro
    "Ollama": (0.0, 0.0),  # self-hosted, free
    "Mock": (0.0, 0.0),  # test double
}


class CostManager:
    """Tracks LLM usage and estimates USD cost for a single framework session.

    One CostManager instance should be created per pipeline execution and
    passed to all components that invoke LLM providers.
    """

    def __init__(self, avg_tokens_per_call: int = 150) -> None:
        """Initialise an empty cost tracker.

        Args:
            avg_tokens_per_call: Estimated average tokens per call, used for
                cache savings calculation.
        """
        self._responses: List[ProviderResponse] = []
        self._cache_hits: int = 0
        self._avg_tokens_per_call = avg_tokens_per_call
        logger.debug("CostManager initialised")

    # ------------------------------------------------------------------
    # Recording
    # ------------------------------------------------------------------

    def record_call(self, response: ProviderResponse) -> None:
        """Record an LLM API response for cost tracking.

        Args:
            response: The ProviderResponse returned by LLMProvider.complete().
        """
        self._responses.append(response)
        logger.debug(
            "CostManager.record_call: provider=%s tokens=%d",
            response.provider,
            response.total_tokens,
        )

    def record_cache_hit(self) -> None:
        """Record that a semantic cache hit avoided an LLM call."""
        self._cache_hits += 1
        logger.debug("CostManager.record_cache_hit: total=%d", self._cache_hits)

    # ------------------------------------------------------------------
    # Calculations
    # ------------------------------------------------------------------

    def get_total_cost(self) -> float:
        """Estimate the total USD cost for all recorded LLM calls.

        Uses per-provider pricing tables. Returns 0.0 for unknown providers.

        Returns:
            Estimated total cost in USD.
        """
        total = 0.0
        for resp in self._responses:
            prompt_rate, completion_rate = _PRICING_TABLE.get(resp.provider, (0.0, 0.0))
            total += (resp.prompt_tokens / 1000.0) * prompt_rate
            total += (resp.completion_tokens / 1000.0) * completion_rate
        return round(total, 6)

    def get_cache_savings(self) -> float:
        """Estimate USD savings from semantic cache hits.

        Assumes that each cache hit replaced one average-sized LLM call
        using the most recent provider's pricing, or Claude as default.

        Returns:
            Estimated cache savings in USD.
        """
        if not self._cache_hits:
            return 0.0
        # Use the last provider seen, or fall back to Claude pricing
        last_provider = self._responses[-1].provider if self._responses else "Claude"
        prompt_rate, completion_rate = _PRICING_TABLE.get(last_provider, (0.003, 0.015))
        avg_prompt_cost = (self._avg_tokens_per_call * 0.7 / 1000.0) * prompt_rate
        avg_completion_cost = (
            self._avg_tokens_per_call * 0.3 / 1000.0
        ) * completion_rate
        savings = self._cache_hits * (avg_prompt_cost + avg_completion_cost)
        return round(savings, 6)

    def get_session_summary(self) -> CostSummary:
        """Return a full cost telemetry summary for this session.

        Returns:
            A CostSummary model with all accumulated metrics.
        """
        prompt_tokens = sum(r.prompt_tokens for r in self._responses)
        completion_tokens = sum(r.completion_tokens for r in self._responses)
        total_tokens = sum(r.total_tokens for r in self._responses)
        return CostSummary(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            estimated_cost_usd=self.get_total_cost(),
            cache_savings_usd=self.get_cache_savings(),
            call_count=len(self._responses),
            cache_hits=self._cache_hits,
        )

    def reset(self) -> None:
        """Clear all recorded data for reuse in a new session."""
        self._responses.clear()
        self._cache_hits = 0
        logger.info("CostManager reset")
