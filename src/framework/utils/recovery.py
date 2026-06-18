"""Failure Recovery and Resumable Execution helper to wrap steps gracefully and persist step checkpoints.

Part of Sprint 7 - Failure Recovery.
"""

import os
import pickle
from typing import Any, Callable, Optional, TypeVar

from framework.utils.logging import setup_logger

logger = setup_logger(__name__)

T = TypeVar("T")


class FailureRecoveryManager:
    """Manages execution checkpoints and safe wrappers to handle failures gracefully without stopping the pipeline."""

    def __init__(self, cache_dir: str = ".governance/cache/recovery") -> None:
        """Initialize FailureRecoveryManager.

        Args:
            cache_dir: Directory path for checkpoint persistence.
        """
        self.cache_dir = cache_dir

    def _ensure_dir(self) -> None:
        """Ensure the checkpoint storage folder exists."""
        os.makedirs(self.cache_dir, exist_ok=True)

    def save_checkpoint(self, repo_path: str, stage: str, data: Any) -> None:
        """Saves current pipeline stage state to a binary pickle checkpoint on disk.

        Args:
            repo_path: Scan target repository root.
            stage: Pipeline phase tag (e.g., 'scan', 'ast', 'rules').
            data: Arbitrary serializable object to cache.
        """
        try:
            self._ensure_dir()
            repo_name = os.path.basename(os.path.abspath(repo_path))
            filename = f"{repo_name}_{stage}.checkpoint"
            checkpoint_path = os.path.join(self.cache_dir, filename)

            with open(checkpoint_path, "wb") as f:
                pickle.dump(data, f)
            logger.info(
                "FailureRecovery: saved stage checkpoint '%s' to %s",
                stage,
                checkpoint_path,
            )
        except Exception as exc:
            logger.warning(
                "FailureRecovery: failed to save stage checkpoint '%s': %s",
                stage,
                str(exc),
            )

    def load_checkpoint(self, repo_path: str, stage: str) -> Optional[Any]:
        """Loads execution state from a checkpoint file if present.

        Args:
            repo_path: Scan target repository root.
            stage: Pipeline phase tag.

        Returns:
            The restored state data, or None.
        """
        try:
            repo_name = os.path.basename(os.path.abspath(repo_path))
            filename = f"{repo_name}_{stage}.checkpoint"
            checkpoint_path = os.path.join(self.cache_dir, filename)

            if os.path.exists(checkpoint_path):
                with open(checkpoint_path, "rb") as f:
                    data = pickle.load(f)
                logger.info(
                    "FailureRecovery: loaded checkpoint stage '%s' from %s",
                    stage,
                    checkpoint_path,
                )
                return data
        except Exception as exc:
            logger.warning(
                "FailureRecovery: failed to load stage checkpoint '%s': %s",
                stage,
                str(exc),
            )
        return None

    def clear_checkpoints(self, repo_path: str) -> None:
        """Clean up checkpoint files for a given repository.

        Args:
            repo_path: Scan target repository root.
        """
        try:
            repo_name = os.path.basename(os.path.abspath(repo_path))
            if os.path.exists(self.cache_dir):
                for f in os.listdir(self.cache_dir):
                    if f.startswith(repo_name) and f.endswith(".checkpoint"):
                        os.remove(os.path.join(self.cache_dir, f))
                logger.info("FailureRecovery: cleared checkpoints for: %s", repo_name)
        except Exception as exc:
            logger.warning(
                "FailureRecovery: error cleaning up checkpoints: %s", str(exc)
            )

    def safe_execute(
        self,
        stage: str,
        action: Callable[..., T],
        fallback: T,
        *args: Any,
        **kwargs: Any,
    ) -> T:
        """Runs the callable action and catches any exceptions, logging the error and returning a fallback.

        Args:
            stage: Phase description.
            action: Method to invoke.
            fallback: Default result value in case of failure.

        Returns:
            The callable execution output, or fallback.
        """
        try:
            logger.debug("Executing step '%s' under safe guard...", stage)
            return action(*args, **kwargs)
        except Exception as exc:
            logger.error(
                "FailureRecovery: Error during stage '%s': %s. Using fallback.",
                stage,
                str(exc),
                exc_info=True,
            )
            return fallback
