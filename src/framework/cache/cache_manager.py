"""CacheManager — top-level orchestrator for all framework cache subsystems.

Provides a single entry point for cache operations across all sub-caches:
RepositoryCache, ASTCache, SemanticCache, and RuleCache.

Part of the Cache Layer (Sprint 3).
"""

import hashlib
from dataclasses import dataclass
from typing import Any, Callable, Optional
from framework.cache.ast_cache import ASTCache
from framework.cache.repository_cache import RepositoryCache
from framework.cache.rule_cache import RuleCache
from framework.cache.semantic_cache import SemanticCache
from framework.config.config import CacheConfig
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


@dataclass
class CacheStats:
    """Aggregate performance statistics across all sub-caches."""

    semantic_hits: int = 0
    semantic_misses: int = 0
    semantic_entries: int = 0
    repository_cache_valid: bool = False
    ast_cache_valid: bool = False


class CacheManager:
    """Orchestrates all sub-caches and provides unified invalidation.

    Usage
    -----
    manager = CacheManager(config)
    index = manager.get_or_build_repository_index(repo_path, builder_fn)
    manager.invalidate(repo_path)
    """

    def __init__(self, config: Optional[CacheConfig] = None) -> None:
        """Initialise all sub-caches from configuration.

        Args:
            config: CacheConfig instance; uses defaults if not provided.
        """
        cfg = config or CacheConfig()
        self._cache_dir = cfg.cache_dir
        self._enabled = cfg.enabled
        self.repository_cache = RepositoryCache(cache_dir=cfg.cache_dir)
        self.ast_cache = ASTCache(cache_dir=cfg.cache_dir)
        self.semantic_cache = SemanticCache(cache_dir=cfg.cache_dir)
        self.rule_cache = RuleCache(cache_dir=cfg.cache_dir)
        logger.info(
            "CacheManager initialised (enabled=%s, dir=%s)",
            self._enabled,
            cfg.cache_dir,
        )

    # ------------------------------------------------------------------
    # High-level helpers
    # ------------------------------------------------------------------

    def get_or_build_repository_index(
        self,
        repo_path: str,
        content_hash: str,
        builder_fn: Callable[[], Any],
    ) -> Any:
        """Return a cached RepositoryIndex or build one via ``builder_fn``.

        If caching is disabled or the cache is stale, ``builder_fn`` is
        called, the result is persisted, and it is returned.

        Args:
            repo_path: Absolute path to the repository root.
            content_hash: Current SHA256 of the repository manifest.
            builder_fn: Zero-argument callable that returns a RepositoryIndex.

        Returns:
            A RepositoryIndex (cached or freshly built).
        """
        if self._enabled and self.repository_cache.is_valid(repo_path, content_hash):
            logger.info("CacheManager: repository index cache HIT for %s", repo_path)
            return self.repository_cache.load(repo_path)

        logger.info("CacheManager: repository index cache MISS — building fresh index")
        index = builder_fn()
        if self._enabled:
            self.repository_cache.save(repo_path, index, content_hash)
        return index

    # ------------------------------------------------------------------
    # Invalidation
    # ------------------------------------------------------------------

    def invalidate(self, repo_path: str) -> None:
        """Wipe all caches for the given repository path.

        Args:
            repo_path: Absolute path to the repository root.
        """
        logger.info("CacheManager: invalidating all caches for %s", repo_path)
        self.repository_cache.clear(repo_path)
        self.ast_cache.clear(repo_path)
        self.semantic_cache.clear()
        self.rule_cache.clear(repo_path)

    def clear_all(self) -> None:
        """Development utility — clear all in-memory caches.

        Does NOT remove persisted files; use ``invalidate(repo_path)``
        for full disk-level invalidation.
        """
        self.semantic_cache.clear()
        self.rule_cache.clear()
        logger.info("CacheManager: all in-memory caches cleared")

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------

    def save_all(self, repo_path: str) -> None:
        """Persist all stateful caches (SemanticCache, RuleCache).

        Args:
            repo_path: Absolute path to the repository root.
        """
        self.semantic_cache.save(repo_path)
        self.rule_cache.save(repo_path)
        logger.info("CacheManager: all caches saved for %s", repo_path)

    def load_all(self, repo_path: str) -> None:
        """Load all persisted caches from disk into memory.

        Args:
            repo_path: Absolute path to the repository root.
        """
        self.semantic_cache.load(repo_path)
        self.rule_cache.load(repo_path)
        logger.info("CacheManager: all caches loaded for %s", repo_path)

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_cache_stats(self, repo_path: str, content_hash: str) -> CacheStats:
        """Return aggregate statistics across all sub-caches.

        Args:
            repo_path: Absolute path to the repository root.
            content_hash: Current content hash for validity checks.

        Returns:
            A CacheStats dataclass with current metrics.
        """
        return CacheStats(
            semantic_hits=self.semantic_cache.cache_hits,
            semantic_misses=self.semantic_cache.cache_misses,
            semantic_entries=self.semantic_cache.size(),
            repository_cache_valid=self.repository_cache.is_valid(
                repo_path, content_hash
            ),
            ast_cache_valid=self.ast_cache.is_valid(repo_path, content_hash),
        )

    @staticmethod
    def compute_manifest_hash(manifest_json: str) -> str:
        """Compute a SHA256 hash of a serialised manifest for cache keying.

        Args:
            manifest_json: JSON string of the RepositoryManifest.

        Returns:
            Hex-encoded SHA256 digest.
        """
        return hashlib.sha256(manifest_json.encode("utf-8")).hexdigest()
