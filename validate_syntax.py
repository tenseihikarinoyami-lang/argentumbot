"""Quick syntax validation script"""
import py_compile
import sys

files = [
    'signal_notification_enhanced.py',
    'news_monitor_telegram.py',
    'ml_performance_reporter.py',
    'asset_rotation_manager.py',
]

print("Validating Python syntax...\n")

errors = []
for file in files:
    try:
        py_compile.compile(file, doraise=True)
        print(f"✅ {file}")
    except py_compile.PyCompileError as e:
        print(f"❌ {file}")
        errors.append((file, str(e)))

if errors:
    print(f"\n❌ {len(errors)} file(s) with syntax errors:")
    for file, error in errors:
        print(f"\n{file}:")
        print(error)
    sys.exit(1)
else:
    print(f"\n✅ All {len(files)} files have valid Python syntax!")
    sys.exit(0)
