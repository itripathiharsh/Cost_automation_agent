"""AST Analysis Models representing nodes, symbols, classes, functions, and parser index.

Part of the Core Data Models (Phase 1, Part 2).
"""

import logging
from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field
from framework.types import ASTNodeType, SymbolType

logger = logging.getLogger(__name__)


class ASTNode(BaseModel):
    """Base class representing a parsed syntax node in the AST index."""

    node_id: UUID = Field(default_factory=uuid4)
    node_type: ASTNodeType
    file_path: str = Field(..., min_length=1)
    start_line: int
    end_line: int
    start_column: int
    parent_node: Optional[UUID] = None
    children: List[UUID] = Field(default_factory=list)
    scope: Optional[str] = None


class Symbol(ASTNode):
    """Model representing a variable or symbol defined within the repository."""

    symbol_id: UUID = Field(default_factory=uuid4)
    name: str = Field(..., min_length=1)
    symbol_type: SymbolType
    defined_line: int
    references: List[int] = Field(default_factory=list)
    inferred_type: Optional[str] = None


class FunctionNode(ASTNode):
    """Model representing a function or method defined inside a file or class."""

    function_id: UUID = Field(default_factory=uuid4)
    name: str = Field(..., min_length=1)
    class_name: Optional[str] = None
    parameters: List[Any] = Field(default_factory=list)
    return_type: Optional[str] = None
    decorators: List[str] = Field(default_factory=list)
    called_functions: List[str] = Field(default_factory=list)
    caller_functions: List[str] = Field(default_factory=list)
    contains_paid_call: bool = False
    contains_record_event: bool = False
    contains_logger: bool = False


class ClassNode(ASTNode):
    """Model representing a class definition."""

    class_id: UUID = Field(default_factory=uuid4)
    class_name: str = Field(..., min_length=1)
    parent_classes: List[str] = Field(default_factory=list)
    decorators: List[str] = Field(default_factory=list)
    methods: List[FunctionNode] = Field(default_factory=list)
    variables: List[str] = Field(default_factory=list)


class ImportNode(ASTNode):
    """Model representing an import statement, module alias, or symbol import."""

    import_id: UUID = Field(default_factory=uuid4)
    module: str = Field(..., min_length=1)
    imported_name: Optional[str] = None
    alias: Optional[str] = None
    line_number: int
    provider_detected: bool = False
    provider_name: Optional[str] = None


class ASTIndex(BaseModel):
    """Master repository-wide index consolidating all parsed syntax nodes."""

    repository_id: UUID
    indexed_files: int
    parser: str
    functions: List[FunctionNode] = Field(default_factory=list)
    classes: List[ClassNode] = Field(default_factory=list)
    imports: List[ImportNode] = Field(default_factory=list)
    symbols: List[Symbol] = Field(default_factory=list)
    decorators: List[str] = Field(default_factory=list)
    exceptions: List[str] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.utcnow)
