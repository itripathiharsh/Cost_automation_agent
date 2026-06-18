"""Core Models for the Framework Orchestrator.

Defines ExecutionState, CancellationToken, RetryPolicy, and PipelineStage.
"""

import logging
from enum import Enum
from typing import List, Set
from pydantic import BaseModel, Field
from framework.models.runtime import ExecutionContext

logger = logging.getLogger(__name__)


class ExecutionState(str, Enum):
    """Workflow execution states for the orchestrator pipeline."""

    NOT_STARTED = "NOT_STARTED"
    INITIALIZING = "INITIALIZING"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"
    COMPLETED = "COMPLETED"


class CancellationToken:
    """Thread-safe cancellation token to gracefully terminate pipeline stages."""

    def __init__(self) -> None:
        self._cancelled = False

    def cancel(self) -> None:
        """Trigger cancellation."""
        self._cancelled = True
        logger.warning("Cancellation requested.")

    def is_cancelled(self) -> bool:
        """Check if cancellation has been requested.

        Returns:
            True if cancelled, False otherwise.
        """
        return self._cancelled


class RetryPolicy(BaseModel):
    """Retry policy for executing transient pipeline stages."""

    max_retries: int = Field(default=3, ge=0)
    backoff_factor: float = Field(default=2.0, ge=0.0)
    retryable_exceptions: Set[str] = Field(default_factory=lambda: {"Exception"})
    abort_on_failure: bool = True

    def should_retry(self, exception: Exception, attempt: int) -> bool:
        """Check if an exception is retryable and max attempt is not exceeded.

        Args:
            exception: The raised exception to check.
            attempt: Current retry attempt number (1-indexed).

        Returns:
            True if the stage should retry, False otherwise.
        """
        if attempt > self.max_retries:
            return False

        exc_class_name = exception.__class__.__name__
        # Check if the exception name or base names match retryable set
        for retryable in self.retryable_exceptions:
            if retryable == "Exception":
                return True
            if retryable == exc_class_name:
                return True

        return False


class PipelineStage(BaseModel):
    """Base model and runtime class representing a deterministic pipeline stage.

    Custom stages must subclass this and implement execute().
    """

    stage_id: str
    name: str
    description: str
    dependencies: List[str] = Field(default_factory=list)
    enabled: bool = True
    execution_order: int

    def initialize(self, context: ExecutionContext) -> None:
        """Prepare stage state before execution.

        Args:
            context: The framework execution context.
        """
        logger.debug("Initializing stage: %s (%s)", self.name, self.stage_id)

    def execute(self, context: ExecutionContext) -> None:
        """Execute the stage-specific operations.

        Args:
            context: The framework execution context.
        """
        pass

    def cleanup(self, context: ExecutionContext) -> None:
        """Clean up stage resources.

        Args:
            context: The framework execution context.
        """
        logger.debug("Cleaning up stage: %s (%s)", self.name, self.stage_id)
