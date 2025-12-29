# 🚨 Log & Error Monitoring + Alerting Tool

A Python-based automated log monitoring system that scans application logs, detects errors, groups patterns, and sends alerts via email/Slack when thresholds are exceeded.

## 🎯 What Problem Does This Solve?

Companies generate logs everywhere — web servers, backend applications, cron jobs, etc. Engineers often miss critical issues unless they constantly monitor logs manually. This tool automates that process by:

- ✅ Automatically scanning log files
- ✅ Detecting error patterns and trends
- ✅ Grouping similar errors together
- ✅ Sending real-time alerts (email/Slack)
- ✅ Maintaining historical data for analysis
- ✅ Configurable thresholds and rules

## 🏗 Architecture

```
/log_monitor
 ┣ config/
 ┃ ┗ settings.json          # Configuration file
 ┣ logs/
 ┃ ┗ app.log                # Example log file
 ┣ data/
 ┃ ┗ log_monitor.db         # SQLite database (auto-created)
 ┣ templates/
 ┃ ┣ base.html              # Base HTML template
 ┃ ┣ dashboard.html         # Dashboard page
 ┃ ┗ login.html             # Login page
 ┣ app/
 ┃ ┣ parser.py              # Log file parser
 ┃ ┣ analyzer.py            # Error detection & analysis
 ┃ ┣ alerts.py              # Email/Slack alerting
 ┃ ┣ database.py            # Database operations
 ┃ ┣ scheduler.py           # Task scheduling
 ┃ ┣ dashboard.py           # Flask web dashboard
 ┃ ┗ __init__.py
 ┣ main.py                  # Main entry point
 ┗ run_dashboard.py         # Dashboard launcher
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Settings

Edit `config/settings.json`:

```json
{
  "log_files": ["logs/app.log"],
  "error_keywords": ["ERROR", "CRITICAL", "FAILED"],
  "warning_keywords": ["WARN", "WARNING"],
  "thresholds": {
    "error": 5,
    "warning": 10
  },
  "scan_interval_minutes": 5,
  "alerts": {
    "email": {
      "enabled": false,
      "smtp_server": "smtp.gmail.com",
      "smtp_port": 587,
      "smtp_username": "your_email@gmail.com",
      "smtp_password": "your_app_password",
      "from_email": "your_email@gmail.com",
      "to_emails": ["team@example.com"]
    },
    "slack": {
      "enabled": false,
      "webhook_url": "https://hooks.slack.com/services/YOUR/WEBHOOK/URL"
    }
  }
}
```

### 3. Run the Monitor

**Single scan (for testing):**
```bash
python main.py --once
```

**Continuous monitoring:**
```bash
python main.py
```

**Web Dashboard:**
```bash
python main.py --dashboard
# or
python run_dashboard.py
```

Then open http://localhost:5000 in your browser (default credentials: admin/admin)

## 📋 Features

### ✅ Log File Reader
- Supports multiple log formats (standard, Apache, Nginx, JSON)
- Handles large files efficiently
- Tails logs for new entries (incremental reading)
- Auto-detects log format

### ✅ Error Detection Rules
- Configurable error/warning keywords
- HTTP status code detection (500, 403, 404, etc.)
- Pattern-based error grouping
- Threshold-based alerting

### ✅ Alert System
- **Email alerts** via SMTP
- **Slack webhooks** for team notifications
- Rate limiting to prevent spam
- Detailed alert messages with context

### ✅ Database Storage
- SQLite database for history
- Stores log entries, error groups, and alerts
- Queryable for analytics and dashboards

### ✅ Scheduler
- Automatic scanning at configurable intervals
- Background process support
- Graceful shutdown handling

## 🔧 Configuration

### Log Files
Add paths to log files you want to monitor:
```json
"log_files": [
  "logs/app.log",
  "/var/log/nginx/access.log",
  "/var/log/apache2/error.log"
]
```

### Error Detection
Customize what counts as an error:
```json
"error_keywords": ["ERROR", "CRITICAL", "FAILED", "FATAL"],
"warning_keywords": ["WARN", "WARNING"],
"http_error_codes": [500, 502, 503, 504, 403, 404]
```

### Thresholds
Set when alerts should trigger:
```json
"thresholds": {
  "error": 5,      # Alert after 5 errors
  "warning": 10    # Alert after 10 warnings
},
"time_window_minutes": 5  # Within 5 minutes
```

### Rate Limiting
Prevent alert spam:
```json
"rate_limiting": {
  "enabled": true,
  "max_alerts_per_hour": 10,
  "cooldown_minutes": 15
}
```

## 📊 Example Output

```
2025-01-04 13:45:22 - INFO - Starting log scan...
2025-01-04 13:45:22 - INFO - Read 15 new entries from logs/app.log
2025-01-04 13:45:22 - WARNING - Error threshold exceeded: 6 errors
2025-01-04 13:45:22 - INFO - Email alert sent for error
2025-01-04 13:45:22 - INFO - Scan complete - Errors: 6, Warnings: 2, Total: 15
```

## 🧪 Testing

### Unit Tests

Run the test suite with pytest:

```bash
# Install test dependencies
pip install -r requirements.txt

