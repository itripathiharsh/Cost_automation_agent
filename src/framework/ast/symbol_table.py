"""Symbol Table Builder component using LibCST.

Part of the Repository Intelligence Layer (Sprint 2).
"""

from typing import Any, Dict, List, Optional, Set

import libcst as cst
from libcst.metadata import PositionProvider

from framework.exceptions import ASTParsingError, ParserInitializationError
from framework.models.ast import Symbol
from framework.types import ASTNodeType, SymbolType
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class Scope:
    """Represents a lexical scope in the AST for symbol resolution."""

    def __init__(
        self, name: str, scope_type: str, parent: Optional["Scope"] = None
    ) -> None:
        self.name: str = name
        self.scope_type: str = scope_type  # "global", "class", "function"
        self.parent: Optional["Scope"] = parent
        self.symbols: Dict[str, Symbol] = {}

    def define(self, name: str, symbol: Symbol) -> None:
        """Define a new symbol in this scope."""
        self.symbols[name] = symbol

    def lookup(self, name: str) -> Optional[Symbol]:
        """Look up a symbol name recursively up the scope chain."""
        if name in self.symbols:
            return self.symbols[name]
        if self.parent:
            return self.parent.lookup(name)
        return None


class SymbolVisitor(cst.metadata.VisitorMetadataProvider[None]):
    """Visitor to collect definitions of classes, functions, parameters, variables and trace references."""

    METADATA_DEPENDENCIES = (PositionProvider,)

    def __init__(self, file_path: str) -> None:
        super().__init__()
        self.file_path: str = file_path
        self.symbols: List[Symbol] = []
        self.current_scope: Scope = Scope("Global", "global")
        self._defined_names: Set[str] = set()

    def _get_position(self, node: cst.CSTNode) -> tuple[int, int, int, int]:
        """Retrieve start_line, end_line, start_column, and end_column of a node."""
        pos = self.get_metadata(PositionProvider, node)
        return pos.start.line, pos.end.line, pos.start.column, pos.end.column

    def visit_ClassDef(self, node: cst.ClassDef) -> Optional[bool]:
        """Register class symbol and enter class scope."""
        start_line, end_line, start_col, _ = self._get_position(node)
        name = node.name.value

        # Define class symbol in parent (current) scope
        sym = Symbol(
            node_type=ASTNodeType.SYMBOL,
            file_path=self.file_path,
            start_line=start_line,
            end_line=end_line,
            start_column=start_col,
            scope=self.current_scope.name,
            name=name,
            symbol_type=SymbolType.CLASS,
            defined_line=start_line,
            references=[start_line],
        )
        self.current_scope.define(name, sym)
        self.symbols.append(sym)

        # Enter class scope
        self.current_scope = Scope(name, "class", self.current_scope)
        return True

    def leave_ClassDef(self, node: cst.ClassDef) -> None:
        """Exit class scope."""
        if self.current_scope.parent:
            self.current_scope = self.current_scope.parent

    def visit_FunctionDef(self, node: cst.FunctionDef) -> Optional[bool]:
        """Register function symbol and enter function scope."""
        start_line, end_line, start_col, _ = self._get_position(node)
        name = node.name.value

        # Define function symbol in parent (current) scope
        sym = Symbol(
            node_type=ASTNodeType.SYMBOL,
            file_path=self.file_path,
            start_line=start_line,
            end_line=end_line,
            start_column=start_col,
            scope=self.current_scope.name,
            name=name,
            symbol_type=SymbolType.FUNCTION,
            defined_line=start_line,
            references=[start_line],
        )
        self.current_scope.define(name, sym)
        self.symbols.append(sym)

        # Enter function scope
        self.current_scope = Scope(name, "function", self.current_scope)

        # Register parameters inside function scope
        for param in node.params.params:
            p_name = param.name.value
            p_start_line, p_end_line, p_start_col, _ = self._get_position(param)
            p_sym = Symbol(
                node_type=ASTNodeType.SYMBOL,
                file_path=self.file_path,
                start_line=p_start_line,
                end_line=p_end_line,
                start_column=p_start_col,
                scope=self.current_scope.name,
                name=p_name,
                symbol_type=SymbolType.PARAMETER,
                defined_line=p_start_line,
                references=[p_start_line],
            )
            self.current_scope.define(p_name, p_sym)
            self.symbols.append(p_sym)

        return True

    def leave_FunctionDef(self, node: cst.FunctionDef) -> None:
        """Exit function scope."""
        if self.current_scope.parent:
            self.current_scope = self.current_scope.parent

    def visit_Assign(self, node: cst.Assign) -> Optional[bool]:
        """Visit assignment to extract defined variables."""
        start_line, end_line, start_col, _ = self._get_position(node)

        # Extract targets recursively
        for target in node.targets:
            self._process_assignment_target(
                target.target, start_line, end_line, start_col
            )

        # Let child nodes visit normally to capture references on the RHS
        return True

    def visit_AnnAssign(self, node: cst.AnnAssign) -> Optional[bool]:
        """Visit annotated assignment to extract defined variables."""
        start_line, end_line, start_col, _ = self._get_position(node)
        self._process_assignment_target(node.target, start_line, end_line, start_col)
        return True

    def _process_assignment_target(
        self, target: cst.CSTNode, start_line: int, end_line: int, start_col: int
    ) -> None:
        if isinstance(target, cst.Name):
            name = target.value
            # Define variable if not already defined in this scope
            existing = self.current_scope.symbols.get(name)
            if existing:
                if start_line not in existing.references:
                    existing.references.append(start_line)
            else:
                sym = Symbol(
                    node_type=ASTNodeType.SYMBOL,
                    file_path=self.file_path,
                    start_line=start_line,
                    end_line=end_line,
                    start_column=start_col,
                    scope=self.current_scope.name,
                    name=name,
                    symbol_type=SymbolType.VARIABLE,
                    defined_line=start_line,
                    references=[start_line],
                )
                self.current_scope.define(name, sym)
                self.symbols.append(sym)
        elif isinstance(target, (cst.Tuple, cst.List)):
            for elem in target.elements:
                self._process_assignment_target(
                    elem.value, start_line, end_line, start_col
                )

    def visit_Name(self, node: cst.Name) -> Optional[bool]:
        """Check if Name node is a reference to a defined symbol."""
        # We only want to track Name nodes that represent variable/symbol usages
        # LibCST visits Name nodes everywhere, including keywords, function call names, decorators etc.
        # But we will look up the name in the active scope stack. If it exists, we track it as a reference.
        name = node.value
        pos = self.get_metadata(PositionProvider, node)
        line = pos.start.line

        sym = self.current_scope.lookup(name)
        if sym:
            # Avoid duplicating defined line if it is already recorded
            if line not in sym.references:
                sym.references.append(line)
        return True


