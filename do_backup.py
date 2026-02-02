import os
import shutil
from datetime import datetime

base = r'C:\Users\usuario\Documents\2'
backup_root = os.path.join(base, 'respaldo')
ts = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
backup_dir = os.path.join(backup_root, f'argentum_{ts}')

os.makedirs(backup_dir, exist_ok=True)

files = [
    'main.py', 'database.py', 'signal_generator.py', 'ml_model.py',
    'signal_evaluator.py', 'web_interface.py', 'web_interface_history.py',
    'dashboard_history.html', 'notifications.py', 'account_risk_manager.py',
    'config.json', 'indicators.py', 'position_sizer.py', 'broker_capture.py',
    'reinforcement_learning_agent.py', 'deep_learning_lstm.py'
]

count = 0
for f in files:
    src = os.path.join(base, f)
    dst = os.path.join(backup_dir, f)
    if os.path.exists(src):
        shutil.copy2(src, dst)
        print(f'[OK] {f}')
        count += 1

print(f'[SUCCESS] {count} archivos respaldados en: {backup_dir}')
