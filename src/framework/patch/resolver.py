"""ConflictResolver — scans proposed patch modifications and handles collision scenarios.

Resolves trivial conflicts automatically and escalates complex signature/callsite overlaps.
"""

import logging
from typing import List
import libcst as cst
from framework.models.patch import (
    PatchFile,
    PatchConflict,
    ConflictType,
    ConflictResolution,
    PatchOperationType,
)

logger = logging.getLogger(__name__)


class ConflictResolver:
    """Scans operations inside PatchFiles, resolving safe collisions and escalating manual ones."""

    def resolve_conflicts(self, patch_file: PatchFile) -> List[PatchConflict]:
        """Detect and attempt resolution on all operations scheduled for a PatchFile.

        Args:
            patch_file: The target PatchFile containing planned operations.

        Returns:
            List of detected PatchConflicts.
        """
        conflicts: List[PatchConflict] = []
        source_code = patch_file.before_source
        if not source_code:
            return conflicts

        try:
            tree = cst.parse_module(source_code)
        except Exception as exc:
            # Code contains syntax errors before we even start
            conflicts.append(
                PatchConflict(
                    conflict_type=ConflictType.MANUAL_MERGE_REQUIRED,
                    file_path=patch_file.file_path,
                    message=f"Pre-existing syntax error in file, cannot parse AST: {exc}",
                    resolution=ConflictResolution.ESCALATED_MANUAL,
                )
            )
            patch_file.conflicts = conflicts
            return conflicts

        # Quick pre-scans
        has_logging_import = (
            "import logging" in source_code or "from logging" in source_code
        )
        has_record_event = "record_event" in source_code

        for op in patch_file.operations:
            if op.operation_type == PatchOperationType.ADD_IMPORT:
                module = op.details.get("module")
                symbol = op.details.get("symbol")

                # Check for duplicate imports
                if module == "logging" and has_logging_import:
                    conflicts.append(
                        PatchConflict(
                            conflict_type=ConflictType.DUPLICATE_IMPORT,
                            file_path=patch_file.file_path,
                            message=f"Logger module '{module}' is already imported.",
                            resolution=ConflictResolution.RESOLVED_AUTO,
                        )
                    )
                elif symbol == "record_event" and has_record_event:
                    conflicts.append(
                        PatchConflict(
                            conflict_type=ConflictType.DUPLICATE_IMPORT,
                            file_path=patch_file.file_path,
                            message=f"Telemetry function '{symbol}' is already imported.",
                            resolution=ConflictResolution.RESOLVED_AUTO,
                        )
                    )

            elif op.operation_type == PatchOperationType.ADD_LOGGER:
                # If function already has logging statements
                fn_name = op.target_node
                if fn_name and "logging." in source_code:
                    # Let's inspect the target function in AST to see if it has logging
                    if self._function_has_pattern(tree, fn_name, "logging."):
                        conflicts.append(
                            PatchConflict(
                                conflict_type=ConflictType.EXISTING_LOGGER,
                                file_path=patch_file.file_path,
                                target_node=fn_name,
                                message=f"Logger statement already present in function '{fn_name}'.",
                                resolution=ConflictResolution.RESOLVED_AUTO,
                            )
                        )

            elif op.operation_type == PatchOperationType.ADD_RECORD_EVENT:
                # If function already has record_event
                fn_name = op.target_node
                if fn_name and "record_event" in source_code:
                    if self._function_has_pattern(tree, fn_name, "record_event"):
                        conflicts.append(
                            PatchConflict(
                                conflict_type=ConflictType.EXISTING_RECORD_EVENT,
                                file_path=patch_file.file_path,
                                target_node=fn_name,
                                message=f"record_event telemetry already present in function '{fn_name}'.",
                                resolution=ConflictResolution.RESOLVED_AUTO,
                            )
                        )

            elif op.operation_type == PatchOperationType.MODIFY_SIGNATURE:
                # Check if parameter name conflicts with any existing parameters
                fn_name = op.target_node
                if fn_name is not None:
                    params_to_add = op.details.get("parameters", [])
                    for p in params_to_add:
                        p_name = p["name"]
                        if self._function_has_parameter_clash(tree, fn_name, p_name):
                            conflicts.append(
                                PatchConflict(
                                    conflict_type=ConflictType.PARAMETER_CONFLICT,
                                    file_path=patch_file.file_path,
                                    target_node=fn_name,
                                    message=f"Parameter name clash: '{p_name}' already exists in function '{fn_name}'.",
                                    resolution=ConflictResolution.ESCALATED_MANUAL,
                                )
                            )

        patch_file.conflicts = conflicts
        return conflicts

    def _function_has_pattern(
        self, tree: cst.Module, fn_name: str, pattern: str
    ) -> bool:
        """AST check if a function body code block contains a keyword string."""

        class PatternScanner(cst.CSTVisitor):
            def __init__(self) -> None:
                self.found = False

            def visit_FunctionDef(self, node: cst.FunctionDef) -> bool:
                if node.name.value == fn_name:
                    # check code representation
                    code_rep = cst.Module([]).code_for_node(node.body)
                    if pattern in code_rep:
                        self.found = True
                return True

        scanner = PatternScanner()
        tree.visit(scanner)
        return scanner.found

    def _function_has_parameter_clash(
        self, tree: cst.Module, fn_name: str, param_name: str
    ) -> bool:
        """AST check if a function already has a parameter with the given name."""

        class ParamScanner(cst.CSTVisitor):
            def __init__(self) -> None:
                self.clash = False

            def visit_FunctionDef(self, node: cst.FunctionDef) -> bool:
                if node.name.value == fn_name:
                    # scan parameters
                    for p in node.params.params:
                        if p.name.value == param_name:
                            self.clash = True
                return True

        scanner = ParamScanner()
        tree.visit(scanner)
        return scanner.clash
