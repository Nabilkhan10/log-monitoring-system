"""
Generate test log entries with current timestamps for testing the monitor.
"""

from datetime import datetime, timedelta
import random


def generate_test_logs(filename="logs/app.log", num_entries=20):
    """Generate test log entries with recent timestamps."""

    log_entries = []
    base_time = datetime.now()

    # Mix of different log levels
    entries = [
        ("INFO", "Application started"),
        ("INFO", "Database connection established"),
        ("WARNING", "Retry in progress for request ID={}"),
        ("INFO", "Job completed successfully"),
        ("ERROR", "User not found ID={}"),
        ("ERROR", "Database connection failed"),
        ("WARNING", "High memory usage detected: {}%"),
        ("ERROR", "User not found ID={}"),
        ("CRITICAL", "System failure detected"),
        ("INFO", "Service restored"),
        ("WARNING", "API rate limit approaching: {}% used"),
        ("INFO", "Scheduled backup completed"),
    ]

    # First, add some errors to trigger threshold (within last 5 minutes)
    for i in range(6):
        timestamp = base_time - timedelta(
            minutes=random.randint(0, 5), seconds=random.randint(0, 59)
        )
        message = f"User not found ID={random.randint(2000, 3000)}"
        log_entries.append(f"{timestamp.strftime('%Y-%m-%d %H:%M:%S')} ERROR {message}")

    # Add some warnings
    for i in range(3):
        timestamp = base_time - timedelta(
            minutes=random.randint(0, 5), seconds=random.randint(0, 59)
        )
        message = f"High memory usage detected: {random.randint(80, 95)}%"
        log_entries.append(
            f"{timestamp.strftime('%Y-%m-%d %H:%M:%S')} WARNING {message}"
        )

    # Add some info entries
    for i in range(num_entries - 9):
        timestamp = base_time - timedelta(
            minutes=random.randint(0, 5), seconds=random.randint(0, 59)
        )
        level, message_template = random.choice([e for e in entries if e[0] == "INFO"])

        if "{}" in message_template:
            message = message_template.format(random.randint(1, 100))
        else:
            message = message_template

        log_entries.append(
            f"{timestamp.strftime('%Y-%m-%d %H:%M:%S')} {level} {message}"
        )

    # Sort by timestamp
    log_entries.sort()

    # Write to file
    with open(filename, "w") as f:
        f.write("\n".join(log_entries))
        f.write("\n")

    print(f"Generated {num_entries} test log entries in {filename}")
    print("Run: python main.py --once")


if __name__ == "__main__":
    generate_test_logs()
