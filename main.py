"""
Main entry point for the Log & Error Monitoring Tool.
"""

import json
import os
import sys
import logging
from pathlib import Path
from app.parser import LogParser
from app.analyzer import LogAnalyzer
from app.alerts import AlertSystem
from app.database import Database
from app.scheduler import Scheduler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("logs/monitor.log"),
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger(__name__)


class LogMonitor:
    """Main log monitoring application."""

    def __init__(self, config_path: str = "config/settings.json"):
        """Initialize the log monitor with configuration."""
        self.config = self._load_config(config_path)
        self.db = Database(self.config["database"]["path"])
        self.analyzer = LogAnalyzer(self.config)
        self.alert_system = AlertSystem(self.config, self.db)
        self.parsers = {}

        # Initialize parsers for each log file
        for log_file in self.config.get("log_files", []):
            self.parsers[log_file] = LogParser(log_file)

    def _load_config(self, config_path: str) -> dict:
        """Load configuration from JSON file."""
        try:
            with open(config_path, "r") as f:
                config = json.load(f)
            logger.info(f"Configuration loaded from {config_path}")
            return config
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {config_path}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration: {e}")
            sys.exit(1)

    def scan_logs(self):
        """Scan all configured log files and process them."""
        logger.info("Starting log scan...")

        all_entries = []

        # Read new lines from each log file
        for log_file, parser in self.parsers.items():
            try:
                entries = parser.read_new_lines()
                logger.info(f"Read {len(entries)} new entries from {log_file}")

                # Store entries in database
                for entry in entries:
                    self.db.insert_log_entry(
                        timestamp=entry.get("timestamp", ""),
                        level=entry.get("level", "INFO"),
                        message=entry.get("message", ""),
                        source_file=log_file,
                    )

                all_entries.extend(entries)

            except Exception as e:
                logger.error(f"Error processing {log_file}: {e}")

        if not all_entries:
            logger.debug("No new log entries found")
            return

        # Analyze logs
        analysis_result = self.analyzer.analyze_logs(all_entries)

        # Store error groups
        for pattern, entries in analysis_result.get("error_groups", {}).items():
            if entries:
                timestamps = [e.get("timestamp", "") for e in entries]
                first_seen = min(timestamps) if timestamps else ""
                last_seen = max(timestamps) if timestamps else ""

                self.db.insert_error_group(
                    error_pattern=pattern,
                    level="ERROR",
                    first_seen=first_seen,
                    last_seen=last_seen,
                    count=len(entries),
                )

        # Check thresholds and send alerts
        thresholds_exceeded = analysis_result.get("thresholds_exceeded", {})

        if "error" in thresholds_exceeded:
            logger.warning(
                f"Error threshold exceeded: {thresholds_exceeded['error']['count']} errors"
            )
            self.alert_system.send_alert("error", analysis_result)

        if "warning" in thresholds_exceeded:
            logger.warning(
                f"Warning threshold exceeded: {thresholds_exceeded['warning']['count']} warnings"
            )
            self.alert_system.send_alert("warning", analysis_result)

        # Log statistics
        stats = analysis_result.get("stats", {})
        logger.info(
            f"Scan complete - Errors: {stats.get('error_count', 0)}, "
            f"Warnings: {stats.get('warning_count', 0)}, "
            f"Total: {stats.get('total_entries', 0)}"
        )

    def run_once(self):
        """Run a single scan (useful for testing or manual runs)."""
        self.scan_logs()

    def run_continuously(self):
        """Run monitoring continuously with scheduled scans."""
        scan_interval = self.config.get("scan_interval_minutes", 5)
        scheduler = Scheduler(scan_interval)
        scheduler.run_continuously(self.scan_logs)


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Log & Error Monitoring Tool")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run a single scan instead of continuous monitoring",
    )
    parser.add_argument(
        "--config", default="config/settings.json", help="Path to configuration file"
    )
    parser.add_argument(
        "--dashboard",
        action="store_true",
        help="Run the web dashboard instead of monitoring",
    )

    args = parser.parse_args()

    # Create necessary directories
    os.makedirs("logs", exist_ok=True)
    os.makedirs("data", exist_ok=True)
    os.makedirs("templates", exist_ok=True)

    if args.dashboard:
        # Run dashboard
        from app.dashboard import init_dashboard, run_dashboard

        logger.info("Starting dashboard...")
        app = init_dashboard(args.config)

        # Get dashboard config
        with open(args.config, "r") as f:
            config = json.load(f)
        dashboard_config = config.get("dashboard", {})

        host = dashboard_config.get("host", "0.0.0.0")
        port = dashboard_config.get("port", 5000)

        logger.info(f"Dashboard running at http://{host}:{port}")
        run_dashboard(host=host, port=port, debug=False)
    else:
        # Initialize and run monitor
        monitor = LogMonitor(args.config)

        if args.once:
            logger.info("Running single scan...")
            monitor.run_once()
        else:
            logger.info("Starting continuous monitoring...")
            monitor.run_continuously()


if __name__ == "__main__":
    main()
