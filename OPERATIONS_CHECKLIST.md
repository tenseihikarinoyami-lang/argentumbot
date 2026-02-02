# Trading Bot - Daily Operations Checklist

**For:** System Administrators & Operators  
**Updated:** Phase 3 Complete  
**Format:** Printable checklist for daily, weekly, and monthly use

---

## 📅 DAILY CHECKLIST (Every Day at Start)

### Morning Check (5 minutes)

- [ ] **Bot Status**
  ```bash
  systemctl status trading-bot          # Linux
  tasklist | find "python"              # Windows
  ```
  Expected: Service running, no errors

- [ ] **Dashboard Access**
  - [ ] Navigate to: `http://127.0.0.1:5000`
  - [ ] Dashboard loads without errors
  - [ ] Real-time data updating
  - [ ] Performance metrics visible

- [ ] **Error Log Review**
  ```bash
  tail -f logs/trading_bot.log          # Linux
  Get-Content logs/trading_bot.log -Tail 20  # Windows
  ```
  Expected: No ERROR or CRITICAL messages
  - [ ] No crashed signals
  - [ ] No database errors
  - [ ] No broker connection failures

- [ ] **Database Integrity**
  ```bash
  sqlite3 trading_signals.db "PRAGMA integrity_check;"
  ```
  Expected: `ok` response

- [ ] **Resource Usage**
  ```bash
  # Linux
  top -p $(pgrep -f 'python main.py')
  
  # Windows
  tasklist /FI "IMAGENAME eq python.exe" /V
  ```
  Expected: Memory <500MB, CPU <25%

### End of Day Check (5 minutes)

- [ ] **Performance Summary**
  ```bash
  curl http://127.0.0.1:5000/api/status 2>/dev/null | python -m json.tool
  ```
  - [ ] Total signals reasonable (10-100+)
  - [ ] Win rate > 50%
  - [ ] No negative trends

- [ ] **Database Size**
  ```bash
  ls -lh trading_signals.db              # Linux
  Get-Item trading_signals.db            # Windows
  ```
  Expected: Growing but <1GB

- [ ] **Recent Errors Check**
  ```bash
  grep "ERROR" logs/trading_bot.log | tail -10
  ```
  Expected: None or minor issues only

- [ ] **Signal Quality**
  - [ ] Confidence scores reasonable (0.55-0.95)
  - [ ] Directions balanced (CALL/PUT)
  - [ ] Payout percentages correct (70-95%)

---

## 🗓️ WEEKLY CHECKLIST (Every Sunday/Monday)

### Performance Review (15 minutes)

- [ ] **Win Rate Analysis**
  ```sql
  SELECT 
    COUNT(*) as total,
    SUM(CASE WHEN result='WIN' THEN 1 ELSE 0 END) as wins,
    (SUM(CASE WHEN result='WIN' THEN 1 ELSE 0 END)*100.0/COUNT(*)) as win_rate
  FROM signals 
  WHERE timestamp >= datetime('now', '-7 days');
  ```
  Expected: Win rate > 55%

- [ ] **Asset Performance**
  ```sql
  SELECT asset, COUNT(*) as signals, 
    AVG(CAST(confidence AS REAL)) as avg_confidence
  FROM signals 
  WHERE timestamp >= datetime('now', '-7 days')
  GROUP BY asset 
  ORDER BY signals DESC;
  ```
  Check: Top performers and underperformers

- [ ] **Signal Distribution**
  - [ ] All assets represented
  - [ ] No asset over-concentrated
  - [ ] Healthy CALL/PUT ratio

- [ ] **System Health**
  - [ ] No sustained high memory usage
  - [ ] No database locks
  - [ ] All API endpoints responsive

### Maintenance Tasks (15 minutes)

- [ ] **Database Optimization**
  ```bash
  sqlite3 trading_signals.db "VACUUM;"
  sqlite3 trading_signals.db "PRAGMA optimize;"
  ```

- [ ] **Log Rotation**
  ```bash
  # Keep last 4 weeks of logs
  find logs -name "*.log" -mtime +30 -delete
  ```

- [ ] **Configuration Backup**
  ```bash
  cp config.json config.json.$(date +%Y%m%d).backup
  ```

- [ ] **Test Suite Run**
  ```bash
  pytest tests/ -v --tb=short
  ```
  Expected: All tests PASS

### Security Check (10 minutes)

- [ ] **Access Logs Review**
  - [ ] All dashboard accesses logged
  - [ ] No suspicious IP addresses
  - [ ] API calls within normal range

- [ ] **Credentials Audit**
  - [ ] No hardcoded credentials in files
  - [ ] Environment variables still valid
  - [ ] API keys not exposed in logs

- [ ] **Configuration Review**
  ```bash
  # Check for placeholder values
  grep -i "YOUR_\|PLACEHOLDER\|CHANGEME\|xxx" config.json .env
  ```
  Expected: No matches or justified ones

