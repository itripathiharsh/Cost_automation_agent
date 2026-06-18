"""PatternLearningEngine — learns repository conventions from intelligence outputs.

Orchestrates ConventionLearner to deterministically infer naming patterns,
business taxonomy, helper structures, context variables, and logging style.
Produces a RepositoryConvention and stores results in SemanticMemory.

The engine never learns compliance violations or incorrect implementations —
only existing repository conventions.

Part of the Learning Layer (Sprint 3).
"""

import time
from typing import Any, Optional
from framework.exceptions import ConventionInferenceError, PatternLearningError
from framework.interfaces.interfaces import Analyzer
from framework.learning.convention_learner import ConventionLearner
from framework.learning.semantic_memory import SemanticMemory
from framework.models.callgraph import (
    ContextDictionary,
    NamingDictionary,
    RepositoryConvention,
)
from framework.models.repository_index import RepositoryIndex
from framework.models.results import LearningResult, PerformanceMetrics
from framework.models.runtime import ExecutionContext
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class PatternLearningEngine(Analyzer):
    """Deterministic repository convention learner.

    Consumes a RepositoryIndex and produces a RepositoryConvention that
    encodes the repository's naming style, domain taxonomy, helper patterns,
    context variables, and logging convention.

    LLM calls are NOT made by this engine — all inference is deterministic.
    """

    def __init__(
        self,
        convention_learner: Optional[ConventionLearner] = None,
        semantic_memory: Optional[SemanticMemory] = None,
    ) -> None:
        """Initialise with optional injected dependencies.

        Args:
            convention_learner: ConventionLearner instance; created if not provided.
            semantic_memory: SemanticMemory instance; created if not provided.
        """
        self._learner = convention_learner or ConventionLearner()
        self._memory = semantic_memory or SemanticMemory()
        logger.debug("PatternLearningEngine initialised")

    # ------------------------------------------------------------------
    # Analyzer interface
    # ------------------------------------------------------------------

    def initialize(self, config: Any) -> None:
        """Accept configuration (no-op — configuration is read from RepositoryIndex).

        Args:
            config: FrameworkConfig or similar; unused here.
        """
        logger.debug("PatternLearningEngine.initialize called")

    def execute(self, context: Any) -> LearningResult:
        """Learn repository conventions from the ExecutionContext.

        Extracts the RepositoryIndex from context and delegates all
        sub-learning steps to ConventionLearner. Updates
        ``context.repository_convention`` with the learned result.

        Args:
            context: ExecutionContext containing repository intelligence data.

        Returns:
            LearningResult with the RepositoryConvention as output.

        Raises:
            PatternLearningError: If convention inference fails critically.
        """
        start = time.monotonic()
        if not isinstance(context, ExecutionContext):
            raise PatternLearningError(
                "PatternLearningEngine.execute requires an ExecutionContext"
            )

        try:
            # Build or extract RepositoryIndex
            index = self._build_index(context)
            convention = self._learn_conventions(index)
            context.repository_convention = convention
            self._persist_to_memory(convention)

            elapsed_ms = (time.monotonic() - start) * 1000
            metrics = PerformanceMetrics(
                execution_time_ms=elapsed_ms,
                files_processed=index.repository_manifest.metadata.total_files,
            )
            logger.info(
                "PatternLearningEngine completed in %.1fms — confidence=%.2f",
                elapsed_ms,
                convention.confidence,
            )
            from framework.types import ComponentStatus

            return LearningResult(
                status=ComponentStatus.SUCCESS,
                output=convention,
                execution_time_ms=elapsed_ms,
                metrics=metrics,
            )
        except ConventionInferenceError:
            raise
        except Exception as exc:
            raise PatternLearningError(f"Pattern learning failed: {exc}") from exc

    def validate(self) -> bool:
        """Always returns True — output is validated via Pydantic model."""
        return True

    def cleanup(self) -> None:
        """No resource cleanup required."""

    # ------------------------------------------------------------------
    # Internal learning steps
    # ------------------------------------------------------------------

    def _build_index(self, context: ExecutionContext) -> RepositoryIndex:
        """Construct a RepositoryIndex from the ExecutionContext fields.

        Args:
            context: The active ExecutionContext.

        Returns:
            A RepositoryIndex assembled from context fields.
        """
        return RepositoryIndex(
            repository_manifest=context.repository_manifest,
            ast_index=context.ast_index,
            dependency_inventory=context.dependency_inventory,
            call_graph=context.call_graph,
            repository_convention=context.repository_convention,
        )

    def _learn_conventions(self, index: RepositoryIndex) -> RepositoryConvention:
        """Run all sub-learning steps and assemble a RepositoryConvention.

        Args:
            index: The unified RepositoryIndex snapshot.

        Returns:
            A fully populated RepositoryConvention with confidence score.

        Raises:
            ConventionInferenceError: If any learning sub-step raises.
        """
        try:
            functions = index.ast_index.functions
            manifest = index.repository_manifest
            call_graph = index.call_graph

            # 1. Naming style
            func_names = [fn.name for fn in functions]
            naming_style = self._learner.detect_naming_style(func_names)

            # 2. Business taxonomy
            taxonomy = self._learner.infer_taxonomy(index.ast_index, manifest)

            # 3. Feature names
            feature_names = self._learner.extract_feature_names(functions)

            # 4. Use cases
            use_cases = self._learner.extract_use_cases(functions, taxonomy)

            # 5. Helper patterns
            helper_patterns = self._learner.extract_helper_patterns(functions)

            # 6. Context variable mapping
            context_vars = self._learner.learn_context_variables(call_graph)

            # 7. Logging convention
            logging_style = self._learner.learn_logging_convention(index.ast_index)

            # Build sub-models
            naming_dict = NamingDictionary(
                feature_naming=feature_names,
                use_cases=use_cases,
                helper_naming=helper_patterns,
                logging_style=logging_style,
                context_naming=list(context_vars.keys()),
            )
            context_dict = ContextDictionary(variables=context_vars)

            # Compute confidence: proportion of categories that yielded results
            filled = sum(
                [
                    bool(feature_names),
                    bool(use_cases),
                    bool(taxonomy),
                    bool(helper_patterns),
                    bool(context_vars),
                    logging_style != "unknown",
                ]
            )
            confidence = filled / 6.0

            convention = RepositoryConvention(
                naming_dictionary=naming_dict,
                context_dictionary=context_dict,
                logging_style=logging_style,
                helper_patterns=helper_patterns,
                business_taxonomy=taxonomy,
                confidence=confidence,
            )
            logger.info(
                "Learned convention: style=%s taxonomy=%s confidence=%.2f",
                naming_style,
                taxonomy,
                confidence,
            )
            return convention
        except Exception as exc:
            raise ConventionInferenceError(
                f"Failed to infer repository conventions: {exc}"
            ) from exc

    def _persist_to_memory(self, convention: RepositoryConvention) -> None:
        """Persist learned convention data to SemanticMemory for future runs.

        Args:
            convention: The RepositoryConvention to remember.
        """
        self._memory.remember_feature_names(convention.naming_dictionary.feature_naming)
        self._memory.remember_taxonomy(convention.business_taxonomy)
        self._memory.remember("logging_style", convention.logging_style)
        self._memory.remember("helper_patterns", convention.helper_patterns)
        self._memory.remember("confidence", convention.confidence)
        logger.debug("PatternLearningEngine: persisted convention to SemanticMemory")
