"""DryRunEngine — performs plan generation and validation checks without disk writes.

Enables risk-free inspection of proposed repository modifications.
"""

import logging
from typing import Dict, Any, List
from framework.models.repository_index import RepositoryIndex
from framework.models.compliance import Gap
from framework.patch.planner import InstrumentationPlanner
from framework.patch.generator import PatchGenerator
from framework.patch.validation import ValidationEngine
from framework.patch.diff import DiffGenerator

logger = logging.getLogger(__name__)


class DryRunEngine:
    """Orchestrates changeset planning, generation, validation, and diff generation in-memory."""

    def __init__(self) -> None:
        self.planner = InstrumentationPlanner()
        self.generator = PatchGenerator()
        self.validation_engine = ValidationEngine()
        self.diff_generator = DiffGenerator()

    def execute_dry_run(
        self, gaps: List[Gap], index: RepositoryIndex
    ) -> Dict[str, Any]:
        """Plan, generate, validate, and compute diffs in-memory.

        Does NOT write changes to disk.

        Args:
            gaps: List of compliance Gaps.
            index: RepositoryIndex.

        Returns:
            Dictionary containing changeset, diff, and validation_status.
        """
        logger.info("DryRunEngine: Executing dry-run pipeline.")

        # 1. Plan changeset
        changeset = self.planner.plan_changeset(gaps, index)

        # 2. Generate patches (in-memory pf.after_source updates)
        self.generator.generate_patches(changeset)

        # 3. Validate
        valid = self.validation_engine.validate_changeset(changeset)

        # 4. Generate Diff
        diff_output = self.diff_generator.generate_diff(changeset)

        return {
            "changeset": changeset,
            "diff": diff_output,
            "validation_status": "PASSED" if valid else "FAILED",
            "is_valid": valid,
        }