class SymbolTableBuilder:
    """Service to index symbol assignments and resolve references repository-wide."""

    def __init__(self) -> None:
        """Initialize builder."""
        logger.debug("SymbolTableBuilder initialized")

    def build_for_file(self, file_path: str, code_content: str) -> List[Symbol]:
        """Parse Python code content and build symbol list with resolved references.

        Args:
            file_path: File path under analysis.
            code_content: Python source code.

        Returns:
            List of detected and resolved Symbol models.

        Raises:
            ASTParsingError: If python content fails compile steps.
            ParserInitializationError: If metadata provider fails.
        """
        logger.debug("Building symbol table for: %s", file_path)
        try:
            cst_tree = cst.parse_module(code_content)
        except Exception as e:
            raise ASTParsingError(
                f"LibCST parse failed for file '{file_path}': {str(e)}"
            )

        try:
            wrapper = cst.metadata.MetadataWrapper(cst_tree)
            visitor = SymbolVisitor(file_path)
            wrapper.visit(visitor)
            return visitor.symbols
        except Exception as e:
            raise ParserInitializationError(
                f"Metadata wrapping failed for file '{file_path}': {str(e)}"
            )

    def build_for_repository(self, repo_manifest: Any, ast_index: Any) -> Any:
        """Update ASTIndex with symbols extracted from python files in the repository.

        Args:
            repo_manifest: RepositoryManifest instance.
            ast_index: ASTIndex instance to populate/update.

        Returns:
            The updated ASTIndex with populated symbols.
        """
        logger.info(
            "Building repository symbol table for: %s", repo_manifest.repository_name
        )
        all_symbols: List[Symbol] = []

        for file_meta in repo_manifest.files:
            if file_meta.language == "Python":
                try:
                    with open(
                        file_meta.absolute_path, "r", encoding="utf-8", errors="ignore"
                    ) as f:
                        code = f.read()
                    symbols = self.build_for_file(file_meta.file_path, code)
                    all_symbols.extend(symbols)
                except Exception as e:
                    logger.warning(
                        "Error building symbols for file '%s': %s",
                        file_meta.file_path,
                        str(e),
                    )

        ast_index.symbols = all_symbols
        return ast_index
