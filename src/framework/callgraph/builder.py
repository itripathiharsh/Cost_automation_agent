"""Call Graph Builder component tracing call paths and context flows across the repository.

Part of the Repository Intelligence Layer (Sprint 2).
"""

import os
from typing import Any, Dict, List, Set, Optional, Tuple
from uuid import UUID

import libcst as cst
from libcst.metadata import PositionProvider

from framework.interfaces.interfaces import Analyzer
from framework.models.callgraph import (
    CallGraph,
    CallNode,
    CallEdge,
    ExecutionPath,
    ContextFlow,
    RepositoryConvention,
    NamingDictionary,
    ContextDictionary,
)
from framework.types import CallNodeType, CallEdgeType
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class FunctionCallVisitor(cst.metadata.VisitorMetadataProvider[None]):
    """Visitor to collect details of function calls made within functions."""

    METADATA_DEPENDENCIES = (PositionProvider,)

    def __init__(self, file_path: str) -> None:
        super().__init__()
        self.file_path: str = file_path
        # Map of function/method name to list of (called_name, line_number, is_async)
        self.calls_by_function: Dict[str, List[Tuple[str, int, bool]]] = {}
        self._current_function: Optional[str] = None
        self._in_await: bool = False

    def _resolve_call_name(self, node: cst.CSTNode) -> str:
        if isinstance(node, cst.Name):
            return node.value
        elif isinstance(node, cst.Attribute):
            base = self._resolve_call_name(node.value)
            if base:
                return f"{base}.{node.attr.value}"
            return node.attr.value
        return ""

    def visit_FunctionDef(self, node: cst.FunctionDef) -> Optional[bool]:
        """Track entry to function definition."""
        self._current_function = node.name.value
        self.calls_by_function[self._current_function] = []
        return True

    def leave_FunctionDef(self, node: cst.FunctionDef) -> None:
        """Track exit from function definition."""
        self._current_function = None

    def visit_Await(self, node: cst.Await) -> Optional[bool]:
        self._in_await = True
        return True

    def leave_Await(self, node: cst.Await) -> None:
        self._in_await = False

    def visit_Call(self, node: cst.Call) -> Optional[bool]:
        """Record function call details."""
        if self._current_function:
            callee = self._resolve_call_name(node.func)
            if callee:
                pos = self.get_metadata(PositionProvider, node)
                line = pos.start.line
                self.calls_by_function[self._current_function].append(
                    (callee, line, self._in_await)
                )
        return True


