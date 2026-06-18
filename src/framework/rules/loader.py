"""RuleLoader — loads rule configurations from YAML, JSON, and Plugin registration.

Part of the Governance Engine (Sprint 4).
"""

import json
import logging
import os
from typing import Any, Dict, List, Optional
import yaml
from framework.exceptions import InvalidRuleConfiguration
from framework.models.compliance import RuleDefinition
from framework.rules.validator import RuleValidator

logger = logging.getLogger(__name__)


class RuleLoader:
    """Loads and parses governance rules from different sources, verifying syntax/semantics."""

    def __init__(self, validator: Optional[RuleValidator] = None) -> None:
        """Initialize RuleLoader.

        Args:
            validator: Custom RuleValidator; created if not provided.
        """
        self._validator = validator or RuleValidator()

    def load_from_yaml(self, file_path: str) -> List[RuleDefinition]:
        """Load rules defined inside a YAML file.

        Args:
            file_path: Absolute or relative path to the YAML file.

        Returns:
            List of parsed and validated RuleDefinition models.

        Raises:
            InvalidRuleConfiguration: If parsing or syntax validation fails.
        """
        if not os.path.exists(file_path):
            logger.warning("Rule file not found: %s", file_path)
            return []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                raw_data = yaml.safe_load(f)

            if raw_data is None:
                return []

            # Could be a single rule dict or list of rule dicts
            raw_rules = raw_data if isinstance(raw_data, list) else [raw_data]
            return self._parse_raw_list(raw_rules)
        except Exception as exc:
            raise InvalidRuleConfiguration(
                f"Failed to load rules from YAML '{file_path}': {exc}"
            ) from exc

    def load_from_json(self, file_path: str) -> List[RuleDefinition]:
        """Load rules defined inside a JSON file.

        Args:
            file_path: Absolute or relative file path.

        Returns:
            List of RuleDefinition models.

        Raises:
            InvalidRuleConfiguration: If JSON format is invalid.
        """
        if not os.path.exists(file_path):
            logger.warning("Rule file not found: %s", file_path)
            return []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)

            raw_rules = raw_data if isinstance(raw_data, list) else [raw_data]
            return self._parse_raw_list(raw_rules)
        except Exception as exc:
            raise InvalidRuleConfiguration(
                f"Failed to load rules from JSON '{file_path}': {exc}"
            ) from exc

    def load_from_plugin(self, plugin: Any) -> List[RuleDefinition]:
        """Extract rules directly registered via a plugin's register_rules() hook.

        Args:
            plugin: An instance of interfaces.Plugin.

        Returns:
            List of RuleDefinition models.
        """
        if not hasattr(plugin, "register_rules"):
            logger.warning("Plugin %s does not implement register_rules hook", plugin)
            return []

        try:
            raw_rules = plugin.register_rules()
            if not raw_rules:
                return []

            validated = []
            for item in raw_rules:
                if isinstance(item, RuleDefinition):
                    self._validator.validate_rule(item)
                    validated.append(item)
                elif isinstance(item, dict):
                    rule_def = self._validator.validate_schema(item)
                    self._validator.validate_rule(rule_def)
                    validated.append(rule_def)
                else:
                    raise InvalidRuleConfiguration(
                        f"Unsupported rule registration object in plugin {plugin}: {type(item)}"
                    )
            return validated
        except Exception as exc:
            raise InvalidRuleConfiguration(
                f"Failed to register rules from plugin {plugin}: {exc}"
            ) from exc

    def load_all(
        self, file_paths: List[str], plugins: List[Any]
    ) -> List[RuleDefinition]:
        """Batch load rules from both config files and plugin instances, checking DAG integrity.

        Args:
            file_paths: List of file paths to load.
            plugins: List of compliance plugins.

        Returns:
            Complete, topologically-safe list of RuleDefinitions.
        """
        all_rules: List[RuleDefinition] = []
        for path in file_paths:
            if path.endswith((".yaml", ".yml")):
                all_rules.extend(self.load_from_yaml(path))
            elif path.endswith(".json"):
                all_rules.extend(self.load_from_json(path))

        for pl in plugins:
            all_rules.extend(self.load_from_plugin(pl))

        # Perform final graph verification
        self._validator.validate_registry(all_rules)
        return all_rules

    def _parse_raw_list(self, raw_list: List[Dict[str, Any]]) -> List[RuleDefinition]:
        """Parse list of raw dicts into validated RuleDefinitions."""
        rules = []
        for item in raw_list:
            rule_def = self._validator.validate_schema(item)
            self._validator.validate_rule(rule_def)
            rules.append(rule_def)
        return rules
