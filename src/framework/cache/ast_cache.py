"""ASTCache — persists and retrieves ASTIndex snapshots.

Part of the Cache Layer (Sprint 3).
"""

import os
from framework.exceptions import CacheReadError, CacheWriteError
from framework.models.ast import ASTIndex
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

_INDEX_FILENAME = "ast_index.json"
_HASH_FILENAME = "ast_index.hash"


class ASTCache:
    """Persists and retrieves ASTIndex snapshots under a repository cache directory.

    Hash-based invalidation ensures that stale caches are detected when any
    source file changes between framework runs.
    """

    def __init__(self, cache_dir: str = ".governance/cache") -> None:
        """Initialise the AST cache.

        Args:
            cache_dir: Relative path (from repo root) where cache files live.
        """
        self._cache_dir = cache_dir
        logger.debug("ASTCache initialised with cache_dir=%s", cache_dir)

    def _ensure_dir(self, repo_path: str) -> str:
        """Return absolute cache directory, creating it when missing.

        Args:
            repo_path: Absolute path to the repository root.

        Returns:
            Absolute path to the cache directory.
        """
        abs_dir = os.path.join(repo_path, self._cache_dir)
        os.makedirs(abs_dir, exist_ok=True)
        return abs_dir

    def save(self, repo_path: str, ast_index: ASTIndex, content_hash: str) -> str:
        """Persist an ASTIndex to the cache directory.

        Args:
            repo_path: Absolute path to the repository root.
            ast_index: The ASTIndex to cache.
            content_hash: SHA256 hash representing the current source state.

        Returns:
            Absolute path of the saved AST index file.

        Raises:
            CacheWriteError: If serialisation or file I/O fails.
        """
        try:
            cache_dir = self._ensure_dir(repo_path)
            index_path = os.path.join(cache_dir, _INDEX_FILENAME)
            hash_path = os.path.join(cache_dir, _HASH_FILENAME)
            with open(index_path, "w", encoding="utf-8") as f:
                f.write(ast_index.model_dump_json(indent=2))
            with open(hash_path, "w", encoding="utf-8") as f:
                f.write(content_hash)
            logger.info("ASTCache saved to %s", index_path)
            return index_path
        except Exception as exc:
            raise CacheWriteError(f"Failed to save ASTIndex: {exc}") from exc

    def load(self, repo_path: str) -> ASTIndex:
        """Load an ASTIndex from the cache directory.

        Args:
            repo_path: Absolute path to the repository root.

        Returns:
            The deserialised ASTIndex.

        Raises:
            CacheReadError: If the cache file is missing or cannot be parsed.
        """
        try:
            cache_dir = self._ensure_dir(repo_path)
            index_path = os.path.join(cache_dir, _INDEX_FILENAME)
            if not os.path.exists(index_path):
                raise FileNotFoundError(f"No cached AST index at {index_path}")
            with open(index_path, "r", encoding="utf-8") as f:
                content = f.read()
            logger.info("ASTCache loaded from %s", index_path)
            return ASTIndex.model_validate_json(content)
        except Exception as exc:
            raise CacheReadError(f"Failed to load ASTIndex: {exc}") from exc

    def is_valid(self, repo_path: str, content_hash: str) -> bool:
        """Return True if the cached AST index is still fresh.

        Args:
            repo_path: Absolute path to the repository root.
            content_hash: Current SHA256 hash of all source files.

        Returns:
            True when the stored hash matches ``content_hash``.
        """
        try:
            cache_dir = self._ensure_dir(repo_path)
            hash_path = os.path.join(cache_dir, _HASH_FILENAME)
            index_path = os.path.join(cache_dir, _INDEX_FILENAME)
            if not os.path.exists(hash_path) or not os.path.exists(index_path):
                return False
            with open(hash_path, "r", encoding="utf-8") as f:
                stored = f.read().strip()
            return stored == content_hash
        except Exception as exc:
            logger.warning("ASTCache validity check failed: %s", exc)
            return False

    def clear(self, repo_path: str) -> None:
        """Remove all AST cache files for the given repository.

        Args:
            repo_path: Absolute path to the repository root.
        """
        cache_dir = self._ensure_dir(repo_path)
        for name in (_INDEX_FILENAME, _HASH_FILENAME):
            path = os.path.join(cache_dir, name)
            if os.path.exists(path):
                os.remove(path)
        logger.info("ASTCache cleared for %s", repo_path)
