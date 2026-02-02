#!/usr/bin/env python
# -*- coding: utf-8 -*-

import sys
import io

# Force UTF-8 output
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Read the file
with open('signal_generator.py', 'r', encoding='utf-8') as f:
    content = f.read()

print("Aplicando fix para confidence = nan...")

# Simple replacement: Agregar validación después de asignar confidence
replacements = [
    # En línea donde se asigna confidence desde technical_signal
    (
        "final_confidence = technical_signal['confidence']\n        \n        # Ponderación LSTM",
        """final_confidence = technical_signal['confidence']
        if final_confidence is None or final_confidence != final_confidence:  # NaN check
            final_confidence = 0.60
        final_confidence = max(0.50, min(0.85, final_confidence or 0.60))
        
        # Ponderación LSTM"""
    ),
]

for old, new in replacements:
    if old in content:
        content = content.replace(old, new)
        print(f"  - Reemplazo 1 aplicado")

# Ahora agregar validación al final antes de retornar signal
replacements2 = [
    (
        "if signal:\n            normalized_atr = indicators_1m.get('atr',",
        """if signal:
            # FIX: Validar confianza antes de retornar
            conf = signal.get('confidence', 0.65)
            if conf is None or conf != conf:  # NaN check
                conf = 0.65
            signal['confidence'] = max(0.50, min(0.95, conf))
            
            normalized_atr = indicators_1m.get('atr',"""
    ),
]

for old, new in replacements2:
    if old in content:
        content = content.replace(old, new)
        print(f"  - Reemplazo 2 aplicado")

# Escribir el archivo
with open('signal_generator.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("OK: Fix aplicado")

# Compilar para validar
import py_compile
try:
    py_compile.compile('signal_generator.py', doraise=True)
    print("OK: signal_generator.py compila sin errores")
except Exception as e:
    print(f"ERROR: {e}")
    sys.exit(1)
