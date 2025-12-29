"""
Database module for storing log history and alerts.
Uses SQLite for simplicity and portability.
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class Database:
    """Handles all database operations for log monitoring."""
    
    def __init__(self, db_path: str):
        """Initialize database connection and create tables if needed."""
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """Create tables if they don't exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Log entries table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS log_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                level TEXT NOT NULL,
                message TEXT NOT NULL,
                source_file TEXT,
                line_number INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Error groups table (for grouping similar errors)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS error_groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                error_pattern TEXT NOT NULL,
                level TEXT NOT NULL,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                count INTEGER DEFAULT 1,
                resolved INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Alerts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_type TEXT NOT NULL,
                message TEXT NOT NULL,
                level TEXT NOT NULL,
                count INTEGER NOT NULL,
                sent_at TEXT DEFAULT CURRENT_TIMESTAMP,
                channel TEXT
            )
        """)
        
        # Create indexes for better query performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_log_timestamp 
            ON log_entries(timestamp)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_log_level 
            ON log_entries(level)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_error_pattern 
            ON error_groups(error_pattern)
        """)
        
        conn.commit()
        conn.close()
        logger.info(f"Database initialized at {self.db_path}")
    
    def insert_log_entry(self, timestamp: str, level: str, message: str, 
                        source_file: Optional[str] = None, 
                        line_number: Optional[int] = None) -> int:
        """Insert a single log entry into the database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO log_entries (timestamp, level, message, source_file, line_number)
            VALUES (?, ?, ?, ?, ?)
        """, (timestamp, level, message, source_file, line_number))
        
        entry_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return entry_id
    
    def insert_error_group(self, error_pattern: str, level: str, 
                          first_seen: str, last_seen: str, count: int) -> int:
        """Insert or update an error group."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Check if error group already exists
        cursor.execute("""
            SELECT id, count FROM error_groups 
            WHERE error_pattern = ? AND level = ? AND resolved = 0
        """, (error_pattern, level))
        
        existing = cursor.fetchone()
        
        if existing:
            # Update existing group
            group_id, old_count = existing
            cursor.execute("""
                UPDATE error_groups 
                SET last_seen = ?, count = ?
                WHERE id = ?
            """, (last_seen, old_count + count, group_id))
            conn.commit()
            conn.close()
            return group_id
        else:
            # Insert new group
            cursor.execute("""
                INSERT INTO error_groups (error_pattern, level, first_seen, last_seen, count)
                VALUES (?, ?, ?, ?, ?)
            """, (error_pattern, level, first_seen, last_seen, count))
            group_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return group_id
    
    def insert_alert(self, alert_type: str, message: str, level: str, 
                    count: int, channel: Optional[str] = None) -> int:
        """Record that an alert was sent."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO alerts (alert_type, message, level, count, channel)
            VALUES (?, ?, ?, ?, ?)
        """, (alert_type, message, level, count, channel))
        
        alert_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return alert_id
    
    def get_recent_alerts(self, hours: int = 24) -> List[Dict]:
        """Get alerts from the last N hours."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM alerts 
            WHERE datetime(sent_at) > datetime('now', '-' || ? || ' hours')
            ORDER BY sent_at DESC
        """, (hours,))
        
        alerts = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return alerts
    
    def get_error_stats(self, hours: int = 24) -> Dict:
        """Get error statistics for the last N hours."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT level, COUNT(*) as count 
            FROM log_entries 
            WHERE datetime(timestamp) > datetime('now', '-' || ? || ' hours')
            GROUP BY level
        """, (hours,))
        
        stats = {row[0]: row[1] for row in cursor.fetchall()}
        conn.close()
        return stats
    
    def get_top_errors(self, limit: int = 10) -> List[Dict]:
        """Get top error patterns by count."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM error_groups 
            WHERE resolved = 0
            ORDER BY count DESC 
            LIMIT ?
        """, (limit,))
        
        errors = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return errors
    
    def check_recent_alert(self, alert_type: str, minutes: int) -> bool:
        """Check if an alert of this type was sent recently (for rate limiting)."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT COUNT(*) FROM alerts 
            WHERE alert_type = ? 
            AND datetime(sent_at) > datetime('now', '-' || ? || ' minutes')
        """, (alert_type, minutes))
        
        count = cursor.fetchone()[0]
        conn.close()
        return count > 0
    
    def _get_connection(self):
        """Get a database connection (for dashboard use)."""
        return sqlite3.connect(self.db_path)

