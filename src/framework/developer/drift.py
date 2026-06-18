"""Drift Detector for the Repository Governance Framework.

Identifies code changes, new files, new providers, removed telemetry markers,
modified naming patterns, and configuration drifts between repository index scans.
"""

import logging
from typing import Any, Dict
from framework.models.repository_index import RepositoryIndex

logger = logging.getLogger(__name__)


class DriftDetector:
    """Compares subsequent RepositoryIndex versions to flag configuration or instrumentation changes."""

    def __init__(self) -> None:
        """Initializes the DriftDetector."""
        logger.info("DriftDetector initialized")

    def detect_drift(
        self,
        base_index: RepositoryIndex,
        new_index: RepositoryIndex,
    ) -> Dict[str, Any]:
        """Detects discrepancies between a base index and a subsequent scan index.

        Args:
            base_index: The starting RepositoryIndex baseline state.
            new_index: The current RepositoryIndex scanned.

        Returns:
            Dictionary containing categorized drift elements and 'has_drift' boolean.
        """
        # 1. Detect New Files
        base_files = {f.file_path for f in base_index.repository_manifest.files}
        new_files = {f.file_path for f in new_index.repository_manifest.files}
        added_files = list(new_files - base_files)
        removed_files = list(base_files - new_files)

        # 2. Detect New Providers
        base_providers = set()
        if (
            hasattr(base_index, "dependency_inventory")
            and base_index.dependency_inventory
        ):
            base_providers = {
                p.provider_name for p in base_index.dependency_inventory.providers
            }

        new_providers = set()
        if (
            hasattr(new_index, "dependency_inventory")
            and new_index.dependency_inventory
        ):
            new_providers = {
                p.provider_name for p in new_index.dependency_inventory.providers
            }

        added_providers = list(new_providers - base_providers)

        # 3. Detect Removed Instrumentation (Functions previously having paid call indicators that are modified)
        base_functions = {fn.name: fn for fn in base_index.ast_index.functions}
        new_functions = {fn.name: fn for fn in new_index.ast_index.functions}

        removed_instrumentation = []
        for name, base_fn in base_functions.items():
            if name in new_functions:
                new_fn = new_functions[name]
                # If function contains paid calls, check telemetry changes
                base_paid = getattr(base_fn, "contains_paid_call", False)
                new_paid = getattr(new_fn, "contains_paid_call", False)
                # If it was paid but no longer logged, or paid calls are lost
                if base_paid and not new_paid:
                    removed_instrumentation.append(
                        {
                            "function_name": name,
                            "file_path": new_fn.file_path,
                            "reason": "Paid call flag removed or function signature changed",
                        }
                    )

        # 4. Changed Conventions
        base_conventions = getattr(base_index, "repository_convention", None)
        new_conventions = getattr(new_index, "repository_convention", None)
        convention_drift = []

        if base_conventions and new_conventions:
            base_features = set(base_conventions.naming.feature_names.values())
            new_features = set(new_conventions.naming.feature_names.values())
            if base_features != new_features:
                convention_drift.append(
                    {
                        "type": "Naming Convention Feature Drift",
                        "details": f"Features changed from {base_features} to {new_features}",
                    }
                )

        has_drift = bool(
            added_files
            or removed_files
            or added_providers
            or removed_instrumentation
            or convention_drift
        )

        return {
            "has_drift": has_drift,
            "added_files": added_files,
            "removed_files": removed_files,
            "added_providers": added_providers,
            "removed_instrumentation": removed_instrumentation,
            "convention_drift": convention_drift,
        }

    def generate_drift_report(self, drift_report: Dict[str, Any]) -> str:
        """Formats the detected drifts into a human-readable Markdown report.

        Args:
            drift_report: Output dictionary from detect_drift.

        Returns:
            Drift report markdown text.
        """
        if not drift_report["has_drift"]:
            return "## Drift Detection Report\nNo configuration or telemetry drift was detected since the baseline scan."

        md = [
            "## Drift Detection Report",
            "⚠️ **Drift detected in the repository index states**:\n",
        ]

        if drift_report["added_files"]:
            md.append("### 📁 New Files Added")
            for f in drift_report["added_files"]:
                md.append(f"- `{f}`")
            md.append("")

        if drift_report["removed_files"]:
            md.append("### 📁 Files Removed")
            for f in drift_report["removed_files"]:
                md.append(f"- `{f}`")
            md.append("")

        if drift_report["added_providers"]:
            md.append("### 🤖 New Provider Usages Found")
            for p in drift_report["added_providers"]:
                md.append(f"- `{p}`")
            md.append("")

        if drift_report["removed_instrumentation"]:
            md.append("### 🛑 Removed Telemetry & Instrumentation")
            for entry in drift_report["removed_instrumentation"]:
                md.append(
                    f"- **{entry['function_name']}** in `{entry['file_path']}`: {entry['reason']}"
                )
            md.append("")

        if drift_report["convention_drift"]:
            md.append("### 📐 Convention Naming Drift")
            for drift in drift_report["convention_drift"]:
                md.append(f"- **{drift['type']}**: {drift['details']}")
            md.append("")

        return "\n".join(md)
