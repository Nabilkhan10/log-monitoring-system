"""
Scheduler module for running log monitoring at regular intervals.
"""

import schedule
import time
import logging
from typing import Callable

logger = logging.getLogger(__name__)


class Scheduler:
    """Handles scheduling of log monitoring tasks."""

    def __init__(self, scan_interval_minutes: int = 5):
        """Initialize scheduler with scan interval."""
        self.scan_interval_minutes = scan_interval_minutes
        self.job = None

    def schedule_job(self, job_function: Callable):
        """Schedule a job to run at regular intervals."""
        self.job = schedule.every(self.scan_interval_minutes).minutes.do(job_function)
        logger.info(f"Scheduled job to run every {self.scan_interval_minutes} minutes")

    def run_pending(self):
        """Run all pending scheduled jobs."""
        schedule.run_pending()

    def run_continuously(self, job_function: Callable):
        """
        Run scheduler continuously (blocking).
        This is the main loop for the monitoring service.
        """
        self.schedule_job(job_function)

        logger.info("Scheduler started. Monitoring logs...")
        logger.info(f"Scan interval: {self.scan_interval_minutes} minutes")

        try:
            while True:
                self.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user")
        except Exception as e:
            logger.error(f"Scheduler error: {e}")
            raise
