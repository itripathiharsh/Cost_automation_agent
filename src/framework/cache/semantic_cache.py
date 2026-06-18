"""SemanticCache — service managing a collection of SemanticCacheEntry records.

Each entry stores the business classification (feature_name, use_case, provider)
inferred for a specific function, keyed by its content_hash. Entries are
invalidated automatically when the hash changes (i.e., when the source changes).

Part of the Cache Layer (Sprint 3).
"""

import os
from datetime import datetime, timezone
from typing import Dict, List, Optional, Set
from framework.exceptions import CacheReadError, CacheWriteError
from framework.models.runtime import SemanticCacheEntry
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

_CACHE_FILENAME = "semantic_cache.json"


class SemanticCache:
    """In-memory + persisted store for per-function semantic cache entries.

    Responsibilities:
    - put: upsert an entry by content_hash
    - get: retrieve a single entry by content_hash
    - get_all: return all live entries
    - invalidate_stale: prune entries whose source has changed
    - save / load: JSON persistence under ``.governance/cache/``
    - Track hit/miss counters for performance reporting
    """

    def __init__(self, cache_dir: str = ".governance/cache") -> None:
        """Initialise an empty semantic cache.

        Args:
            cache_dir: Relative path (from repo root) for JSON persistence.
        """
        self._cache_dir = cache_dir
        self._entries: Dict[str, SemanticCacheEntry] = {}
        self.cache_hits: int = 0
        self.cache_misses: int = 0
        logger.debug("SemanticCache initialised with cache_dir=%s", cache_dir)

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    def put(self, entry: SemanticCacheEntry) -> None:
        """Upsert a cache entry keyed by its content_hash.

        Args:
            entry: The SemanticCacheEntry to store.
        """
        entry_copy = entry.model_copy(
            update={"last_updated": datetime.now(timezone.utc)}
        )
        self._entries[entry.content_hash] = entry_copy
        logger.debug(
            "SemanticCache.put: %s (%s)", entry.function_name, entry.content_hash[:8]
        )

    def get(self, content_hash: str) -> Optional[SemanticCacheEntry]:
        """Retrieve a cache entry by content hash.

        Args:
            content_hash: SHA256 hash of the function source.

        Returns:
            The matching SemanticCacheEntry, or None if not cached.
        """
        result = self._entries.get(content_hash)
        if result is not None:
            self.cache_hits += 1
            logger.debug("SemanticCache hit: %s", content_hash[:8])
        else:
            self.cache_misses += 1
            logger.debug("SemanticCache miss: %s", content_hash[:8])
        return result

    def get_all(self) -> List[SemanticCacheEntry]:
        """Return all live cache entries.

        Returns:
            A list of all stored SemanticCacheEntry objects.
        """
        return list(self._entries.values())

    def invalidate_stale(self, current_hashes: Set[str]) -> int:
        """Remove entries whose content_hash is no longer present in the repo.

        Args:
            current_hashes: Set of content hashes for all currently active functions.

        Returns:
            Number of entries removed.
        """
        stale_keys = [k for k in self._entries if k not in current_hashes]
        for key in stale_keys:
            del self._entries[key]
        if stale_keys:
            logger.info("SemanticCache invalidated %d stale entries", len(stale_keys))
        return len(stale_keys)

    def size(self) -> int:
        """Return the number of entries currently in the cache.

        Returns:
            Integer count of cache entries.
        """
        return len(self._entries)

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _ensure_dir(self, repo_path: str) -> str:
        """Create and return the absolute cache directory path.

        Args:
            repo_path: Absolute path to the repository root.

        Returns:
            Absolute path to the cache directory.
        """
        abs_dir = os.path.join(repo_path, self._cache_dir)
        os.makedirs(abs_dir, exist_ok=True)
        return abs_dir

    def save(self, repo_path: str) -> str:
        """Persist all cache entries to a JSON file.

        Args:
            repo_path: Absolute path to the repository root.

        Returns:
            Absolute path of the saved cache file.

        Raises:
            CacheWriteError: If file I/O fails.
        """
        try:
            cache_dir = self._ensure_dir(repo_path)
            cache_path = os.path.join(cache_dir, _CACHE_FILENAME)
            data = [e.model_dump(mode="json") for e in self._entries.values()]
            import json

            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=str)
            logger.info("SemanticCache saved %d entries to %s", len(data), cache_path)
            return cache_path
        except Exception as exc:
            raise CacheWriteError(f"Failed to save SemanticCache: {exc}") from exc

    def load(self, repo_path: str) -> None:
        """Load cache entries from a JSON file into memory.

        If the file does not exist, the cache starts empty without error.

        Args:
            repo_path: Absolute path to the repository root.

        Raises:
            CacheReadError: If the file exists but cannot be parsed.
        """
        import json

        try:
            cache_dir = self._ensure_dir(repo_path)
            cache_path = os.path.join(cache_dir, _CACHE_FILENAME)
            if not os.path.exists(cache_path):
                logger.debug("SemanticCache file not found, starting empty")
                return
            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._entries = {}
            for raw in data:
                entry = SemanticCacheEntry.model_validate(raw)
                self._entries[entry.content_hash] = entry
            logger.info(
                "SemanticCache loaded %d entries from %s",
                len(self._entries),
                cache_path,
            )
        except Exception as exc:
            raise CacheReadError(f"Failed to load SemanticCache: {exc}") from exc

    def clear(self) -> None:
        """Remove all in-memory entries and reset hit/miss counters."""
        self._entries.clear()
        self.cache_hits = 0
        self.cache_misses = 0
        logger.info("SemanticCache cleared")
