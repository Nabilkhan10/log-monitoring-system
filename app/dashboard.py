"""
Flask dashboard for visualizing log monitoring data.
"""

from flask import Flask, render_template, jsonify, request, session, redirect, url_for
from functools import wraps
import json
import os
import sqlite3
from datetime import datetime, timedelta
from app.database import Database
import logging

logger = logging.getLogger(__name__)

# Get the project root directory (parent of 'app' directory)
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
template_dir = os.path.join(project_root, "templates")

app = Flask(__name__, template_folder=template_dir)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

# Global database instance (will be initialized)
db = None


def init_dashboard(config_path: str = "config/settings.json"):
    """Initialize dashboard with configuration."""
    global db

    try:
        with open(config_path, "r") as f:
            config = json.load(f)

        db_path = config.get("database", {}).get("path", "data/log_monitor.db")
        db = Database(db_path)

        # Update app config with dashboard settings
        dashboard_config = config.get("dashboard", {})
        app.config["DASHBOARD_USERNAME"] = dashboard_config.get("username", "admin")
        app.config["DASHBOARD_PASSWORD"] = dashboard_config.get("password", "admin")
        app.config["DASHBOARD_ENABLED"] = dashboard_config.get("enabled", True)

        logger.info("Dashboard initialized")
        return app
    except Exception as e:
        logger.error(f"Failed to initialize dashboard: {e}")
        raise


def login_required(f):
    """Decorator to require login for routes."""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not app.config.get("DASHBOARD_ENABLED", True):
            return f()

        if "logged_in" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorated_function


@app.route("/")
@login_required
def index():
    """Main dashboard page."""
    return render_template("dashboard.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """Login page."""
    if not app.config.get("DASHBOARD_ENABLED", True):
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if (
            username == app.config["DASHBOARD_USERNAME"]
            and password == app.config["DASHBOARD_PASSWORD"]
        ):
            session["logged_in"] = True
            return redirect(url_for("index"))
        else:
            return render_template("login.html", error="Invalid credentials")

    return render_template("login.html")


@app.route("/logout")
def logout():
    """Logout and clear session."""
    session.pop("logged_in", None)
    return redirect(url_for("login"))


@app.route("/api/stats")
@login_required
def api_stats():
    """Get overall statistics."""
    try:
        # Get stats for last 24 hours
        stats = db.get_error_stats(hours=24)

        # Get total counts
        conn = db._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM log_entries")
        total_entries = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM error_groups WHERE resolved = 0")
        active_errors = cursor.fetchone()[0]

        cursor.execute(
            """
            SELECT COUNT(*) FROM alerts 
            WHERE datetime(sent_at) > datetime('now', '-24 hours')
        """
        )
        recent_alerts = cursor.fetchone()[0]

        conn.close()

        return jsonify(
            {
                "success": True,
                "stats": {
                    "total_entries": total_entries,
                    "active_errors": active_errors,
                    "recent_alerts": recent_alerts,
                    "errors_24h": stats.get("ERROR", 0),
                    "warnings_24h": stats.get("WARNING", 0),
                    "info_24h": stats.get("INFO", 0),
                    "critical_24h": stats.get("CRITICAL", 0),
                },
            }
        )
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/errors-by-day")
@login_required
def api_errors_by_day():
    """Get error counts by day for the last 7 days."""
    try:
        conn = db._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT DATE(timestamp) as date, level, COUNT(*) as count
            FROM log_entries
            WHERE datetime(timestamp) > datetime('now', '-7 days')
            GROUP BY DATE(timestamp), level
            ORDER BY date ASC
        """
        )

        results = cursor.fetchall()
        conn.close()

        # Organize by date
        by_date = {}
        for date, level, count in results:
            if date not in by_date:
                by_date[date] = {"ERROR": 0, "WARNING": 0, "CRITICAL": 0, "INFO": 0}
            by_date[date][level] = count

        # Format for Chart.js
        dates = sorted(by_date.keys())
        errors = [by_date.get(d, {}).get("ERROR", 0) for d in dates]
        warnings = [by_date.get(d, {}).get("WARNING", 0) for d in dates]
        criticals = [by_date.get(d, {}).get("CRITICAL", 0) for d in dates]

        return jsonify(
            {
                "success": True,
                "data": {
                    "labels": dates,
                    "datasets": [
                        {
                            "label": "Errors",
                            "data": errors,
                            "backgroundColor": "rgba(239, 68, 68, 0.5)",
                            "borderColor": "rgba(239, 68, 68, 1)",
                            "borderWidth": 1,
                        },
                        {
                            "label": "Warnings",
                            "data": warnings,
                            "backgroundColor": "rgba(251, 191, 36, 0.5)",
                            "borderColor": "rgba(251, 191, 36, 1)",
                            "borderWidth": 1,
                        },
                        {
                            "label": "Critical",
                            "data": criticals,
                            "backgroundColor": "rgba(220, 38, 38, 0.5)",
                            "borderColor": "rgba(220, 38, 38, 1)",
                            "borderWidth": 1,
                        },
                    ],
                },
            }
        )
    except Exception as e:
        logger.error(f"Error getting errors by day: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/top-errors")
@login_required
def api_top_errors():
    """Get top error patterns."""
    try:
        limit = request.args.get("limit", 10, type=int)
        errors = db.get_top_errors(limit=limit)

        return jsonify({"success": True, "data": errors})
    except Exception as e:
        logger.error(f"Error getting top errors: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/recent-alerts")
@login_required
def api_recent_alerts():
    """Get recent alerts."""
    try:
        hours = request.args.get("hours", 24, type=int)
        alerts = db.get_recent_alerts(hours=hours)

        return jsonify({"success": True, "data": alerts})
    except Exception as e:
        logger.error(f"Error getting recent alerts: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/search")
@login_required
def api_search():
    """Search log entries."""
    try:
        query = request.args.get("q", "")
        level = request.args.get("level", "")
        limit = request.args.get("limit", 100, type=int)

        if not query and not level:
            return jsonify({"success": False, "error": "Query or level required"}), 400

        conn = db._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        sql = "SELECT * FROM log_entries WHERE 1=1"
        params = []

        if query:
            sql += " AND message LIKE ?"
            params.append(f"%{query}%")

        if level:
            sql += " AND level = ?"
            params.append(level.upper())

        sql += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        cursor.execute(sql, params)
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return jsonify({"success": True, "data": results, "count": len(results)})
    except Exception as e:
        logger.error(f"Error searching logs: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


def run_dashboard(host="0.0.0.0", port=5000, debug=False):
    """Run the Flask dashboard server."""
    app.run(host=host, port=port, debug=debug)
