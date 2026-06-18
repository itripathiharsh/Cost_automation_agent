"""RuleCache — persists and retrieves rule execution results, graphs, and plans.

Part of the Cache Layer (Sprint 4).
"""

import json
import os
from typing import Any, Dict, List, Optional
from framework.exceptions import CacheReadError, CacheWriteError
from framework.version import __version__
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

_RULE_CACHE_FILENAME = "rule_results.json"


class RuleCache:
    """Persists and retrieves rule execution results and DAG plans to/from disk.

    Supports invalidation when rule definitions or repository manifest change.
    """

    def __init__(self, cache_dir: str = ".governance/cache") -> None:
        """Initialize the rule cache.

        Args:
            cache_dir: Relative path (from repo root) for cache storage.
        """
        self._cache_dir = cache_dir
        self._data: Dict[str, Any] = {}
        logger.debug("RuleCache initialised with cache_dir=%s", cache_dir)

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

    def save(
        self,
        repo_path: str,
        rules_hash: Optional[str] = None,
        manifest_hash: Optional[str] = None,
        execution_plan: Optional[List[str]] = None,
        rule_definitions: Optional[Dict[str, Any]] = None,
        dependency_graph: Optional[Dict[str, List[str]]] = None,
        execution_results: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Persist rule results and metadata to the cache directory.

        Args:
            repo_path: Absolute path to the repository root.
            rules_hash: Optional hash representing the rule definitions.
            manifest_hash: Optional hash representing the current repository manifest state.
            execution_plan: Optional topologically sorted list of rule IDs.
            rule_definitions: Optional dictionary of serialized rule configurations.
            dependency_graph: Optional map representing DAG dependencies.
            execution_results: Optional map of rule execution results.

        Returns:
            Absolute path of the saved cache file.

        Raises:
            CacheWriteError: If JSON persistence fails.
        """
        try:
            cache_dir = self._ensure_dir(repo_path)
            cache_path = os.path.join(cache_dir, _RULE_CACHE_FILENAME)

            if rules_hash is not None:
                self._data = {
                    "framework_version": __version__,
                    "rules_hash": rules_hash,
                    "manifest_hash": manifest_hash,
                    "execution_plan": execution_plan or [],
                    "rule_definitions": rule_definitions or {},
                    "dependency_graph": dependency_graph or {},
                    "execution_results": execution_results or {},
                }

            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, default=str)
            logger.info("RuleCache: saved execution results to %s", cache_path)
            return cache_path
        except Exception as exc:
            raise CacheWriteError(f"Failed to save RuleCache: {exc}") from exc

    def load(self, repo_path: str) -> Optional[Dict[str, Any]]:
        """Load cached rule results from disk.

        Args:
            repo_path: Absolute path to the repository root.

        Returns:
            The loaded raw cache dictionary, or None if missing.

        Raises:
            CacheReadError: If rule file is corrupted.
        """
        try:
            cache_dir = self._ensure_dir(repo_path)
            cache_path = os.path.join(cache_dir, _RULE_CACHE_FILENAME)

            if not os.path.exists(cache_path):
                return None

            with open(cache_path, "r", encoding="utf-8") as f:
                self._data = json.load(f)

            logger.info("RuleCache: loaded execution results from %s", cache_path)
            return self._data
        except Exception as exc:
            raise CacheReadError(f"Failed to load RuleCache: {exc}") from exc

    def is_valid(self, repo_path: str, rules_hash: str, manifest_hash: str) -> bool:
        """Check cache validity against current definitions, manifest, and framework version.

        Args:
            repo_path: Absolute path to the repository root.
            rules_hash: Current hash of rule definitions.
            manifest_hash: Current manifest hash.

        Returns:
            True if cached data is present and valid, False otherwise.
        """
        try:
            cache_dir = self._ensure_dir(repo_path)
            cache_path = os.path.join(cache_dir, _RULE_CACHE_FILENAME)

            if not os.path.exists(cache_path):
                return False

            if not self._data:
                loaded = self.load(repo_path)
                if not loaded:
                    return False

            version_match = self._data.get("framework_version") == __version__
            rules_match = self._data.get("rules_hash") == rules_hash
            manifest_match = self._data.get("manifest_hash") == manifest_hash

            return version_match and rules_match and manifest_match
        except Exception as exc:
            logger.warning("RuleCache validity check failed: %s", exc)
            return False

    def clear(self, repo_path: Optional[str] = None) -> None:
        """Remove rule cache files from disk and reset in-memory state.

        Args:
            repo_path: Optional absolute path to the repository root.
        """
        self._data.clear()
        if repo_path:
            cache_dir = self._ensure_dir(repo_path)
            cache_path = os.path.join(cache_dir, _RULE_CACHE_FILENAME)
            if os.path.exists(cache_path):
                os.remove(cache_path)
            logger.info("RuleCache: cleared rule cache files for %s", repo_path)
