"""Patch, ChangeSet, and Conflict Models for the Repository Governance Framework.

Defines schemas representing planned codebase modifications, overlaps,
validation results, and rollback metadata.
"""

import logging
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class ConflictType(str, Enum):
    """Types of instrumentation conflicts detected during planning."""

    DUPLICATE_IMPORT = "Duplicate Import"
    EXISTING_RECORD_EVENT = "Existing record_event"
    EXISTING_LOGGER = "Existing Logger"
    DUPLICATE_WRAPPER = "Duplicate Wrapper"
    FUNCTION_SIGNATURE_CONFLICT = "Function Signature Conflict"
    CALLSITE_CONFLICT = "Callsite Conflict"
    PARAMETER_CONFLICT = "Parameter Conflict"
    MANUAL_MERGE_REQUIRED = "Manual Merge Required"


class ConflictResolution(str, Enum):
    """Resolution actions applied to patch conflicts."""

    RESOLVED_AUTO = "Resolved Automatically"
    RESOLVED_MERGE = "Resolved by Merging"
    ESCALATED_MANUAL = "Escalated for Manual Review"
    SKIPPED = "Skipped"


class PatchConflict(BaseModel):
    """Details of an instrumentation collision and how it is resolved."""

    conflict_id: UUID = Field(default_factory=uuid4)
    conflict_type: ConflictType
    file_path: str
    target_node: Optional[str] = None
    message: str
    resolution: ConflictResolution = ConflictResolution.ESCALATED_MANUAL
    details: Dict[str, Any] = Field(default_factory=dict)


class PatchOperationType(str, Enum):
    """Individual atomic changes applied via CST."""

    ADD_IMPORT = "ADD_IMPORT"
    ADD_TIMER = "ADD_TIMER"
    ADD_RECORD_EVENT = "ADD_RECORD_EVENT"
    ADD_LOGGER = "ADD_LOGGER"
    MODIFY_SIGNATURE = "MODIFY_SIGNATURE"
    MODIFY_CALLSITE = "MODIFY_CALLSITE"
    ROLLBACK = "ROLLBACK"


class PatchOperation(BaseModel):
    """An atomic edit operation targeting a specific AST node or line."""

    operation_id: UUID = Field(default_factory=uuid4)
    operation_type: PatchOperationType
    target_node: Optional[str] = None  # Class or function name
    line_number: int = 0
    before_source: str = ""
    after_source: str = ""
    details: Dict[str, Any] = Field(default_factory=dict)


class PatchFile(BaseModel):
    """Collects all planned operations and conflicts for a single codebase file."""

    file_path: str
    operations: List[PatchOperation] = Field(default_factory=list)
    conflicts: List[PatchConflict] = Field(default_factory=list)
    before_source: str = ""
    after_source: str = ""
    is_modified: bool = False


class PatchSummary(BaseModel):
    """Aggregated statistics for a proposed patch set."""

    total_files: int = 0
    modified_files: int = 0
    total_operations: int = 0
    conflicts_detected: int = 0
    conflicts_resolved: int = 0
    conflicts_escalated: int = 0
    generation_time_ms: float = 0.0


class PatchPreview(BaseModel):
    """Summarizes changes and estimates confidence before applying a modification."""

    preview_id: UUID = Field(default_factory=uuid4)
    patch_files: List[PatchFile] = Field(default_factory=list)
    summary: PatchSummary = Field(default_factory=PatchSummary)
    impact_estimate: str = "LOW"  # LOW, MEDIUM, HIGH
    confidence: float = 1.0


class ChangeSet(BaseModel):
    """A logical repository modification aggregating files, diff previews, validation and rollback data."""

    changeset_id: UUID = Field(default_factory=uuid4)
    patch_id: UUID = Field(default_factory=uuid4)
    created_time: datetime = Field(default_factory=datetime.utcnow)
    modified_files: List[str] = Field(default_factory=list)
    operations: List[PatchOperation] = Field(default_factory=list)
    rollback_steps: List[str] = Field(default_factory=list)
    author: str = "Framework"
    framework_version: str = "0.1.0"
    previews: List[PatchPreview] = Field(default_factory=list)
    patch_files: List[PatchFile] = Field(default_factory=list)
    conflicts: List[PatchConflict] = Field(default_factory=list)
    validation_status: str = "PENDING"  # PENDING, PASSED, FAILED
    is_applied: bool = False
