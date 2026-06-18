"""CI/CD integration wrapper for the Repository Governance Framework.

Evaluates check statuses for GitHub Actions, GitLab CI, Azure Pipelines, and Jenkins,
managing warning/failure gates based on rule severity constraints.
"""

import logging
from typing import Any, Dict
from framework.models.compliance import ComplianceResult

logger = logging.getLogger(__name__)


class CIIntegration:
    """Orchestrates CI/CD gates, build failure decisions, and warning mode parameters."""

    def __init__(
        self,
        system_type: str = "GitHub Actions",
        fail_on_severity: str = "HIGH",
        warning_mode: bool = False,
    ) -> None:
        """Initializes the CIIntegration layer.

        Args:
            system_type: CI system name (e.g. GitHub Actions, GitLab CI, Jenkins).
            fail_on_severity: Minimum rule severity to trigger build failures (HIGH, MEDIUM, LOW).
            warning_mode: If True, never fails the build but logs warnings instead.
        """
        self.system_type = system_type
        self.fail_on_severity = fail_on_severity.upper()
        self.warning_mode = warning_mode
        logger.info(
            "CIIntegration loaded for system: %s, fail_level: %s, warning_mode: %s",
            system_type,
            fail_on_severity,
            warning_mode,
        )

    def evaluate_gate(self, compliance_result: ComplianceResult) -> Dict[str, Any]:
        """Evaluates compliance results to decide if the CI build should fail or pass.

        Args:
            compliance_result: The target ComplianceResult to audit.

        Returns:
            Dictionary detailing gate decisions: {should_fail: bool, exit_code: int, reason: str}.
        """
        should_fail = False
        reason = "All governance rules passed or infractions fell below the failure threshold."

        if compliance_result.failed_rules_count > 0:
            # Check if any violation matches or exceeds the fail_on_severity limit
            severity_order = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
            fail_threshold = severity_order.get(self.fail_on_severity, 3)

            triggering_violations = []
            for viol in compliance_result.violations:
                viol_sev = (
                    viol.severity.value.upper()
                    if hasattr(viol.severity, "value")
                    else str(viol.severity).upper()
                )
                viol_level = severity_order.get(viol_sev, 2)
                if viol_level >= fail_threshold:
                    triggering_violations.append(viol)

            if triggering_violations:
                if self.warning_mode:
                    reason = f"Warning mode active: found {len(triggering_violations)} severe violations but allowed pass."
                else:
                    should_fail = True
                    reason = (
                        f"Build failed due to {len(triggering_violations)} violations "
                        f"meeting or exceeding severity threshold '{self.fail_on_severity}'."
                    )

        exit_code = 1 if should_fail else 0

        logger.info(
            "CI Gate Evaluation: fail=%s, exit_code=%s, reason=%s",
            should_fail,
            exit_code,
            reason,
        )

        return {
            "should_fail": should_fail,
            "exit_code": exit_code,
            "reason": reason,
            "system": self.system_type,
        }

    def generate_ci_summary(
        self,
        compliance_result: ComplianceResult,
        gate_result: Dict[str, Any],
    ) -> str:
        """Formats a simple concise summary text suitable for CI log/markdown steps.

        Args:
            compliance_result: The active ComplianceResult.
            gate_result: Output from evaluate_gate.

        Returns:
            Formatted CI summary string.
        """
        lines = []
        lines.append(f"=== {self.system_type} Governance Check Summary ===")
        lines.append(
            f"Result Status: {'FAILED' if gate_result['should_fail'] else 'PASSED'}"
        )
        lines.append(f"Reason: {gate_result['reason']}")
        lines.append(f"Total Violations: {len(compliance_result.violations)}")
        for i, viol in enumerate(compliance_result.violations, 1):
            lines.append(
                f"  {i}. [{viol.severity}] {viol.rule_id} at {viol.file_path}:{viol.line_number}"
            )
        return "\n".join(lines)
