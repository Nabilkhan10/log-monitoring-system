"""
Log parser module for reading and parsing log files.
Handles various log formats and large files efficiently.
"""

import re
import os
from typing import List, Dict, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class LogParser:
    """Parses log files and extracts structured information."""
    
    # Common log patterns
    PATTERNS = {
        'standard': re.compile(
            r'(?P<timestamp>\d{4}-\d{2}-\d{2}[\sT]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?)\s+'
            r'(?P<level>\w+)\s+'
            r'(?P<message>.*)'
        ),
        'apache': re.compile(
            r'\[(?P<timestamp>[^\]]+)\]\s+'
            r'\[(?P<level>\w+)\]\s+'
            r'(?P<message>.*)'
        ),
        'nginx': re.compile(
            r'(?P<remote_addr>\S+)\s+'
            r'(?P<remote_user>\S+)\s+'
            r'\[(?P<timestamp>[^\]]+)\]\s+'
            r'"(?P<method>\S+)\s+(?P<path>\S+)\s+(?P<protocol>\S+)"\s+'
            r'(?P<status>\d+)\s+'
            r'(?P<body_bytes_sent>\S+)\s+'
            r'"(?P<http_referer>[^"]*)"\s+'
            r'"(?P<http_user_agent>[^"]*)"'
        ),
        'json': re.compile(
            r'\{.*?"timestamp":\s*"(?P<timestamp>[^"]+)".*?'
            r'"level":\s*"(?P<level>[^"]+)".*?'
            r'"message":\s*"(?P<message>[^"]+)".*?\}'
        )
    }
    
    def __init__(self, log_file_path: str):
        """Initialize parser with a log file path."""
        self.log_file_path = log_file_path
        self.last_position = 0
        self._detect_format()
    
    def _detect_format(self):
        """Auto-detect log format based on first few lines."""
        if not os.path.exists(self.log_file_path):
            self.format = 'standard'
            return
        
        try:
            with open(self.log_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                first_lines = [f.readline() for _ in range(5)]
            
            for line in first_lines:
                if line.strip():
                    # Check for JSON format
                    if line.strip().startswith('{'):
                        self.format = 'json'
                        return
                    # Check for Apache format
                    if '[' in line and ']' in line and line.count('[') >= 2:
                        self.format = 'apache'
                        return
                    # Check for Nginx format
                    if re.match(r'^\S+\s+\S+\s+\[', line):
                        self.format = 'nginx'
                        return
                    # Default to standard
                    self.format = 'standard'
                    return
        except Exception as e:
            logger.warning(f"Could not detect format, using standard: {e}")
            self.format = 'standard'
    
    def parse_line(self, line: str) -> Optional[Dict]:
        """Parse a single log line and return structured data."""
        if not line.strip():
            return None
        
        pattern = self.PATTERNS.get(self.format, self.PATTERNS['standard'])
        match = pattern.match(line.strip())
        
        if match:
            data = match.groupdict()
            
            # For nginx format, extract status code as level
            if self.format == 'nginx':
                status = int(data.get('status', 200))
                if status >= 500:
                    data['level'] = 'ERROR'
                elif status >= 400:
                    data['level'] = 'WARNING'
                else:
                    data['level'] = 'INFO'
                data['message'] = f"{data.get('method')} {data.get('path')} - {status}"
            
            # Normalize timestamp
            if 'timestamp' in data:
                data['timestamp'] = self._normalize_timestamp(data['timestamp'])
            
            # Normalize level
            if 'level' in data:
                data['level'] = data['level'].upper()
            
            return data
        
        # Fallback: try to extract at least level and message
        return self._parse_fallback(line)
    
    def _normalize_timestamp(self, timestamp_str: str) -> str:
        """Normalize timestamp to ISO format."""
        # Try various timestamp formats
        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%dT%H:%M:%S.%f',
            '%d/%b/%Y:%H:%M:%S',
            '%Y-%m-%d %H:%M:%S.%f'
        ]
        
        for fmt in formats:
            try:
                dt = datetime.strptime(timestamp_str.split('.')[0].split('+')[0].split('Z')[0], fmt)
                return dt.isoformat()
            except:
                continue
        
        # If all fail, return as-is
        return timestamp_str
    
    def _parse_fallback(self, line: str) -> Optional[Dict]:
        """Fallback parser for unrecognized formats."""
        # Try to find ERROR, WARNING, INFO, etc.
        level_match = re.search(r'\b(ERROR|WARNING|WARN|INFO|DEBUG|CRITICAL|FATAL)\b', line, re.IGNORECASE)
        level = level_match.group(1).upper() if level_match else 'INFO'
        
        # Try to find timestamp
        timestamp_match = re.search(r'\d{4}-\d{2}-\d{2}[\sT]\d{2}:\d{2}:\d{2}', line)
        timestamp = timestamp_match.group(0) if timestamp_match else datetime.now().isoformat()
        
        return {
            'timestamp': timestamp,
            'level': level,
            'message': line.strip()
        }
    
    def read_new_lines(self) -> List[Dict]:
        """Read only new lines since last read (for tailing logs)."""
        if not os.path.exists(self.log_file_path):
            logger.warning(f"Log file not found: {self.log_file_path}")
            return []
        
        parsed_lines = []
        
        try:
            with open(self.log_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                # Seek to last position
                f.seek(self.last_position)
                
                # Read new lines
                new_lines = f.readlines()
                self.last_position = f.tell()
                
                # Parse each line
                for line in new_lines:
                    parsed = self.parse_line(line)
                    if parsed:
                        parsed_lines.append(parsed)
        
        except Exception as e:
            logger.error(f"Error reading log file {self.log_file_path}: {e}")
        
        return parsed_lines
    
    def read_all_lines(self) -> List[Dict]:
        """Read all lines from the log file (for initial scan)."""
        if not os.path.exists(self.log_file_path):
            logger.warning(f"Log file not found: {self.log_file_path}")
            return []
        
        parsed_lines = []
        
        try:
            with open(self.log_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    parsed = self.parse_line(line)
                    if parsed:
                        parsed_lines.append(parsed)
            
            # Update last position
            self.last_position = os.path.getsize(self.log_file_path)
        
        except Exception as e:
            logger.error(f"Error reading log file {self.log_file_path}: {e}")
        
        return parsed_lines
    
    def reset_position(self):
        """Reset file position (useful for re-reading from start)."""
        self.last_position = 0

