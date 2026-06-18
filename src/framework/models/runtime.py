"""Runtime Framework execution and caching models.

Part of the Core Data Models (Phase 1, Part 5).
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field
from framework.models.manifest import RepositoryManifest
from framework.models.ast import ASTIndex
from framework.models.dependency import DependencyInventory
from framework.models.callgraph import CallGraph, RepositoryConvention
from framework.types import ExecutionMode

logger = logging.getLogger(__name__)


class SemanticCacheEntry(BaseModel):
    """Cache entry storing a business classification inferred for one function.

    Keyed by ``content_hash`` so stale entries are invalidated when
    the underlying source code changes.
    """

    cache_id: UUID = Field(default_factory=uuid4)
    repository_id: UUID
    file_path: str = Field(..., min_length=1)
    function_name: str = Field(..., min_length=1)
    content_hash: str = Field(..., min_length=1)
    feature_name: Optional[str] = None
    use_case: Optional[str] = None
    provider: Optional[str] = None
    service_type: Optional[str] = None
    confidence: float = 0.0
    llm_provider: Optional[str] = None
    prompt_version: str = "1.0.0"
    framework_version: str = "0.1.0"
    cache_version: int = 1
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class ExecutionContext(BaseModel):
    """Central working memory containing all mutable pipeline states.

    This is the single mutable object passed through the pipeline.
    Read-only intelligence snapshots are stored in ``repository_index``.
    """

    execution_id: UUID = Field(default_factory=uuid4)
    repository_manifest: RepositoryManifest
    ast_index: ASTIndex
    dependency_inventory: DependencyInventory
    call_graph: CallGraph
    repository_convention: Optional[RepositoryConvention] = None
    repository_index: Optional[Any] = (
        None  # RepositoryIndex — typed as Any to avoid circular import
    )
    active_plugins: List[str] = Field(default_factory=list)
    loaded_rules: List[Any] = Field(default_factory=list)
    semantic_cache: Optional[SemanticCacheEntry] = None
    runtime_configuration: Dict[str, Any] = Field(default_factory=dict)
    execution_mode: ExecutionMode
    dry_run: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Orchestration Extensions
    current_stage: Optional[str] = None
    completed_stages: List[str] = Field(default_factory=list)
    failed_stages: List[str] = Field(default_factory=list)
    elapsed_time: float = 0.0
    cancellation_token: Optional[Any] = None
    telemetry: Dict[str, Any] = Field(default_factory=dict)
    repository_path: Optional[str] = None
    active_profile: Optional[str] = None
