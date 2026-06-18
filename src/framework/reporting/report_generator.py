"""Report generator for compiling scan results into JSON, Markdown, and HTML format.

Includes repository and plugin summaries, scores, coverage, violations, gaps, planned changes,
validation results, patch statistics, LLM usages, cost summary, and dynamic execution metrics.
"""

import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from framework.models.repository_index import RepositoryIndex
from framework.models.compliance import ComplianceResult, GapSummary, RepositoryScore
from framework.models.patch import ChangeSet

logger = logging.getLogger(__name__)


class ReportGenerator:
    """Compiles repository governance scans and patch information into reports."""

    def __init__(self) -> None:
        """Initializes the ReportGenerator."""
        logger.info("ReportGenerator initialized")

    def generate_json(
        self,
        index: RepositoryIndex,
        compliance_result: ComplianceResult,
        score: RepositoryScore,
        gap_summary: GapSummary,
        changeset: Optional[ChangeSet] = None,
        execution_metrics: Optional[Dict[str, Any]] = None,
        llm_usage: Optional[Dict[str, Any]] = None,
        plugins: Optional[List[str]] = None,
    ) -> str:
        """Generates a JSON-formatted report string.

        Args:
            index: The active RepositoryIndex.
            compliance_result: The ComplianceResult evaluated.
            score: The overall RepositoryScore.
            gap_summary: The detected GapSummary.
            changeset: Optional ChangeSet representing planned patches.
            execution_metrics: Optional execution performance logs.
            llm_usage: Optional LLM usage metrics.
            plugins: Optional list of active plugin names.

        Returns:
            JSON string containing all compiled report metrics.
        """
        data = self._compile_report_data(
            index,
            compliance_result,
            score,
            gap_summary,
            changeset,
            execution_metrics,
            llm_usage,
            plugins,
        )
        return json.dumps(data, indent=2, default=str)

    def generate_markdown(
        self,
        index: RepositoryIndex,
        compliance_result: ComplianceResult,
        score: RepositoryScore,
        gap_summary: GapSummary,
        changeset: Optional[ChangeSet] = None,
        execution_metrics: Optional[Dict[str, Any]] = None,
        llm_usage: Optional[Dict[str, Any]] = None,
        plugins: Optional[List[str]] = None,
    ) -> str:
        """Generates a Markdown-formatted report string.

        Args:
            index: The active RepositoryIndex.
            compliance_result: The ComplianceResult evaluated.
            score: The overall RepositoryScore.
            gap_summary: The detected GapSummary.
            changeset: Optional ChangeSet representing planned patches.
            execution_metrics: Optional execution performance logs.
            llm_usage: Optional LLM usage metrics.
            plugins: Optional list of active plugin names.

        Returns:
            Markdown-formatted report.
        """
        repo_name = index.repository_manifest.repository_name
        time_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

        md = []
        md.append(f"# Repository Governance Framework Report - {repo_name}")
        md.append(f"Generated at: **{time_str}**")
        md.append("")
        md.append("## 1. Repository & Score Summary")
        md.append(
            f"- **Repository Path**: `{index.repository_manifest.repository_path}`"
        )
        md.append(f"- **Default Branch**: `{index.repository_manifest.default_branch}`")
        md.append(f"- **Overall Health Score**: `{score.compliance_percentage:.1f}%`")
        md.append(f"- **Rule Pass Rate**: `{score.rule_pass_rate:.1f}%`")
        md.append(f"- **Rule Fail Rate**: `{score.rule_fail_rate:.1f}%`")
        md.append(f"- **Coverage Percentage**: `{score.coverage_percentage:.1f}%`")
        md.append("")

        md.append("### Plugin Coverage")
        if score.plugin_coverage:
            for plugin, val in score.plugin_coverage.items():
                md.append(f"- **{plugin}**: {val:.1f}%")
        else:
            md.append("No plugin coverage metrics available.")
        md.append("")

        md.append("### Provider Coverage")
        if score.provider_coverage:
            for prov, val in score.provider_coverage.items():
                md.append(f"- **{prov}**: {val:.1f}%")
        else:
            md.append("No provider coverage metrics available.")
        md.append("")

        md.append("## 2. Compliance Summary")
        md.append(
            f"- **Total Rules Processed**: {compliance_result.passed_rules_count + compliance_result.failed_rules_count}"
        )
        md.append(f"- **Passed Rules**: {compliance_result.passed_rules_count}")
        md.append(f"- **Failed Rules**: {compliance_result.failed_rules_count}")
        md.append("")

        md.append("### Violations Detected")
        if compliance_result.violations:
            md.append("| Rule ID | File Path | Function | Severity | Message |")
            md.append("| :--- | :--- | :--- | :--- | :--- |")
            for viol in compliance_result.violations:
                md.append(
                    f"| {viol.rule_id} | `{viol.file_path}` | `{viol.function_name}` | {viol.severity} | {viol.message} |"
                )
        else:
            md.append("No compliance violations detected.")
        md.append("")

        md.append("## 3. Gap Summary")
        md.append(f"- **Total Actionable Gaps**: {gap_summary.total_gaps}")
        md.append(f"- **Critical Gaps (HIGH Severity)**: {gap_summary.critical_gaps}")
        md.append(f"- **Warning Gaps (MEDIUM Severity)**: {gap_summary.warning_gaps}")
        md.append("")

        md.append("### Actionable Gaps")
        if gap_summary.groups:
            for group in gap_summary.groups:
                md.append(
                    f"#### Group: `{group.group_key}` (Score: {group.impact_score:.1f})"
                )
                for gap in group.gaps:
                    md.append(
                        f"- [{gap.severity}] **{gap.rule_id}** — "
                        f"`{gap.missing_element}`: {gap.action_required}"
                    )
        else:
            md.append("No compliance gaps reported.")
        md.append("")

        md.append("## 4. Planned Changes & Patch Statistics")
        if changeset:
            md.append(f"- **Patch ID**: `{changeset.patch_id}`")
            md.append(f"- **Validation Status**: **{changeset.validation_status}**")
            md.append(f"- **Modified Files Count**: {len(changeset.modified_files)}")
            md.append(f"- **Total Applied Operations**: {len(changeset.operations)}")
            md.append("")
            md.append("### Operation Details")
            if changeset.operations:
                md.append("| Target Node | Operation Type | Line Number | details |")
                md.append("| :--- | :--- | :--- | :--- |")
                for op in changeset.operations:
                    md.append(
                        f"| `{op.target_node}` | {op.operation_type} | {op.line_number} | {op.details} |"
                    )
            else:
                md.append("No planned operations.")
        else:
            md.append("No planned patch execution for this scan.")
        md.append("")

        md.append("## 5. Execution Metrics & Metadata")
        if execution_metrics:
            for key, val in execution_metrics.items():
                md.append(f"- **{key}**: {val}")
        else:
            md.append("- Execution metrics not specified.")

        if llm_usage:
            md.append("\n### LLM Usage & Cost Summary")
            for key, val in llm_usage.items():
                md.append(f"- **{key}**: {val}")

        if plugins:
            md.append("\n### Active Dynamic Plugins")
            for plug in plugins:
                md.append(f"- `{plug}`")

        return "\n".join(md)

    def generate_html(
        self,
        index: RepositoryIndex,
        compliance_result: ComplianceResult,
        score: RepositoryScore,
        gap_summary: GapSummary,
        changeset: Optional[ChangeSet] = None,
        execution_metrics: Optional[Dict[str, Any]] = None,
        llm_usage: Optional[Dict[str, Any]] = None,
        plugins: Optional[List[str]] = None,
    ) -> str:
        """Generates an HTML-formatted report string.

        Args:
            index: The active RepositoryIndex.
            compliance_result: The ComplianceResult evaluated.
            score: The overall RepositoryScore.
            gap_summary: The detected GapSummary.
            changeset: Optional ChangeSet representing planned patches.
            execution_metrics: Optional execution performance logs.
            llm_usage: Optional LLM usage metrics.
            plugins: Optional list of active plugin names.

        Returns:
            An HTML report string.
        """
        markdown_content = self.generate_markdown(
            index,
            compliance_result,
            score,
            gap_summary,
            changeset,
            execution_metrics,
            llm_usage,
            plugins,
        )

        # Simple HTML Wrapper with HSL styling for high quality premium look
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Governance Report - {index.repository_manifest.repository_name}</title>
    <style>
        body {{
            font-family: 'Outfit', 'Inter', system-ui, sans-serif;
            line-height: 1.6;
            color: #e2e8f0;
            background-color: #0f172a;
            max-width: 1000px;
            margin: 40px auto;
            padding: 0 20px;
        }}
        h1, h2, h3, h4 {{
            color: #f8fafc;
            border-bottom: 1px solid #334155;
            padding-bottom: 8px;
        }}
        h1 {{
            color: #38bdf8;
            font-size: 2.5rem;
            margin-bottom: 2rem;
            border-bottom: 2px solid #38bdf8;
        }}
        h2 {{
            color: #f472b6;
            margin-top: 2rem;
        }}
        ul {{
            list-style: none;
            padding-left: 0;
        }}
        li {{
            margin-bottom: 8px;
            background-color: #1e293b;
            padding: 10px 15px;
            border-radius: 6px;
            border-left: 4px solid #3b82f6;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            background-color: #1e293b;
            border-radius: 8px;
            overflow: hidden;
        }}
        th, td {{
            padding: 12px 15px;
            text-align: left;
            border-bottom: 1px solid #334155;
        }}
        th {{
            background-color: #334155;
            color: #f8fafc;
            font-weight: 600;
        }}
        tr:hover {{
            background-color: #273549;
        }}
        code {{
            background-color: #334155;
            padding: 2px 6px;
            border-radius: 4px;
            font-family: monospace;
            color: #f1f5f9;
        }}
        pre {{
            background-color: #1e293b;
            padding: 15px;
            border-radius: 8px;
            overflow-x: auto;
            border: 1px solid #334155;
        }}
    </style>
