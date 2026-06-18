"""Unified RepositoryIndex model consolidating all intelligence pipeline outputs.

RepositoryIndex is an immutable data snapshot produced after the full
intelligence pipeline (Scanner → AST → Dependency → CallGraph → Learning).
Downstream components consume RepositoryIndex for read-only access instead
of receiving individual models as separate arguments.

Part of the Semantic Intelligence Layer — Sprint 3 (Sprint 2 Blocker).
"""

import logging
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field
from framework.models.manifest import RepositoryManifest
from framework.models.ast import ASTIndex
from framework.models.dependency import DependencyInventory
from framework.models.callgraph import CallGraph, RepositoryConvention
from framework.version import __version__

logger = logging.getLogger(__name__)


class RepositoryIndex(BaseModel):
    """Unified immutable snapshot of all repository intelligence outputs.

    Produced once per pipeline run and consumed by all downstream semantic,
    compliance, and planning components.

    Attributes:
        index_id: Unique identifier for this index snapshot.
        repository_manifest: File/directory layout and metadata.
        ast_index: Parsed syntax nodes for all Python source files.
        dependency_inventory: Detected external providers and SDK packages.
        call_graph: Execution paths and context flow chains.
        repository_convention: Learned naming and structural conventions.
        generated_at: UTC timestamp of index generation.
        framework_version: Framework version that produced this index.
    """

    index_id: UUID = Field(default_factory=uuid4)
    repository_manifest: RepositoryManifest
    ast_index: ASTIndex
    dependency_inventory: DependencyInventory
    call_graph: CallGraph
    repository_convention: Optional[RepositoryConvention] = None
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    framework_version: str = __version__
