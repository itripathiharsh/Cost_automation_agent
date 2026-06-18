"""SemanticMemory — repository-specific long-term semantic knowledge store.

Remembers approved LLM decisions, feature names, helper roles, and naming
conventions so that subsequent framework runs do not repeat expensive
inference steps.

Part of the Learning Layer (Sprint 3).
"""

import json
import os
from typing import Any, Dict, List, Optional
from framework.exceptions import CacheReadError, CacheWriteError
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

_MEMORY_FILENAME = "semantic_memory.json"
_MEMORY_SUBDIR = ".governance"


class SemanticMemory:
    """In-memory + persisted repository-specific semantic knowledge base.

    Responsibilities
    ----------------
    - remember: store a semantic fact under a string key
    - recall: retrieve a previously stored fact
    - forget: remove a specific key
    - save / load: JSON persistence under ``.governance/semantic_memory.json``
    """

    def __init__(self) -> None:
        """Initialise an empty semantic memory store."""
        self._store: Dict[str, Any] = {}
        logger.debug("SemanticMemory initialised")

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    def remember(self, key: str, value: Any) -> None:
        """Store a semantic fact under the given key.

        Subsequent calls with the same key overwrite the previous value.

        Args:
            key: Unique string key identifying the fact.
            value: Any JSON-serialisable value to store.
        """
        self._store[key] = value
        logger.debug("SemanticMemory.remember: %s", key)

    def recall(self, key: str) -> Optional[Any]:
        """Retrieve a stored semantic fact by key.

        Args:
            key: The key to look up.

        Returns:
            The stored value, or None if the key is not present.
        """
        value = self._store.get(key)
        logger.debug(
            "SemanticMemory.recall: %s -> %s",
            key,
            "found" if value is not None else "not found",
        )
        return value

    def recall_all(self) -> Dict[str, Any]:
        """Return the entire memory store as a dictionary.

        Returns:
            A copy of the internal memory dictionary.
        """
        return dict(self._store)

    def forget(self, key: str) -> bool:
        """Remove a specific memory entry.

        Args:
            key: The key to remove.

        Returns:
            True if the key was present and removed, False otherwise.
        """
        if key in self._store:
            del self._store[key]
            logger.debug("SemanticMemory.forget: removed key %s", key)
            return True
        return False

    def size(self) -> int:
        """Return the number of keys currently in memory.

        Returns:
            Integer count of stored keys.
        """
        return len(self._store)

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------

    def remember_feature_names(self, feature_names: List[str]) -> None:
        """Store the list of inferred feature names.

        Args:
            feature_names: Ordered list of feature name strings.
        """
        self.remember("feature_names", feature_names)

    def recall_feature_names(self) -> List[str]:
        """Retrieve previously stored feature names.

        Returns:
            List of feature name strings, or empty list if not set.
        """
        return self.recall("feature_names") or []

    def remember_taxonomy(self, taxonomy: List[str]) -> None:
        """Store the inferred business domain taxonomy.

        Args:
            taxonomy: List of domain taxonomy terms.
        """
        self.remember("taxonomy", taxonomy)

    def recall_taxonomy(self) -> List[str]:
        """Retrieve the stored business taxonomy.

        Returns:
            List of taxonomy terms, or empty list if not set.
        """
        return self.recall("taxonomy") or []

    def remember_llm_decision(
        self, function_name: str, decision: Dict[str, Any]
    ) -> None:
        """Store an approved LLM classification decision for a function.

        Args:
            function_name: The name of the function the decision applies to.
            decision: Dictionary of classification fields (feature_name, use_case, etc.)
        """
        key = f"llm_decision:{function_name}"
        self.remember(key, decision)
        logger.info("SemanticMemory: stored LLM decision for %s", function_name)

    def recall_llm_decision(self, function_name: str) -> Optional[Dict[str, Any]]:
        """Retrieve a previously stored LLM decision for a function.

        Args:
            function_name: The function name to look up.

        Returns:
            The stored decision dict, or None if no decision exists.
        """
        key = f"llm_decision:{function_name}"
        return self.recall(key)

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _get_path(self, repo_path: str) -> str:
        """Return the absolute path to the semantic memory file.

        Args:
            repo_path: Absolute path to the repository root.

        Returns:
            Absolute path to the JSON persistence file.
        """
        memory_dir = os.path.join(repo_path, _MEMORY_SUBDIR)
        os.makedirs(memory_dir, exist_ok=True)
        return os.path.join(memory_dir, _MEMORY_FILENAME)

    def save(self, repo_path: str) -> str:
        """Persist the memory store to a JSON file.

        Args:
            repo_path: Absolute path to the repository root.

        Returns:
            Absolute path to the saved file.

        Raises:
            CacheWriteError: If file I/O fails.
        """
        try:
            path = self._get_path(repo_path)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self._store, f, indent=2, default=str)
            logger.info("SemanticMemory saved %d entries to %s", len(self._store), path)
            return path
        except Exception as exc:
            raise CacheWriteError(f"Failed to save SemanticMemory: {exc}") from exc

    def load(self, repo_path: str) -> None:
        """Load memory entries from a JSON file.

        If the file does not exist, the memory starts empty without error.

        Args:
            repo_path: Absolute path to the repository root.

        Raises:
            CacheReadError: If the file exists but cannot be parsed.
        """
        try:
            path = self._get_path(repo_path)
            if not os.path.exists(path):
                logger.debug("SemanticMemory file not found, starting empty")
                return
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._store = data if isinstance(data, dict) else {}
            logger.info(
                "SemanticMemory loaded %d entries from %s", len(self._store), path
            )
        except Exception as exc:
            raise CacheReadError(f"Failed to load SemanticMemory: {exc}") from exc

    def clear(self) -> None:
        """Remove all in-memory entries."""
        self._store.clear()
        logger.info("SemanticMemory cleared")