---

## 📆 MONTHLY CHECKLIST (1st of Month)

### Full System Review (30 minutes)

- [ ] **Performance Analysis**
  ```sql
  SELECT DATE(timestamp) as day,
    COUNT(*) as signals,
    SUM(CASE WHEN result='WIN' THEN 1 ELSE 0 END) as wins,
    ROUND(100.0*SUM(CASE WHEN result='WIN' THEN 1 ELSE 0 END)/COUNT(*), 2) as win_rate,
    ROUND(AVG(CAST(confidence AS REAL)), 3) as avg_confidence
  FROM signals 
  WHERE timestamp >= datetime('now', '-30 days')
  GROUP BY DATE(timestamp)
  ORDER BY day DESC;
  ```

- [ ] **Trend Analysis**
  - [ ] Win rate trending (up/down/stable)?
  - [ ] Signal volume consistent?
  - [ ] Confidence levels stable?
  - [ ] Any anomalies detected?

- [ ] **Asset Performance Ranking**
  ```sql
  SELECT asset,
    COUNT(*) as signals,
    ROUND(100.0*SUM(CASE WHEN result='WIN' THEN 1 ELSE 0 END)/COUNT(*), 2) as win_rate,
    ROUND(AVG(CAST(confidence AS REAL)), 3) as avg_confidence,
    ROUND(AVG(CAST(payout AS REAL)), 2) as avg_payout
  FROM signals 
  WHERE timestamp >= datetime('now', '-30 days')
  GROUP BY asset 
  ORDER BY win_rate DESC;
  ```

### Database Maintenance (20 minutes)

- [ ] **Full Database Optimization**
  ```bash
  sqlite3 trading_signals.db << EOF
  VACUUM;
  PRAGMA optimize;
  PRAGMA integrity_check;
  EOF
  ```

- [ ] **Backup Creation**
  ```bash
  # Full backup
  cp trading_signals.db trading_signals.db.monthly.$(date +%Y%m%d)
  
  # Compressed backup
  gzip -k trading_signals.db.monthly.$(date +%Y%m%d)
  ```

- [ ] **Database Export for Archive**
  ```bash
  sqlite3 trading_signals.db ".mode csv" \
    "SELECT * FROM signals WHERE timestamp >= datetime('now', '-30 days');" \
    > signals_$(date +%Y%m).csv
  ```

- [ ] **Backup Verification**
  ```bash
  sqlite3 trading_signals.db.monthly.* "SELECT COUNT(*) FROM signals;"
  ```
  Expected: Same record count as main database

### System Update (15 minutes)

- [ ] **Dependency Check**
  ```bash
  pip list --outdated
  ```
  - [ ] Review security updates
  - [ ] Test compatibility before updating
  - [ ] Update non-critical packages

- [ ] **Performance Baseline**
  ```bash
  python -m cProfile -s cumtime main.py 2>&1 | head -20
  ```
  Compare with previous month's baseline

- [ ] **Storage Usage**
  ```bash
  # Check disk space
  df -h .                                 # Linux
  Get-Volume                              # Windows
  ```
  Expected: <80% used

### Configuration Review (10 minutes)

- [ ] **Parameter Validation**
  ```bash
  python -c "from config_validator import ConfigValidator; \
    is_valid, errors = ConfigValidator.validate_config('config.json'); \
    print('Valid' if is_valid else f'Errors: {errors}')"
  ```

- [ ] **Indicator Parameter Review**
  - [ ] RSI settings appropriate for market?
  - [ ] Bollinger Bands sensitive enough?
  - [ ] ADX threshold reasonable?
  - [ ] Consider optimization if win rate <55%

- [ ] **Run Parameter Optimization (if needed)**
  ```bash
  # Takes 30-60 minutes
  python optimizer.py
  ```
  - [ ] Review suggested parameters
  - [ ] Compare improvement vs current
  - [ ] Update if improvement >5%

### Documentation Update (10 minutes)

- [ ] **Update Operations Log**
  - [ ] Record any issues encountered
  - [ ] Document configuration changes
  - [ ] Note unusual patterns
  - [ ] Plan adjustments if needed

- [ ] **Review Documentation**
  - [ ] Check DEPLOYMENT_GUIDE for accuracy
  - [ ] Update troubleshooting if needed
  - [ ] Verify all URLs still valid

- [ ] **Communication**
  - [ ] Send monthly report to stakeholders
  - [ ] Include performance metrics
  - [ ] Highlight issues and solutions

---

## 🚨 EMERGENCY PROCEDURES

### Bot Crashed

**Detection:**
```bash
# Service not responding
curl http://127.0.0.1:5000/api/status
# Expected response: JSON with status
# Error response: Connection refused
```

**Recovery Steps:**

