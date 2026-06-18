"""Compliance and Violation Models for the Repository Governance Framework.

Contains enums, data schemas, and score aggregates representing compliance checks
and repository gap summaries.
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field
from framework.types import RuleSeverity, RuleState, RulePriority, DependencyType

logger = logging.getLogger(__name__)


class Violation(BaseModel):
    """Represents a specific compliance rule violation detected in the repository."""

    violation_id: UUID = Field(default_factory=uuid4)
    rule_id: str = Field(..., min_length=1)
    file_path: str = Field(..., min_length=1)
    function_name: Optional[str] = None
    line_number: int = 0
    severity: RuleSeverity = RuleSeverity.MEDIUM
    message: str = Field(..., min_length=1)
    confidence: float = 1.0
    details: Dict[str, Any] = Field(default_factory=dict)
    detected_at: datetime = Field(default_factory=datetime.utcnow)


class RuleResult(BaseModel):
    """Contains the evaluation result for a single governance rule execution."""

    rule_id: str = Field(..., min_length=1)
    status: RuleState = RuleState.WAITING
    warnings: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    violations: List[Violation] = Field(default_factory=list)
    execution_time_ms: float = 0.0
    retries_count: int = 0
    cache_hit: bool = False
    metrics: Dict[str, Any] = Field(default_factory=dict)


class ComplianceResult(BaseModel):
    """The master outcome of evaluating a repository against all governance rules."""

    result_id: UUID = Field(default_factory=uuid4)
    execution_id: UUID
    violations: List[Violation] = Field(default_factory=list)
    passed_rules_count: int = 0
    failed_rules_count: int = 0
    skipped_rules_count: int = 0
    compliance_percentage: float = 100.0
    rule_results: List[RuleResult] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class Gap(BaseModel):
    """A human-actionable gap identified from one or more rule violations."""

    gap_id: UUID = Field(default_factory=uuid4)
    rule_id: str
    feature_name: Optional[str] = None
    use_case: Optional[str] = None
    provider: Optional[str] = None
    missing_element: str  # e.g. "record_event", "latency", "logger"
    action_required: str
    severity: RuleSeverity = RuleSeverity.MEDIUM


class GapGroup(BaseModel):
    """Group of related compliance gaps categorized by a shared dimension."""

    group_key: str  # e.g. "openai" (provider) or "interview" (use-case)
    gaps: List[Gap] = Field(default_factory=list)
    impact_score: float = 0.0  # Weighted severity score across all gaps in this group


class GapSummary(BaseModel):
    """Aggregated compliance gap metrics across the repository."""

    summary_id: UUID = Field(default_factory=uuid4)
    groups: List[GapGroup] = Field(default_factory=list)
    total_gaps: int = 0
    critical_gaps: int = 0
    warning_gaps: int = 0
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class RepositoryScore(BaseModel):
    """Consolidated metric dashboard representing overall repository health."""

    score_id: UUID = Field(default_factory=uuid4)
    coverage_percentage: float = 0.0
    compliance_percentage: float = 0.0
    rule_pass_rate: float = 0.0
    rule_fail_rate: float = 0.0
    plugin_coverage: Dict[str, float] = Field(default_factory=dict)
    provider_coverage: Dict[str, float] = Field(default_factory=dict)
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class RuleDefinition(BaseModel):
    """Serialized JSON/YAML configuration definition for a rule."""

    rule_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    description: str = ""
    severity: RuleSeverity = RuleSeverity.MEDIUM
    priority: RulePriority = RulePriority.MEDIUM
    plugin_owner: str = ""
    dependencies: List[str] = Field(default_factory=list)
    dependency_type: DependencyType = DependencyType.HARD
    condition: Dict[str, Any] = Field(default_factory=dict)
    action: str = "REPORT"  # REPORT, WARN, ERROR, PLAN_PATCH, MANUAL_REVIEW, SKIP
