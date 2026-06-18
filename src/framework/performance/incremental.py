"""Incremental Execution Engine to track changes across files, rules, plugins, and dependencies.

Part of Sprint 7 - Performance and Scalability.
"""

import hashlib
import json
from typing import Any, Dict, List, Set

from framework.models.compliance import RuleDefinition, RuleResult
from framework.rules.context import RuleContext
from framework.rules.engine import RuleExecutionEngine
from framework.scanner.incremental import IncrementalScanner
from framework.utils.logging import setup_logger

logger = setup_logger(__name__)


class IncrementalExecutionEngine:
    """Orchestrates incremental execution of rule scanning and compliance validation based on changes."""

    def __init__(self, cache_manager: Any = None) -> None:
        """Initialize IncrementalExecutionEngine.

        Args:
            cache_manager: CacheManager to access repository and rule caches.
        """
        self.cache_manager = cache_manager
        self._incremental_scanner = IncrementalScanner()
        logger.info("IncrementalExecutionEngine initialized")

    def _compute_rules_hash(self, rules: List[RuleDefinition]) -> str:
        """Compute SHA256 hash representing all rule configurations and counts.

        Args:
            rules: List of active rule definitions.

        Returns:
            Hex string of the hash.
        """
        serialized = sorted([r.model_dump_json() for r in rules])
        content = "".join(serialized).encode("utf-8")
        return hashlib.sha256(content).hexdigest()

    def _compute_plugins_hash(self, plugins: List[str]) -> str:
        """Compute SHA256 hash representing current active plugins list.

        Args:
            plugins: List of plugin class names.

        Returns:
            Hex string of the hash.
        """
        content = "".join(sorted(plugins)).encode("utf-8")
        return hashlib.sha256(content).hexdigest()

    def _get_changed_rules(
        self,
        current_rules: List[RuleDefinition],
        cached_definitions: Dict[str, Any],
    ) -> Set[str]:
        """Detect which rules have modified their configuration.

        Args:
            current_rules: Rules currently in execution registry.
            cached_definitions: Serialized rules dictionary loaded from cache.

        Returns:
            Set of rule IDs representing changed rules.
        """
        changed = set()
        for rule in current_rules:
            rule_id = rule.rule_id
            if rule_id not in cached_definitions:
                changed.add(rule_id)
            else:
                # Compare fields using dump comparison
                cached_rule_dict = cached_definitions[rule_id]
                current_rule_dict = rule.model_dump()
                # Expose only keys present in both
                for k in current_rule_dict:
                    if (
                        k in cached_rule_dict
                        and current_rule_dict[k] != cached_rule_dict[k]
                    ):
                        changed.add(rule_id)
                        break
        return changed

    def execute_incremental(
        self,
        repo_path: str,
        current_rules: List[RuleDefinition],
        plugins: List[str],
        rule_ctx: RuleContext,
        execution_engine: RuleExecutionEngine,
    ) -> List[RuleResult]:
        """Runs compliance checks incrementally, skipping rules with cached outputs unless changes detected.

        Args:
            repo_path: Path of the scanning repository.
            current_rules: List of active rule definitions.
            plugins: List of active plugins.
            rule_ctx: Execution context and indices.
            execution_engine: Governance rule runner.

        Returns:
            List of compiled RuleResults (combining fresh execution + cached).
        """
        logger.info("Starting incremental execution check for: %s", repo_path)

        rule_cache = rule_ctx.rule_cache
        if not rule_cache:
            logger.info("No rule cache configured. Executing full ruleset analysis.")
            return execution_engine.execute_rules(current_rules, rule_ctx)

        # 1. Load cache
        cached_data = rule_cache.load(repo_path)
        if not cached_data:
            logger.info("No cached execution found. Executing full ruleset analysis.")
            return execution_engine.execute_rules(current_rules, rule_ctx)

        # 2. Check changes in rules
        cached_definitions = cached_data.get("rule_definitions", {})
        changed_rule_ids = self._get_changed_rules(current_rules, cached_definitions)

        # 3. Check changes in plugins
        current_plugins_hash = self._compute_plugins_hash(plugins)
        cached_plugins_hash = cached_data.get("plugins_hash", "")
        plugins_changed = current_plugins_hash != cached_plugins_hash

        # 4. Check changes in dependencies
        # Build dependency hashes comparison
        current_deps = rule_ctx.repository_index.dependency_inventory.sdk_information
        current_deps_json = json.dumps(
            [d.model_dump() for d in current_deps], sort_keys=True
        )
        current_deps_hash = hashlib.sha256(
            current_deps_json.encode("utf-8")
        ).hexdigest()
        cached_deps_hash = cached_data.get("dependencies_hash", "")
        dependencies_changed = current_deps_hash != cached_deps_hash

        # 5. Check changes in files (detect added, modified, deleted)
        new_manifest = rule_ctx.repository_index.repository_manifest
        changes = self._incremental_scanner.detect_changes(repo_path, new_manifest)
        has_file_changes = any(
            len(changes[k]) > 0 for k in ["added", "deleted", "modified"]
        )

        # Decide which rules need to run
        rules_to_execute: List[RuleDefinition] = []
        cached_results_map: Dict[str, Any] = cached_data.get("execution_results", {})
        results: List[RuleResult] = []

        logger.info(
            "Incremental check: changed_rules=%s, plugins_changed=%s, deps_changed=%s, file_changes=%s",
            changed_rule_ids,
            plugins_changed,
            dependencies_changed,
            has_file_changes,
        )

        for rule in current_rules:
            rule_id = rule.rule_id

            # Reasons to run rule:
            # - Rule itself changed configuration
            # - Rule results not in cache
            # - Dependencies changed (if the rule evaluates dependencies or integrations)
            # - Plugins changed
            # - File changes occurred (specifically check if rules inspect changed file paths or if they are global)

            should_run = False
            if rule_id in changed_rule_ids:
                logger.info("Rule %s will be re-run: configuration changed.", rule_id)
                should_run = True
            elif rule_id not in cached_results_map:
                logger.info("Rule %s will be run: no cached result found.", rule_id)
                should_run = True
            elif plugins_changed:
                logger.info(
                    "Rule %s will be re-run: active plugins list changed.", rule_id
                )
                should_run = True
            elif dependencies_changed and (
                "dependency" in rule_id.lower()
                or "pkg" in rule_id.lower()
                or rule.rule_id.startswith("DEP")
            ):
                logger.info(
                    "Rule %s will be re-run: package dependencies changed.", rule_id
                )
                should_run = True
            elif has_file_changes:
                # Check if this rule is file-specific or global
                # Rules are typically file-specific or query AST/imports.
                # To be completely safe, we re-run file inspection rules if files changed
                logger.info("Rule %s will be re-run: file changes detected.", rule_id)
                should_run = True

            if should_run:
                rules_to_execute.append(rule)
            else:
                # Reuse cache
                logger.debug("Rule %s reused from cache.", rule_id)
                cached_res = cached_results_map[rule_id]
                # Reconstruct RuleResult object
                results.append(RuleResult(**cached_res))

        # 6. Execute rules that require re-evaluation
        if rules_to_execute:
            logger.info("Executing %d rules incrementally.", len(rules_to_execute))
            fresh_results = execution_engine.execute_rules(rules_to_execute, rule_ctx)
            results.extend(fresh_results)
        else:
            logger.info("All rule results loaded from cache. Re-execution skipped.")

        # 7. Re-save cache with current hashes and combined execution results
        combined_results_map = {}
        for r in results:
            combined_results_map[r.rule_id] = r.model_dump()

        current_rules_hash = self._compute_rules_hash(current_rules)
        current_manifest_hash = (
            new_manifest.metadata.latest_commit
            or hashlib.sha256(
                "".join([f.content_hash for f in new_manifest.files]).encode("utf-8")
            ).hexdigest()
        )

        # Update cache data dictionary manually for additional fields
        rule_cache._data = {
            "framework_version": cached_data.get("framework_version"),
            "rules_hash": current_rules_hash,
            "manifest_hash": current_manifest_hash,
            "plugins_hash": current_plugins_hash,
            "dependencies_hash": current_deps_hash,
            "rule_definitions": {r.rule_id: r.model_dump() for r in current_rules},
            "execution_results": combined_results_map,
        }
        rule_cache.save(repo_path)

        return results
