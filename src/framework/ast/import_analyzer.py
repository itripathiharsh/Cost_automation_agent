"""Import Analyzer component for resolving module paths and detecting circular dependencies.

Part of the Repository Intelligence Layer (Sprint 2).
"""

import os
from typing import Any, Dict, List, Set, Optional

from framework.exceptions import CircularDependencyError
from framework.models.ast import ASTIndex, ImportNode
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class ImportAnalyzer:
    """Service to track imports, resolve aliasing and relative path imports, and detect circular dependencies."""

    def __init__(self) -> None:
        """Initialize import analyzer."""
        logger.debug("ImportAnalyzer initialized")

    def _file_to_module_parts(self, file_path: str) -> List[str]:
        """Convert a file path to its module parts list, removing extension."""
        name, _ = os.path.splitext(file_path)
        parts = [p for p in name.replace("\\", "/").split("/") if p]
        return parts

    def resolve_relative_import(self, current_file: str, module_name: str) -> str:
        """Resolve a relative import (e.g. '.models' or '..exceptions') using current file context.

        Args:
            current_file: The path of the file containing the import.
            module_name: The raw module string (starts with dots).

        Returns:
            The resolved absolute module path string.
        """
        if not module_name.startswith("."):
            return module_name

        # Count dots
        dots_count = 0
        for char in module_name:
            if char == ".":
                dots_count += 1
            else:
                break

        remaining_module = module_name[dots_count:]
        current_parts = self._file_to_module_parts(current_file)

        # In Python, from . import X inside package foo means from package foo.
        # Current parts contains [package, module_name].
        # If dots_count is 1, we stay in the same directory (pop current module name).
        # If dots_count is 2, we go one level up.
        pop_count = dots_count
        if pop_count > len(current_parts):
            logger.warning(
                "Relative import '%s' exceeds module depth for '%s'",
                module_name,
                current_file,
            )
            return remaining_module

        base_parts = current_parts[:-pop_count]
        if remaining_module:
            base_parts.extend(remaining_module.split("."))

        return ".".join(base_parts)

    def build_module_mapping(self, repo_manifest: Any) -> Dict[str, str]:
        """Build maps from possible module names to relative file paths.

        Args:
            repo_manifest: RepositoryManifest instance.

        Returns:
            A dictionary mapping module names (e.g., 'src.framework.cli', 'framework.cli') to file path.
        """
        mapping = {}
        for file_meta in repo_manifest.files:
            if file_meta.language == "Python":
                parts = self._file_to_module_parts(file_meta.file_path)
                # Register all suffixes to handle different import roots (e.g. src.framework vs framework)
                for i in range(len(parts)):
                    suffix_module = ".".join(parts[i:])
                    mapping[suffix_module] = file_meta.file_path
        return mapping

    def resolve_import_to_file(
        self, current_file: str, import_node: ImportNode, module_mapping: Dict[str, str]
    ) -> Optional[str]:
        """Resolve an import node to a local file path if it matches a local module.

        Args:
            current_file: Path of the importing file.
            import_node: The import statement details.
            module_mapping: Local module mapping from build_module_mapping.

        Returns:
            The local file path if resolved, else None.
        """
        module_name = import_node.module
        if module_name.startswith("."):
            resolved_module = self.resolve_relative_import(current_file, module_name)
        else:
            resolved_module = module_name

        # Check direct match
        if resolved_module in module_mapping:
            return module_mapping[resolved_module]

        # Check if it is a sub-import, e.g. from framework.ast.parser import PythonASTVisitor
        # we check framework.ast.parser or framework.ast or framework
        parts = resolved_module.split(".")
        for i in range(len(parts), 0, -1):
            sub_module = ".".join(parts[:i])
            if sub_module in module_mapping:
                return module_mapping[sub_module]

        # Check if imported_name combined with module matches a module (e.g. from framework.ast import parser)
        if import_node.imported_name and import_node.imported_name != "*":
            combined = f"{resolved_module}.{import_node.imported_name}"
            if combined in module_mapping:
                return module_mapping[combined]

        return None

    def build_dependency_graph(
        self, ast_index: ASTIndex, repo_manifest: Any
    ) -> Dict[str, Set[str]]:
        """Build a local file dependency graph: file_path -> Set of imported file_paths.

        Args:
            ast_index: ASTIndex representing all parsed code nodes.
            repo_manifest: RepositoryManifest listing all files.

        Returns:
            Graph dictionary mapping each python file path to its set of imported local file paths.
        """
        module_mapping = self.build_module_mapping(repo_manifest)
        graph: Dict[str, Set[str]] = {
            f.file_path: set() for f in repo_manifest.files if f.language == "Python"
        }

        # Group imports by importing file
        imports_by_file: Dict[str, List[ImportNode]] = {}
        for imp in ast_index.imports:
            imports_by_file.setdefault(imp.file_path, []).append(imp)

        for current_file, imports in imports_by_file.items():
            if current_file not in graph:
                continue
            for imp in imports:
                resolved_file = self.resolve_import_to_file(
                    current_file, imp, module_mapping
                )
                if resolved_file and resolved_file != current_file:
                    graph[current_file].add(resolved_file)

        return graph

    def detect_cycles(self, graph: Dict[str, Set[str]]) -> List[List[str]]:
        """Detect circular dependency cycles in the local module graph.

        Args:
            graph: Dependency graph mapping file_path -> Set of imported file_paths.

        Returns:
            A list of dependency cycles, where each cycle is a list of file paths.
        """
        cycles: List[List[str]] = []
        visited: Dict[str, int] = {}  # 0 = unvisited, 1 = visiting, 2 = visited
        path: List[str] = []

        def dfs(node: str) -> None:
            visited[node] = 1
            path.append(node)

            for neighbor in graph.get(node, []):
                if visited.get(neighbor, 0) == 1:
                    # Cycle detected! Reconstruct the cycle path.
                    cycle_start_idx = path.index(neighbor)
                    cycles.append(path[cycle_start_idx:] + [neighbor])
                elif visited.get(neighbor, 0) == 0:
                    dfs(neighbor)

            path.pop()
            visited[node] = 2

        for node in graph:
            if visited.get(node, 0) == 0:
                dfs(node)

        return cycles

    def validate_no_circular_dependencies(
        self, ast_index: ASTIndex, repo_manifest: Any
    ) -> None:
        """Scan and validate that no circular dependency cycles exist in the local module imports.

        Args:
            ast_index: Compiled ASTIndex.
            repo_manifest: RepositoryManifest listing all files.

        Raises:
            CircularDependencyError: If a cycle is detected.
        """
        graph = self.build_dependency_graph(ast_index, repo_manifest)
        cycles = self.detect_cycles(graph)
        if cycles:
            cycle_desc = " -> ".join(cycles[0])
            raise CircularDependencyError(
                f"Circular dependency cycle detected: {cycle_desc}",
                warnings=[f"Total cycles detected: {len(cycles)}"],
            )
