"""GapDetectionEngine — converts rule violations into human-actionable gaps.

Part of the Governance Engine (Sprint 4).
"""

import logging
from typing import Dict, List
from framework.models.compliance import Gap, GapGroup, GapSummary, Violation
from framework.models.repository_index import RepositoryIndex
from framework.types import RuleSeverity

logger = logging.getLogger(__name__)


class GapDetectionEngine:
    """Processes rule violations and transforms them into categorized, prioritized compliance gaps."""

    def detect_gaps(
        self, violations: List[Violation], index: RepositoryIndex
    ) -> GapSummary:
        """Convert a list of compliance violations into categorized gaps.

        Args:
            violations: List of Violation objects.
            index: RepositoryIndex snapshot to enrich gap features/providers.

        Returns:
            A populated GapSummary.
        """
        gaps: List[Gap] = []
        critical_count = 0
        warning_count = 0

        # Build helpers for AST lookups
        fn_map = {fn.name: fn for fn in index.ast_index.functions}

        for v in violations:
            # 1. Resolve metadata (feature_name, use_case, provider)
            feature_name = v.details.get("feature_name")
            use_case = v.details.get("use_case")
            provider = v.details.get("provider")

            # Try AST resolution
            if v.function_name and v.function_name in fn_map:
                # Default feature / use-case resolution logic from name
                if not feature_name:
                    feature_name = v.function_name.replace("handle_", "").replace(
                        "process_", ""
                    )
                if not use_case:
                    # Simple heuristic
                    use_case = "general"

            # 2. Determine missing elements and actions
            missing_element = "compliance"
            if "record_event" in v.rule_id or "COST_001" in v.rule_id:
                missing_element = "record_event"
            elif "pricing" in v.rule_id or "COST_002" in v.rule_id:
                missing_element = "pricing"
            elif "logging" in v.rule_id or "LOG_001" in v.rule_id:
                missing_element = "logging"

            action = v.message
            if v.function_name:
                action = f"Add missing '{missing_element}' to function '{v.function_name}' inside '{v.file_path}'"

            # 3. Instantiate Gap
            gap = Gap(
                rule_id=v.rule_id,
                feature_name=feature_name,
                use_case=use_case,
                provider=provider,
                missing_element=missing_element,
                action_required=action,
                severity=v.severity,
            )
            gaps.append(gap)

            # Severity tally
            if v.severity in (RuleSeverity.CRITICAL, RuleSeverity.HIGH):
                critical_count += 1
            else:
                warning_count += 1

        # 4. Grouping by Provider, Feature, Use Case, and Plugin Owner
        grouped_dict: Dict[str, List[Gap]] = {}
        for gap in gaps:
            # Group keys
            prov_key = f"provider:{gap.provider or 'unknown'}"
            feat_key = f"feature:{gap.feature_name or 'unknown'}"
            uc_key = f"use_case:{gap.use_case or 'unknown'}"

            # Simple heuristic mapping rules to plugins
            plugin_owner = "cost"
            if "LOG" in gap.rule_id:
                plugin_owner = "logging"
            pl_key = f"plugin:{plugin_owner}"

            for key in (prov_key, feat_key, uc_key, pl_key):
                if key not in grouped_dict:
                    grouped_dict[key] = []
                grouped_dict[key].append(gap)

        # Severity weight map for impact scoring
        _severity_weights = {
            RuleSeverity.CRITICAL: 4.0,
            RuleSeverity.HIGH: 3.0,
            RuleSeverity.MEDIUM: 2.0,
            RuleSeverity.LOW: 1.0,
        }

        def _compute_impact(group_gaps: List[Gap]) -> float:
            return sum(_severity_weights.get(g.severity, 1.0) for g in group_gaps)

        gap_groups = [
            GapGroup(group_key=k, gaps=v, impact_score=_compute_impact(v))
            for k, v in grouped_dict.items()
        ]

        logger.info(
            "GapDetectionEngine: Compiled %d gaps into %d groups (%d critical, %d warnings)",
            len(gaps),
            len(gap_groups),
            critical_count,
            warning_count,
        )

        return GapSummary(
            groups=gap_groups,
            total_gaps=len(gaps),
            critical_gaps=critical_count,
            warning_gaps=warning_count,
        )
