"""
Alert system for sending notifications via email and Slack.
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List, Optional
import requests
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class AlertSystem:
    """Handles sending alerts via email and Slack."""

    def __init__(self, config: Dict, database):
        """Initialize alert system with configuration and database."""
        self.config = config
        self.db = database
        self.alert_config = config.get("alerts", {})
        self.rate_limiting = config.get("rate_limiting", {})

    def send_alert(self, alert_type: str, analysis_result: Dict) -> bool:
        """
        Send alert if thresholds are exceeded.

        Args:
            alert_type: 'error' or 'warning'
            analysis_result: Result from LogAnalyzer.analyze_logs()

        Returns:
            True if alert was sent, False otherwise
        """
        thresholds_exceeded = analysis_result.get("thresholds_exceeded", {})

        if alert_type not in thresholds_exceeded:
            return False

        threshold_data = thresholds_exceeded[alert_type]

        # Check rate limiting
        if self._is_rate_limited(alert_type):
            logger.info(f"Alert rate limited for {alert_type}")
            return False

        # Build alert message
        message = self._build_alert_message(alert_type, threshold_data, analysis_result)

        # Send via configured channels
        sent = False

        # Email
        if self.alert_config.get("email", {}).get("enabled", False):
            if self._send_email(alert_type, message):
                sent = True
                self.db.insert_alert(
                    alert_type,
                    message,
                    alert_type.upper(),
                    threshold_data["count"],
                    "email",
                )

        # Slack
        if self.alert_config.get("slack", {}).get("enabled", False):
            if self._send_slack(alert_type, message):
                sent = True
                self.db.insert_alert(
                    alert_type,
                    message,
                    alert_type.upper(),
                    threshold_data["count"],
                    "slack",
                )

        return sent

    def _build_alert_message(
        self, alert_type: str, threshold_data: Dict, analysis_result: Dict
    ) -> str:
        """Build a human-readable alert message."""
        count = threshold_data["count"]
        threshold = threshold_data["threshold"]

        message = f"🚨 {alert_type.upper()} Alert\n\n"
        message += f"Threshold exceeded: {count} {alert_type}s detected (threshold: {threshold})\n"
        message += (
            f"Time window: {analysis_result['stats']['time_window_minutes']} minutes\n"
        )
        message += f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        # Add error group details if available
        if "groups" in threshold_data:
            message += "Top Error Patterns:\n"
            for i, group in enumerate(threshold_data["groups"][:5], 1):
                message += f"\n{i}. {group['pattern'][:80]}\n"
                message += f"   Count: {group['count']}\n"
                message += f"   First seen: {group['first_seen']}\n"
                message += f"   Last seen: {group['last_seen']}\n"

        # Add sample errors
        errors = analysis_result.get("errors", [])[:3]
        if errors:
            message += "\nSample Errors:\n"
            for error in errors:
                msg = error.get("message", "")[:100]
                timestamp = error.get("timestamp", "")
                message += f"  - [{timestamp}] {msg}\n"

        return message

    def _send_email(self, alert_type: str, message: str) -> bool:
        """Send alert via email."""
        email_config = self.alert_config.get("email", {})

        try:
            smtp_server = email_config.get("smtp_server")
            smtp_port = email_config.get("smtp_port", 587)
            username = email_config.get("smtp_username")
            password = email_config.get("smtp_password")
            from_email = email_config.get("from_email")
            to_emails = email_config.get("to_emails", [])

            if not all([smtp_server, username, password, from_email, to_emails]):
                logger.warning("Email configuration incomplete")
                return False

            # Create message
            msg = MIMEMultipart()
            msg["From"] = from_email
            msg["To"] = ", ".join(to_emails)
            msg["Subject"] = (
                f"Log Monitor Alert: {alert_type.upper()} Threshold Exceeded"
            )

            msg.attach(MIMEText(message, "plain"))

            # Send email
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(username, password)
                server.send_message(msg)

            logger.info(f"Email alert sent for {alert_type}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")
            return False

    def _send_slack(self, alert_type: str, message: str) -> bool:
        """Send alert via Slack webhook."""
        slack_config = self.alert_config.get("slack", {})
        webhook_url = slack_config.get("webhook_url")

        if not webhook_url:
            logger.warning("Slack webhook URL not configured")
            return False

        try:
            # Format message for Slack
            slack_message = {
                "text": f"🚨 Log Monitor Alert: {alert_type.upper()}",
                "blocks": [
                    {
                        "type": "header",
                        "text": {
                            "type": "plain_text",
                            "text": f"🚨 {alert_type.upper()} Alert",
                        },
                    },
                    {
                        "type": "section",
                        "text": {"type": "mrkdwn", "text": f"```{message}```"},
                    },
                ],
            }

            response = requests.post(webhook_url, json=slack_message, timeout=10)
            response.raise_for_status()

            logger.info(f"Slack alert sent for {alert_type}")
            return True

        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")
            return False

    def _is_rate_limited(self, alert_type: str) -> bool:
        """Check if alerts are rate limited."""
        if not self.rate_limiting.get("enabled", True):
            return False

        cooldown_minutes = self.rate_limiting.get("cooldown_minutes", 15)

        # Check if alert was sent recently
        if self.db.check_recent_alert(alert_type, cooldown_minutes):
            return True

        # Check max alerts per hour
        max_per_hour = self.rate_limiting.get("max_alerts_per_hour", 10)
        recent_alerts = self.db.get_recent_alerts(hours=1)
        alert_count = len(
            [a for a in recent_alerts if a.get("alert_type") == alert_type]
        )

        return alert_count >= max_per_hour
