"""PatchGenerator — orchestrates AST transformations on changeset files.

Converts planned operations into concrete code patches using LibCST.
"""

import logging
import libcst as cst
from framework.models.patch import ChangeSet, PatchOperationType
from framework.patch.transformers import (
    ImportTransformer,
    SignatureTransformer,
    CallsiteTransformer,
    FunctionTransformer,
    LoggerTransformer,
    LatencyTransformer,
)
from framework.patch.resolver import ConflictResolver

logger = logging.getLogger(__name__)


class PatchGenerator:
    """Consumes planned ChangeSets and applies LibCST transformations to generate code modifications."""

    def __init__(self) -> None:
        self.conflict_resolver = ConflictResolver()

    def generate_patches(self, changeset: ChangeSet) -> None:
        """Apply LibCST transformations for all scheduled operations in a changeset.

        Args:
            changeset: The target ChangeSet to process.
        """
        logger.info("PatchGenerator: starting code modification generation.")

        for pf in changeset.patch_files:
            # If it's a virtual/non-python file or doesn't have source, skip CST
            if not pf.file_path.endswith(".py") or not pf.before_source:
                # If there are changes to pyproject.toml or configurations, perform simple text edits
                if pf.file_path == "pyproject.toml" and pf.operations:
                    # Simple simulation of pyproject additions
                    lines = pf.before_source.splitlines()
                    for op in pf.operations:
                        lines.append(f"# Added: {op.details}")
                    pf.after_source = "\n".join(lines) + "\n"
                    pf.is_modified = True
                continue

            try:
                # Parse source to AST using LibCST
                tree = cst.parse_module(pf.before_source)

                # Apply each operation sequentially using corresponding transformers
                for op in pf.operations:
                    transformer: cst.CSTTransformer
                    if op.operation_type == PatchOperationType.ADD_IMPORT:
                        module = str(op.details.get("module") or "")
                        symbol = op.details.get("symbol")
                        if symbol is not None:
                            symbol = str(symbol)
                        transformer = ImportTransformer(
                            module_name=module, symbol_name=symbol
                        )
                        tree = tree.visit(transformer)

                    elif op.operation_type == PatchOperationType.ADD_RECORD_EVENT:
                        fn_name = op.target_node
                        if fn_name is not None:
                            provider = str(op.details.get("provider") or "Unknown")
                            feat = str(op.details.get("feature_name") or "billing")
                            uc = str(op.details.get("use_case") or "general")
                            transformer = FunctionTransformer(
                                function_name=fn_name,
                                provider=provider,
                                feature_name=feat,
                                use_case=uc,
                            )
                            tree = tree.visit(transformer)

                    elif op.operation_type == PatchOperationType.ADD_LOGGER:
                        fn_name = op.target_node
                        if fn_name is not None:
                            msg = str(op.details.get("message") or "Log message")
                            lvl = str(op.details.get("level") or "INFO")
                            transformer = LoggerTransformer(
                                function_name=fn_name,
                                message=msg,
                                level=lvl,
                            )
                            tree = tree.visit(transformer)

                    elif op.operation_type == PatchOperationType.ADD_TIMER:
                        fn_name = op.target_node
                        if fn_name is not None:
                            transformer = LatencyTransformer(function_name=fn_name)
                            tree = tree.visit(transformer)

                    elif op.operation_type == PatchOperationType.MODIFY_SIGNATURE:
                        fn_name = op.target_node
                        if fn_name is not None:
                            params = op.details.get("parameters", [])
                            transformer = SignatureTransformer(
                                function_name=fn_name,
                                new_params=params,
                            )
                            tree = tree.visit(transformer)

                    elif op.operation_type == PatchOperationType.MODIFY_CALLSITE:
                        caller_name = op.target_node
                        callee_name = op.details.get("callee")
                        if caller_name is not None and callee_name is not None:
                            args = op.details.get("arguments", [])
                            transformer = CallsiteTransformer(
                                caller_name=caller_name,
                                callee_name=str(callee_name),
                                new_args=args,
                            )
                            tree = tree.visit(transformer)

                # Set post-transformation source code
                pf.after_source = tree.code

                # Check if file was actually modified
                if pf.after_source != pf.before_source:
                    pf.is_modified = True

            except Exception as exc:
                logger.error(
                    "PatchGenerator: Failed to apply transformations on file %s: %s",
                    pf.file_path,
                    exc,
                )

        # Re-verify and update conflicts
        for pf in changeset.patch_files:
            self.conflict_resolver.resolve_conflicts(pf)

        # Update changeset master lists
        changeset.conflicts = sum([pf.conflicts for pf in changeset.patch_files], [])
