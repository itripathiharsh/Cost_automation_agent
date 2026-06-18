"""Call Graph and Execution Flow Models.

Part of the Core Data Models (Phase 1, Part 4).
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field
from framework.models.dependency import Provider
from framework.types import CallNodeType, CallEdgeType

logger = logging.getLogger(__name__)


class CallNode(BaseModel):
    """Model representing a function block node participating in code paths."""

    node_id: UUID = Field(default_factory=uuid4)
    function_name: str = Field(..., min_length=1)
    file_path: str = Field(..., min_length=1)
    node_type: CallNodeType
    parent_node: Optional[UUID] = None
    child_nodes: List[UUID] = Field(default_factory=list)
    depth: int = 0
    contains_provider_call: bool = False
    execution_order: int = 0


class CallEdge(BaseModel):
    """Model representing execution references from caller to callee."""

    edge_id: UUID = Field(default_factory=uuid4)
    source_node: UUID
    target_node: UUID
    edge_type: CallEdgeType
    conditional: bool = False
    recursive: bool = False


class ExecutionPath(BaseModel):
    """Model representing one complete execution path from entry point to provider call."""

    path_id: UUID = Field(default_factory=uuid4)
    entry_point: str = Field(..., min_length=1)
    nodes: List[CallNode] = Field(default_factory=list)
    provider: Optional[Provider] = None
    depth: int = 0
    execution_type: Optional[str] = None


class ContextFlow(BaseModel):
    """Model representing how cost context variables propagate across helper chains."""

    flow_id: UUID = Field(default_factory=uuid4)
    context_variable: str = Field(..., min_length=1)
    origin_node: UUID
    propagated_nodes: List[UUID] = Field(default_factory=list)
    missing_nodes: List[UUID] = Field(default_factory=list)
    propagation_complete: bool = False


class NamingDictionary(BaseModel):
    """Aggregate model representing conventions used for naming variables/features."""

    feature_naming: List[str] = Field(default_factory=list)
    use_cases: List[str] = Field(default_factory=list)
    helper_naming: List[str] = Field(default_factory=list)
    logging_style: Optional[str] = None
    context_naming: List[str] = Field(default_factory=list)


class ContextDictionary(BaseModel):
    """Dictionary model matching context variable aliases to standard framework keys."""

    variables: Dict[str, str] = Field(default_factory=dict)


class RepositoryConvention(BaseModel):
    """Aggregate model describing repository-specific coding patterns."""

    convention_id: UUID = Field(default_factory=uuid4)
    naming_dictionary: NamingDictionary
    context_dictionary: ContextDictionary
    logging_style: Optional[str] = None
    helper_patterns: List[str] = Field(default_factory=list)
    business_taxonomy: List[str] = Field(default_factory=list)
    confidence: float = 0.0


class CallGraph(BaseModel):
    """Master class representing the complete directory call structure graph."""

    graph_id: UUID = Field(default_factory=uuid4)
    nodes: List[CallNode] = Field(default_factory=list)
    edges: List[CallEdge] = Field(default_factory=list)
    entry_points: List[str] = Field(default_factory=list)
    execution_paths: List[ExecutionPath] = Field(default_factory=list)
    context_flow: List[ContextFlow] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.utcnow)
