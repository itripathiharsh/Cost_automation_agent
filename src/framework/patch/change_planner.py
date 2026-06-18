"""ChangePlanner — determines the ordering and grouping of patch operations.

Ensures dependencies are modified in the correct sequence to prevent compiler/AST errors.
"""

import logging
from typing import List
from framework.models.patch import ChangeSet, PatchFile, PatchOperation

logger = logging.getLogger(__name__)


class ChangePlanner:
    """Schedules the order of file modifications and operations in a changeset."""

    def plan_execution_sequence(self, changeset: ChangeSet) -> List[PatchFile]:
        """Order the PatchFiles inside a changeset for safe sequential execution.

        Typically, leaf helper files are modified before entry points / callers to ensure
        signatures exist before callsites are rewritten.

        Args:
            changeset: The target ChangeSet.

        Returns:
            Ordered list of PatchFile objects.
        """

        # Simple sorting heuristic:
        # Files containing signature modifications (leaf helper files) are placed first.
        # Files with callsite updates or additions only are placed later.
        def sort_key(pf: PatchFile) -> int:
            has_sig = any(
                op.operation_type == "MODIFY_SIGNATURE" for op in pf.operations
            )
            has_callsite = any(
                op.operation_type == "MODIFY_CALLSITE" for op in pf.operations
            )
            if has_sig and not has_callsite:
                return 0  # Leaf helpers first
            elif has_sig and has_callsite:
                return 1  # Intermediate helpers second
            else:
                return 2  # Handlers / entry point callers last

        ordered_files = sorted(changeset.patch_files, key=sort_key)

        # Also sort operations within each PatchFile:
        # 1. ADD_IMPORT (imports at the top of file)
        # 2. MODIFY_SIGNATURE (signatures before callsites)
        # 3. ADD_LOGGER / ADD_RECORD_EVENT / ADD_TIMER
        # 4. MODIFY_CALLSITE
        def op_key(op: PatchOperation) -> int:
            op_type = op.operation_type.value
            if "IMPORT" in op_type:
                return 0
            elif "SIGNATURE" in op_type:
                return 1
            elif "LOGGER" in op_type or "RECORD_EVENT" in op_type or "TIMER" in op_type:
                return 2
            else:
                return 3

        for pf in ordered_files:
            pf.operations.sort(key=op_key)

        logger.info(
            "ChangePlanner: Scheduled execution sequence for %d files.",
            len(ordered_files),
        )
        return ordered_files
