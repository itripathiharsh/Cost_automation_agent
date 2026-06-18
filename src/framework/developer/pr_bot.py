"""PR Review Bot for Repository Governance Framework.

Generates pull request review summaries, highlights missing logging/latency/instrumentation,
displays confidence scores and suggested fixes, and formats comments for GitHub, GitLab, and Azure DevOps.
"""

import logging
from typing import Any, Dict, List, Optional
from framework.models.compliance import ComplianceResult
from framework.models.patch import ChangeSet

logger = logging.getLogger(__name__)


class PRReviewBot:
    """Evaluates scan results and builds pull request review feedback comments."""

    def __init__(self, platform: str = "GitHub") -> None:
        """Initializes the PRReviewBot for a target provider platform.

        Args:
            platform: Platform name (GitHub, GitLab, Azure DevOps).
        """
        self.platform = platform
        logger.info("PRReviewBot initialized for platform: %s", platform)

    def generate_review_summary(
        self,
        compliance_result: ComplianceResult,
        changeset: Optional[ChangeSet] = None,
        confidence_score: float = 1.0,
    ) -> str:
        """Generates a high-level review summary markdown description.

        Args:
            compliance_result: The active ComplianceResult.
            changeset: Optional ChangeSet with proposed fixes.
            confidence_score: The model/analysis confidence score (0.0 to 1.0).

        Returns:
            Review summary markdown.
        """
        status = "PASSED" if compliance_result.failed_rules_count == 0 else "FAILED"
        emoji = "✅" if status == "PASSED" else "❌"

        summary = []
        summary.append(f"## {emoji} Repository Governance Bot PR Review")
        summary.append(f"**Status**: `{status}`")
        summary.append(
            f"**Framework Confidence Score**: `{confidence_score * 100:.1f}%`\n"
        )

        summary.append("### Compliance Highlights")
        summary.append(f"- Passed Rules: {compliance_result.passed_rules_count}")
        summary.append(f"- Failed Rules: {compliance_result.failed_rules_count}")
        summary.append(
            f"- Compliance Violations Count: {len(compliance_result.violations)}\n"
        )

        if compliance_result.violations:
            summary.append("### Violations to Address")
            for viol in compliance_result.violations:
                summary.append(
                    f"- **{viol.rule_id}** in `{viol.file_path}` (Fn: `{viol.function_name}`): {viol.message}"
                )

        if changeset and changeset.operations:
            summary.append("\n### Suggested Automatic Fixes")
            summary.append(
                f"The framework generated **{len(changeset.operations)}** patch operations to auto-resolve these gaps:"
            )
            for op in changeset.operations:
                summary.append(
                    f"- Prepend {op.operation_type} on target function `{op.target_node}`"
                )
        elif not compliance_result.violations:
            summary.append(
                "Awesome! The code in this PR is fully compliant with all governance rules."
            )

        return "\n".join(summary)

    def generate_inline_comments(
        self,
        compliance_result: ComplianceResult,
        changeset: Optional[ChangeSet] = None,
    ) -> List[Dict[str, Any]]:
        """Compiles inline file review comments matching target platform layouts.

        Args:
            compliance_result: The active ComplianceResult.
            changeset: Optional ChangeSet with suggestions.

        Returns:
            List of dictionaries matching platform-specific message targets.
        """
        comments = []

        # Map changeset operations for easy lookup by file/function
        op_map: Dict[str, Dict[str, str]] = {}
        if changeset:
            for op in changeset.operations:
                file_path = op.details.get("file_path", "")
                if file_path and op.target_node:
                    if file_path not in op_map:
                        op_map[file_path] = {}
                    op_map[file_path][op.target_node] = op.after_source

        for viol in compliance_result.violations:
            body = []
            body.append(f"### ⚠️ Governance Rule Violation: **{viol.rule_id}**")
            body.append(f"**Severity**: `{viol.severity}`")
            body.append(f"**Message**: {viol.message}")

            # Highlight suggested fix if one exists
            suggested_code = None
            if (
                viol.file_path in op_map
                and viol.function_name in op_map[viol.file_path]
            ):
                suggested_code = op_map[viol.file_path][viol.function_name]

            if suggested_code:
                body.append("\n**Suggested Fix**:")
                body.append("```python")
                body.append(suggested_code.strip())
                body.append("```")
            else:
                body.append(
                    "\n*Manual instrumentation is required to resolve this gap.*"
                )

            comment_body = "\n".join(body)

            # Platform Specific Formats
            if self.platform.lower() == "github":
                comments.append(
                    {
                        "path": viol.file_path,
                        "line": viol.line_number or 1,
                        "body": comment_body,
                        "side": "RIGHT",
                    }
                )
            elif self.platform.lower() == "gitlab":
                comments.append(
                    {
                        "position": {
                            "base_sha": "base_sha_placeholder",
                            "start_sha": "start_sha_placeholder",
                            "head_sha": "head_sha_placeholder",
                            "new_path": viol.file_path,
                            "new_line": viol.line_number or 1,
                        },
                        "body": comment_body,
                    }
                )
            else:  # Azure DevOps
                comments.append(
                    {
                        "filePath": viol.file_path,
                        "lineNumber": viol.line_number or 1,
                        "content": comment_body,
                    }
                )

        return comments
