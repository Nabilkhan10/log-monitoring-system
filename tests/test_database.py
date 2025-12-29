"""
Tests for database module.
"""

import pytest
import os
import tempfile
from app.database import Database


class TestDatabase:
    """Test cases for Database."""

    @pytest.fixture
    def db(self):
        """Create temporary database for testing."""
        fd, db_path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        db = Database(db_path)
        yield db
        os.unlink(db_path)

    def test_insert_log_entry(self, db):
        """Test inserting log entries."""
        entry_id = db.insert_log_entry(
            timestamp="2025-01-04T13:45:22",
            level="ERROR",
            message="Test error message",
            source_file="test.log"
        )
        assert entry_id > 0

    def test_insert_error_group(self, db):
        """Test inserting error groups."""
        group_id = db.insert_error_group(
            error_pattern="User not found ID=N",
            level="ERROR",
            first_seen="2025-01-04T13:45:22",
            last_seen="2025-01-04T13:46:22",
            count=5
        )
        assert group_id > 0

    def test_error_group_update(self, db):
        """Test that error groups are updated, not duplicated."""
        pattern = "Test error pattern"
        level = "ERROR"
        
        id1 = db.insert_error_group(
            error_pattern=pattern,
            level=level,
            first_seen="2025-01-04T13:45:22",
            last_seen="2025-01-04T13:45:22",
            count=3
        )
        
        id2 = db.insert_error_group(
            error_pattern=pattern,
            level=level,
            first_seen="2025-01-04T13:45:22",
            last_seen="2025-01-04T13:46:22",
            count=2
        )
        
        # Should return same ID (updated, not new)
        assert id1 == id2

    def test_get_error_stats(self, db):
        """Test getting error statistics."""
        from datetime import datetime
        
        # Insert some entries with current timestamps
        now = datetime.now().isoformat()
        db.insert_log_entry(now, "ERROR", "Error 1")
        db.insert_log_entry(now, "ERROR", "Error 2")
        db.insert_log_entry(now, "WARNING", "Warning 1")

        stats = db.get_error_stats(hours=24)
        assert stats.get("ERROR", 0) >= 2
        assert stats.get("WARNING", 0) >= 1

    def test_get_top_errors(self, db):
        """Test getting top error patterns."""
        # Insert multiple error groups
        db.insert_error_group("Pattern 1", "ERROR", "2025-01-04T13:45:22", 
                             "2025-01-04T13:45:22", 10)
        db.insert_error_group("Pattern 2", "ERROR", "2025-01-04T13:45:22", 
                             "2025-01-04T13:45:22", 5)

        top_errors = db.get_top_errors(limit=10)
        assert len(top_errors) >= 2
        # Should be sorted by count descending
        assert top_errors[0]["count"] >= top_errors[1]["count"]

    def test_insert_alert(self, db):
        """Test inserting alerts."""
        alert_id = db.insert_alert(
            alert_type="error",
            message="Test alert",
            level="ERROR",
            count=5,
            channel="email"
        )
        assert alert_id > 0

    def test_check_recent_alert(self, db):
        """Test checking for recent alerts."""
        # No recent alerts initially
        assert not db.check_recent_alert("error", 15)

        # Insert an alert
        db.insert_alert("error", "Test", "ERROR", 5, "email")

        # Should find recent alert
        assert db.check_recent_alert("error", 15)

