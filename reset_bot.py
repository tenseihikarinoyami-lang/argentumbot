"""
Complete bot reset script
Clears database, ML models, caches, and logs to start fresh
"""

import os
import sqlite3
import shutil
import glob

def reset_database():
    """Delete and recreate trading signals database"""
    db_path = 'trading_signals.db'
    if os.path.exists(db_path):
        os.remove(db_path)
        print("[RESET] Database deleted")

    # Create fresh database
    conn = sqlite3.connect(db_path)
    conn.close()
    print("[RESET] Fresh database created")

def clear_ml_models():
    """Delete all saved ML model files"""
    model_files = glob.glob('*.pkl')
    for file in model_files:
        os.remove(file)
        print(f"[RESET] ML model deleted: {file}")

def clear_logs():
    """Clear all log files"""
    log_files = glob.glob('*.log')
    for file in log_files:
        os.remove(file)
        print(f"[RESET] Log deleted: {file}")

def clear_caches():
    """Clear cache directories and files"""
    cache_dirs = ['__pycache__', '.pytest_cache']
    for dir_name in cache_dirs:
        if os.path.exists(dir_name):
            shutil.rmtree(dir_name)
            print(f"[RESET] Cache cleared: {dir_name}")

    # Clear other cache files
    cache_files = ['test_*.log', 'bot_*.log', '*.pyc']
    for pattern in cache_files:
        for file in glob.glob(pattern):
            os.remove(file)
            print(f"[RESET] Cache file cleared: {file}")

def main():
    print("[RESET] RESETTING BOT TO FRESH STATE...")
    print("=" * 50)

    reset_database()
    clear_ml_models()
    clear_logs()
    clear_caches()

    print("=" * 50)
    print("[RESET] BOT RESET COMPLETE - READY FOR FRESH START")
    print("[RESET] Next: Run 'python main.py' to start learning")

if __name__ == "__main__":
    main()
