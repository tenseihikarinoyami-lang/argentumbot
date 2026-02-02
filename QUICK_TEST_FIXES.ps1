# Quick test script for the 2 fixes

Write-Host "========================================"
Write-Host "🔍 TESTING 2 FIXES"
Write-Host "========================================"
Write-Host ""

# Test 1: History Database
Write-Host "Test 1: Checking History Database..."
python -c "
import sqlite3
from pathlib import Path

db_path = 'timeseries.db'
if Path(db_path).exists():
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM trade_executions')
    count = cursor.fetchone()[0]
    print(f'✅ History DB has {count} trades')
    
    cursor.execute('''SELECT direction, COUNT(*) FROM trade_executions GROUP BY direction''')
    for direction, cnt in cursor.fetchall():
        print(f'   {direction}: {cnt}')
    conn.close()
else:
    print('⚠️  timeseries.db not found yet (first run)')
"

Write-Host ""
Write-Host "Test 2: Running Signal Generator Test..."
python DIAGNOSE_HISTORY_AND_SIGNALS.py

Write-Host ""
Write-Host "========================================"
Write-Host "✅ Tests Complete"
Write-Host "========================================"
