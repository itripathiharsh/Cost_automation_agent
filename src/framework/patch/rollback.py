"""RollbackEngine — manages patch history and performs reversible code restorations.

Enables safe reversion of any changeset applied to the repository.
"""

import logging
import os
from typing import List
from framework.models.patch import ChangeSet

logger = logging.getLogger(__name__)


class RollbackEngine:
    """Manages patch logs and restores original file contents when rollbacks are executed."""

    def __init__(self) -> None:
        self.history: List[ChangeSet] = []

    def execute_rollback(self, changeset: ChangeSet) -> bool:
        """Restore all modified files in a ChangeSet back to their original state.

        Args:
            changeset: The applied ChangeSet metadata containing original sources.

        Returns:
            True if rollback was completely successful, False otherwise.
        """
        if not changeset.is_applied:
            logger.warning(
                "RollbackEngine: ChangeSet %s was not marked as applied. Skipping.",
                changeset.changeset_id,
            )
            return False

        logger.info(
            "RollbackEngine: Initiating rollback for ChangeSet %s (authored by %s)",
            changeset.changeset_id,
            changeset.author,
        )

        success = True
        for pf in changeset.patch_files:
            # We must restore pf.before_source
            file_path = pf.file_path

            # Skip non-code virtual files like pyproject.toml if they were not created on disk
            if not pf.before_source and not os.path.exists(file_path):
                continue

            try:
                # Resolve absolute path (if it exists, write)
                if os.path.exists(file_path):
                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(pf.before_source)
                    logger.info("RollbackEngine: restored file '%s'", file_path)
                else:
                    # File was newly created by patch, delete it!
                    os.remove(file_path)
                    logger.info(
                        "RollbackEngine: removed newly created file '%s'", file_path
                    )
            except Exception as exc:
                logger.error(
                    "RollbackEngine: Failed to restore original content for %s: %s",
                    file_path,
                    exc,
                )
                success = False

        if success:
            changeset.is_applied = False
            logger.info("RollbackEngine: ChangeSet rollback completed successfully.")
        else:
            logger.error("RollbackEngine: Rollback encountered failures.")

        return success

    def record_applied(self, changeset: ChangeSet) -> None:
        """Add applied changeset to the runtime patch history."""
        self.history.append(changeset)
