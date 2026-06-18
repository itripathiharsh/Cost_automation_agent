"""Error & Exception Hierarchy for the Repository Governance Framework.

Every component must raise typed exceptions inheriting from GovernanceError.
"""

import logging
from typing import Any, Dict, Optional

# Setup module logging
logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


class GovernanceError(Exception):
    """Base exception class for all governance errors.

    Contains standardized error metadata: status, success, failure,
    warnings, execution_time, error_type, error_message, stack_trace, and output_model.
    """

    def __init__(
        self,
        message: str,
        warnings: Optional[list[str]] = None,
        execution_time: float = 0.0,
        error_type: Optional[str] = None,
        stack_trace: Optional[str] = None,
        output_model: Optional[Any] = None,
    ) -> None:
        super().__init__(message)
        self.status: str = "failure"
        self.success: bool = False
        self.failure: bool = True
        self.warnings: list[str] = warnings or []
        self.execution_time: float = execution_time
        self.error_type: str = error_type or self.__class__.__name__
        self.error_message: str = message
        self.stack_trace: Optional[str] = stack_trace
        self.output_model: Optional[Any] = output_model
        logger.error("GovernanceError raised: %s - %s", self.error_type, message)

    def to_dict(self) -> Dict[str, Any]:
        """Convert error fields to a standard response dictionary contract.

        Returns:
            A dictionary containing the error contract details.
        """
        return {
            "status": self.status,
            "success": self.success,
            "failure": self.failure,
            "warnings": self.warnings,
            "execution_time": self.execution_time,
            "error_type": self.error_type,
            "error_message": self.error_message,
            "stack_trace": self.stack_trace,
            "output_model": self.output_model,
        }


# --- Repository Scanner exceptions ---
class ScannerError(GovernanceError):
    """Base exception for Repository Scanner errors."""


class RepositoryNotFoundError(ScannerError):
    """Raised when the specified repository path does not exist."""


class UnsupportedRepositoryError(ScannerError):
    """Raised when repository format/type is not supported."""


class InvalidRepositoryStructureError(ScannerError):
    """Raised when repository directory structure is corrupt or invalid."""


# --- AST Analyzer exceptions ---
class ASTError(GovernanceError):
    """Base exception for AST Analyzer errors."""


class ParserInitializationError(ASTError):
    """Raised when AST parsing engine (Tree-sitter/LibCST) fails to initialize."""


class ASTParsingError(ASTError):
    """Raised when syntax parsing fails for a file."""


class UnsupportedLanguageError(ASTError):
    """Raised when encountering a file in an unsupported language."""


class SyntaxTreeCorruptedError(ASTError):
    """Raised when syntax tree operations corruption occurs."""


# --- Dependency Analyzer exceptions ---
class DependencyError(GovernanceError):
    """Base exception for Dependency Analyzer errors."""


class DependencyResolutionError(DependencyError):
    """Raised when external package dependencies cannot be parsed."""


class UnknownProviderError(DependencyError):
    """Raised when a dependency provider is invalid or unrecognized."""


class CircularDependencyError(DependencyError):
    """Raised when dependency analyzer detects a circular reference."""


# --- Learning exceptions ---
class LearningError(GovernanceError):
    """Base exception for Pattern Learning Engine errors."""


class PatternLearningError(LearningError):
    """Raised when naming or format pattern training fails."""


class ConventionInferenceError(LearningError):
    """Raised when learning fails to infer local repository conventions."""


class SemanticCacheError(LearningError):
    """Raised when semantic cache operations fail."""


# --- Compliance/Rule exceptions ---
class ComplianceError(GovernanceError):
    """Base exception for Compliance Engine errors."""


class RuleExecutionError(ComplianceError):
    """Raised when evaluating a rule fails during execution."""


class InvalidRuleConfiguration(ComplianceError):
    """Raised when rule definition or file has schema violations."""


class PluginRuleConflictError(ComplianceError):
    """Raised when duplicate or conflicting rules are registered."""


# --- Planning/Gap exceptions ---
class PlanningError(GovernanceError):
    """Base exception for Instrumentation Planner errors."""


class GapDetectionError(PlanningError):
    """Raised when gap detection logic fails to verify violations."""


class PatchPlanningError(PlanningError):
    """Raised when instrumentation planner blueprint creation fails."""


class ContextPropagationError(PlanningError):
    """Raised when tracing context parameters through helper chains fails."""


# --- Patch Generation exceptions ---
class PatchGenerationError(GovernanceError):
    """Base exception for Patch Generator errors."""


class UnsupportedTransformationError(PatchGenerationError):
    """Raised when LibCST transformer cannot perform requested modification."""


class CallSiteUpdateError(PatchGenerationError):
    """Raised when updating callsites fails or breaks signatures."""


# --- Validation exceptions ---
class ValidationError(GovernanceError):
    """Base exception for Validation Engine errors."""


class SyntaxValidationError(ValidationError):
    """Raised when modified code fails basic syntax compilation."""


class ImportValidationError(ValidationError):
    """Raised when generated imports break scopes or are missing."""


class ASTValidationError(ValidationError):
    """Raised when generated AST fails integrity verification."""


class DuplicateInstrumentationError(ValidationError):
    """Raised when duplicate instrumentation blocks are detected in validation."""


# --- Reporting exceptions ---
class ReportingError(GovernanceError):
    """Base exception for Report Generator errors."""


class ReportGenerationError(ReportingError):
    """Raised when report creation fails."""


class DashboardSerializationError(ReportingError):
    """Raised when converting coverage metrics for dashboard fails."""


# --- LLM exceptions ---
class LLMError(GovernanceError):
    """Base exception for all LLM provider errors."""


class LLMProviderError(LLMError):
    """Raised when an LLM SDK call or network request fails."""


class LLMTokenLimitError(LLMError):
    """Raised when a prompt exceeds the provider's maximum token limit."""


class LLMTimeoutError(LLMError):
    """Raised when an LLM request exceeds the configured timeout."""


class LLMSDKNotInstalledError(LLMError):
    """Raised when the required LLM provider SDK package is not installed."""


# --- Cache exceptions ---
class CacheError(GovernanceError):
    """Base exception for cache layer errors."""


class CacheWriteError(CacheError):
    """Raised when writing to the cache persistence layer fails."""


class CacheReadError(CacheError):
    """Raised when loading from the cache persistence layer fails."""


class CacheInvalidationError(CacheError):
    """Raised when cache invalidation logic encounters an error."""


# --- Security exceptions ---
class SecurityError(GovernanceError):
    """Raised when security boundaries or paths are violated."""


# --- Orchestrator exceptions ---
class OrchestratorError(GovernanceError):
    """Base exception for orchestrator errors."""


class PipelineStageError(OrchestratorError):
    """Raised when a specific pipeline stage execution fails."""


class PipelineCancellationError(OrchestratorError):
    """Raised when a pipeline execution is cancelled."""
