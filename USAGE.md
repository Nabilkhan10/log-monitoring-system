# Quick Usage Guide

## First Time Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure settings:**
   - Edit `config/settings.json`
   - Add your log file paths
   - Configure email/Slack if you want alerts

3. **Generate test logs (optional):**
   ```bash
   python generate_test_logs.py
   ```

## Running the Monitor

### Single Scan (Testing)
```bash
python main.py --once
```

This runs one scan and exits. Useful for testing.

### Continuous Monitoring
```bash
python main.py
```

This runs continuously, scanning logs every 5 minutes (configurable).

Press `Ctrl+C` to stop.

## Understanding the Output

```
2025-12-29 12:28:35 - INFO - Starting log scan...
2025-12-29 12:28:35 - INFO - Read 20 new entries from logs/app.log
2025-12-29 12:28:35 - INFO - Scan complete - Errors: 4, Warnings: 2, Total: 20
```

- **Errors/Warnings**: Counted within the configured time window (default: 5 minutes)
- **Total**: All entries read from log files
- **Alerts**: Sent when thresholds are exceeded (check your email/Slack)

## Testing Alerts

To test the alert system:

1. **Generate errors:**
   ```bash
   python generate_test_logs.py
   ```

2. **Or manually add errors to your log file:**
   ```
   2025-12-29 12:30:00 ERROR Test error message
   ```

3. **Run the monitor:**
   ```bash
   python main.py --once
   ```

4. **Check alerts** (if configured):
   - Email: Check your inbox
   - Slack: Check your configured channel

## Time Window Filtering

The analyzer only counts errors/warnings within the configured time window (default: 5 minutes). This prevents old errors from triggering alerts.

To see all errors regardless of time:
- Increase `time_window_minutes` in `config/settings.json`
- Or set it to a very large number (e.g., 1440 for 24 hours)

## Database

All log entries and alerts are stored in `data/log_monitor.db` (SQLite).

You can query it directly:
```bash
sqlite3 data/log_monitor.db "SELECT * FROM log_entries LIMIT 10;"
```

## Troubleshooting

**No errors detected?**
- Check that log timestamps are recent (within time window)
- Verify log format matches expected patterns
- Check that error keywords match your log entries

**Alerts not sending?**
- Verify email/Slack configuration in `config/settings.json`
- Check that alerts are enabled (`"enabled": true`)
- Check rate limiting settings (may be suppressing alerts)

**File not found errors?**
- Verify log file paths in `config/settings.json`
- Check file permissions

