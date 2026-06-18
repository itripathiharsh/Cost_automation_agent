"""ContextPropagationEngine — propagates context parameters through call paths.

Automatically updates function signatures and callsites for helper functions in execution paths.
"""

import logging
import os
from typing import Dict
from framework.models.repository_index import RepositoryIndex
from framework.models.callgraph import ExecutionPath, CallNode
from framework.models.patch import PatchFile, PatchOperation, PatchOperationType

logger = logging.getLogger(__name__)


class ContextPropagationEngine:
    """Propagates context arguments (e.g., func_name, user_id) down helper functions."""

    def propagate(
        self, patch_files_map: Dict[str, PatchFile], index: RepositoryIndex
    ) -> None:
        """Scan the call graph paths to identify signature and callsite modifications.

        Args:
            patch_files_map: Map of file path to PatchFile objects.
            index: RepositoryIndex.
        """
        call_graph = index.call_graph
        if not call_graph or not call_graph.execution_paths:
            logger.debug(
                "ContextPropagationEngine: no execution paths found to propagate context."
            )
            return

        for path in call_graph.execution_paths:
            self._propagate_path(path, patch_files_map, index)

    def _propagate_path(
        self,
        path: ExecutionPath,
        patch_files_map: Dict[str, PatchFile],
        index: RepositoryIndex,
    ) -> None:
        """Trace a single execution path and schedule signature and callsite updates."""
        nodes = path.nodes
        if len(nodes) < 2:
            return  # Only handler to provider call directly, no helper chains to propagate through

        # The last node contains the provider call. Nodes are in execution order:
        # nodes[0] (handler) -> nodes[1] (helper) -> ... -> nodes[-1] (leaf helper / provider call)
        # We need to propagate context parameters backward from leaf helper up to the handler's direct callee.
        for idx in range(len(nodes) - 1, 0, -1):
            caller_node = nodes[idx - 1]
            callee_node = nodes[idx]

            # We need to modify:
            # 1. Callee function definition signature: add context params
            self._add_signature_modification(callee_node, patch_files_map, index)

            # 2. Caller body: modify the callsite calling callee
            self._add_callsite_modification(
                caller_node, callee_node, patch_files_map, index
            )

    def _add_signature_modification(
        self,
        node: CallNode,
        patch_files_map: Dict[str, PatchFile],
        index: RepositoryIndex,
    ) -> None:
        """Schedule a signature update for a helper function definition."""
        path = node.file_path
        pf = self._get_or_create_patch_file(path, index, patch_files_map)

        # Check if already scheduled
        if not any(
            op.operation_type == PatchOperationType.MODIFY_SIGNATURE
            and op.target_node == node.function_name
            for op in pf.operations
        ):
            pf.operations.append(
                PatchOperation(
                    operation_type=PatchOperationType.MODIFY_SIGNATURE,
                    target_node=node.function_name,
                    details={
                        "parameters": [
                            {"name": "func_name", "type": "str", "default": "None"}
                        ]
                    },
                )
            )

    def _add_callsite_modification(
        self,
        caller: CallNode,
        callee: CallNode,
        patch_files_map: Dict[str, PatchFile],
        index: RepositoryIndex,
    ) -> None:
        """Schedule a callsite update inside a caller function."""
        path = caller.file_path
        pf = self._get_or_create_patch_file(path, index, patch_files_map)

        # Check if already scheduled
        if not any(
            op.operation_type == PatchOperationType.MODIFY_CALLSITE
            and op.target_node == caller.function_name
            and op.details.get("callee") == callee.function_name
            for op in pf.operations
        ):
            pf.operations.append(
                PatchOperation(
                    operation_type=PatchOperationType.MODIFY_CALLSITE,
                    target_node=caller.function_name,
                    details={
                        "callee": callee.function_name,
                        "arguments": [{"name": "func_name", "value": "func_name"}],
                    },
                )
            )

    def _get_or_create_patch_file(
        self, path: str, index: RepositoryIndex, patch_files_map: Dict[str, PatchFile]
    ) -> PatchFile:
        """Retrieve existing or initialize a new PatchFile schema wrapper."""
        if path not in patch_files_map:
            before_source = ""
            for file_meta in index.repository_manifest.files:
                if file_meta.file_path == path:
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
