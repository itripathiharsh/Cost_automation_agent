"""InstrumentationPlanner — translates compliance gaps into changeset implementation plans.

Produces PatchPreview and ChangeSet objects for downstream code generation and validation.
"""

import logging
import os
import time
from typing import List, Dict
from uuid import uuid4
from datetime import datetime

from framework.models.repository_index import RepositoryIndex
from framework.models.compliance import Gap
from framework.models.patch import (
    PatchPreview,
    PatchFile,
    PatchOperation,
    PatchOperationType,
    PatchSummary,
    ChangeSet,
)
from framework.patch.propagation import ContextPropagationEngine

logger = logging.getLogger(__name__)


class InstrumentationPlanner:
    """Converts detected repository gaps into concrete CST modification plans."""

    def __init__(self) -> None:
        self.propagation_engine = ContextPropagationEngine()

    def plan_changeset(self, gaps: List[Gap], index: RepositoryIndex) -> ChangeSet:
        """Analyze gaps and index to compile a logical repository ChangeSet.

        Args:
            gaps: List of compliance Gaps.
            index: RepositoryIndex.

        Returns:
            A ChangeSet containing all planned file patches.
        """
        start_time = time.monotonic()
        patch_files_map: Dict[str, PatchFile] = {}

        # Scan for telemetry and logging targets
        for gap in gaps:
            if gap.missing_element == "record_event":
                self._plan_record_event(gap, index, patch_files_map)
            elif gap.missing_element == "logging":
                self._plan_logging(gap, index, patch_files_map)
            elif gap.missing_element == "pricing":
                self._plan_pricing(gap, index, patch_files_map)

        # Propagate context changes across signatures and callsites
        self.propagation_engine.propagate(patch_files_map, index)

        # Build final previews and summaries
        patch_files = list(patch_files_map.values())
        for pf in patch_files:
            if pf.operations:
                pf.is_modified = True

        total_ops = sum(len(pf.operations) for pf in patch_files)
        total_conflicts = sum(len(pf.conflicts) for pf in patch_files)

        summary = PatchSummary(
            total_files=len(index.repository_manifest.files),
            modified_files=len([pf for pf in patch_files if pf.is_modified]),
            total_operations=total_ops,
            conflicts_detected=total_conflicts,
            conflicts_resolved=0,
            conflicts_escalated=total_conflicts,
            generation_time_ms=(time.monotonic() - start_time) * 1000,
        )

        preview = PatchPreview(
            patch_files=patch_files,
            summary=summary,
            impact_estimate="MEDIUM" if total_ops > 5 else "LOW",
            confidence=1.0 if total_conflicts == 0 else 0.8,
        )

        # Compile flat list of operations and modified files for Rollback Metadata
        flat_ops = []
        modified_paths = []
        for pf in patch_files:
            if pf.is_modified:
                flat_ops.extend(pf.operations)
                modified_paths.append(pf.file_path)

        changeset_id = uuid4()
        patch_id = uuid4()

        # Compile reversible rollback steps
        rollback_steps = [
            f"Restore original content for file: {path}" for path in modified_paths
        ]

        return ChangeSet(
            changeset_id=changeset_id,
            patch_id=patch_id,
            created_time=datetime.utcnow(),
            modified_files=modified_paths,
            operations=flat_ops,
            rollback_steps=rollback_steps,
            previews=[preview],
            patch_files=patch_files,
            conflicts=sum([pf.conflicts for pf in patch_files], []),
            validation_status="PENDING",
            is_applied=False,
        )

    def _plan_record_event(
        self, gap: Gap, index: RepositoryIndex, patch_files_map: Dict[str, PatchFile]
    ) -> None:
        """Plan record_event and telemetry import additions."""
        # Find functions missing record_event
        for fn in index.ast_index.functions:
            if fn.contains_paid_call and not fn.contains_record_event:
                path = fn.file_path
                pf = self._get_or_create_patch_file(path, index, patch_files_map)

                # Add telemetry import
                if not any(
                    op.operation_type == PatchOperationType.ADD_IMPORT
                    and "record_event" in op.details.get("symbol", "")
                    for op in pf.operations
                ):
                    pf.operations.append(
                        PatchOperation(
                            operation_type=PatchOperationType.ADD_IMPORT,
                            details={
                                "module": "framework.utils.telemetry",
                                "symbol": "record_event",
                            },
                        )
                    )

                # Add record_event call
                pf.operations.append(
                    PatchOperation(
                        operation_type=PatchOperationType.ADD_RECORD_EVENT,
                        target_node=fn.name,
                        line_number=fn.start_line,
                        details={
                            "provider": gap.provider or "Unknown",
                            "feature_name": gap.feature_name or "billing",
                            "use_case": gap.use_case or "general",
                        },
                    )
                )

    def _plan_logging(
        self, gap: Gap, index: RepositoryIndex, patch_files_map: Dict[str, PatchFile]
    ) -> None:
        """Plan logger insertion for handler functions."""
        for fn in index.ast_index.functions:
            # Check handler functions missing logger
            if (
                fn.name.startswith(("handle_", "on_", "process_"))
                and not fn.contains_logger
            ):
                path = fn.file_path
                pf = self._get_or_create_patch_file(path, index, patch_files_map)

                # Add logger import
                if not any(
                    op.operation_type == PatchOperationType.ADD_IMPORT
                    and "logging" in op.details.get("module", "")
                    for op in pf.operations
                ):
                    pf.operations.append(
                        PatchOperation(
                            operation_type=PatchOperationType.ADD_IMPORT,
                            details={
                                "module": "logging",
                                "symbol": None,
                            },
                        )
                    )

                # Add Logger Statement
                pf.operations.append(
                    PatchOperation(
                        operation_type=PatchOperationType.ADD_LOGGER,
                        target_node=fn.name,
                        line_number=fn.start_line,
                        details={
                            "message": f"Handler {fn.name} invoked",
                            "level": "INFO",
                        },
                    )
                )

    def _plan_pricing(
        self, gap: Gap, index: RepositoryIndex, patch_files_map: Dict[str, PatchFile]
    ) -> None:
        """Plan modifications for pricing configuration."""
        # For this sprint, pricing table gaps plan changes inside configs or pyproject.toml
        # We model this as a non-code patch operation to pyproject.toml or configurations
        path = "pyproject.toml"
        pf = self._get_or_create_patch_file(path, index, patch_files_map)
        pf.operations.append(
            PatchOperation(
                operation_type=PatchOperationType.ADD_RECORD_EVENT,
                target_node="pricing_tables",
                details={
                    "pricing_provider": gap.provider or "LemonFox",
                    "action": "Append missing pricing configuration mappings",
                },
            )
        )

    def _get_or_create_patch_file(
        self, path: str, index: RepositoryIndex, patch_files_map: Dict[str, PatchFile]
    ) -> PatchFile:
        """Retrieve existing or initialize a new PatchFile schema wrapper."""
        if path not in patch_files_map:
            # Find matching file metadata
            before_source = ""
            for file_meta in index.repository_manifest.files:
                if file_meta.file_path == path:
                    # If we can read it, keep a record
                    try:
                        abs_p = file_meta.absolute_path
                        if abs_p and os.path.exists(abs_p):
                            with open(abs_p, "r", encoding="utf-8") as f:
                                before_source = f.read()
                    except Exception:
                        pass
            patch_files_map[path] = PatchFile(
                file_path=path,
                before_source=before_source,
                after_source=before_source,
            )
        return patch_files_map[path]
