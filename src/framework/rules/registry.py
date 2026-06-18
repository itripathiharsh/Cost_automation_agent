"""RuleRegistry — manages all loaded and validated governance rules.

Part of the Governance Engine (Sprint 4).
"""

import logging
from typing import Dict, List, Optional
from framework.models.compliance import RuleDefinition
from framework.rules.graph import DependencyGraph

logger = logging.getLogger(__name__)


class RuleRegistry:
    """Central store indexing all active rules by ID and plugin owner."""

    def __init__(self) -> None:
        self._rules: Dict[str, RuleDefinition] = {}
        self._plugin_map: Dict[str, List[str]] = {}

    def register_rule(self, rule: RuleDefinition) -> None:
        """Register a validated rule definition.

        Args:
            rule: RuleDefinition instance.
        """
        self._rules[rule.rule_id] = rule

        plugin_owner = rule.plugin_owner or "global"
        if plugin_owner not in self._plugin_map:
            self._plugin_map[plugin_owner] = []

        if rule.rule_id not in self._plugin_map[plugin_owner]:
            self._plugin_map[plugin_owner].append(rule.rule_id)

        logger.debug(
            "RuleRegistry: registered rule %s (owner=%s)",
            rule.rule_id,
            plugin_owner,
        )

    def register_multiple(self, rules: List[RuleDefinition]) -> None:
        """Register a list of rules in the registry.

        Args:
            rules: List of RuleDefinitions.
        """
        for rule in rules:
            self.register_rule(rule)

    def get_rule(self, rule_id: str) -> Optional[RuleDefinition]:
        """Fetch a registered rule by its ID.

        Args:
            rule_id: Unique rule identifier.

        Returns:
            The RuleDefinition, or None if not found.
        """
        return self._rules.get(rule_id)

    def get_all_rules(self) -> List[RuleDefinition]:
        """Return all registered rules.

        Returns:
            List of all RuleDefinition instances.
        """
        return list(self._rules.values())

    def get_rules_by_plugin(self, plugin_name: str) -> List[RuleDefinition]:
        """Fetch all rules registered by a specific plugin.

        Args:
            plugin_name: The plugin owner name.

        Returns:
            List of RuleDefinition instances.
        """
        rule_ids = self._plugin_map.get(plugin_name, [])
        return [self._rules[rid] for rid in rule_ids if rid in self._rules]

    def build_dependency_graph(self) -> DependencyGraph:
        """Construct a DependencyGraph DAG from the registered rules.

        Returns:
            DependencyGraph representation of rule dependencies.
        """
        graph = DependencyGraph()
        for r in self._rules.values():
            graph.add_rule(r.rule_id, r.dependencies, r.dependency_type)
        return graph

    def clear(self) -> None:
        """Clear all registered rules."""
        self._rules.clear()
        self._plugin_map.clear()
        logger.debug("RuleRegistry cleared")
