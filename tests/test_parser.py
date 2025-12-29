"""
Tests for log parser module.
"""

import pytest
import os
import tempfile
from app.parser import LogParser


class TestLogParser:
    """Test cases for LogParser."""

    def test_parse_standard_log(self):
        """Test parsing standard log format."""
        # Create temporary log file
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
            f.write("2025-01-04 13:45:22 INFO Application started\n")
            f.write("2025-01-04 13:46:14 ERROR User not found ID=2231\n")
            f.write("2025-01-04 13:47:01 WARNING High memory usage\n")
            temp_file = f.name

        try:
            parser = LogParser(temp_file)
            entries = parser.read_all_lines()

            assert len(entries) == 3
            assert entries[0]['level'] == 'INFO'
            assert entries[1]['level'] == 'ERROR'
            assert entries[2]['level'] == 'WARNING'
            assert 'Application started' in entries[0]['message']
        finally:
            os.unlink(temp_file)

    def test_parse_error_detection(self):
        """Test that errors are correctly identified."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
            f.write("2025-01-04 13:45:22 ERROR Database connection failed\n")
            f.write("2025-01-04 13:46:14 CRITICAL System failure\n")
            temp_file = f.name

        try:
            parser = LogParser(temp_file)
            entries = parser.read_all_lines()

            assert len(entries) == 2
            assert entries[0]['level'] == 'ERROR'
            assert entries[1]['level'] == 'CRITICAL'
        finally:
            os.unlink(temp_file)

    def test_parse_missing_file(self):
        """Test handling of missing log file."""
        parser = LogParser("nonexistent.log")
        entries = parser.read_new_lines()
        assert len(entries) == 0

    def test_incremental_reading(self):
        """Test that read_new_lines only reads new content."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
            f.write("2025-01-04 13:45:22 INFO First entry\n")
            temp_file = f.name

        try:
            parser = LogParser(temp_file)
            entries1 = parser.read_new_lines()
            assert len(entries1) == 1

            # Add more content
            with open(temp_file, 'a') as f:
                f.write("2025-01-04 13:46:00 ERROR New error\n")

            entries2 = parser.read_new_lines()
            assert len(entries2) == 1
            assert entries2[0]['level'] == 'ERROR'
        finally:
            os.unlink(temp_file)

