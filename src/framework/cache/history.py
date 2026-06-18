"""History Manager for the Repository Governance Framework.

Saves scan logs, repository scores, and rule stats to disk and computes historical trend metrics.
"""

import json
import logging
import os
from datetime import datetime
from typing import Any, Dict, List
from uuid import uuid4

logger = logging.getLogger(__name__)


class HistoryManager:
    """Manages history persistence and trends for repository scans and rule checks."""

    def __init__(self, history_dir: str = ".governance/history") -> None:
        """Initializes the HistoryManager with a target storage directory.

        Args:
            history_dir: Path to directory for saving historical scan logs.
        """
        self.history_dir = history_dir
        logger.info("HistoryManager initialized with directory: %s", history_dir)

    def save_scan(
        self,
        repository_id: str,
        compliance_percentage: float,
        coverage_percentage: float,
        passed_rules: int,
        failed_rules: int,
    ) -> Dict[str, Any]:
        """Saves a single execution run history record to storage.

        Args:
            repository_id: The ID of the repository scanned.
            compliance_percentage: The evaluated compliance score.
            coverage_percentage: The evaluated instrumentation coverage.
            passed_rules: The number of rules that passed.
            failed_rules: The number of rules that failed.

        Returns:
            The saved history entry dict.
        """
        os.makedirs(self.history_dir, exist_ok=True)

        entry = {
            "entry_id": str(uuid4()),
            "timestamp": datetime.utcnow().isoformat(),
            "repository_id": str(repository_id),
            "compliance_percentage": compliance_percentage,
            "coverage_percentage": coverage_percentage,
            "passed_rules_count": passed_rules,
            "failed_rules_count": failed_rules,
        }

        file_path = os.path.join(self.history_dir, f"scan_{entry['entry_id']}.json")
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(entry, f, indent=2)
            logger.debug("Scan history entry saved to %s", file_path)
        except Exception as e:
            logger.error("Failed to save history entry: %s", str(e))

        return entry

    def load_history(self) -> List[Dict[str, Any]]:
        """Loads all historical scan profiles from disk, sorted by timestamp.

        Returns:
            List of scan history entry dictionaries.
        """
        entries: List[Dict[str, Any]] = []
        if not os.path.exists(self.history_dir):
            return entries

        try:
            for file_name in os.listdir(self.history_dir):
                if file_name.startswith("scan_") and file_name.endswith(".json"):
                    file_path = os.path.join(self.history_dir, file_name)
                    with open(file_path, "r", encoding="utf-8") as f:
                        entries.append(json.load(f))
        except Exception as e:
            logger.error("Failed to load history files: %s", str(e))

        # Sort by timestamp ascending
        entries.sort(key=lambda x: x.get("timestamp", ""))
        return entries

    def get_trends(self) -> Dict[str, Any]:
        """Computes compliance score and coverage trajectory directions.

        Returns:
            Dictionary containing trend vectors: {compliance_delta: float, coverage_delta: float, direction: str}.
        """
        history = self.load_history()
        if len(history) < 2:
            return {
                "compliance_delta": 0.0,
                "coverage_delta": 0.0,
                "direction": "STABLE",
                "total_scans": len(history),
            }

        first = history[0]
        last = history[-1]

        comp_delta = last.get("compliance_percentage", 0.0) - first.get(
            "compliance_percentage", 0.0
        )
        cov_delta = last.get("coverage_percentage", 0.0) - first.get(
            "coverage_percentage", 0.0
        )

        direction = "STABLE"
        if comp_delta > 0:
            direction = "UPWARD"
        elif comp_delta < 0:
            direction = "DOWNWARD"

        return {
            "compliance_delta": comp_delta,
            "coverage_delta": cov_delta,
            "direction": direction,
            "total_scans": len(history),
        }

    def clear(self) -> None:
        """Clears all persistent history json files from storage."""
        if not os.path.exists(self.history_dir):
            return
        for file_name in os.listdir(self.history_dir):
            if file_name.endswith(".json"):
                try:
                    os.remove(os.path.join(self.history_dir, file_name))
                except Exception:
                    pass
