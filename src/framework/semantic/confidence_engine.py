"""ConfidenceEngine — scores semantic classification confidence deterministically.

Produces a ConfidenceScore for each classification dimension (feature_name,
use_case, provider). When the score falls below the configured threshold,
``requires_llm`` is set to True, signalling that an LLM call is needed.

Part of the Semantic Layer (Sprint 3).
"""

from typing import List
from framework.models.callgraph import RepositoryConvention
from framework.models.semantic import ConfidenceScore
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class ConfidenceEngine:
    """Computes deterministic confidence scores for semantic classification.

    Scoring is based on overlap between candidates and known conventions,
    without invoking any LLM.
    """

    def __init__(self, threshold: float = 0.85) -> None:
        """Initialise with a default confidence threshold.

        Args:
            threshold: Minimum confidence below which LLM fallback is required.
        """
        self._threshold = threshold
        logger.debug("ConfidenceEngine initialised with threshold=%.2f", threshold)

    def score_feature_name(
        self,
        candidates: List[str],
        convention: RepositoryConvention,
    ) -> ConfidenceScore:
        """Score confidence for feature name candidates.

        Confidence = proportion of candidates that appear in the known
        feature naming dictionary of the convention.

        Args:
            candidates: Candidate feature name strings to score.
            convention: RepositoryConvention providing known feature names.

        Returns:
            A ConfidenceScore instance.
        """
        if not candidates:
            return self._zero_score("feature_name", candidates)

        known = set(convention.naming_dictionary.feature_naming)
        if not known:
            # No reference set — use taxonomy overlap as fallback
            return self._taxonomy_fallback("feature_name", candidates, convention)

        matches = sum(1 for c in candidates if c in known)
        value = matches / len(candidates)
        return self._make_score(value, "feature_name", candidates)

    def score_use_case(
        self,
        candidates: List[str],
        taxonomy: List[str],
    ) -> ConfidenceScore:
        """Score confidence for use-case candidates against taxonomy.

        Confidence = proportion of candidates that appear in the taxonomy.

        Args:
            candidates: Candidate use-case strings to score.
            taxonomy: Business domain taxonomy terms.

        Returns:
            A ConfidenceScore instance.
        """
        if not candidates or not taxonomy:
            return self._zero_score("use_case", candidates)

        taxonomy_set = {t.lower() for t in taxonomy}
        matches = sum(1 for c in candidates if c.lower() in taxonomy_set)
        value = matches / len(candidates)
        return self._make_score(value, "use_case", candidates)

    def score_provider(
        self,
        detected_imports: List[str],
    ) -> ConfidenceScore:
        """Score confidence for provider detection from import statements.

        Confidence is high (1.0) when a well-known provider SDK module is
        present, lower when only generic HTTP client imports are found.

        Args:
            detected_imports: List of imported module names.

        Returns:
            A ConfidenceScore instance.
        """
        # Known SDK module prefixes that definitively identify a provider
        known_providers = {
            "openai",
            "anthropic",
            "google.generativeai",
            "google.genai",
            "groq",
            "cohere",
            "mistral",
            "ollama",
            "boto3",
            "azure.ai",
            "azure.openai",
        }
        # Generic HTTP clients — lower confidence
        http_clients = {"requests", "httpx", "aiohttp", "urllib"}

        import_set = {imp.lower().split(".")[0] for imp in detected_imports}
        if import_set & known_providers:
            return self._make_score(1.0, "provider", detected_imports)
        if import_set & http_clients:
            return self._make_score(0.5, "provider", detected_imports)
        return self._zero_score("provider", detected_imports)

    def requires_llm_review(
        self,
        score: ConfidenceScore,
        threshold: float | None = None,
    ) -> bool:
        """Return True if the score is below the LLM fallback threshold.

        Args:
            score: The ConfidenceScore to evaluate.
            threshold: Override the instance threshold for this call.

        Returns:
            True when LLM review is required.
        """
        effective_threshold = threshold if threshold is not None else self._threshold
        return score.value < effective_threshold

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _make_score(
        self,
        value: float,
        classification: str,
        candidates: List[str],
    ) -> ConfidenceScore:
        """Build a ConfidenceScore and set ``requires_llm`` flag.

        Args:
            value: Raw confidence value in [0, 1].
            classification: The classification dimension label.
            candidates: The candidate strings that were scored.

        Returns:
            A populated ConfidenceScore.
        """
        requires_llm = value < self._threshold
        logger.debug(
            "ConfidenceEngine: %s score=%.3f requires_llm=%s",
            classification,
            value,
            requires_llm,
        )
        return ConfidenceScore(
            value=value,
            classification=classification,
            method="deterministic",
            candidates=candidates,
            requires_llm=requires_llm,
        )

    def _zero_score(
        self,
        classification: str,
        candidates: List[str],
    ) -> ConfidenceScore:
        """Return a zero-confidence score (no data to score).

        Args:
            classification: The classification dimension label.
            candidates: The candidate list (may be empty).

        Returns:
            A ConfidenceScore with value=0.0 and requires_llm=True.
        """
        return ConfidenceScore(
            value=0.0,
            classification=classification,
            method="deterministic",
            candidates=candidates,
            requires_llm=True,
        )

    def _taxonomy_fallback(
        self,
        classification: str,
        candidates: List[str],
        convention: RepositoryConvention,
    ) -> ConfidenceScore:
        """Fall back to taxonomy matching when no feature naming reference exists.

        Args:
            classification: The classification dimension label.
            candidates: Candidate strings.
            convention: RepositoryConvention with business_taxonomy.

        Returns:
            A ConfidenceScore based on taxonomy overlap.
        """
        taxonomy_set = {t.lower() for t in convention.business_taxonomy}
        if not taxonomy_set:
            return self._zero_score(classification, candidates)
        matches = sum(
            1 for c in candidates if any(t in c.lower() for t in taxonomy_set)
        )
        value = matches / len(candidates)
        return self._make_score(value, classification, candidates)
