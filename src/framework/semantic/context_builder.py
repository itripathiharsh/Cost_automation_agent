"""ContextBuilder — assembles optimised semantic context for LLM consumption.

Builds a SemanticContext containing only the information relevant to
classifying a specific function: imports, call chain, parent handler,
helper signatures, and convention hints. Never includes entire files or
the entire repository.

Part of the Semantic Layer (Sprint 3).
"""

from typing import List, Optional
from framework.models.ast import FunctionNode
from framework.models.callgraph import CallGraph
from framework.models.repository_index import RepositoryIndex
from framework.models.semantic import SemanticContext
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class ContextBuilder:
    """Builds a SemanticContext object for a specific function.

    The context is intentionally minimal — it contains only what the LLM
    needs to classify the function's business role, never the entire codebase.
    """

    def build(
        self,
        function: FunctionNode,
        index: RepositoryIndex,
    ) -> SemanticContext:
        """Build a SemanticContext for the given function.

        Args:
            function: The FunctionNode to build context for.
            index: The RepositoryIndex providing the full intelligence snapshot.

        Returns:
            A SemanticContext instance ready for LLM consumption.
        """
        imports = self._extract_relevant_imports(function, index)
        call_chain = self._extract_call_chain(function, index.call_graph)
        helper_signatures = self._extract_helper_signatures(function, index)
        parent_handler = self._find_parent_handler(function, index.call_graph)
        convention_hints = self._extract_convention_hints(index)

        ctx = SemanticContext(
            function_name=function.name,
            file_path=function.file_path,
            imports=imports,
            call_chain=call_chain,
            helper_signatures=helper_signatures,
            parent_handler=parent_handler,
            convention_hints=convention_hints,
        )
        logger.debug(
            "ContextBuilder: built context for %s (imports=%d, chain=%d)",
            function.name,
            len(imports),
            len(call_chain),
        )
        return ctx

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _extract_relevant_imports(
        self,
        function: FunctionNode,
        index: RepositoryIndex,
    ) -> List[str]:
        """Collect import statements from the same file as the function.

        Args:
            function: The target FunctionNode.
            index: The full RepositoryIndex.

        Returns:
            List of import module strings relevant to the function's file.
        """
        return [
            imp.module
            for imp in index.ast_index.imports
            if imp.file_path == function.file_path
        ]

    def _extract_call_chain(
        self,
        function: FunctionNode,
        call_graph: CallGraph,
    ) -> List[str]:
        """Extract the ordered call chain from entry point to this function.

        Args:
            function: The target FunctionNode.
            call_graph: Repository call graph.

        Returns:
            Ordered list of function names in the execution path leading
            to ``function``.
        """
        for path in call_graph.execution_paths:
            names = [n.function_name for n in path.nodes]
            if function.name in names:
                return names
        return [function.name]

    def _extract_helper_signatures(
        self,
        function: FunctionNode,
        index: RepositoryIndex,
    ) -> List[str]:
        """Collect brief signatures of functions directly called by this function.

        Args:
            function: The target FunctionNode.
            index: The full RepositoryIndex.

        Returns:
            List of signature strings: ``"func_name(param1, param2)"``.
        """
        signatures: List[str] = []
        called = set(function.called_functions)
        for fn in index.ast_index.functions:
            if fn.name in called and fn.name != function.name:
                params = ", ".join(str(p) for p in fn.parameters)
                signatures.append(f"{fn.name}({params})")
        return signatures

    def _find_parent_handler(
        self,
        function: FunctionNode,
        call_graph: CallGraph,
    ) -> Optional[str]:
        """Find the entry-point handler that ultimately calls this function.

        Args:
            function: The target FunctionNode.
            call_graph: Repository call graph.

        Returns:
            Name of the parent handler, or None if this is a top-level handler.
        """
        for path in call_graph.execution_paths:
            names = [n.function_name for n in path.nodes]
            if function.name in names and names[0] != function.name:
                return names[0]
        return None

    def _extract_convention_hints(
        self,
        index: RepositoryIndex,
    ) -> dict:  # type: ignore[type-arg]
        """Extract naming and style hints from the RepositoryConvention.

        Args:
            index: The full RepositoryIndex.

        Returns:
            Dictionary of convention hints to include in the prompt context.
        """
        if index.repository_convention is None:
            return {}
        conv = index.repository_convention
        return {
            "feature_naming_examples": conv.naming_dictionary.feature_naming[:3],
            "use_case_examples": conv.naming_dictionary.use_cases[:3],
            "logging_style": conv.logging_style,
            "business_taxonomy": conv.business_taxonomy[:5],
            "confidence": conv.confidence,
        }
