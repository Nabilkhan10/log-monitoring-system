"""
Tests for log analyzer module.
"""

import pytest
from datetime import datetime, timedelta
from app.analyzer import LogAnalyzer


class TestLogAnalyzer:
    """Test cases for LogAnalyzer."""

    @pytest.fixture
    def config(self):
        """Default configuration for tests."""
        return {
            "error_keywords": ["ERROR", "CRITICAL", "FAILED"],
            "warning_keywords": ["WARN", "WARNING"],
            "http_error_codes": [500, 502, 503, 504],
            "thresholds": {
                "error": 5,
                "warning": 10
            },
            "time_window_minutes": 5
        }

    @pytest.fixture
    def analyzer(self, config):
        """Create analyzer instance."""
        return LogAnalyzer(config)

    def test_detect_errors(self, analyzer):
        """Test error detection."""
        assert analyzer._is_error("ERROR", "Something went wrong")
        assert analyzer._is_error("CRITICAL", "System failure")
        assert analyzer._is_error("INFO", "ERROR in message")
        assert not analyzer._is_error("INFO", "Everything is fine")

    def test_detect_warnings(self, analyzer):
        """Test warning detection."""
        assert analyzer._is_warning("WARNING", "High memory usage")
        assert analyzer._is_warning("WARN", "Retry needed")
        assert analyzer._is_warning("INFO", "WARNING: something")
        assert not analyzer._is_warning("INFO", "Normal operation")

    def test_http_error_detection(self, analyzer):
        """Test HTTP error code detection."""
        assert analyzer._is_error("INFO", "HTTP 500 Internal Server Error")
        assert analyzer._is_error("INFO", "Status code 502")
        assert not analyzer._is_error("INFO", "HTTP 200 OK")

    def test_threshold_exceeded(self, analyzer):
        """Test threshold detection."""
        # Create entries with recent timestamps
        now = datetime.now()
        entries = []
        for i in range(6):
            entry = {
                "timestamp": (now - timedelta(minutes=i)).isoformat(),
                "level": "ERROR",
                "message": f"Error {i}"
            }
            entries.append(entry)

        result = analyzer.analyze_logs(entries)

        assert "error" in result["thresholds_exceeded"]
        assert result["thresholds_exceeded"]["error"]["count"] == 6
        assert result["stats"]["error_count"] == 6

    def test_error_grouping(self, analyzer):
        """Test that similar errors are grouped."""
        now = datetime.now()
        entries = [
            {
                "timestamp": now.isoformat(),
                "level": "ERROR",
                "message": "User not found ID=123"
            },
            {
                "timestamp": now.isoformat(),
                "level": "ERROR",
                "message": "User not found ID=456"
            }
        ]

        result = analyzer.analyze_logs(entries)
        assert len(result["error_groups"]) == 1  # Should be grouped together

    def test_time_window_filtering(self, analyzer):
        """Test that old entries are filtered out."""
        old_time = datetime.now() - timedelta(hours=1)
        recent_time = datetime.now() - timedelta(minutes=2)

        entries = [
            {
                "timestamp": old_time.isoformat(),
                "level": "ERROR",
                "message": "Old error"
            },
            {
                "timestamp": recent_time.isoformat(),
                "level": "ERROR",
                "message": "Recent error"
            }
        ]

        result = analyzer.analyze_logs(entries)
        # Only recent error should be counted
        assert result["stats"]["error_count"] == 1

