"""ChunkBuilder — selects and bounds source code excerpts for LLM consumption.

Applies one of four strategies to build a token-bounded CodeChunk:
- FUNCTION_ONLY: only the target function body
- WITH_HELPERS: function + direct callees
- WITH_IMPORTS: function + file-level imports
- FULL_CHAIN: function + full call chain up to the entry-point handler

Never sends entire files or the entire repository to an LLM.

Part of the Semantic Layer (Sprint 3).
"""

from typing import List, Optional
from framework.models.ast import FunctionNode
from framework.models.repository_index import RepositoryIndex
from framework.models.semantic import CodeChunk
from framework.types import ChunkStrategy
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

# Rough characters-per-token approximation (conservative: 3 chars/token)
_CHARS_PER_TOKEN: int = 3


def _estimate_tokens(lines: List[str]) -> int:
    """Estimate token count from a list of source lines.

    Args:
        lines: Source code lines.

    Returns:
        Rough token estimate (characters / 3).
    """
    total_chars = sum(len(line) for line in lines)
    return max(1, total_chars // _CHARS_PER_TOKEN)


class ChunkBuilder:
    """Builds token-bounded CodeChunk objects using configurable strategies.

    The ``max_tokens`` limit prevents sending excessively large context
    to the LLM. When a chunk exceeds the limit, it is truncated and
    ``CodeChunk.truncated`` is set to True.
    """

    def __init__(self, max_tokens: int = 3000) -> None:
        """Initialise with a token budget.

        Args:
            max_tokens: Maximum number of tokens permitted in a single chunk.
        """
        self._max_tokens = max_tokens
        logger.debug("ChunkBuilder initialised with max_tokens=%d", max_tokens)

    def build_chunk(
        self,
        function: FunctionNode,
        index: RepositoryIndex,
        strategy: ChunkStrategy = ChunkStrategy.WITH_HELPERS,
    ) -> CodeChunk:
        """Build a CodeChunk for ``function`` using the specified strategy.

        Args:
            function: The target FunctionNode.
            index: The full RepositoryIndex.
            strategy: The code selection strategy to apply.

        Returns:
            A CodeChunk with ``code_lines``, ``token_estimate``, and
            ``truncated`` set appropriately.
        """
        lines = self._collect_lines(function, index, strategy)
        truncated = False

        if _estimate_tokens(lines) > self._max_tokens:
            lines = self._truncate(lines)
            truncated = True
            logger.debug(
                "ChunkBuilder: truncated chunk for %s (strategy=%s)",
                function.name,
                strategy.value,
            )

        chunk = CodeChunk(
            function_name=function.name,
            file_path=function.file_path,
            code_lines=lines,
            token_estimate=_estimate_tokens(lines),
            strategy=strategy,
            truncated=truncated,
        )
        logger.debug(
            "ChunkBuilder: built chunk for %s — %d lines, ~%d tokens, truncated=%s",
            function.name,
            len(lines),
            chunk.token_estimate,
            truncated,
        )
        return chunk

    # ------------------------------------------------------------------
    # Strategy implementations
    # ------------------------------------------------------------------

    def _collect_lines(
        self,
        function: FunctionNode,
        index: RepositoryIndex,
        strategy: ChunkStrategy,
    ) -> List[str]:
        """Dispatch to the appropriate strategy collector.

        Args:
            function: The target FunctionNode.
            index: The full RepositoryIndex.
            strategy: The selected ChunkStrategy.

        Returns:
            List of source code lines for the chunk.
        """
        if strategy == ChunkStrategy.FUNCTION_ONLY:
            return self._function_only(function, index)
        elif strategy == ChunkStrategy.WITH_HELPERS:
            return self._with_helpers(function, index)
        elif strategy == ChunkStrategy.WITH_IMPORTS:
            return self._with_imports(function, index)
        elif strategy == ChunkStrategy.FULL_CHAIN:
            return self._full_chain(function, index)
        # Fallback
        return self._function_only(function, index)

    def _read_function_lines(
        self,
        function: FunctionNode,
        index: RepositoryIndex,
    ) -> List[str]:
        """Read source lines for ``function`` from its file.

        Args:
            function: The target FunctionNode.
            index: The full RepositoryIndex (used to resolve absolute paths).

        Returns:
            Source lines for the function (start_line to end_line inclusive),
            or a synthetic placeholder when the file cannot be read.
        """
        # Find the absolute path via the manifest
        abs_path: Optional[str] = None
        for fm in index.repository_manifest.files:
            if fm.file_path == function.file_path:
                abs_path = fm.absolute_path
                break

        if abs_path is None:
            return [f"# {function.name} — source not available"]

        try:
            with open(abs_path, "r", encoding="utf-8", errors="replace") as fh:
                all_lines = fh.readlines()
            start = max(0, function.start_line - 1)
            end = min(len(all_lines), function.end_line)
            return [line.rstrip("\n") for line in all_lines[start:end]]
        except OSError:
            return [f"# {function.name} — source not readable"]

    def _function_only(
        self,
        function: FunctionNode,
        index: RepositoryIndex,
    ) -> List[str]:
        """Return lines for the function body only.

        Args:
            function: Target FunctionNode.
            index: RepositoryIndex.

        Returns:
            Source lines for the target function.
        """
        return self._read_function_lines(function, index)

    def _with_helpers(
        self,
        function: FunctionNode,
        index: RepositoryIndex,
    ) -> List[str]:
        """Return lines for the function + all directly called helpers.

        Args:
            function: Target FunctionNode.
            index: RepositoryIndex.

        Returns:
            Combined source lines for the function and its direct callees.
        """
        lines = self._read_function_lines(function, index)
        called = set(function.called_functions)
        for fn in index.ast_index.functions:
            if fn.name in called and fn.name != function.name:
                lines.append("")
                lines.extend(self._read_function_lines(fn, index))
        return lines

    def _with_imports(
        self,
        function: FunctionNode,
        index: RepositoryIndex,
    ) -> List[str]:
        """Return lines for the function body + file-level imports.

        Args:
            function: Target FunctionNode.
            index: RepositoryIndex.

        Returns:
            Import lines prepended before the function body.
        """
        import_lines = [
            f"import {imp.module}"
            for imp in index.ast_index.imports
            if imp.file_path == function.file_path
        ]
        func_lines = self._read_function_lines(function, index)
        return import_lines + [""] + func_lines if import_lines else func_lines

    def _full_chain(
        self,
        function: FunctionNode,
        index: RepositoryIndex,
    ) -> List[str]:
        """Return lines for the entire call chain from entry point to function.

        Args:
            function: Target FunctionNode.
            index: RepositoryIndex.

        Returns:
            Source lines for each function in the execution path.
        """
        # Find the execution path containing this function
        chain_names: List[str] = [function.name]
        for path in index.call_graph.execution_paths:
            names = [n.function_name for n in path.nodes]
            if function.name in names:
                chain_names = names
                break

        lines: List[str] = []
        fn_map = {fn.name: fn for fn in index.ast_index.functions}
        for name in chain_names:
            if name in fn_map:
                if lines:
                    lines.append("")
                lines.extend(self._read_function_lines(fn_map[name], index))
        return lines or self._read_function_lines(function, index)

    def _truncate(self, lines: List[str]) -> List[str]:
        """Trim lines until they fit within the token budget.

        Args:
            lines: Full list of source lines.

        Returns:
            Truncated list of lines within the token budget.
        """
        result: List[str] = []
        for line in lines:
            candidate = result + [line]
            if _estimate_tokens(candidate) > self._max_tokens:
                result.append("# ... (truncated)")
                break
            result.append(line)
        return result
