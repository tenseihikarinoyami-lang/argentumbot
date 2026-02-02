"""
Simple fix para evitar confidence = nan en signals
Reemplaza valores nan por defaults antes de guardar en BD
"""

import sys

def apply_fix():
    with open('signal_generator.py', 'r') as f:
        lines = f.readlines()
    
    new_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]
        
        # Encontrar línea donde se asigna confidence
        if "final_confidence = technical_signal['confidence']" in line:
            new_lines.append(line)
            i += 1
            # Agregar validación NaN
            new_lines.append("        # ✅ FIX: Validar que confidence no sea nan\n")
            new_lines.append("        if isinstance(final_confidence, float) and final_confidence != final_confidence:\n")
            new_lines.append("            final_confidence = 0.60\n")
            new_lines.append("        final_confidence = max(0.50, min(0.85, final_confidence or 0.60))\n")
            continue
        
        # Encontrar donde se asigna confidence en get_strong_trend_signal
        if "confidence = min(base_conf + adx_bonus, 0.95)" in line:
            new_lines.append(line)
            i += 1
            new_lines.append("            if confidence != confidence:\n")  # NaN check
            new_lines.append("                confidence = 0.65\n")
            new_lines.append("            confidence = max(0.50, min(0.95, confidence))\n")
            continue
        
        # Encontrar donde se multiplica confidence por 0.75
        if "*= 0.75" in line and "confidence" in line:
            # Reemplazar la línea entera
            new_lines.append("                    conf = signal.get('confidence', 0.65)\n")
            new_lines.append("                    if conf != conf: conf = 0.65\n")
            new_lines.append("                    signal['confidence'] = max(0.50, conf * 0.75)\n")
            i += 1
            continue
        
        new_lines.append(line)
        i += 1
    
    with open('signal_generator.py', 'w') as f:
        f.writelines(new_lines)
    
    print("✅ Fix aplicado a signal_generator.py")

if __name__ == "__main__":
    apply_fix()
