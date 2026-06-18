"""RuleValidator — validates rule configurations, schemas, and dependencies.

Part of the Governance Engine (Sprint 4).
"""

import logging
from typing import Any, Dict, List
from framework.exceptions import InvalidRuleConfiguration
from framework.models.compliance import RuleDefinition
from framework.rules.graph import DependencyGraph
from framework.types import RuleSeverity, RulePriority

logger = logging.getLogger(__name__)

SUPPORTED_ACTIONS = {"REPORT", "WARN", "ERROR", "PLAN_PATCH", "MANUAL_REVIEW", "SKIP"}


class RuleValidator:
    """Validates structure, types, and graphs of governance rules before loading."""

    def validate_schema(self, raw_data: Dict[str, Any]) -> RuleDefinition:
        """Validate raw rule dictionaries against Pydantic schema.

        Args:
            raw_data: Unvalidated rule dictionary.

        Returns:
            Validated RuleDefinition Pydantic model.

        Raises:
            InvalidRuleConfiguration: If validation fails.
        """
        try:
            return RuleDefinition.model_validate(raw_data)
        except Exception as exc:
            raise InvalidRuleConfiguration(
                f"Rule schema validation failed: {exc}"
            ) from exc

    def validate_rule(self, rule: RuleDefinition) -> None:
        """Perform semantic validation on rule definitions.

        Args:
            rule: RuleDefinition to check.

        Raises:
            InvalidRuleConfiguration: If validations fail.
        """
        # 1. Action validation
        if rule.action not in SUPPORTED_ACTIONS:
            raise InvalidRuleConfiguration(
                f"Rule '{rule.rule_id}' specifies unsupported action: {rule.action}. "
                f"Supported: {SUPPORTED_ACTIONS}"
            )

        # 2. Condition validation
        if not rule.condition:
            raise InvalidRuleConfiguration(
                f"Rule '{rule.rule_id}' must specify a non-empty condition block."
            )

        if "check" not in rule.condition:
            raise InvalidRuleConfiguration(
                f"Rule '{rule.rule_id}' condition block must specify a 'check' type."
            )

        # 3. Severity & Priority validation
        if not isinstance(rule.severity, RuleSeverity):
            raise InvalidRuleConfiguration(
                f"Rule '{rule.rule_id}' contains invalid severity value: {rule.severity}"
            )

        if not isinstance(rule.priority, RulePriority):
            raise InvalidRuleConfiguration(
                f"Rule '{rule.rule_id}' contains invalid priority value: {rule.priority}"
            )

    def validate_registry(self, rules: List[RuleDefinition]) -> None:
        """Validate the full registry of rules for cycles and broken dependencies.

        Args:
            rules: Full list of loaded rules.

        Raises:
            InvalidRuleConfiguration: If duplicate IDs or missing/circular dependencies are found.
        """
        # 1. Duplicate check
        seen_ids: Dict[str, RuleDefinition] = {}
        for r in rules:
            if r.rule_id in seen_ids:
                raise InvalidRuleConfiguration(
                    f"Duplicate rule ID found in registry: {r.rule_id}"
                )
            seen_ids[r.rule_id] = r

        # 2. Dependency resolution and cycle checks
        graph = DependencyGraph()
        for r in rules:
            # Check if dependencies exist
            for dep in r.dependencies:
                if dep not in seen_ids:
                    raise InvalidRuleConfiguration(
                        f"Rule '{r.rule_id}' depends on missing rule: '{dep}'"
                    )
            graph.add_rule(r.rule_id, r.dependencies, r.dependency_type)

        try:
            # Sort to trigger cycle detection
            graph.topological_sort()
        except Exception as exc:
            raise InvalidRuleConfiguration(
                f"Dependency graph validation failed: {exc}"
            ) from exc
