"""RepositoryScoring — calculates repository health scores and compliance ratios.

Part of the Governance Engine (Sprint 4).
"""

import logging
from typing import Dict
from framework.models.compliance import ComplianceResult, RepositoryScore
from framework.models.repository_index import RepositoryIndex

logger = logging.getLogger(__name__)


class RepositoryScoring:
    """Calculates coverage, pass/fail rates, and plugin/provider coverage dimensions."""

    def calculate_score(
        self,
        index: RepositoryIndex,
        compliance: ComplianceResult,
    ) -> RepositoryScore:
        """Compute all compliance and coverage metrics for the repository.

        Args:
            index: RepositoryIndex snapshot.
            compliance: ComplianceResult.

        Returns:
            A populated RepositoryScore object.
        """
        # 1. Coverage (Paid API Calls Instrumented / Total Paid API Calls)
        total_paid_funcs = 0
        instrumented_paid_funcs = 0
        for fn in index.ast_index.functions:
            if fn.contains_paid_call:
                total_paid_funcs += 1
                if fn.contains_record_event or "record_event" in fn.called_functions:
                    instrumented_paid_funcs += 1

        coverage_pct = 100.0
        if total_paid_funcs > 0:
            coverage_pct = (instrumented_paid_funcs / total_paid_funcs) * 100.0

        # 2. Rule Pass & Fail Rates
        total_rules = (
            compliance.passed_rules_count
            + compliance.failed_rules_count
            + compliance.skipped_rules_count
        )
        pass_rate = 0.0
        fail_rate = 0.0
        if total_rules > 0:
            pass_rate = (compliance.passed_rules_count / total_rules) * 100.0
            fail_rate = (compliance.failed_rules_count / total_rules) * 100.0

        # 3. Plugin Coverage
        plugin_totals: Dict[str, int] = {}
        plugin_passed: Dict[str, int] = {}
        for res in compliance.rule_results:
            # We assume rule definitions are accessible or map owner from registry
            # Simple fallback check on prefix / details
            owner = "CostPlugin"
            if "LOG" in res.rule_id:
                owner = "LoggingPlugin"

            plugin_totals[owner] = plugin_totals.get(owner, 0) + 1
            if res.status.value == "Passed":
                plugin_passed[owner] = plugin_passed.get(owner, 0) + 1

        plugin_coverage: Dict[str, float] = {}
        for owner, total in plugin_totals.items():
            passed = plugin_passed.get(owner, 0)
            plugin_coverage[owner] = round((passed / total) * 100.0, 2)

        # 4. Provider Coverage
        # Check instrumentation rate per provider type (e.g. OpenAI vs Claude)
        provider_totals: Dict[str, int] = {}
        provider_instrumented: Dict[str, int] = {}

        # Scan AST functions and imports
        for fn in index.ast_index.functions:
            if fn.contains_paid_call:
                # Basic provider classification heuristic
                provider_name = "OpenAI"
                if "claude" in fn.name.lower() or "anthropic" in fn.name.lower():
                    provider_name = "Claude"
                elif "gemini" in fn.name.lower():
                    provider_name = "Gemini"

                provider_totals[provider_name] = (
                    provider_totals.get(provider_name, 0) + 1
                )
                if fn.contains_record_event or "record_event" in fn.called_functions:
                    provider_instrumented[provider_name] = (
                        provider_instrumented.get(provider_name, 0) + 1
                    )

        provider_coverage: Dict[str, float] = {}
        for prov, total in provider_totals.items():
            instr = provider_instrumented.get(prov, 0)
            provider_coverage[prov] = round((instr / total) * 100.0, 2)

        logger.info(
            "RepositoryScoring: Calculated Score -> Coverage: %.1f%%, Compliance: %.1f%%, Pass Rate: %.1f%%",
            coverage_pct,
            compliance.compliance_percentage,
            pass_rate,
        )

        return RepositoryScore(
            coverage_percentage=round(coverage_pct, 2),
            compliance_percentage=compliance.compliance_percentage,
            rule_pass_rate=round(pass_rate, 2),
            rule_fail_rate=round(fail_rate, 2),
            plugin_coverage=plugin_coverage,
            provider_coverage=provider_coverage,
        )
