# 🌐 Dashboard Quick Start Guide

## Starting the Dashboard

### Option 1: Using main.py
```bash
python main.py --dashboard
```

### Option 2: Using run_dashboard.py
```bash
python run_dashboard.py
```

The dashboard will start on http://localhost:5000 (or the port configured in `config/settings.json`)

## Default Credentials

- **Username:** `admin`
- **Password:** `admin`

⚠️ **Change these in production!** Edit `config/settings.json`:
```json
"dashboard": {
  "username": "your_username",
  "password": "your_secure_password"
}
```

## Dashboard Features

### 📊 Statistics Cards
- **Total Log Entries** - All entries in database
- **Active Errors** - Unresolved error groups
- **Errors (24h)** - Error count in last 24 hours
- **Warnings (24h)** - Warning count in last 24 hours
- **Recent Alerts** - Alerts sent in last 24 hours

### 📈 Charts
- **Errors by Day** - Bar chart showing errors, warnings, and critical issues over the last 7 days
- Uses Chart.js for beautiful, interactive visualizations

### 🔍 Top Error Patterns
- Shows the most common error patterns
- Displays count, first seen, and last seen timestamps
- Helps identify recurring issues

### 🚨 Recent Alerts
- History of all alerts sent
- Shows alert type, level, count, and channel (email/Slack)
- Sorted by most recent first

### 🔎 Search
- Search log entries by message content
- Filter by log level (ERROR, WARNING, CRITICAL, INFO)
- Real-time search results

## API Endpoints

The dashboard exposes REST API endpoints:

- `GET /api/stats` - Overall statistics
- `GET /api/errors-by-day` - Error counts by day (last 7 days)
- `GET /api/top-errors?limit=10` - Top error patterns
- `GET /api/recent-alerts?hours=24` - Recent alerts
- `GET /api/search?q=query&level=ERROR` - Search logs

All endpoints require authentication (login first).

## Auto-Refresh

The dashboard automatically refreshes data every 30 seconds to show the latest information.

## Customization

### Change Port
Edit `config/settings.json`:
```json
"dashboard": {
  "port": 8080
}
```

### Disable Authentication
Edit `config/settings.json`:
```json
"dashboard": {
  "enabled": false
}
```

Note: Setting `enabled: false` disables the login requirement but the dashboard still runs.

### Change Host
To allow external access:
```json
"dashboard": {
  "host": "0.0.0.0"  // Listen on all interfaces
}
```

For localhost only:
```json
"dashboard": {
  "host": "127.0.0.1"
}
```

## Troubleshooting

**Dashboard won't start?**
- Check that Flask is installed: `pip install flask`
- Verify port 5000 is not in use
- Check `config/settings.json` syntax

**Can't login?**
- Default credentials: admin/admin
- Check `config/settings.json` for custom credentials
- Clear browser cookies if session is stuck

**No data showing?**
- Make sure the monitor has run at least once: `python main.py --once`
- Check that `data/log_monitor.db` exists and has data
- Generate test logs: `python generate_test_logs.py`

**Charts not loading?**
- Check browser console for errors
- Verify internet connection (Chart.js loads from CDN)
- Try refreshing the page

## Production Deployment

For production use:

1. **Change default credentials** in `config/settings.json`
2. **Set a secure secret key** via environment variable:
   ```bash
   export SECRET_KEY="your-random-secret-key-here"
   ```
3. **Use a production WSGI server** (e.g., Gunicorn):
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 "app.dashboard:app"
   ```
4. **Set up reverse proxy** (nginx/Apache) for HTTPS
5. **Enable firewall rules** to restrict access

## Screenshots

The dashboard features:
- Clean, modern UI with responsive design
- Color-coded badges for different log levels
- Interactive charts with hover tooltips
- Real-time data updates
- Mobile-friendly layout

---

**Enjoy your log monitoring dashboard!** 🚀

