"""DiffGenerator — generates unified diffs for code patches.

Provides git-compatible unified diff outputs for file preview workflows.
"""

import difflib
import logging
from framework.models.patch import ChangeSet

from typing import List

logger = logging.getLogger(__name__)


class DiffGenerator:
    """Generates unified diff streams from Changeset previews."""

    def generate_diff(self, changeset: ChangeSet) -> str:
        """Create a unified git-compatible diff for all modified files in a ChangeSet.

        Args:
            changeset: The target ChangeSet containing original and modified source codes.

        Returns:
            A unified diff string.
        """
        diff_lines: List[str] = []
        for pf in changeset.patch_files:
            if not pf.is_modified:
                continue

            before = pf.before_source.splitlines(keepends=True)
            after = pf.after_source.splitlines(keepends=True)

            file_diff = difflib.unified_diff(
                before,
                after,
                fromfile=f"a/{pf.file_path}",
                tofile=f"b/{pf.file_path}",
            )
            diff_lines.extend(file_diff)

        unified_diff_str = "".join(diff_lines)
        logger.debug(
            "DiffGenerator: generated diff of length %d", len(unified_diff_str)
        )
        return unified_diff_str
