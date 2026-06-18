"""RepositoryCache — persists and retrieves RepositoryIndex snapshots.

Part of the Cache Layer (Sprint 3).
"""

import os
from framework.exceptions import CacheReadError, CacheWriteError
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

_INDEX_FILENAME = "repository_index.json"
_HASH_FILENAME = "repository_index.hash"


class RepositoryCache:
    """Persists and retrieves RepositoryIndex snapshots for a repository path.

    Caches are stored under ``<repo_path>/<cache_dir>/`` as JSON files.
    A companion ``.hash`` file records the content hash used for
    invalidation checks.
    """

    def __init__(self, cache_dir: str = ".governance/cache") -> None:
        """Initialize with the target cache directory name.

        Args:
            cache_dir: Relative path (from repo root) where cache files live.
        """
        self._cache_dir = cache_dir
        logger.debug("RepositoryCache initialised with cache_dir=%s", cache_dir)

    def _ensure_dir(self, repo_path: str) -> str:
        """Return the absolute cache directory path, creating it if needed.

        Args:
            repo_path: Absolute path to the repository root.

        Returns:
            Absolute path to the cache directory.
        """
        abs_dir = os.path.join(repo_path, self._cache_dir)
        os.makedirs(abs_dir, exist_ok=True)
        return abs_dir

    def save(self, repo_path: str, index: object, content_hash: str) -> str:
        """Persist a RepositoryIndex to the cache directory.

        Args:
            repo_path: Absolute path to the repository root.
            index: A RepositoryIndex Pydantic model instance.
            content_hash: SHA256 hash of the current repository state.

        Returns:
            Absolute path of the saved index file.

        Raises:
            CacheWriteError: If serialisation or file I/O fails.
        """
        try:
            from framework.models.repository_index import RepositoryIndex

            if not isinstance(index, RepositoryIndex):
                raise TypeError("index must be a RepositoryIndex instance")
            cache_dir = self._ensure_dir(repo_path)
            index_path = os.path.join(cache_dir, _INDEX_FILENAME)
            hash_path = os.path.join(cache_dir, _HASH_FILENAME)
            with open(index_path, "w", encoding="utf-8") as f:
                f.write(index.model_dump_json(indent=2))
            with open(hash_path, "w", encoding="utf-8") as f:
                f.write(content_hash)
            logger.info("RepositoryCache saved index to %s", index_path)
            return index_path
        except Exception as exc:
            raise CacheWriteError(f"Failed to save RepositoryIndex: {exc}") from exc

    def load(self, repo_path: str) -> object:
        """Load a RepositoryIndex from the cache directory.

        Args:
            repo_path: Absolute path to the repository root.

        Returns:
            The deserialised RepositoryIndex instance.

        Raises:
            CacheReadError: If the cache file is missing or corrupted.
        """
        try:
            from framework.models.repository_index import RepositoryIndex

            cache_dir = self._ensure_dir(repo_path)
            index_path = os.path.join(cache_dir, _INDEX_FILENAME)
            if not os.path.exists(index_path):
                raise FileNotFoundError(f"No cached index at {index_path}")
            with open(index_path, "r", encoding="utf-8") as f:
                content = f.read()
            logger.info("RepositoryCache loaded index from %s", index_path)
            return RepositoryIndex.model_validate_json(content)
        except Exception as exc:
            raise CacheReadError(f"Failed to load RepositoryIndex: {exc}") from exc

    def is_valid(self, repo_path: str, content_hash: str) -> bool:
        """Check whether the cached index matches the current repository state.

        Args:
            repo_path: Absolute path to the repository root.
            content_hash: Current SHA256 hash of the repository manifest.

        Returns:
            True if the stored hash equals ``content_hash``, False otherwise.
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
            logger.warning("RepositoryCache validity check failed: %s", exc)
            return False

    def clear(self, repo_path: str) -> None:
        """Remove all repository cache files.

        Args:
            repo_path: Absolute path to the repository root.
        """
        cache_dir = self._ensure_dir(repo_path)
        for name in (_INDEX_FILENAME, _HASH_FILENAME):
            path = os.path.join(cache_dir, name)
            if os.path.exists(path):
                os.remove(path)
        logger.info("RepositoryCache cleared for %s", repo_path)
