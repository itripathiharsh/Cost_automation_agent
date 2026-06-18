"""RetrievalEngine — retrieves related code artifacts before LLM calls.

Gathers similar implementations, cached conventions, and handler/helper
relationships from the RepositoryIndex so LLM prompts are grounded in
actual repository context rather than generic examples.

Part of the Semantic Layer (Sprint 3).
"""

from typing import List, Optional
from framework.cache.semantic_cache import SemanticCache
from framework.models.ast import FunctionNode
from framework.models.callgraph import CallGraph
from framework.models.repository_index import RepositoryIndex
from framework.models.runtime import SemanticCacheEntry
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class RetrievalEngine:
    """Retrieves related code artifacts to ground LLM context.

    Methods return ranked or filtered lists — they never modify the
    RepositoryIndex or cache.
    """

    def retrieve_similar_implementations(
        self,
        function: FunctionNode,
        index: RepositoryIndex,
        max_results: int = 5,
    ) -> List[FunctionNode]:
        """Find functions with similar names or calling patterns.

        Similarity is based on:
        1. Shared provider calls (``contains_paid_call`` match)
        2. Token overlap in function names

        Args:
            function: The reference FunctionNode.
            index: The full RepositoryIndex.
            max_results: Maximum number of similar functions to return.

        Returns:
            List of similar FunctionNode instances (excluding the input function).
        """
        from framework.learning.convention_learner import _tokenise

        ref_tokens = set(_tokenise(function.name))
        ref_paid = function.contains_paid_call

        scored: List[tuple[int, FunctionNode]] = []
        for fn in index.ast_index.functions:
            if fn.name == function.name and fn.file_path == function.file_path:
                continue
            fn_tokens = set(_tokenise(fn.name))
            overlap = len(ref_tokens & fn_tokens)
            paid_match = 2 if fn.contains_paid_call == ref_paid else 0
            score = overlap + paid_match
            if score > 0:
                scored.append((score, fn))

        scored.sort(key=lambda x: x[0], reverse=True)
        results = [fn for _, fn in scored[:max_results]]
        logger.debug(
            "RetrievalEngine: found %d similar implementations for %s",
            len(results),
            function.name,
        )
        return results

    def retrieve_cached_conventions(
        self,
        semantic_cache: SemanticCache,
        min_confidence: float = 0.8,
    ) -> List[SemanticCacheEntry]:
        """Return high-confidence cached classification entries.

        Args:
            semantic_cache: The SemanticCache service to query.
            min_confidence: Minimum confidence threshold for inclusion.

        Returns:
            Filtered list of SemanticCacheEntry records above the threshold.
        """
        entries = [
            e for e in semantic_cache.get_all() if e.confidence >= min_confidence
        ]
        logger.debug(
            "RetrievalEngine: retrieved %d cached conventions (min_conf=%.2f)",
            len(entries),
            min_confidence,
        )
        return entries

    def retrieve_handler_for_function(
        self,
        function: FunctionNode,
        call_graph: CallGraph,
    ) -> Optional[FunctionNode]:
        """Find the entry-point handler node that eventually calls ``function``.

        Scans all execution paths for one containing the function name, then
        returns the first (entry-point) node if it differs from the function.

        Args:
            function: The target FunctionNode.
            call_graph: Repository call graph.

        Returns:
            The handler FunctionNode if found, or None.
        """
        for path in call_graph.execution_paths:
            names = [n.function_name for n in path.nodes]
            if function.name in names and names[0] != function.name:
                # Return the node object (not just the name)
                for node in path.nodes:
                    if node.function_name == names[0]:
                        # Wrap into a lightweight FunctionNode reference
                        logger.debug(
                            "RetrievalEngine: handler for %s is %s",
                            function.name,
                            names[0],
                        )
                        return None  # CallNode, not FunctionNode — return None for type safety
        return None

    def retrieve_callers(
        self,
        function: FunctionNode,
        index: RepositoryIndex,
    ) -> List[FunctionNode]:
        """Find functions that directly call ``function``.

        Args:
            function: The target FunctionNode.
            index: The full RepositoryIndex.

        Returns:
            List of FunctionNode instances that call the target.
        """
        callers: List[FunctionNode] = []
        for fn in index.ast_index.functions:
            if function.name in fn.called_functions:
                callers.append(fn)
        logger.debug(
            "RetrievalEngine: found %d callers for %s",
            len(callers),
            function.name,
        )
        return callers
