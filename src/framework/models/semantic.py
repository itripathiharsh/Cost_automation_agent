"""Semantic Intelligence Models for context, chunking, confidence, and cost.

Part of the Semantic Intelligence Layer (Sprint 3).
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field
from framework.types import ChunkStrategy

logger = logging.getLogger(__name__)


class SemanticContext(BaseModel):
    """Optimized context object passed to the LLM for a specific function.

    Contains only the information needed for classification — never the
    entire repository or file.
    """

    context_id: UUID = Field(default_factory=uuid4)
    function_name: str = Field(..., min_length=1)
    file_path: str = Field(..., min_length=1)
    imports: List[str] = Field(default_factory=list)
    call_chain: List[str] = Field(default_factory=list)
    helper_signatures: List[str] = Field(default_factory=list)
    parent_handler: Optional[str] = None
    convention_hints: Dict[str, Any] = Field(default_factory=dict)
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class CodeChunk(BaseModel):
    """A bounded excerpt of source code selected for LLM consumption.

    Enforces a token budget and records the strategy used to build it.
    """

    chunk_id: UUID = Field(default_factory=uuid4)
    function_name: str = Field(..., min_length=1)
    file_path: str = Field(..., min_length=1)
    code_lines: List[str] = Field(default_factory=list)
    token_estimate: int = 0
    strategy: ChunkStrategy = ChunkStrategy.FUNCTION_ONLY
    truncated: bool = False


class ConfidenceScore(BaseModel):
    """Confidence measurement for a semantic classification decision.

    A value below the configured threshold triggers LLM fallback.
    """

    score_id: UUID = Field(default_factory=uuid4)
    value: float = Field(..., ge=0.0, le=1.0)
    classification: str = Field(..., min_length=1)
    method: str = "deterministic"
    candidates: List[str] = Field(default_factory=list)
    requires_llm: bool = False


class CostSummary(BaseModel):
    """Aggregated LLM cost telemetry for a single framework execution session."""

    summary_id: UUID = Field(default_factory=uuid4)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    cache_savings_usd: float = 0.0
    call_count: int = 0
    cache_hits: int = 0
    generated_at: datetime = Field(default_factory=datetime.utcnow)
