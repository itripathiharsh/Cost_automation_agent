"""RuleContext — provides rule execution environment with access to indices and caches.

Part of the Governance Engine (Sprint 4).
"""

from typing import Any, Optional
from pydantic import BaseModel, ConfigDict
from framework.models.repository_index import RepositoryIndex
from framework.models.runtime import ExecutionContext
from framework.learning.semantic_memory import SemanticMemory
from framework.cache.rule_cache import RuleCache


class RuleContext(BaseModel):
    """Execution context passed to every governance rule during check evaluation."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    repository_index: RepositoryIndex
    execution_context: ExecutionContext
    semantic_memory: SemanticMemory
    rule_cache: RuleCache
    config: Optional[Any] = None
