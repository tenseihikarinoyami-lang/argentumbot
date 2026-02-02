"""
Execute bot with real data verification and automatic graph reading fallback
"""
import subprocess
import time
import sys
import os
from pathlib import Path

print("""
╔════════════════════════════════════════════════════════════════════════════╗
║          🚀 TRADING BOT - REAL DATA EXECUTION WITH AUTO FALLBACK          ║
╚════════════════════════════════════════════════════════════════════════════╝
""")

print("""
📋 PRE-EXECUTION CHECKLIST:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ STEP 1: Verify Chrome is running on port 9222
   Command to execute in another PowerShell (Admin):
   
   & "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" --remote-debugging-port=9222 https://qxbroker.com
   
   Then press ENTER here to continue...
""")

user_input = input("Are Chrome running on port 9222? (yes/no): ").lower().strip()
if user_input not in ['yes', 'y']:
    print("❌ Chrome not running. Please start Chrome first with:")
    print("   & \"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe\" --remote-debugging-port=9222 https://qxbroker.com")
    sys.exit(1)

print("\n✅ Starting bot...\n")
print("="*80)

# Execute main.py
try:
    result = subprocess.run(
        [sys.executable, "c:\\Users\\usuario\\Documents\\2\\main.py"],
        capture_output=False,
        text=True,
        timeout=None
    )
    sys.exit(result.returncode)
except KeyboardInterrupt:
    print("\n\n[CTRL-C] Bot interrupted by user")
    sys.exit(0)
except Exception as e:
    print(f"\n❌ Error executing bot: {e}")
    sys.exit(1)