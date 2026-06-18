"""Coverage Dashboard generator for the Repository Governance Framework.

Calculates repository, provider, feature, and use case coverage, presenting metrics in interactive HTML dashboards.
"""

import json
import logging
from typing import Any, Dict
from framework.models.repository_index import RepositoryIndex
from framework.models.compliance import ComplianceResult, GapSummary, RepositoryScore

logger = logging.getLogger(__name__)


class CoverageDashboard:
    """Computes coverage statistics and generates HTML/JSON dashboard reports."""

    def __init__(self) -> None:
        """Initializes CoverageDashboard."""
        logger.info("CoverageDashboard initialized")

    def calculate_metrics(
        self,
        index: RepositoryIndex,
        compliance_result: ComplianceResult,
        gap_summary: GapSummary,
        score: RepositoryScore,
    ) -> Dict[str, Any]:
        """Calculates comprehensive dashboard coverage and compliance metrics.

        Args:
            index: The active RepositoryIndex.
            compliance_result: The ComplianceResult.
            gap_summary: The GapSummary.
            score: The overall RepositoryScore.

        Returns:
            Dictionary containing computed metrics.
        """
        # Determine total and instrumented paid functions from AST index
        total_functions = len(index.ast_index.functions)
        paid_functions = [
            fn
            for fn in index.ast_index.functions
            if getattr(fn, "contains_paid_call", False)
        ]
        total_paid_calls = len(paid_functions)

        # Uninstrumented paid functions are those flagged by COST_001 or representing gaps
        uninstrumented_paid = 0
        for viol in compliance_result.violations:
            if viol.rule_id == "COST_001":
                uninstrumented_paid += 1

        instrumented_paid = max(0, total_paid_calls - uninstrumented_paid)
        instrumentation_coverage = (
            (instrumented_paid / total_paid_calls * 100.0)
            if total_paid_calls > 0
            else 100.0
        )

        # Provider Coverage calculations
        provider_totals: Dict[str, int] = {}
        provider_compliant: Dict[str, int] = {}
        for fn in paid_functions:
            prov = "Unknown"
            if hasattr(index, "dependency_inventory") and index.dependency_inventory:
                for provider in index.dependency_inventory.providers:
                    if fn.file_path in provider.detected_files:
                        prov = provider.provider_name
                        break
            if prov == "Unknown":
                if "openai" in fn.name.lower():
                    prov = "OpenAI"
                elif "google" in fn.name.lower() or "gemini" in fn.name.lower():
                    prov = "Google"

            provider_totals[prov] = provider_totals.get(prov, 0) + 1
            provider_compliant[prov] = provider_compliant.get(prov, 0) + 1

        # Adjust compliant count based on violations
        for viol in compliance_result.violations:
            prov = (
                viol.details.get("provider", "Unknown") if viol.details else "Unknown"
            )
            if prov in provider_compliant:
                provider_compliant[prov] = max(0, provider_compliant[prov] - 1)

        provider_coverage = {}
        for prov, total in provider_totals.items():
            comp = provider_compliant.get(prov, 0)
            provider_coverage[prov] = (comp / total * 100.0) if total > 0 else 100.0

        # Feature and Use Case Coverage
        feature_totals: Dict[str, int] = {}
        feature_compliant: Dict[str, int] = {}
        for fn in index.ast_index.functions:
            feat = "default"
            # Attempt to extract feature name from conventions
            if hasattr(index, "repository_convention") and index.repository_convention:
                for (
                    pattern,
                    name,
                ) in index.repository_convention.naming.feature_names.items():  # type: ignore
                    if pattern in fn.name:
                        feat = name
                        break

            feature_totals[feat] = feature_totals.get(feat, 0) + 1
            feature_compliant[feat] = feature_compliant.get(feat, 0) + 1

        # Adjust compliant count based on violations
        for viol in compliance_result.violations:
            feat = (
                viol.details.get("feature_name", "default")
                if viol.details
                else "default"
            )
            if feat in feature_compliant:
                feature_compliant[feat] = max(0, feature_compliant[feat] - 1)

        feature_coverage = {}
        for feat, total in feature_totals.items():
            comp = feature_compliant.get(feat, 0)
            feature_coverage[feat] = (comp / total * 100.0) if total > 0 else 100.0

        # Build gap distribution details
        gap_distribution = {
            "total": gap_summary.total_gaps,
            "critical": gap_summary.critical_gaps,
            "warning": gap_summary.warning_gaps,
        }

        # Rule Coverage (passed / total)
        total_rules = (
            compliance_result.passed_rules_count + compliance_result.failed_rules_count
        )
        rule_coverage = (
            (compliance_result.passed_rules_count / total_rules * 100.0)
            if total_rules > 0
            else 100.0
        )

        return {
            "compliance_percentage": compliance_result.compliance_percentage,
            "instrumentation_coverage": instrumentation_coverage,
            "rule_coverage": rule_coverage,
            "provider_coverage": provider_coverage,
            "feature_coverage": feature_coverage,
            "gap_distribution": gap_distribution,
            "total_functions": total_functions,
            "total_paid_calls": total_paid_calls,
            "instrumented_paid_calls": instrumented_paid,
            "uninstrumented_paid_calls": uninstrumented_paid,
        }

    def generate_json(
        self,
        index: RepositoryIndex,
        compliance_result: ComplianceResult,
        gap_summary: GapSummary,
        score: RepositoryScore,
    ) -> str:
        """Returns computed coverage metrics as a formatted JSON string.

        Args:
            index: The active RepositoryIndex.
            compliance_result: The ComplianceResult.
            gap_summary: The GapSummary.
            score: The overall RepositoryScore.

        Returns:
            JSON metrics string.
        """
        metrics = self.calculate_metrics(index, compliance_result, gap_summary, score)
        return json.dumps(metrics, indent=2)

    def generate_html(
        self,
        index: RepositoryIndex,
        compliance_result: ComplianceResult,
        gap_summary: GapSummary,
        score: RepositoryScore,
    ) -> str:
        """Generates a premium HTML Dashboard summarizing coverage statistics.

        Args:
            index: The active RepositoryIndex.
            compliance_result: The ComplianceResult.
            gap_summary: The GapSummary.
            score: The overall RepositoryScore.

        Returns:
            HTML dashboard string.
        """
        metrics = self.calculate_metrics(index, compliance_result, gap_summary, score)

        # Format provider rows
        provider_rows = ""
        for prov, cov in metrics["provider_coverage"].items():
            provider_rows += f"""
            <div class="metric-row">
                <span class="metric-label">{prov}</span>
                <div class="progress-bar-container">
                    <div class="progress-bar" style="width: {cov:.1f}%"></div>
                </div>
                <span class="metric-value">{cov:.1f}%</span>
            </div>
            """

        # Format feature rows
        feature_rows = ""
        for feat, cov in metrics["feature_coverage"].items():
            feature_rows += f"""
            <div class="metric-row">
                <span class="metric-label">{feat}</span>
                <div class="progress-bar-container">
                    <div class="progress-bar progress-feature" style="width: {cov:.1f}%"></div>
                </div>
                <span class="metric-value">{cov:.1f}%</span>
            </div>
            """

        # Dynamic HSL visual dashboard structure
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Governance Coverage Dashboard</title>
    <style>
        body {{
            font-family: 'Outfit', 'Inter', system-ui, sans-serif;
            background-color: #0b0f19;
            color: #f8fafc;
            margin: 0;
            padding: 24px;
        }}
        .header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid #1e293b;
            padding-bottom: 20px;
            margin-bottom: 30px;
        }}
        .header h1 {{
            margin: 0;
            color: #38bdf8;
            font-size: 2.2rem;
        }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 24px;
            margin-bottom: 30px;
        }}
        .card {{
            background-color: #111827;
            border: 1px solid #1e293b;
            border-radius: 12px;
            padding: 24px;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        }}
        .card-title {{
            color: #94a3b8;
            font-size: 0.9rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 12px;
        }}
        .card-value {{
            font-size: 2.2rem;
            font-weight: 700;
            color: #f8fafc;
        }}
        .card-sub {{
            font-size: 0.85rem;
            color: #64748b;
            margin-top: 8px;
        }}
        .detail-section {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
        }}
        @media(max-width: 768px) {{
            .detail-section {{
                grid-template-columns: 1fr;
            }}
        }}
        .detail-card {{
            background-color: #111827;
            border: 1px solid #1e293b;
            border-radius: 12px;
            padding: 24px;
        }}
        .detail-title {{
            font-size: 1.2rem;
            color: #f8fafc;
            margin-bottom: 20px;
            border-bottom: 1px solid #1e293b;
            padding-bottom: 10px;
        }}
        .metric-row {{
            display: flex;
            align-items: center;
            margin-bottom: 16px;
        }}
        .metric-label {{
            width: 120px;
            font-size: 0.95rem;
            color: #cbd5e1;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }}
        .progress-bar-container {{
            flex-grow: 1;
            background-color: #1e293b;
            height: 10px;
            border-radius: 9999px;
            margin: 0 16px;
            overflow: hidden;
        }}
        .progress-bar {{
            background-color: #10b981;
            height: 100%;
            border-radius: 9999px;
        }}
        .progress-feature {{
            background-color: #a855f7;
        }}
        .metric-value {{
            width: 50px;
            text-align: right;
            font-size: 0.95rem;
            font-weight: 600;
        }}
    </style>
</head>
<body>
    <div class="header">
        <div>
            <h1>Governance Coverage Dashboard</h1>
            <div style="color: #64748b; margin-top: 4px;">Repo: {index.repository_manifest.repository_name}</div>
        </div>
    </div>

    <div class="grid">
        <div class="card">
            <div class="card-title">Compliance Percentage</div>
            <div class="card-value" style="color: #10b981;">{metrics["compliance_percentage"]:.1f}%</div>
            <div class="card-sub">Of evaluated governance rules passing</div>
        </div>
        <div class="card">
            <div class="card-title">Instrumentation Coverage</div>
            <div class="card-value" style="color: #3b82f6;">{metrics["instrumentation_coverage"]:.1f}%</div>
            <div class="card-sub">{metrics["instrumented_paid_calls"]} / {metrics["total_paid_calls"]} paid calls instrumented</div>
        </div>
        <div class="card">
            <div class="card-title">Rule Pass Rate</div>
            <div class="card-value" style="color: #8b5cf6;">{metrics["rule_coverage"]:.1f}%</div>
            <div class="card-sub">Score: {score.compliance_percentage:.1f}% (Health Index)</div>
        </div>
        <div class="card">
            <div class="card-title">Gaps Inventory</div>
            <div class="card-value" style="color: #f59e0b;">{metrics["gap_distribution"]["total"]} Gaps</div>
            <div class="card-sub">{metrics["gap_distribution"]["critical"]} critical, {metrics["gap_distribution"]["warning"]} warnings</div>
        </div>
    </div>

    <div class="detail-section">
        <div class="detail-card">
            <div class="detail-title">Provider Coverage Summary</div>
            {provider_rows if provider_rows else "<div style='color: #64748b;'>No provider metrics available.</div>"}
        </div>
        <div class="detail-card">
            <div class="detail-title">Feature Coverage Breakdown</div>
            {feature_rows if feature_rows else "<div style='color: #64748b;'>No feature metrics available.</div>"}
        </div>
    </div>
</body>
</html>
"""
        return html
