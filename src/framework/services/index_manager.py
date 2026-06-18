"""Index Manager service to serialize, persist, and load repository indexes.

Part of the Repository Intelligence Layer (Sprint 2).
"""

import os

from framework.models.ast import ASTIndex
from framework.models.callgraph import CallGraph
from framework.models.dependency import DependencyInventory
from framework.models.manifest import RepositoryManifest
from framework.models.runtime import ExecutionContext
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

DEFAULT_GOVERNANCE_DIR = ".governance"


class IndexManager:
    """Service to handle serialization, loading, and persistence of the repository index metadata."""

    def __init__(self, governance_dir: str = DEFAULT_GOVERNANCE_DIR) -> None:
        """Initialize index manager.

        Args:
            governance_dir: The subdirectory name to store index files under.
        """
        self.governance_dir = governance_dir
        logger.debug("IndexManager initialized with governance_dir: %s", governance_dir)

    def _get_path(self, repo_path: str, filename: str) -> str:
        """Helper to get the absolute path for a file inside the governance directory."""
        dir_path = os.path.join(repo_path, self.governance_dir)
        os.makedirs(dir_path, exist_ok=True)
        return os.path.join(dir_path, filename)

    def save_manifest(self, repo_path: str, manifest: RepositoryManifest) -> str:
        """Save RepositoryManifest to file.

        Args:
            repo_path: The local repository root path.
            manifest: The manifest instance to save.

        Returns:
            The file path where the manifest was saved.
        """
        path = self._get_path(repo_path, "manifest.json")
        logger.info("Saving repository manifest to: %s", path)
        with open(path, "w", encoding="utf-8") as f:
            f.write(manifest.model_dump_json(indent=2))
        return path

    def load_manifest(self, repo_path: str) -> RepositoryManifest:
        """Load RepositoryManifest from file.

        Args:
            repo_path: The local repository root path.

        Returns:
            The deserialized RepositoryManifest.
        """
        path = self._get_path(repo_path, "manifest.json")
        logger.info("Loading repository manifest from: %s", path)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Manifest file not found at: {path}")
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        return RepositoryManifest.model_validate_json(content)

    def save_ast_index(self, repo_path: str, ast_index: ASTIndex) -> str:
        """Save ASTIndex to file.

        Args:
            repo_path: The local repository root path.
            ast_index: The ASTIndex instance to save.

        Returns:
            The file path where the index was saved.
        """
        path = self._get_path(repo_path, "ast_index.json")
        logger.info("Saving AST index to: %s", path)
        with open(path, "w", encoding="utf-8") as f:
            f.write(ast_index.model_dump_json(indent=2))
        return path

    def load_ast_index(self, repo_path: str) -> ASTIndex:
        """Load ASTIndex from file.

        Args:
            repo_path: The local repository root path.

        Returns:
            The deserialized ASTIndex.
        """
        path = self._get_path(repo_path, "ast_index.json")
        logger.info("Loading AST index from: %s", path)
        if not os.path.exists(path):
            raise FileNotFoundError(f"AST Index file not found at: {path}")
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        return ASTIndex.model_validate_json(content)

    def save_dependency_inventory(
        self, repo_path: str, inventory: DependencyInventory
    ) -> str:
        """Save DependencyInventory to file.

        Args:
            repo_path: The local repository root path.
            inventory: The DependencyInventory instance to save.

        Returns:
            The file path where the inventory was saved.
        """
        path = self._get_path(repo_path, "dependency_inventory.json")
        logger.info("Saving dependency inventory to: %s", path)
        with open(path, "w", encoding="utf-8") as f:
            f.write(inventory.model_dump_json(indent=2))
        return path

    def load_dependency_inventory(self, repo_path: str) -> DependencyInventory:
        """Load DependencyInventory from file.

        Args:
            repo_path: The local repository root path.

        Returns:
            The deserialized DependencyInventory.
        """
        path = self._get_path(repo_path, "dependency_inventory.json")
        logger.info("Loading dependency inventory from: %s", path)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Dependency Inventory file not found at: {path}")
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        return DependencyInventory.model_validate_json(content)

    def save_call_graph(self, repo_path: str, call_graph: CallGraph) -> str:
        """Save CallGraph to file.

        Args:
            repo_path: The local repository root path.
            call_graph: The CallGraph instance to save.

        Returns:
            The file path where the graph was saved.
        """
        path = self._get_path(repo_path, "call_graph.json")
        logger.info("Saving call graph to: %s", path)
        with open(path, "w", encoding="utf-8") as f:
            f.write(call_graph.model_dump_json(indent=2))
        return path

    def load_call_graph(self, repo_path: str) -> CallGraph:
        """Load CallGraph from file.

        Args:
            repo_path: The local repository root path.

        Returns:
            The deserialized CallGraph.
        """
        path = self._get_path(repo_path, "call_graph.json")
        logger.info("Loading call graph from: %s", path)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Call Graph file not found at: {path}")
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        return CallGraph.model_validate_json(content)

    def save_context(self, repo_path: str, context: ExecutionContext) -> str:
        """Save full ExecutionContext to disk.

        Args:
            repo_path: Local repository root path.
            context: ExecutionContext.

        Returns:
            The path of the main context index.
        """
        path = self._get_path(repo_path, "execution_context.json")
        logger.info("Saving full execution context to: %s", path)
        # ExecutionContext contains loaded_rules which may not be JSON serializable (classes/objects).
        # We temporarily clear them for serialization.
        rules_backup = context.loaded_rules
        context.loaded_rules = []
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(context.model_dump_json(indent=2))
        finally:
            context.loaded_rules = rules_backup
        return path

    def load_context(self, repo_path: str) -> ExecutionContext:
        """Load ExecutionContext from disk.

        Args:
            repo_path: Local repository root path.

        Returns:
            The deserialized ExecutionContext.
        """
        path = self._get_path(repo_path, "execution_context.json")
        logger.info("Loading full execution context from: %s", path)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Execution context file not found at: {path}")
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        return ExecutionContext.model_validate_json(content)
