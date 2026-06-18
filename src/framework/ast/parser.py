"""AST Analyzer parsing component using LibCST.

Part of the Repository Intelligence Layer (Sprint 2).
"""

from datetime import datetime, timezone
from typing import Any, List, Optional
import libcst as cst
from libcst.metadata import PositionProvider
from framework.exceptions import ASTParsingError, ParserInitializationError
from framework.interfaces.interfaces import Analyzer
from framework.models.ast import (
    ASTIndex,
    ClassNode,
    FunctionNode,
    ImportNode,
    Symbol,
)
from framework.types import (
    ASTNodeType as TypesASTNodeType,
    SymbolType as TypesSymbolType,
)
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class PythonASTVisitor(cst.metadata.VisitorMetadataProvider[None]):
    """Visitor collecting function, class, import, and symbol nodes from Python code."""

    METADATA_DEPENDENCIES = (PositionProvider,)

    def __init__(self, file_path: str) -> None:
        """Initialize visitor parameters.

        Args:
            file_path: Relative file path under scanning.
        """
        super().__init__()
        self.file_path: str = file_path
        self.functions: List[FunctionNode] = []
        self.classes: List[ClassNode] = []
        self.imports: List[ImportNode] = []
        self.symbols: List[Symbol] = []
        self._class_stack: List[str] = []
        self._current_scope: str = "Global"

    def visit_ClassDef(self, node: cst.ClassDef) -> Optional[bool]:
        """Visit Class definition block."""
        pos = self.get_metadata(PositionProvider, node)
        name = node.name.value

        # Collect base classes
        bases: List[str] = []
        for arg in node.bases:
            if isinstance(arg.value, (cst.Name, cst.Attribute)):
                bases.append(cst.helpers.get_full_name_for_node(arg.value) or "")

        # Collect decorators
        decorators: List[str] = []
        for dec in node.decorators:
            if isinstance(dec.decorator, (cst.Name, cst.Call)):
                dec_node = (
                    dec.decorator.func
                    if isinstance(dec.decorator, cst.Call)
                    else dec.decorator
                )
                if isinstance(dec_node, cst.Name):
                    decorators.append(dec_node.value)

        # Class node placeholder - methods will be collected in visit_FunctionDef
        cls_node = ClassNode(
            node_type=TypesASTNodeType.CLASS,
            file_path=self.file_path,
            start_line=pos.start.line,
            end_line=pos.end.line,
            start_column=pos.start.column,
            scope=self._current_scope,
            class_name=name,
            parent_classes=bases,
            decorators=decorators,
            methods=[],
        )
        self.classes.append(cls_node)

        # Track scope
        self._class_stack.append(name)
        self._current_scope = "Class"
        return True

    def leave_ClassDef(self, node: cst.ClassDef) -> None:
        """Leave Class definition block."""
        if self._class_stack:
            self._class_stack.pop()
        self._current_scope = "Class" if self._class_stack else "Global"

    def visit_FunctionDef(self, node: cst.FunctionDef) -> Optional[bool]:
        """Visit Function or Method definition block."""
        pos = self.get_metadata(PositionProvider, node)
        name = node.name.value
        parent_class = self._class_stack[-1] if self._class_stack else None

        # Extract parameters
        parameters: List[str] = []
        for param in node.params.params:
            parameters.append(param.name.value)

        # Return type annotation
        return_type: Optional[str] = None
        if node.returns:
            if isinstance(node.returns.annotation, cst.Name):
                return_type = node.returns.annotation.value

        # Decorators
        decorators: List[str] = []
        for dec in node.decorators:
            if isinstance(dec.decorator, (cst.Name, cst.Call)):
                dec_node = (
                    dec.decorator.func
                    if isinstance(dec.decorator, cst.Call)
                    else dec.decorator
                )
                if isinstance(dec_node, cst.Name):
                    decorators.append(dec_node.value)

        func_node = FunctionNode(
            node_type=TypesASTNodeType.FUNCTION,
            file_path=self.file_path,
            start_line=pos.start.line,
            end_line=pos.end.line,
            start_column=pos.start.column,
            scope=self._current_scope,
            name=name,
            class_name=parent_class,
            parameters=parameters,
            return_type=return_type,
            decorators=decorators,
        )

        # Assign method to parent class if nested
        if parent_class:
            for cls_node in self.classes:
                if (
                    cls_node.class_name == parent_class
                    and cls_node.file_path == self.file_path
                ):
                    cls_node.methods.append(func_node)
                    break
        else:
            self.functions.append(func_node)

        return True

    def visit_Import(self, node: cst.Import) -> Optional[bool]:
        """Visit explicit module import block."""
        pos = self.get_metadata(PositionProvider, node)
        for name in node.names:
            alias = None
            if name.asname and isinstance(name.asname.name, cst.Name):
                alias = name.asname.name.value
            module_name = cst.helpers.get_full_name_for_node(name.name) or ""

            import_node = ImportNode(
                node_type=TypesASTNodeType.IMPORT,
                file_path=self.file_path,
                start_line=pos.start.line,
                end_line=pos.end.line,
                start_column=pos.start.column,
                scope=self._current_scope,
                module=module_name,
                alias=alias,
                line_number=pos.start.line,
            )
            self.imports.append(import_node)
        return True

    def visit_ImportFrom(self, node: cst.ImportFrom) -> Optional[bool]:
        """Visit import from module block."""
        pos = self.get_metadata(PositionProvider, node)
        module_name = ""
        if node.module:
            module_name = cst.helpers.get_full_name_for_node(node.module) or ""

        # Handle dot prefix relative imports (e.g. from .models import X)
        dots = "." * len(node.relative)
        module_name = dots + module_name

        if isinstance(node.names, cst.ImportStar):
            import_node = ImportNode(
                node_type=TypesASTNodeType.IMPORT,
                file_path=self.file_path,
                start_line=pos.start.line,
                end_line=pos.end.line,
                start_column=pos.start.column,
                scope=self._current_scope,
                module=module_name,
                imported_name="*",
                line_number=pos.start.line,
            )
            self.imports.append(import_node)
        else:
            for name in node.names:
                alias = None
                if name.asname and isinstance(name.asname.name, cst.Name):
                    alias = name.asname.name.value
                imported_name = cst.helpers.get_full_name_for_node(name.name)
                import_node = ImportNode(
                    node_type=TypesASTNodeType.IMPORT,
                    file_path=self.file_path,
                    start_line=pos.start.line,
                    end_line=pos.end.line,
                    start_column=pos.start.column,
                    scope=self._current_scope,
                    module=module_name,
                    imported_name=imported_name,
                    alias=alias,
                    line_number=pos.start.line,
                )
                self.imports.append(import_node)
        return True

    def visit_Assign(self, node: cst.Assign) -> Optional[bool]:
        """Visit Variable Assignment statements."""
        pos = self.get_metadata(PositionProvider, node)
        for target in node.targets:
            if isinstance(target.target, cst.Name):
                name = target.target.value
                sym = Symbol(
                    node_type=TypesASTNodeType.SYMBOL,
                    file_path=self.file_path,
                    start_line=pos.start.line,
                    end_line=pos.end.line,
                    start_column=pos.start.column,
                    scope=self._current_scope,
                    name=name,
                    symbol_type=TypesSymbolType.VARIABLE,
                    defined_line=pos.start.line,
                    references=[pos.start.line],
                )
                self.symbols.append(sym)
        return True


