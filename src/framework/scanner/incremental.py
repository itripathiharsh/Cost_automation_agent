"""Incremental Scanner component to track file changes and incrementally update indexes.

Part of the Repository Intelligence Layer (Sprint 2).
"""

from typing import Dict, List, Optional

from framework.ast.parser import ASTAnalyzer
from framework.models.ast import ASTIndex
from framework.models.manifest import RepositoryManifest
from framework.services.index_manager import IndexManager
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class IncrementalScanner:
    """Service to check file system changes against the persistent index and update ASTIndex incrementally."""

    def __init__(self, index_manager: Optional[IndexManager] = None) -> None:
        """Initialize incremental scanner.

        Args:
            index_manager: Persistent index management service.
        """
        self.index_manager = index_manager or IndexManager()
        self._ast_analyzer = ASTAnalyzer()
        logger.debug("IncrementalScanner initialized")

    def detect_changes(
        self, repo_path: str, new_manifest: RepositoryManifest
    ) -> Dict[str, List[str]]:
        """Compare the new repository manifest with the persisted manifest.

        Args:
            repo_path: The local repository root path.
            new_manifest: The newly scanned RepositoryManifest.

        Returns:
            Dictionary containing 'added', 'deleted', and 'modified' file paths relative to repo root.
        """
        logger.info("Detecting changes incrementally for path: %s", repo_path)
        added: List[str] = []
        deleted: List[str] = []
        modified: List[str] = []

        try:
            old_manifest = self.index_manager.load_manifest(repo_path)
        except Exception as e:
            logger.info(
                "Could not load previous manifest (%s). Performing full scan status.",
                str(e),
            )
            # No previous index exists. All files are considered added.
            return {
                "added": [f.file_path for f in new_manifest.files],
                "deleted": [],
                "modified": [],
            }

        # Build maps for easy lookup
        old_files = {f.file_path: f for f in old_manifest.files}
        new_files = {f.file_path: f for f in new_manifest.files}

        # Find added and modified files
        for path, new_f in new_files.items():
            if path not in old_files:
                added.append(path)
            else:
                old_f = old_files[path]
                # Compare content hash or last modified times
                if (
                    new_f.content_hash != old_f.content_hash
                    or new_f.last_modified != old_f.last_modified
                ):
                    modified.append(path)

        # Find deleted files
        for path in old_files:
            if path not in new_files:
                deleted.append(path)

        logger.info(
            "Incremental scan result: %d added, %d modified, %d deleted files",
            len(added),
            len(modified),
            len(deleted),
        )
        return {"added": added, "deleted": deleted, "modified": modified}

    def update_index_incrementally(
        self,
        repo_path: str,
        changes: Dict[str, List[str]],
        new_manifest: RepositoryManifest,
        ast_index: ASTIndex,
    ) -> ASTIndex:
        """Incrementally update the ASTIndex by only re-parsing changed files.

        Args:
            repo_path: Local repository root path.
            changes: Changes dict mapping change categories to lists of paths.
            new_manifest: Current RepositoryManifest.
            ast_index: ASTIndex to update in-place.

        Returns:
            The updated ASTIndex instance.
        """
        logger.info(
            "Incrementally updating ASTIndex for %d file changes",
            sum(len(v) for v in changes.values()),
        )

        # Files to remove from the AST index (both deleted and modified files need their old AST nodes removed)
        to_remove = set(changes["deleted"] + changes["modified"])
        # Files to parse and add to the AST index
        to_parse = set(changes["added"] + changes["modified"])

        # Filter out nodes belonging to removed files
        ast_index.functions = [
            fn for fn in ast_index.functions if fn.file_path not in to_remove
        ]
        ast_index.classes = [
            c for c in ast_index.classes if c.file_path not in to_remove
        ]
        ast_index.imports = [
            imp for imp in ast_index.imports if imp.file_path not in to_remove
        ]
        ast_index.symbols = [
            sym for sym in ast_index.symbols if sym.file_path not in to_remove
        ]

        # Map new manifest files for absolute path retrieval
        new_files_map = {f.file_path: f for f in new_manifest.files}

        # Parse new/modified files
        python_files_processed = 0
        for path in to_parse:
            file_meta = new_files_map.get(path)
            if not file_meta or file_meta.language != "Python":
                continue

            python_files_processed += 1
            try:
                with open(
                    file_meta.absolute_path, "r", encoding="utf-8", errors="ignore"
                ) as f:
                    code = f.read()

                visitor = self._ast_analyzer.parse_file(file_meta.file_path, code)
                ast_index.functions.extend(visitor.functions)
                ast_index.classes.extend(visitor.classes)
                ast_index.imports.extend(visitor.imports)
                ast_index.symbols.extend(visitor.symbols)
            except Exception as e:
                logger.warning(
                    "Error parsing AST incrementally for file '%s': %s", path, str(e)
                )

        # Recount indexed files in ASTIndex (re-calculate total python files in manifest)
        python_files_count = sum(
            1 for f in new_manifest.files if f.language == "Python"
        )
        ast_index.indexed_files = python_files_count

        logger.info(
            "ASTIndex updated. Re-parsed %d python files. Total indexed: %d",
            python_files_processed,
            python_files_count,
        )
        return ast_index
