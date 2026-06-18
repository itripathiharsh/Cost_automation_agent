"""Notification Manager for the Repository Governance Framework.

Exposes dispatch routes to Console, Slack, Teams, and generic webhooks for governance milestones.
"""

import json
import logging
import urllib.request
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class NotificationManager:
    """Dispatches notifications on score shifts, critical rule violations, and drift."""

    def __init__(
        self,
        webhook_url: Optional[str] = None,
        slack_url: Optional[str] = None,
        teams_url: Optional[str] = None,
    ) -> None:
        """Initializes the NotificationManager with optional communication endpoints.

        Args:
            webhook_url: Generic webhook target URL.
            slack_url: Slack Incoming Webhook URL.
            teams_url: Microsoft Teams Webhook URL.
        """
        self.webhook_url = webhook_url
        self.slack_url = slack_url
        self.teams_url = teams_url
        logger.info("NotificationManager initialized")

    def notify_score_change(self, old_score: float, new_score: float) -> bool:
        """Sends an alert regarding compliance score changes.

        Args:
            old_score: Starting compliance score.
            new_score: Updated compliance score.

        Returns:
            True if all messages were sent successfully.
        """
        msg = f"⚠️ Governance Score Changed: from {old_score:.1f}% to {new_score:.1f}%"
        return self._dispatch(
            msg, {"type": "score_change", "old": old_score, "new": new_score}
        )

    def notify_critical_violations(self, count: int) -> bool:
        """Sends an alert regarding critical rule failures.

        Args:
            count: Number of critical violations found.

        Returns:
            True if all messages were sent successfully.
        """
        msg = f"🚨 Critical Governance Violations: Found {count} critical gaps requiring immediate review!"
        return self._dispatch(msg, {"type": "critical_violations", "count": count})

    def notify_execution_complete(self, repo_name: str, score: float) -> bool:
        """Sends a completion status notification.

        Args:
            repo_name: Repository name scanned.
            score: Resulting compliance score percentage.

        Returns:
            True if all messages were sent successfully.
        """
        msg = f"📊 Governance Scan Completed: '{repo_name}' scored {score:.1f}% compliance."
        return self._dispatch(
            msg, {"type": "execution_complete", "repo": repo_name, "score": score}
        )

    def notify_drift(self, details: str) -> bool:
        """Sends an alert when configuration/naming drift is found.

        Args:
            details: Drift details description.

        Returns:
            True if all messages were sent successfully.
        """
        msg = f"⚠️ Telemetry & Convention Drift Detected: {details}"
        return self._dispatch(msg, {"type": "drift_detected", "details": details})

    def _dispatch(self, text_message: str, payload: Dict[str, Any]) -> bool:
        """Dispatches structured payloads to active console and web hook locations."""
        # 1. Console Dispatch
        logger.info("[Notification] %s", text_message)

        success = True

        # 2. Generic Webhook (safely catch and mock)
        if self.webhook_url:
            success = success and self._send_http(
                self.webhook_url, {"text": text_message, "payload": payload}
            )

        # 3. Slack Webhook (slack-ready format)
        if self.slack_url:
            success = success and self._send_http(
                self.slack_url, {"text": text_message}
            )

        # 4. Teams Webhook (teams-ready card format)
        if self.teams_url:
            teams_card = {
                "@type": "MessageCard",
                "@context": "http://schema.org/extensions",
                "summary": "Governance Notification",
                "sections": [
                    {
                        "activityTitle": text_message,
                        "facts": [
                            {"name": "Type", "value": payload.get("type", "alert")}
                        ],
                    }
                ],
            }
            success = success and self._send_http(self.teams_url, teams_card)

        return success

    def _send_http(self, url: str, body: Dict[str, Any]) -> bool:
        """Helper to send JSON payloads via urllib."""
        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(body).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            # Short timeout to prevent hanging test suites or pipelines
            with urllib.request.urlopen(req, timeout=1.0) as response:
                response.read()
            return True
        except Exception as e:
            logger.debug(
                "Webhook post failed (expected if mock endpoint or offline): %s", str(e)
            )
            return False