class ASTAnalyzer(Analyzer):
    """Static analysis component parsing code files deterministically using LibCST."""

    def __init__(self) -> None:
        """Initialize parser configurations."""
        logger.debug("ASTAnalyzer initialized")

    def initialize(self, config: Any) -> None:
        """Setup configurations."""
        pass

    def execute(self, context: Any) -> ASTIndex:
        """Scan and compile AST nodes for the repository workspace in ExecutionContext.

        Args:
            context: ExecutionContext reference.

        Returns:
            The compiled ASTIndex.
        """
        raise NotImplementedError(
            "Analyzer execute should be called via parse_repository() or parse_file()"
        )

    def validate(self) -> bool:
        """Validate analyzer format output."""
        return True

    def cleanup(self) -> None:
        """Perform cleanup."""
        pass

    def parse_file(self, file_path: str, code_content: str) -> PythonASTVisitor:
        """Parse string python contents using LibCST visitor.

        Args:
            file_path: The file path key.
            code_content: Source code script contents.

        Returns:
            The traversed PythonASTVisitor instance containing collected nodes.

        Raises:
            ASTParsingError: If python content fails compile steps.
        """
        logger.debug("Parsing file contents: %s", file_path)
        try:
            cst_tree = cst.parse_module(code_content)
        except Exception as e:
            raise ASTParsingError(
                f"LibCST parse failed for file '{file_path}': {str(e)}"
            )

        try:
            wrapper = cst.metadata.MetadataWrapper(cst_tree)
            visitor = PythonASTVisitor(file_path)
            wrapper.visit(visitor)
            return visitor
        except Exception as e:
            raise ParserInitializationError(
                f"Metadata wrapping failed for file '{file_path}': {str(e)}"
            )

    def parse_repository(self, repo_manifest: Any) -> ASTIndex:
        """Process all Python scripts listed in the manifest and compile ASTIndex.

        Args:
            repo_manifest: RepositoryManifest instance.

        Returns:
            An ASTIndex.
        """
        logger.info(
            "Starting repository AST parse for manifest: %s",
            repo_manifest.repository_name,
        )
        all_functions: List[FunctionNode] = []
        all_classes: List[ClassNode] = []
        all_imports: List[ImportNode] = []
        all_symbols: List[Symbol] = []
        python_files_count = 0

        for file_meta in repo_manifest.files:
            if file_meta.language == "Python":
                python_files_count += 1
                try:
                    with open(
                        file_meta.absolute_path, "r", encoding="utf-8", errors="ignore"
                    ) as f:
                        code = f.read()
                    visitor = self.parse_file(file_meta.file_path, code)
                    all_functions.extend(visitor.functions)
                    all_classes.extend(visitor.classes)
                    all_imports.extend(visitor.imports)
                    all_symbols.extend(visitor.symbols)
                except Exception as e:
                    logger.warning(
                        "Error parsing AST for file '%s': %s",
                        file_meta.file_path,
                        str(e),
                    )

        ast_index = ASTIndex(
            repository_id=repo_manifest.metadata.repository_id,
            indexed_files=python_files_count,
            parser="LibCST",
            functions=all_functions,
            classes=all_classes,
            imports=all_imports,
            symbols=all_symbols,
            generated_at=datetime.now(timezone.utc),
        )
        logger.info(
            "Compiled ASTIndex successfully. Discovered %d classes, %d functions",
            len(all_classes),
            len(all_functions),
        )
        return ast_index
