"""Quick test to verify all imports work correctly."""

try:
    from app.parser import LogParser
    from app.analyzer import LogAnalyzer
    from app.database import Database
    from app.alerts import AlertSystem
    from app.scheduler import Scheduler

    print("All imports successful!")
    print("Project structure is correct!")
except ImportError as e:
    print(f"✗ Import error: {e}")
    exit(1)
