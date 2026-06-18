"""Typed component result models wrapping every pipeline stage output.

Every component produces a ComponentResult instead of returning raw models
directly. This enables uniform status reporting, performance metrics, and
warning propagation across the full pipeline.

Part of the Semantic Intelligence Layer — Sprint 3 (Sprint 2 Blocker).
"""

import logging
from datetime import datetime
from typing import Any, Generic, List, Optional, TypeVar
from uuid import UUID, uuid4
from pydantic import BaseModel, Field
from framework.types import ComponentStatus

logger = logging.getLogger(__name__)

# Generic output type bound to any Pydantic model or typed object
T = TypeVar("T")


class PerformanceMetrics(BaseModel):
    """Execution performance counters for a single component run."""

    execution_time_ms: float = 0.0
    files_processed: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    memory_usage_mb: float = 0.0


class ComponentResult(BaseModel, Generic[T]):
    """Generic typed result wrapper returned by every framework component.

    Provides a uniform contract for status, warnings, errors, metrics,
    and the strongly-typed output payload.
    """

    result_id: UUID = Field(default_factory=uuid4)
    status: ComponentStatus = ComponentStatus.SUCCESS
    execution_time_ms: float = 0.0
    warnings: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    metrics: PerformanceMetrics = Field(default_factory=PerformanceMetrics)
    output: Optional[Any] = None
    generated_at: datetime = Field(default_factory=datetime.utcnow)

    @classmethod
    def success(
        cls,
        output: Any,
        execution_time_ms: float = 0.0,
        warnings: Optional[List[str]] = None,
        metrics: Optional[PerformanceMetrics] = None,
    ) -> "ComponentResult[Any]":
        """Construct a successful result with output payload.

        Args:
            output: The typed output model produced by the component.
            execution_time_ms: Wall-clock time in milliseconds.
            warnings: Optional non-fatal warning messages.
            metrics: Optional performance metrics.

        Returns:
            A ComponentResult with SUCCESS status.
        """
        return cls(
            status=ComponentStatus.SUCCESS,
            output=output,
            execution_time_ms=execution_time_ms,
            warnings=warnings or [],
            metrics=metrics or PerformanceMetrics(execution_time_ms=execution_time_ms),
        )

    @classmethod
    def failure(
        cls,
        errors: List[str],
        execution_time_ms: float = 0.0,
        warnings: Optional[List[str]] = None,
    ) -> "ComponentResult[Any]":
        """Construct a failure result with error messages.

        Args:
            errors: List of error messages explaining the failure.
            execution_time_ms: Wall-clock time in milliseconds.
            warnings: Optional non-fatal warning messages.

        Returns:
            A ComponentResult with FAILURE status.
        """
        return cls(
            status=ComponentStatus.FAILURE,
            errors=errors,
            execution_time_ms=execution_time_ms,
            warnings=warnings or [],
        )

    @classmethod
    def skipped(cls, reason: str) -> "ComponentResult[Any]":
        """Construct a skipped result with an explanatory reason.

        Args:
            reason: Human-readable explanation for why execution was skipped.

        Returns:
            A ComponentResult with SKIPPED status.
        """
        return cls(
            status=ComponentStatus.SKIPPED,
            warnings=[f"Skipped: {reason}"],
        )


class ScannerResult(ComponentResult[Any]):
    """Result produced by the RepositoryScanner component."""


class ASTAnalysisResult(ComponentResult[Any]):
    """Result produced by the ASTAnalyzer component."""


class DependencyAnalysisResult(ComponentResult[Any]):
    """Result produced by the DependencyAnalyzer component."""


class CallGraphResult(ComponentResult[Any]):
    """Result produced by the CallGraphBuilder component."""


class LearningResult(ComponentResult[Any]):
    """Result produced by the PatternLearningEngine component."""
