"""ComplianceEngine — evaluates repository execution results against governance rules.

Part of the Governance Engine (Sprint 4).
"""

import logging
from uuid import UUID
from typing import List
from framework.models.compliance import ComplianceResult, RuleResult, Violation
from framework.types import RuleState

logger = logging.getLogger(__name__)


class ComplianceEngine:
    """Evaluates RuleResults, extracts violations, and aggregates repository compliance scores."""

    def evaluate(
        self, execution_id: UUID, results: List[RuleResult]
    ) -> ComplianceResult:
        """Process execution outputs and generate a repository ComplianceResult.

        Args:
            execution_id: UUID of the current pipeline execution session.
            results: List of RuleResults returned by RuleExecutionEngine.

        Returns:
            The compiled ComplianceResult.
        """
        violations: List[Violation] = []
        passed = 0
        failed = 0
        skipped = 0

        for res in results:
            if res.status == RuleState.PASSED:
                passed += 1
            elif res.status == RuleState.FAILED:
                failed += 1
                violations.extend(res.violations)
            elif res.status == RuleState.SKIPPED:
                skipped += 1

        total_rules = passed + failed
        compliance_pct = 100.0
        if total_rules > 0:
            compliance_pct = (passed / total_rules) * 100.0

        logger.info(
            "ComplianceEngine: Evaluation finished: %d passed, %d failed, %d skipped. Compliance=%.1f%%",
            passed,
            failed,
            skipped,
            compliance_pct,
        )

        return ComplianceResult(
            execution_id=execution_id,
            violations=violations,
            passed_rules_count=passed,
            failed_rules_count=failed,
            skipped_rules_count=skipped,
            compliance_percentage=round(compliance_pct, 2),
            rule_results=results,
        )
