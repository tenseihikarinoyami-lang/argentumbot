#!/usr/bin/env python
# -*- coding: utf-8 -*-

print("=" * 60)
print("VERIFICACION RAPIDA DE CODIGO")
print("=" * 60)

# Check 1: main.py
print("\n[1] Verificando main.py...")
with open('main.py', 'r', encoding='utf-8') as f:
    content = f.read()
    
check1 = "'signal_type': direction" in content
check2 = "'timestamp': datetime.now().isoformat()" in content
check3 = "signal_data['signal_type'].upper()" in content

print(f"  ✓ signal_type field: {check1}")
print(f"  ✓ timestamp field: {check2}")
print(f"  ✓ print signal_type: {check3}")

# Check 2: web_interface.py
print("\n[2] Verificando web_interface.py...")
with open('web_interface.py', 'r', encoding='utf-8') as f:
    content = f.read()

check4 = "insert(0, signal)" in content
check5 = "trading_state['current_signals']" in content

print(f"  ✓ Insert signal: {check4}")
print(f"  ✓ current_signals: {check5}")

# Check 3: dashboard_pro.html
print("\n[3] Verificando dashboard_pro.html...")
with open('dashboard_pro.html', 'r', encoding='utf-8') as f:
    content = f.read()

check6 = "signal.signal_type" in content

print(f"  ✓ Uses signal.signal_type: {check6}")

# Summary
print("\n" + "=" * 60)
all_checks = [check1, check2, check3, check4, check5, check6]
passed = sum(all_checks)
total = len(all_checks)
print(f"RESULTADO: {passed}/{total} checks passed")
print("=" * 60)

if passed == total:
    print("\nSUCCESS! Todo el codigo esta correctamente configurado.")
else:
    print("\nWARNING: Algunos checks fallaron")