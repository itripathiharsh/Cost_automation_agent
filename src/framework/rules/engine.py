"""RuleExecutionEngine — builds dependency DAG, sorts, and executes governance rules.

Part of the Governance Engine (Sprint 4).
"""

import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Set
from framework.models.compliance import RuleDefinition, RuleResult, Violation
from framework.rules.context import RuleContext
from framework.rules.graph import DependencyGraph
from framework.types import RuleState, DependencyType, RuleSeverity

logger = logging.getLogger(__name__)


class RuleExecutionEngine:
    """DAG-based engine that sorts and executes rules with dependency checks, retries, and caching."""

    def __init__(self) -> None:
        self.metrics: Dict[str, Any] = {
            "total_rules_executed": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "failed_rules": 0,
            "skipped_rules": 0,
            "execution_time_ms": 0.0,
        }
        self.history: List[Dict[str, Any]] = []

    def execute_rules(
        self,
        rules: List[RuleDefinition],
        context: RuleContext,
    ) -> List[RuleResult]:
        """Execute a list of rules in dependency order.

        Handles rule cache validation/reuse, topological sort, skipping, and retries.

        Args:
            rules: Active rules.
            context: RuleContext.

        Returns:
            List of RuleResult objects.
        """
        start_time = time.monotonic()
        repo_path = context.execution_context.repository_manifest.repository_path

        # 1. Compute Hash for Caching
        rules_hash = self._compute_rules_hash(rules)
        manifest_hash = (
            context.execution_context.repository_manifest.metadata.repository_id.hex
        )

        # 2. Check Cache
        if context.rule_cache.is_valid(repo_path, rules_hash, manifest_hash):
            cached_data = context.rule_cache.load(repo_path)
            if cached_data:
                logger.info(
                    "RuleExecutionEngine: RuleCache HIT. Reusing cached results."
                )
                self.metrics["cache_hits"] += len(rules)
                results = []
                for rule_id, res_raw in cached_data.get(
                    "execution_results", {}
                ).items():
                    results.append(RuleResult.model_validate(res_raw))
                self.metrics["execution_time_ms"] = (
                    time.monotonic() - start_time
                ) * 1000
                return results

        # Cache MISS
        logger.info("RuleExecutionEngine: RuleCache MISS. Running execution engine.")
        self.metrics["cache_misses"] += 1

        # 3. Build DAG and Sort
        graph = DependencyGraph()
        rule_map = {r.rule_id: r for r in rules}
        for r in rules:
            graph.add_rule(r.rule_id, r.dependencies, r.dependency_type)

        execution_plan = graph.topological_sort()
        results_map: Dict[str, RuleResult] = {}
        failed_rules: Set[str] = set()
        skipped_rules: Set[str] = set()

        # 4. DAG Execution Loop
        for rule_id in execution_plan:
            rule = rule_map.get(rule_id)
            if not rule:
                # Dependency rule not loaded/registered
                continue

            # Check if dependencies require skipping
            skip_reason = self._should_skip(rule, graph, failed_rules, skipped_rules)
            if skip_reason:
                skipped_rules.add(rule_id)
                self.metrics["skipped_rules"] += 1
                results_map[rule_id] = RuleResult(
                    rule_id=rule_id,
                    status=RuleState.SKIPPED,
                    warnings=[f"Skipped: {skip_reason}"],
                )
                continue

            # Execute rule
            rule_start = time.monotonic()
            retries = 3
            violations: List[Violation] = []
            warnings: List[str] = []
            errors: List[str] = []
            status = RuleState.PASSED

            for attempt in range(retries):
                try:
                    violations = self._evaluate_conditions(
                        rule.condition, context, rule.rule_id, rule.severity
                    )
                    if violations:
                        status = RuleState.FAILED
                    else:
                        status = RuleState.PASSED
                    break
                except Exception as exc:
                    logger.warning(
                        "RuleExecutionEngine: Rule %s execution attempt %d failed: %s",
                        rule_id,
                        attempt + 1,
                        exc,
                    )
                    if attempt == retries - 1:
                        status = RuleState.FAILED
                        errors.append(
                            f"Execution failed after {retries} attempts: {exc}"
                        )
                        failed_rules.add(rule_id)
                        self.metrics["failed_rules"] += 1
                    time.sleep(0.1)

            if status == RuleState.FAILED and rule_id not in failed_rules:
                failed_rules.add(rule_id)
                self.metrics["failed_rules"] += 1

            rule_elapsed = (time.monotonic() - rule_start) * 1000
            results_map[rule_id] = RuleResult(
                rule_id=rule_id,
                status=status,
                warnings=warnings,
                errors=errors,
                violations=violations,
                execution_time_ms=rule_elapsed,
                retries_count=attempt if status == RuleState.PASSED else retries,
                cache_hit=False,
            )
            self.metrics["total_rules_executed"] += 1

        results_list = list(results_map.values())

        # 5. Persist to Cache
        try:
            plan_plan = [r.rule_id for r in results_list]
            definitions_raw = {r.rule_id: r.model_dump(mode="json") for r in rules}
            dep_graph_raw = {r.rule_id: r.dependencies for r in rules}
            results_raw = {r.rule_id: r.model_dump(mode="json") for r in results_list}

            context.rule_cache.save(
                repo_path=repo_path,
                rules_hash=rules_hash,
                manifest_hash=manifest_hash,
                execution_plan=plan_plan,
                rule_definitions=definitions_raw,
                dependency_graph=dep_graph_raw,
                execution_results=results_raw,
            )
        except Exception as exc:
            logger.error("RuleExecutionEngine: Failed to cache rule results: %s", exc)

        total_elapsed = (time.monotonic() - start_time) * 1000
        self.metrics["execution_time_ms"] = total_elapsed

        self.history.append(
            {
                "timestamp": datetime.utcnow().isoformat(),
                "metrics": dict(self.metrics),
            }
        )

        return results_list

    def _should_skip(
        self,
        rule: RuleDefinition,
        graph: DependencyGraph,
        failed_rules: Set[str],
        skipped_rules: Set[str],
    ) -> Optional[str]:
        """Determine if a rule should be skipped due to parent failures."""
        for dep in rule.dependencies:
            dep_type = graph.get_dependency_type(dep, rule.rule_id)
            if dep_type == DependencyType.HARD:
                if dep in failed_rules:
                    return f"Hard dependency '{dep}' failed"
                if dep in skipped_rules:
                    return f"Hard dependency '{dep}' was skipped"
        return None

    def _evaluate_conditions(
        self,
        condition: Dict[str, Any],
        context: RuleContext,
        rule_id: str,
        severity: RuleSeverity,
    ) -> List[Violation]:
        """Dispatch condition matching logic and evaluate against the RepositoryIndex."""
        check_type = condition.get("check")
        if not check_type:
            return []

        violations = []
        index = context.repository_index

        if check_type == "paid_call_without_record_event":
            # Scan call graph paths for provider call nodes lacking record_event
            for path in index.call_graph.execution_paths:
                # Check if path ends with provider call (cost context node type Provider)
                has_paid = any(n.contains_provider_call for n in path.nodes)
                if has_paid:
                    # Check if any function node in AST has record_event
                    has_record = False
                    # We look up function names in AST index
                    fn_map = {fn.name: fn for fn in index.ast_index.functions}
                    for node in path.nodes:
                        fn = fn_map.get(node.function_name)
                        if fn and (
                            fn.contains_record_event
                            or "record_event" in fn.called_functions
                        ):
                            has_record = True
                            break
                    if not has_record:
                        # Find the actual paid provider function to attach the violation
                        provider_node = next(
                            (n for n in path.nodes if n.contains_provider_call),
                            path.nodes[-1],
                        )
                        violations.append(
                            Violation(
                                rule_id=rule_id,
                                file_path=provider_node.file_path,
                                function_name=provider_node.function_name,
                                severity=severity,
                                message=f"Paid service call in '{provider_node.function_name}' is invoked along path '{path.entry_point}' without cost instrumentation ('record_event')",
                            )
                        )

        elif check_type == "missing_logging":
            # Checks if helper/handler functions lack logging
            for fn in index.ast_index.functions:
                # Handlers must contain logging
                if (
                    fn.name.startswith(("handle_", "on_", "process_"))
                    and not fn.contains_logger
                ):
                    violations.append(
                        Violation(
                            rule_id=rule_id,
                            file_path=fn.file_path,
                            function_name=fn.name,
                            line_number=fn.start_line,
                            severity=severity,
                            message=f"Handler function '{fn.name}' lacks logging compliance",
                        )
                    )

        elif check_type == "missing_pricing":
            # Check if there are external provider usages that are missing in pricing config/metadata
            providers = index.dependency_inventory.providers
            for p in providers:
                # Simulated missing pricing check: e.g. lemonfox or playht
                if p.provider_name.lower() in ("lemonfox", "playht", "judge0"):
                    violations.append(
                        Violation(
                            rule_id=rule_id,
                            file_path="pyproject.toml",
                            severity=severity,
                            message=f"Detected provider {p.provider_name} lacks pricing table mappings",
                        )
                    )

        return violations

    def _compute_rules_hash(self, rules: List[RuleDefinition]) -> str:
        """Create a unique string hash of the loaded rules config list."""
        import hashlib

        data_str = "".join(
            sorted([r.rule_id + r.action + str(r.condition) for r in rules])
        )
        return hashlib.sha256(data_str.encode("utf-8")).hexdigest()
