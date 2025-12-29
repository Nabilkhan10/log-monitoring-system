"""
Analyzer module for detecting errors, patterns, and threshold violations.
"""

import re
from typing import List, Dict, Set
from datetime import datetime, timedelta
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


class LogAnalyzer:
    """Analyzes parsed log entries to detect issues and patterns."""

    def __init__(self, config: Dict):
        """Initialize analyzer with configuration."""
        self.config = config
        self.error_keywords = [kw.upper() for kw in config.get("error_keywords", [])]
        self.warning_keywords = [
            kw.upper() for kw in config.get("warning_keywords", [])
        ]
        self.http_error_codes = config.get("http_error_codes", [500, 502, 503, 504])
        self.error_threshold = config.get("thresholds", {}).get("error", 5)
        self.warning_threshold = config.get("thresholds", {}).get("warning", 10)
        self.time_window_minutes = config.get("time_window_minutes", 5)

    def analyze_logs(self, log_entries: List[Dict]) -> Dict:
        """
        Analyze a list of log entries and return analysis results.

        Returns:
            {
                'errors': [...],
                'warnings': [...],
                'error_groups': {...},
                'thresholds_exceeded': {...},
                'stats': {...}
            }
        """
        if not log_entries:
            return {
                "errors": [],
                "warnings": [],
                "error_groups": {},
                "thresholds_exceeded": {},
                "stats": {},
            }

        errors = []
        warnings = []
        error_groups = defaultdict(list)

        # Filter entries by time window
        cutoff_time = datetime.now() - timedelta(minutes=self.time_window_minutes)

        for entry in log_entries:
            # Parse timestamp
            try:
                entry_time = datetime.fromisoformat(
                    entry.get("timestamp", "").replace("Z", "+00:00")
                )
            except:
                entry_time = datetime.now()

            # Skip entries outside time window
            if entry_time < cutoff_time:
                continue

            level = entry.get("level", "").upper()
            message = entry.get("message", "")

            # Classify entry
            is_error = self._is_error(level, message)
            is_warning = self._is_warning(level, message)

            if is_error:
                errors.append(entry)
                # Group similar errors
                pattern = self._extract_error_pattern(message)
                error_groups[pattern].append(entry)
            elif is_warning:
                warnings.append(entry)

        # Count errors and warnings
        error_count = len(errors)
        warning_count = len(warnings)

        # Check thresholds
        thresholds_exceeded = {}
        if error_count >= self.error_threshold:
            thresholds_exceeded["error"] = {
                "count": error_count,
                "threshold": self.error_threshold,
                "groups": self._summarize_error_groups(error_groups),
            }

        if warning_count >= self.warning_threshold:
            thresholds_exceeded["warning"] = {
                "count": warning_count,
                "threshold": self.warning_threshold,
            }

        # Calculate statistics
        stats = {
            "total_entries": len(log_entries),
            "error_count": error_count,
            "warning_count": warning_count,
            "info_count": len(
                [e for e in log_entries if e.get("level", "").upper() == "INFO"]
            ),
            "time_window_minutes": self.time_window_minutes,
        }

        return {
            "errors": errors,
            "warnings": warnings,
            "error_groups": dict(error_groups),
            "thresholds_exceeded": thresholds_exceeded,
            "stats": stats,
        }

    def _is_error(self, level: str, message: str) -> bool:
        """Check if an entry is an error."""
        # Check level
        if level in ["ERROR", "CRITICAL", "FATAL"]:
            return True

        # Check keywords
        message_upper = message.upper()
        for keyword in self.error_keywords:
            if keyword in message_upper:
                return True

        # Check HTTP error codes
        http_codes = re.findall(r"\b(\d{3})\b", message)
        for code in http_codes:
            if int(code) in self.http_error_codes:
                return True

        return False

    def _is_warning(self, level: str, message: str) -> bool:
        """Check if an entry is a warning."""
        if level in ["WARNING", "WARN"]:
            return True

        message_upper = message.upper()
        for keyword in self.warning_keywords:
            if keyword in message_upper:
                return True

        return False

    def _extract_error_pattern(self, message: str) -> str:
        """
        Extract a normalized error pattern from a message.
        This groups similar errors together (e.g., "User not found ID=123" and "User not found ID=456").
        """
        # Remove variable parts (numbers, IDs, etc.)
        pattern = message

        # Replace numbers with placeholders
        pattern = re.sub(r"\b\d+\b", "N", pattern)

        # Replace UUIDs
        pattern = re.sub(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            "UUID",
            pattern,
            flags=re.IGNORECASE,
        )

        # Replace email addresses
        pattern = re.sub(r"\b[\w\.-]+@[\w\.-]+\.\w+\b", "EMAIL", pattern)

        # Replace URLs
        pattern = re.sub(r"https?://\S+", "URL", pattern)

        # Normalize whitespace
        pattern = " ".join(pattern.split())

        return pattern[:200]  # Limit length

    def _summarize_error_groups(
        self, error_groups: Dict[str, List[Dict]]
    ) -> List[Dict]:
        """Summarize error groups for alerting."""
        summaries = []

        for pattern, entries in error_groups.items():
            if entries:
                timestamps = [e.get("timestamp", "") for e in entries]
                first_seen = min(timestamps) if timestamps else ""
                last_seen = max(timestamps) if timestamps else ""

                summaries.append(
                    {
                        "pattern": pattern,
                        "count": len(entries),
                        "first_seen": first_seen,
                        "last_seen": last_seen,
                        "sample_message": entries[0].get("message", "")[:100],
                    }
                )

        # Sort by count (descending)
        summaries.sort(key=lambda x: x["count"], reverse=True)

        return summaries
