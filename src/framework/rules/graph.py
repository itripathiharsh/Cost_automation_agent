"""Rule Dependency Graph — cycle detection and topological sorting.

Part of the Governance Engine (Sprint 4).
"""

import logging
from typing import Dict, List, Optional, Set, Tuple
from framework.exceptions import CircularDependencyError
from framework.types import DependencyType

logger = logging.getLogger(__name__)


class DependencyGraph:
    """Directed Acyclic Graph representing dependency relationships among rules."""

    def __init__(self) -> None:
        self._adjacency_list: Dict[str, Set[str]] = {}
        self._dependency_types: Dict[Tuple[str, str], DependencyType] = {}
        self._rules: Set[str] = set()

    def add_rule(
        self,
        rule_id: str,
        dependencies: List[str],
        dependency_type: DependencyType = DependencyType.HARD,
    ) -> None:
        """Add a rule and its dependencies to the graph.

        Args:
            rule_id: The unique ID of the rule.
            dependencies: List of parent rule IDs this rule depends on.
            dependency_type: HARD or SOFT dependency category.
        """
        self._rules.add(rule_id)
        if rule_id not in self._adjacency_list:
            self._adjacency_list[rule_id] = set()

        for dep in dependencies:
            self._rules.add(dep)
            if dep not in self._adjacency_list:
                self._adjacency_list[dep] = set()

            # Edges flow from dependency (parent) to dependent (child)
            # dep -> rule_id (must run dep before rule_id)
            self._adjacency_list[dep].add(rule_id)
            self._dependency_types[(dep, rule_id)] = dependency_type

        logger.debug(
            "DependencyGraph: added rule %s with dependencies %s",
            rule_id,
            dependencies,
        )

    def get_dependencies(self, rule_id: str) -> List[str]:
        """Return the parent rules that rule_id depends on.

        Args:
            rule_id: The target rule ID.

        Returns:
            List of parent rule IDs.
        """
        parents = []
        for parent, children in self._adjacency_list.items():
            if rule_id in children:
                parents.append(parent)
        return parents

    def get_dependency_type(self, parent_id: str, child_id: str) -> DependencyType:
        """Return the dependency type between parent and child rules.

        Args:
            parent_id: The dependency rule.
            child_id: The dependent rule.

        Returns:
            DependencyType (HARD or SOFT).
        """
        return self._dependency_types.get((parent_id, child_id), DependencyType.HARD)

    def topological_sort(self) -> List[str]:
        """Perform a topological sort on the rules.

        Returns:
            Ordered list of rule IDs to execute.

        Raises:
            CircularDependencyError: If a dependency cycle is detected.
        """
        # Kahn's algorithm
        in_degree: Dict[str, int] = {r: 0 for r in self._rules}
        for parent, children in self._adjacency_list.items():
            for child in children:
                in_degree[child] += 1

        # Nodes with 0 in-degree
        queue = [r for r in self._rules if in_degree[r] == 0]
        # Sort queue to ensure deterministic ordering (lexicographical)
        queue.sort()

        order = []
        while queue:
            node = queue.pop(0)
            order.append(node)

            sorted_children = sorted(list(self._adjacency_list.get(node, set())))
            for child in sorted_children:
                in_degree[child] -= 1
                if in_degree[child] == 0:
                    queue.append(child)

            # Keep queue sorted for deterministic execution
            queue.sort()

        if len(order) < len(self._rules):
            # There is a cycle in the graph. Let's find the cycle for error reporting.
            cycle = self._find_cycle()
            cycle_str = " -> ".join(cycle)
            raise CircularDependencyError(
                f"Circular dependency detected in rule graph: {cycle_str}"
            )

        return order

    def _find_cycle(self) -> List[str]:
        """Internal helper to trace and return a circular dependency cycle."""
        visited: Dict[str, int] = {
            r: 0 for r in self._rules
        }  # 0: unvisited, 1: visiting, 2: visited
        parent_map: Dict[str, str] = {}

        cycle_start: Optional[str] = None
        cycle_end: Optional[str] = None

        def dfs(node: str) -> bool:
            nonlocal cycle_start, cycle_end
            visited[node] = 1
            children = sorted(list(self._adjacency_list.get(node, set())))
            for child in children:
                if visited[child] == 1:
                    cycle_start = child
                    cycle_end = node
                    return True
                elif visited[child] == 0:
                    parent_map[child] = node
                    if dfs(child):
                        return True
            visited[node] = 2
            return False

        for r in sorted(list(self._rules)):
            if visited[r] == 0:
                if dfs(r):
                    break

        if cycle_start is not None and cycle_end is not None:
            # Reconstruct the cycle
            cycle = [cycle_start]
            curr = cycle_end
            while curr != cycle_start:
                cycle.append(curr)
                curr = parent_map[curr]
            cycle.append(cycle_start)
            return list(reversed(cycle))

        return []