# Run all tests
pytest

# Run with coverage report
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_parser.py -v
```

The test suite includes:
- ✅ Log parser tests (format detection, parsing, incremental reading)
- ✅ Analyzer tests (error detection, threshold checking, pattern grouping)
- ✅ Database tests (CRUD operations, error grouping, statistics)

### Manual Testing

1. **Test with example logs:**
   ```bash
   python generate_test_logs.py
   python main.py --once
   ```

2. **Add your own test logs:**
   Edit `logs/app.log` or add new log files to `config/settings.json`

3. **Test alerts:**
   - Configure email/Slack in `config/settings.json`
   - Generate errors in your log file
   - Watch for alerts when thresholds are exceeded

## 🚀 Deployment

### As a Background Process

**Linux (systemd):**
```bash
# Create service file: /etc/systemd/system/log-monitor.service
[Unit]
Description=Log Monitor Service
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/log-monitor
ExecStart=/usr/bin/python3 /path/to/log-monitor/main.py
Restart=always

[Install]
WantedBy=multi-user.target

# Enable and start
sudo systemctl enable log-monitor
sudo systemctl start log-monitor
```

**Windows (Task Scheduler):**
- Create a scheduled task to run `python main.py` at startup
- Or use `pythonw.exe` to run without a console window

**Using PM2 (Node.js process manager):**
```bash
pm2 start main.py --name log-monitor --interpreter python3
pm2 save
pm2 startup
```

### Docker (Coming Soon)
Docker support will be added in a future update.

## 🌐 Web Dashboard

The dashboard provides a beautiful web interface to visualize your log data:

### Features:
- 📊 **Real-time Statistics** - Total entries, active errors, warnings, alerts
- 📈 **Charts** - Errors by day (last 7 days) with Chart.js
- 🔍 **Top Error Patterns** - Most common errors grouped by pattern
- 🚨 **Recent Alerts** - History of all alerts sent
- 🔎 **Search** - Search log entries by message or level
- 🔐 **Authentication** - Simple login protection

### Access:
1. Start the dashboard: `python main.py --dashboard`
2. Open http://localhost:5000
3. Login with credentials from `config/settings.json` (default: admin/admin)

### Dashboard Configuration:
Edit `config/settings.json`:
```json
"dashboard": {
  "enabled": true,
  "host": "0.0.0.0",
  "port": 5000,
  "username": "admin",
  "password": "admin"
}
```

## 📈 Future Enhancements

- [x] Flask web dashboard with charts ✅
- [x] Authentication for dashboard ✅
- [x] Unit tests (pytest) ✅
- [ ] Docker support
- [ ] Retry logic for failed alerts
- [ ] Support for remote log files (SSH, S3)
- [ ] Machine learning for anomaly detection
- [ ] Integration with Grafana/Prometheus

## 🛠 Tech Stack

- **Python 3.7+**
- **SQLite** - Database
- **schedule** - Task scheduling
- **requests** - HTTP/Slack webhooks
- **smtplib** - Email alerts (built-in)
- **re** - Pattern matching (built-in)

## 📝 Resume Bullets

> Built an automated Python-based log monitoring system that parses server logs, detects error trends, and triggers email/Slack alerts based on configurable thresholds, reducing time-to-detection for critical failures.

> Designed and implemented a modular log analysis tool with SQLite backend to store error history, group similar errors, and provide queryable analytics for troubleshooting.

> Implemented scheduling, rate-limited alerting, and exception handling to ensure reliability in a production-like environment.

## 📄 License

MIT License - feel free to use this project for your portfolio!

## 🤝 Contributing

This is a portfolio project, but suggestions and improvements are welcome!

---

**Built with ❤️ for demonstrating real-world engineering skills**