</head>
<body>
    <div class="content">
        <!-- Render simple markdown parts -->
        {self._convert_markdown_to_basic_html(markdown_content)}
    </div>
</body>
</html>
"""
        return html

    def _compile_report_data(
        self,
        index: RepositoryIndex,
        compliance_result: ComplianceResult,
        score: RepositoryScore,
        gap_summary: GapSummary,
        changeset: Optional[ChangeSet] = None,
        execution_metrics: Optional[Dict[str, Any]] = None,
        llm_usage: Optional[Dict[str, Any]] = None,
        plugins: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Compiles variables into a nested dictionary structure."""
        return {
            "repository_name": index.repository_manifest.repository_name,
            "repository_path": index.repository_manifest.repository_path,
            "score": score.model_dump(),
            "compliance": {
                "passed_rules_count": compliance_result.passed_rules_count,
                "failed_rules_count": compliance_result.failed_rules_count,
                "compliance_percentage": compliance_result.compliance_percentage,
                "violations": [v.model_dump() for v in compliance_result.violations],
            },
            "gaps": gap_summary.model_dump(),
            "changeset": changeset.model_dump() if changeset else None,
            "execution_metrics": execution_metrics or {},
            "llm_usage": llm_usage or {},
            "plugins": plugins or [],
        }

    def _convert_markdown_to_basic_html(self, md: str) -> str:
        """Helper to convert structured markdown text into equivalent HTML elements."""
        lines = md.split("\n")
        html_lines = []
        in_list = False
        in_table = False

        for line in lines:
            line = line.strip()
            if not line:
                if in_list:
                    html_lines.append("</ul>")
                    in_list = False
                if in_table:
                    html_lines.append("</tbody></table>")
                    in_table = False
                continue

            # Headers
            if line.startswith("# "):
                html_lines.append(f"<h1>{line[2:]}</h1>")
            elif line.startswith("## "):
                html_lines.append(f"<h2>{line[3:]}</h2>")
            elif line.startswith("### "):
                html_lines.append(f"<h3>{line[4:]}</h3>")
            elif line.startswith("#### "):
                html_lines.append(f"<h4>{line[5:]}</h4>")

            # Lists
            elif line.startswith("- "):
                if not in_list:
                    html_lines.append("<ul>")
                    in_list = True
                content = line[2:]
                # Inline bold mapping
                content = content.replace("**", "<strong>", 1).replace(
                    "**", "</strong>", 1
                )
                content = content.replace("`", "<code>", 1).replace("`", "</code>", 1)
                html_lines.append(f"<li>{content}</li>")

            # Table lines
            elif line.startswith("|"):
                parts = [p.strip() for p in line.split("|")[1:-1]]
                if line.startswith("| :---") or line.startswith("|:---"):
                    continue  # alignment row
                if not in_table:
                    html_lines.append("<table><thead><tr>")
                    for p in parts:
                        html_lines.append(f"<th>{p}</th>")
                    html_lines.append("</tr></thead><tbody>")
                    in_table = True
                else:
                    html_lines.append("<tr>")
                    for p in parts:
                        p = p.replace("`", "<code>", 1).replace("`", "</code>", 1)
                        html_lines.append(f"<td>{p}</td>")
                    html_lines.append("</tr>")
            else:
                # Ordinary paragraph
                line = line.replace("**", "<strong>", 1).replace("**", "</strong>", 1)
                line = line.replace("`", "<code>", 1).replace("`", "</code>", 1)
                html_lines.append(f"<p>{line}</p>")

        if in_list:
            html_lines.append("</ul>")
        if in_table:
            html_lines.append("</tbody></table>")

        return "\n".join(html_lines)
