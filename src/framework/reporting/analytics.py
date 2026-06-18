"""Analytics Engine for calculating repository metrics and trends.

Compiles top violations, common providers, missing instrumentation, modified files,
execution performances, and rule execution counts.
"""

import logging
from typing import Any, Dict, Optional
from framework.models.repository_index import RepositoryIndex
from framework.models.compliance import ComplianceResult, GapSummary
from framework.models.patch import ChangeSet

logger = logging.getLogger(__name__)


class AnalyticsEngine:
    """Computes advanced repository analytics and statistics across executions."""

    def __init__(self) -> None:
        """Initializes the AnalyticsEngine."""
        logger.info("AnalyticsEngine initialized")

    def analyze(
        self,
        index: RepositoryIndex,
        compliance_result: ComplianceResult,
        gap_summary: GapSummary,
        changeset: Optional[ChangeSet] = None,
        performance_metrics: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Performs analytical aggregation of repository metrics.

        Args:
            index: The active RepositoryIndex.
            compliance_result: The ComplianceResult containing violations.
            gap_summary: The detected GapSummary.
            changeset: Optional ChangeSet representing generated patches.
            performance_metrics: Optional performance timing telemetry logs.

        Returns:
            Dictionary containing aggregated statistics.
        """
        # 1. Top Violations
        violation_counts: Dict[str, int] = {}
        for viol in compliance_result.violations:
            violation_counts[viol.rule_id] = violation_counts.get(viol.rule_id, 0) + 1

        top_violations = [
            {"rule_id": k, "count": v}
            for k, v in sorted(
                violation_counts.items(), key=lambda item: item[1], reverse=True
            )
        ]

        # 2. Most Common Providers
        provider_counts: Dict[str, int] = {}
        if hasattr(index, "dependency_inventory") and index.dependency_inventory:
            for provider in index.dependency_inventory.providers:
                count = len(provider.detected_files) or 1
                provider_counts[provider.provider_name] = (
                    provider_counts.get(provider.provider_name, 0) + count
                )

        common_providers = [
            {"provider_name": k, "count": v}
            for k, v in sorted(
                provider_counts.items(), key=lambda item: item[1], reverse=True
            )
        ]

        # 3. Most Missing Instrumentation (uninstrumented functions per file)
        missing_instrumentation: Dict[str, int] = {}
        for viol in compliance_result.violations:
            if viol.rule_id == "COST_001":
                missing_instrumentation[viol.file_path] = (
                    missing_instrumentation.get(viol.file_path, 0) + 1
                )

        most_missing = [
            {"file_path": k, "count": v}
            for k, v in sorted(
                missing_instrumentation.items(), key=lambda item: item[1], reverse=True
            )
        ]

        # 4. Most Modified Files
        modified_files = []
        if changeset:
            # Group operations by target file
            file_ops: Dict[str, int] = {}
            for op in changeset.operations:
                # Deduce file path from details or changeset files
                file_path = op.details.get("file_path", "unknown")
                file_ops[file_path] = file_ops.get(file_path, 0) + 1

            modified_files = [
                {"file_path": k, "operations": v}
                for k, v in sorted(
                    file_ops.items(), key=lambda item: item[1], reverse=True
                )
            ]

        # 5. Rule Statistics
        passed = compliance_result.passed_rules_count
        failed = compliance_result.failed_rules_count
        total = passed + failed
        pass_rate = (passed / total * 100.0) if total > 0 else 100.0

        rule_stats = {
            "total_rules": total,
            "passed_rules": passed,
            "failed_rules": failed,
            "pass_rate": pass_rate,
        }

        # 6. Patch statistics
        patch_stats = {}
        if changeset:
            patch_stats = {
                "changeset_id": str(changeset.changeset_id),
                "operations_count": len(changeset.operations),
                "modified_files": changeset.modified_files,
                "validation_status": changeset.validation_status,
            }

        return {
            "top_violations": top_violations,
            "common_providers": common_providers,
            "most_missing_instrumentation": most_missing,
            "most_modified_files": modified_files,
            "rule_statistics": rule_stats,
            "execution_performance": performance_metrics or {},
            "patch_statistics": patch_stats,
            "health_trend_indicator": (
                "STABLE" if pass_rate >= 80.0 else "NEEDS_IMPROVEMENT"
            ),
        }