class CallGraphBuilder(Analyzer):
    """Component to build repository-wide caller-callee graphs and track context propagation."""

    def __init__(self) -> None:
        """Initialize call graph builder."""
        logger.debug("CallGraphBuilder initialized")
        self.config: Any = None

    def initialize(self, config: Any) -> None:
        """Initialize builder.

        Args:
            config: Framework configuration.
        """
        self.config = config

    def validate(self) -> bool:
        """Validate builder format output."""
        return True

    def cleanup(self) -> None:
        """Perform cleanup."""
        pass

    def _determine_node_type(
        self, name: str, class_name: Optional[str], decorators: List[str], is_paid: bool
    ) -> CallNodeType:
        """Heuristically identify function role."""
        if is_paid:
            return CallNodeType.PROVIDER

        name_lower = name.lower()
        # API Handlers decorators or prefixes
        handler_indicators = {
            "get",
            "post",
            "put",
            "delete",
            "route",
            "handler",
            "handle",
        }
        if any(h in name_lower for h in handler_indicators) or any(
            any(h in dec.lower() for h in handler_indicators) for dec in decorators
        ):
            return CallNodeType.HANDLER

        # Service classes
        if class_name and (
            class_name.lower().endswith("service")
            or class_name.lower().endswith("client")
            or class_name.lower().endswith("manager")
        ):
            return CallNodeType.SERVICE

        return CallNodeType.HELPER

    def execute(self, context: Any) -> CallGraph:
        """Analyze repository codebase to map function interactions and traces.

        Args:
            context: Shared ExecutionContext.

        Returns:
            The CallGraph model.
        """
        logger.info(
            "Building call graph for repository: %s",
            context.repository_manifest.repository_name,
        )
        ast_index = context.ast_index
        manifest = context.repository_manifest

        nodes: List[CallNode] = []
        edges: List[CallEdge] = []
        execution_paths: List[ExecutionPath] = []
        context_flows: List[ContextFlow] = []
        entry_points_names: List[str] = []

        # Maps for quick lookup
        # key: file_path -> list of calls in file: function_name -> [(callee, line_number, is_async)]
        calls_map: Dict[str, Dict[str, List[Tuple[str, int, bool]]]] = {}

        # 1. Parse and extract call sites using LibCST
        for file_meta in manifest.files:
            if file_meta.language == "Python":
                try:
                    with open(
                        file_meta.absolute_path, "r", encoding="utf-8", errors="ignore"
                    ) as f:
                        code = f.read()
                    cst_tree = cst.parse_module(code)
                    wrapper = cst.metadata.MetadataWrapper(cst_tree)
                    visitor = FunctionCallVisitor(file_meta.file_path)
                    wrapper.visit(visitor)
                    calls_map[file_meta.file_path] = visitor.calls_by_function
                except Exception as e:
                    logger.warning(
                        "Error extracting calls for file %s: %s",
                        file_meta.file_path,
                        str(e),
                    )

        # 2. Build Call Nodes from functions/methods in ASTIndex
        # Key: (file_path, function_name) -> CallNode
        node_lookup: Dict[Tuple[str, str], CallNode] = {}
        # Key: function_name -> List[CallNode] (for fuzzy global resolution)
        name_lookup: Dict[str, List[CallNode]] = {}

        for fn in ast_index.functions:
            is_paid = fn.contains_paid_call
            node_type = self._determine_node_type(
                fn.name, fn.class_name, fn.decorators, is_paid
            )

            call_node = CallNode(
                function_name=(
                    f"{fn.class_name}.{fn.name}" if fn.class_name else fn.name
                ),
                node_type=node_type,
                file_path=fn.file_path,
                contains_provider_call=is_paid,
            )
            nodes.append(call_node)
            node_lookup[(fn.file_path, fn.name)] = call_node
            name_lookup.setdefault(fn.name, []).append(call_node)

        # 3. Resolve Callees and Build Call Edges
        edge_lookup: Dict[Tuple[UUID, UUID], CallEdge] = {}
        for file_path, func_calls in calls_map.items():
            for caller_name, calls in func_calls.items():
                caller_node = node_lookup.get((file_path, caller_name))
                if not caller_node:
                    continue

                for callee_raw, line, is_async in calls:
                    # Resolve callee name (e.g. self.helper() or helper())
                    callee_clean = callee_raw.split(".")[-1]
                    callee_node: Optional[CallNode] = None

                    # Try resolving in the same file first
                    if (file_path, callee_clean) in node_lookup:
                        callee_node = node_lookup[(file_path, callee_clean)]
                    # Try resolving via global name
                    elif callee_clean in name_lookup:
                        # Match first node (closest match or same folder)
                        candidates = name_lookup[callee_clean]
                        for cand in candidates:
                            if os.path.dirname(cand.file_path) == os.path.dirname(
                                file_path
                            ):
                                callee_node = cand
                                break
                        if not callee_node:
                            callee_node = candidates[0]

                    if callee_node:
                        edge_key = (caller_node.node_id, callee_node.node_id)
                        if edge_key not in edge_lookup:
                            edge = CallEdge(
                                source_node=caller_node.node_id,
                                target_node=callee_node.node_id,
                                edge_type=(
                                    CallEdgeType.ASYNC
                                    if is_async
                                    else CallEdgeType.DIRECT
                                ),
                            )
                            edges.append(edge)
                            edge_lookup[edge_key] = edge

                            # Update caller/callee links in nodes
                            if callee_node.node_id not in caller_node.child_nodes:
                                caller_node.child_nodes.append(callee_node.node_id)
                            callee_node.parent_node = caller_node.node_id

                            # Update function called/caller metadata in ASTIndex
                            for fn in ast_index.functions:
                                if (
                                    fn.file_path == caller_node.file_path
                                    and fn.name == caller_name
                                ):
                                    if (
                                        callee_node.function_name
                                        not in fn.called_functions
                                    ):
                                        fn.called_functions.append(
                                            callee_node.function_name
                                        )
                                if (
                                    fn.file_path == callee_node.file_path
                                    and fn.name == callee_clean
                                ):
                                    if (
                                        caller_node.function_name
                                        not in fn.caller_functions
                                    ):
                                        fn.caller_functions.append(
                                            caller_node.function_name
                                        )

        # 4. Tracing execution paths from handlers
        # Build adjacency graph
        adj: Dict[UUID, List[Tuple[UUID, CallEdge]]] = {}
        for edge in edges:
            adj.setdefault(edge.source_node, []).append((edge.target_node, edge))

        node_map = {n.node_id: n for n in nodes}

        # Calculate depths and execution order via simple topo/graph traversal
        def dfs_paths(
            current_id: UUID, current_path_nodes: List[CallNode], visited: Set[UUID]
        ) -> None:
            curr_node = node_map[current_id]
            visited.add(current_id)

            neighbors = adj.get(current_id, [])
            # If leaf node or paid provider, log path
            if not neighbors or curr_node.node_type == CallNodeType.PROVIDER:
                execution_paths.append(
                    ExecutionPath(
                        entry_point=current_path_nodes[0].function_name,
                        nodes=current_path_nodes.copy(),
                        depth=len(current_path_nodes),
                    )
                )
            else:
                for next_id, edge in neighbors:
                    if next_id not in visited:
                        next_node = node_map[next_id]
                        current_path_nodes.append(next_node)
                        dfs_paths(next_id, current_path_nodes, visited)
                        current_path_nodes.pop()

            visited.remove(current_id)

        # Find entry nodes (Handlers or nodes with no incoming edges)
        incoming_counts = {n.node_id: 0 for n in nodes}
        for edge in edges:
            incoming_counts[edge.target_node] = (
                incoming_counts.get(edge.target_node, 0) + 1
            )

        entries = [
            nid
            for nid, count in incoming_counts.items()
            if count == 0 or node_map[nid].node_type == CallNodeType.HANDLER
        ]

        for entry_id in entries:
            entry_node = node_map[entry_id]
            entry_points_names.append(entry_node.function_name)
            dfs_paths(entry_id, [entry_node], set())

        # Set depths and execution order on nodes in paths
        for path in execution_paths:
            for idx, node in enumerate(path.nodes):
                node.depth = max(node.depth, idx)
                node.execution_order = max(node.execution_order, idx + 1)

        # 5. Build Context Flow mapping (e.g. tracking "request_id" or "context" variable propagation)
        # Search parameters of handlers for "request_id" or "context" or "trace_id" and trace call chains
        context_keywords = {
            "request_id",
            "req_id",
            "context",
            "ctx",
            "trace_id",
            "session_id",
        }
        for entry_id in entries:
            entry_node = node_map[entry_id]
            # Find matching AST function to get parameters list
            ast_fn = next(
                (
                    f
                    for f in ast_index.functions
                    if f.file_path == entry_node.file_path
                    and f.name == entry_node.function_name.split(".")[-1]
                ),
                None,
            )
            if not ast_fn:
                continue

            for param in ast_fn.parameters:
                if any(
                    kw in param.lower() or param.lower() in kw
                    for kw in context_keywords
                ):
                    # We have a context variable! Trace its presence in paths starting from this entry
                    for path in execution_paths:
                        if path.nodes[0].node_id == entry_id:
                            propagated = []
                            missing = []
                            complete = True

                            for node in path.nodes:
                                fn = next(
                                    (
                                        f
                                        for f in ast_index.functions
                                        if f.file_path == node.file_path
                                        and f.name == node.function_name.split(".")[-1]
                                    ),
                                    None,
                                )
                                has_param = fn and any(
                                    p == param for p in fn.parameters
                                )
                                if has_param:
                                    propagated.append(node.node_id)
                                else:
                                    complete = False
                                    missing.append(node.node_id)

                            context_flows.append(
                                ContextFlow(
                                    context_variable=param,
                                    origin_node=entry_id,
                                    propagated_nodes=propagated,
                                    missing_nodes=missing,
                                    propagation_complete=complete,
                                )
                            )

        # 6. Extract repository conventions (decorators, loggers)
        decorators_detected = set()
        for fn in ast_index.functions:
            decorators_detected.update(fn.decorators)

        naming_dict = NamingDictionary(
            feature_naming=[],
            use_cases=[],
            helper_naming=["Service", "Client", "Manager"],
            logging_style="logging",
            context_naming=sorted(list(context_keywords)),
        )
        context_dict = ContextDictionary(variables={})

        convention = RepositoryConvention(
            naming_dictionary=naming_dict,
            context_dictionary=context_dict,
            logging_style="logging",
            helper_patterns=["Service", "Client", "Manager"],
        )
        context.repository_convention = convention

        call_graph = CallGraph(
            graph_id=manifest.metadata.repository_id,
            nodes=nodes,
            edges=edges,
            entry_points=entry_points_names,
            execution_paths=execution_paths,
            context_flow=context_flows,
        )

        logger.info(
            "Compiled CallGraph successfully. Discovered %d nodes, %d edges, %d execution paths",
            len(nodes),
            len(edges),
            len(execution_paths),
        )
        return call_graph