1. **Check Logs**
   ```bash
   tail -50 logs/trading_bot.log
   grep -i "error\|critical" logs/trading_bot.log | tail -20
   ```

2. **Restart Service**
   ```bash
   systemctl restart trading-bot           # Linux
   python main.py                          # Manual start
   ```

3. **Verify Recovery**
   ```bash
   sleep 5
   curl http://127.0.0.1:5000/api/status
   ```

4. **If Still Failing**
   - Check system resources (disk, memory, CPU)
   - Verify database: `sqlite3 trading_signals.db "SELECT COUNT(*) FROM signals;"`
   - Check configuration: `python quick_start.py`
   - Review error logs for root cause

### Database Corruption

**Detection:**
```bash
sqlite3 trading_signals.db "PRAGMA integrity_check;"
# Expected: ok
# Error: corruption detected or errors present
```

**Recovery:**

1. **Restore from Backup**
   ```bash
   cp trading_signals.db.backup trading_signals.db
   sqlite3 trading_signals.db "PRAGMA integrity_check;"
   ```

2. **If No Recent Backup**
   ```bash
   # Attempt repair
   sqlite3 trading_signals.db ".recover" | sqlite3 recovered.db
   ```

3. **Last Resort**
   ```bash
   # Start fresh (signals lost)
   rm trading_signals.db
   python -c "from database import TradingDatabase; TradingDatabase()"
   ```

### High Memory Usage

**Detection:**
```bash
# Check process memory
ps aux | grep python | grep main
# If >1GB, take action
```

**Resolution:**

1. **Reduce Concurrent Assets**
   ```json
   "max_concurrent_assets": 5  // Lower from 10
   ```

2. **Clear Old Signals (Optional)**
   ```sql
   DELETE FROM signals WHERE timestamp < datetime('now', '-60 days');
   VACUUM;
   ```

3. **Restart Bot**
   ```bash
   systemctl restart trading-bot
   ```

### Broker Connection Lost

**Detection:**
```bash
tail logs/trading_bot.log | grep -i "broker\|connection"
```

**Resolution:**

1. **Check Network**
   ```bash
   ping 8.8.8.8
   ```

2. **Verify Credentials**
   - Check .env file values
   - Verify with broker website

3. **Restart Connection**
   ```bash
   systemctl restart trading-bot
   ```

4. **Check API Status**
   - Visit broker status page
   - Verify API endpoints available

---

## 📊 REPORTING TEMPLATES

### Daily Status Report

```
Date: YYYY-MM-DD
Time: HH:MM UTC

SYSTEM STATUS
- Bot Running: ✓/✗
- Dashboard: ✓/✗
- Database: ✓/✗
- Memory: XXX MB
- Disk: XX%

TRADING PERFORMANCE (Last 24h)
- Total Signals: XXX
- Wins: XXX
- Losses: XXX
- Win Rate: XX.X%
- Avg Confidence: X.XX

ISSUES
- [None] / [Issue 1, Issue 2...]

NEXT STEPS
- [Action items]
```

### Weekly Summary Report

```
Week of: YYYY-MM-DD

PERFORMANCE METRICS
- Total Signals: XXX
- Win Rate: XX.X%
- Best Asset: XXX (XX.X%)
- Worst Asset: XXX (XX.X%)
- Avg Payout: XX.X%

SYSTEM HEALTH
- Uptime: 99.9%
- Errors: X
- Database Size: XXX MB
- Memory Avg: XXX MB

IMPROVEMENTS
- [Optimization applied/planned]

RECOMMENDATIONS
- [Action items for next week]
```

---

## 🔗 Quick Reference Links

| Task | Command | Time |
|------|---------|------|
| Check status | `curl http://127.0.0.1:5000/api/status` | <1s |
| View logs | `tail -f logs/trading_bot.log` | 1s |
| Database check | `sqlite3 trading_signals.db "PRAGMA integrity_check;"` | 1s |
| Resource check | `top -p $(pgrep -f 'python main.py')` | 1s |
| Full tests | `pytest tests/ -v` | 5s |
| Parameter tune | `python optimizer.py` | 30-60m |

---

## 📱 Alert Thresholds

Set up alerts for these conditions:

| Metric | Yellow Alert | Red Alert |
|--------|-------------|-----------|
| Win Rate | <55% | <50% |
| Memory | >600 MB | >1 GB |
| CPU | >50% | >80% |
| Disk | >80% | >95% |
| Error Rate | >0.5% | >2% |
| Response Time | >500ms | >5s |
| DB Size | >1.5 GB | >2 GB |

---

## ✅ Sign-Off

- [ ] Checklist completed
- [ ] No issues found
- [ ] All systems operational
- [ ] Next review scheduled

**Operator:** ________________  
**Date:** ________________  
**Notes:** ________________

---

**Last Updated:** Phase 3 Complete
**Version:** 3.0
**Status:** Production Ready