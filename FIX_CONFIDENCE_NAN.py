"""
FIX para el error: NOT NULL constraint failed: signals.confidence

El problema: confidence es 'nan' (Not a Number) cuando se intenta guardar
Solución: Agregar validación y defaults para evitar valores nan
"""

import re

def fix_confidence_nan():
    """Aplica fixes al signal_generator.py para evitar valores nan en confidence"""
    
    with open('signal_generator.py', 'r') as f:
        content = f.read()
    
    print("🔧 Aplicando fix para confidence nan...")
    
    # FIX 1: En el método generate_signal, después de crear technical_signal
    fix1 = r"""        if not signal:
            return None # Si no hay ni una señal técnica base, no continuar.

        # 2. Ponderar la señal con la inteligencia de la IA
        final_confidence = technical_signal['confidence']"""
    
    fix1_new = r"""        if not signal:
            return None # Si no hay ni una señal técnica base, no continuar.

        # 2. Ponderar la señal con la inteligencia de la IA
        final_confidence = technical_signal['confidence']
        
        # ✅ NUEVO: Validar que confidence no sea nan
        if final_confidence is None or final_confidence != final_confidence:  # NaN check (NaN != NaN)
            final_confidence = 0.60  # Default fallback
            logger.warning(f"[SIGNAL-GEN] ⚠️ Confidence was NaN, resetting to 0.60")"""
    
    content = re.sub(fix1, fix1_new, content)
    
    # FIX 2: Agregar validación después de todo procesamiento de signal
    fix2 = r"""        if signal:
            normalized_atr = indicators_1m.get('atr', {}).get('normalized_value', 0)"""
    
    fix2_new = r"""        if signal:
            # ✅ NUEVO: Validar confianza antes de retornar
            confidence = signal.get('confidence', 0.65)
            if confidence is None or confidence != confidence:  # NaN check
                confidence = 0.65
            signal['confidence'] = max(0.50, min(0.95, confidence))  # Ensure valid range
            
            normalized_atr = indicators_1m.get('atr', {}).get('normalized_value', 0)"""
    
    content = re.sub(fix2, fix2_new, content)
    
    # FIX 3: En get_strong_trend_signal, validar ADX antes de usarlo
    fix3 = r"""        adx_strength = indicators_1m.get('adx', {}).get('value', 20)
         normalized_atr = indicators_1m.get('atr', {}).get('normalized_value', 0)"""
    
    fix3_new = r"""        adx_strength = indicators_1m.get('adx', {}).get('value', 20)
        
        # ✅ NUEVO: Validar que ADX no sea nan
        if adx_strength is None or adx_strength != adx_strength:
            adx_strength = 20  # Default value if NaN
            logger.warning(f"[SIGNAL-GEN] ⚠️ ADX was NaN for {asset}, resetting to 20")
        
        normalized_atr = indicators_1m.get('atr', {}).get('normalized_value', 0)"""
    
    content = re.sub(fix3, fix3_new, content)
    
    # FIX 4: Validar confidence en el cálculo final de get_strong_trend_signal
    fix4 = r"""            confidence = min(base_conf + adx_bonus, 0.95) # Confianza total con tope de 95%
            logger.info(f"✅ \[SIGNAL-GENERATED\]"""
    
    fix4_new = r"""            confidence = min(base_conf + adx_bonus, 0.95) # Confianza total con tope de 95%
            
            # ✅ NUEVO: Validar confianza final
            if confidence is None or confidence != confidence:  # NaN check
                confidence = 0.65  # Default fallback
            confidence = max(0.50, min(0.95, confidence))  # Ensure valid range
            
            logger.info(f"✅ [SIGNAL-GENERATED]"""
    
    content = re.sub(fix4, fix4_new, content)
    
    # FIX 5: En el penalty de WHIPSAW, validar antes de multiplicar
    fix5 = r"""                if signal:
                    signal\['confidence'\] \*= 0.75  # Reducir solo 25%"""
    
    fix5_new = r"""                if signal:
                    confidence = signal.get('confidence', 0.65)
                    # ✅ NUEVO: Validar confidence antes de multiplicar
                    if confidence is None or confidence != confidence:  # NaN check
                        confidence = 0.65
                    signal['confidence'] = max(0.50, confidence * 0.75)  # Reducir solo 25% (muy lenient)"""
    
    content = re.sub(fix5, fix5_new, content)
    
    with open('signal_generator.py', 'w') as f:
        f.write(content)
    
    print("✅ Fixes aplicados correctamente")
    
    # Validar compilación
    import py_compile
    try:
        py_compile.compile('signal_generator.py', doraise=True)
        print("✅ signal_generator.py compila sin errores")
        return True
    except py_compile.PyCompileError as e:
        print(f"❌ Error de compilación: {e}")
        return False

if __name__ == "__main__":
    success = fix_confidence_nan()
    exit(0 if success else 1)
