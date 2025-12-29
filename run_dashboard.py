"""
Simple script to run the dashboard.
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.dashboard import init_dashboard, run_dashboard

if __name__ == "__main__":
    config_path = "config/settings.json"
    
    print("Initializing dashboard...")
    app = init_dashboard(config_path)
    
    import json
    with open(config_path, "r") as f:
        config = json.load(f)
    dashboard_config = config.get("dashboard", {})
    
    host = dashboard_config.get("host", "0.0.0.0")
    port = dashboard_config.get("port", 5000)
    
    print(f"\n🚀 Dashboard starting...")
    print(f"📍 Access at: http://localhost:{port}")
    print(f"👤 Default credentials: admin / admin")
    print(f"\nPress Ctrl+C to stop\n")
    
    run_dashboard(host=host, port=port, debug=False)

