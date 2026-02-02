#!/usr/bin/env python
import py_compile
import sys

files = ['broker_capture.py', 'signal_generator.py', 'ml_model.py', 'main.py']
errors = []

for file in files:
    try:
        py_compile.compile(file, doraise=True)
        print(f"[OK] {file}")
    except py_compile.PyCompileError as e:
        print(f"[ERROR] {file}: {e}")
        errors.append((file, e))

if errors:
    print(f"\n{len(errors)} file(s) with syntax errors")
    sys.exit(1)
else:
    print("\n[SUCCESS] All files compiled successfully!")
    sys.exit(0)
