#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PRUEBA AUTOMATIZADA: 5+ Señales con Telegram Notifications
- Inicia bot en background
- Monitorea generación de señales
- Verifica envío a Telegram
- Reporta resultados finales
"""

import subprocess
import time
import sys
import os
import json
import sqlite3
from datetime import datetime
from pathlib import Path
import threading

class TestRunner:
    def __init__(self):
        self.bot_process = None
        self.signals_generated = 0
        self.signals_closed = 0
        self.telegram_notifications = 0
        self.start_time = None
        self.test_duration = 0
        self.results = []
        self.log_file = None
        self.running = True
        
    def print_header(self):
        print("\n" + "="*90)
        print("[TEST AUTOMATIZADO] PRUEBA DE 5+ SENALES CON TELEGRAM")
        print("="*90)
        print("\nObjetivo:")
        print("  1. Generar al menos 5 senales")
        print("  2. Monitorear que se cierren las operaciones")
        print("  3. Verificar que se envien a Telegram")
        print("  4. Reporte final con resultados")
        print("\n" + "="*90 + "\n")
    
    def print_step(self, step, description):
        print(f"\n[PASO {step}] {description}")
        print("-" * 90)
    
    def check_requirements(self):
        """Verifica que todo lo necesario existe"""
        self.print_step(1, "Verificando requisitos")
        
        requirements = {
            'main.py': 'Bot principal',
            'config.json': 'Configuracion',
            'notifications.py': 'Notificador Telegram',
            'database.py': 'Database'
        }
        
        all_ok = True
        for file, desc in requirements.items():
            if os.path.exists(file):
                print(f"  [OK] {file:<25} ({desc})")
            else:
                print(f"  [ERROR] {file:<25} ({desc}) - NO ENCONTRADO")
                all_ok = False
        
        # Verificar config.json
        try:
            with open('config.json', 'r') as f:
                config = json.load(f)
            if 'notifications' in config:
                token = config['notifications'].get('telegram_token', '')
                chat_id = config['notifications'].get('telegram_chat_id', '')
                if token and chat_id:
                    print(f"\n  [OK] Telegram configurado correctamente")
                    print(f"      Token: {token[:10]}...{token[-10:]}")
                    print(f"      Chat ID: {chat_id}")
                else:
                    print(f"  [ERROR] Telegram token o chat_id faltante")
                    all_ok = False
        except Exception as e:
            print(f"  [ERROR] Error leyendo config.json: {e}")
            all_ok = False
        
        if not all_ok:
            print("\n  [CRITICO] Faltan requisitos. Abortando prueba.")
            sys.exit(1)
        
        print("\n  [OK] Todos los requisitos cumplidos. Iniciando prueba...")
    
    def start_bot(self):
        """Inicia el bot en background"""
        self.print_step(2, "Iniciando bot en background")
        
        try:
            # Iniciar bot en nuevo proceso
            self.bot_process = subprocess.Popen(
                [sys.executable, 'main.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                bufsize=1
            )
            
            self.start_time = datetime.now()
            print(f"  [OK] Bot iniciado (PID: {self.bot_process.pid})")
            print(f"      Hora inicio: {self.start_time.strftime('%H:%M:%S')}")
            print(f"\n  [INFO] Esperando a que bot se estabilice...")
            
            # Esperar a que bot se inicie
            time.sleep(10)
            
            # Verificar que bot está corriendo
            if self.bot_process.poll() is None:
                print(f"  [OK] Bot está corriendo correctamente")
            else:
                print(f"  [ERROR] Bot terminó inesperadamente")
                sys.exit(1)
            
            # Iniciar thread de monitoreo de logs
            log_thread = threading.Thread(target=self.monitor_logs, daemon=True)
            log_thread.start()
            
        except Exception as e:
            print(f"  [ERROR] Error iniciando bot: {e}")
            sys.exit(1)
    
    def monitor_logs(self):
        """Monitorea los logs del bot en tiempo real"""
        try:
            while self.running and self.bot_process and self.bot_process.poll() is None:
                try:
                    line = self.bot_process.stdout.readline()
                    if line:
                        # Buscar patrones de señales
                        if 'New signal generated' in line or 'Nueva senal' in line:
                            self.signals_generated += 1
                            print(f"\n  [SIGNAL {self.signals_generated}] {line.strip()}")
                        
                        # Buscar patrones de Telegram
                        if 'Resultado enviado a Telegram' in line or 'send_trade_result' in line:
                            self.telegram_notifications += 1
                            print(f"  [TELEGRAM {self.telegram_notifications}] {line.strip()}")
                        
                        # Buscar patrones de cierre
                        if 'Trade execution recorded' in line or 'HISTORY' in line:
                            self.signals_closed += 1
                            print(f"  [CLOSED] {line.strip()}")
                except:
                    pass
        except:
            pass
    
    def monitor_progress(self):
        """Monitorea el progreso en tiempo real"""
        self.print_step(3, "Monitoreando generacion de senales (Duracion: 5 minutos)")
        
        print("\n  Progreso en tiempo real:")
        print("  " + "-" * 85)
        
        test_duration_seconds = 300  # 5 minutos
        start = time.time()
        
        while True:
            elapsed = int(time.time() - start)
            remaining = test_duration_seconds - elapsed
            
            # Mostrar estado
            progress = min(100, int((elapsed / test_duration_seconds) * 100))
            bar = "[" + "=" * (progress // 2) + " " * (50 - progress // 2) + "]"
            
            status = (
                f"\r  Tiempo: {elapsed:3d}s / {test_duration_seconds}s {bar} {progress:3d}% | "
                f"Senales: {self.signals_generated} | "
                f"Cerradas: {self.signals_closed} | "
                f"Telegram: {self.telegram_notifications}"
            )
            sys.stdout.write(status)
            sys.stdout.flush()
            
            # Parar si alcanzamos 5 señales y al menos 1 cerrada
            if self.signals_generated >= 5 and self.signals_closed >= 1:
                print(f"\n\n  [OK] Objetivo alcanzado: {self.signals_generated} senales generadas")
                break
            
            # Parar si se acabó el tiempo
            if remaining <= 0:
                print(f"\n\n  [INFO] Tiempo limite alcanzado")
                break
            
            time.sleep(1)
        
        self.test_duration = int(time.time() - start)
    
    def verify_database(self):
        """Verifica los datos guardados en la database"""
        self.print_step(4, "Verificando datos en database")
        
        try:
            conn = sqlite3.connect('trading_signals.db')
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Obtener trade executions
            cursor.execute('''
                SELECT * FROM trade_executions 
                ORDER BY timestamp DESC 
                LIMIT 5
            ''')
            
            trades = cursor.fetchall()
            
            print(f"\n  [OK] Encontrados {len(trades)} trades en database")
            
            if trades:
                print(f"\n  Operaciones registradas:")
                print("  " + "-" * 85)
                print(f"  {'Asset':<15} {'Direction':<12} {'Entry':<12} {'Exit':<12} {'Result':<10} {'Profit':<12}")
                print("  " + "-" * 85)
                
                for trade in trades:
                    asset = trade['asset'] or 'N/A'
                    direction = trade['direction'] or 'N/A'
                    entry = f"{trade['entry_price']:.5f}" if trade['entry_price'] else 'N/A'
                    exit_price = f"{trade['exit_price']:.5f}" if trade['exit_price'] else 'N/A'
                    result = trade['result'] or 'PENDING'
                    profit = f"{trade['profit']:.6f}" if trade['profit'] else 'N/A'
                    
                    print(f"  {asset:<15} {direction:<12} {entry:<12} {exit_price:<12} {result:<10} {profit:<12}")
                    
                    self.results.append({
                        'asset': asset,
                        'direction': direction,
                        'entry': entry,
                        'exit': exit_price,
                        'result': result,
                        'profit': profit
                    })
            
            conn.close()
            
        except Exception as e:
            print(f"  [ERROR] Error accediendo database: {e}")
    
    def generate_report(self):
        """Genera reporte final"""
        self.print_step(5, "Reporte Final de Prueba")
        
        print(f"\n  RESUMEN EJECUTIVO:")
        print("  " + "-" * 85)
        print(f"  Duracion total: {self.test_duration} segundos ({self.test_duration/60:.1f} minutos)")
        print(f"  Senales generadas: {self.signals_generated}")
        print(f"  Operaciones cerradas: {self.signals_closed}")
        print(f"  Notificaciones Telegram: {self.telegram_notifications}")
        print()
        
        # Estadísticas
        if self.signals_generated > 0:
            wins = sum(1 for r in self.results if 'WIN' in r['result'].upper())
            losses = sum(1 for r in self.results if 'LOSS' in r['result'].upper())
            win_rate = (wins / len(self.results) * 100) if self.results else 0
            
            print(f"  RESULTADOS:")
            print("  " + "-" * 85)
            print(f"  Operaciones WIN: {wins}")
            print(f"  Operaciones LOSS: {losses}")
            print(f"  Win Rate: {win_rate:.1f}%")
            
            if self.results:
                total_profit = sum(float(r['profit'].replace('+', '')) if r['profit'] != 'N/A' else 0 
                                  for r in self.results)
                print(f"  Ganancia/Pérdida total: {total_profit:+.6f}")
            
            print()
        
        # Verificación de Telegram
        print(f"  VERIFICACION TELEGRAM:")
        print("  " + "-" * 85)
        if self.telegram_notifications > 0:
            print(f"  [OK] Se enviaron {self.telegram_notifications} notificaciones a Telegram")
            print(f"  [OK] Telegram está funcionando correctamente")
        else:
            print(f"  [WARNING] No se detectaron notificaciones a Telegram")
            print(f"  [INFO] Verifica que:")
            print(f"         - config.json tiene telegram_token correcto")
            print(f"         - config.json tiene telegram_chat_id correcto")
            print(f"         - Notificador está habilitado")
        
        print()
        
        # Verificación final
        print(f"  VERIFICACION FINAL:")
        print("  " + "-" * 85)
        
        checks = [
            (self.signals_generated >= 5, f"Se generaron {self.signals_generated}/5 senales"),
            (self.signals_closed >= 1, f"Se cerraron {self.signals_closed} operaciones"),
            (self.telegram_notifications >= 1, f"Se enviaron {self.telegram_notifications} notificaciones Telegram"),
            (len(self.results) >= 1, f"Se registraron {len(self.results)} resultados en database")
        ]
        
        all_passed = True
        for passed, description in checks:
            status = "[OK]" if passed else "[FALLO]"
            print(f"  {status} {description}")
            if not passed:
                all_passed = False
        
        print()
        print("  " + "=" * 85)
        if all_passed:
            print("  [EXITO] PRUEBA COMPLETADA CORRECTAMENTE")
            print("  ")
            print("  La integracion de Telegram + Historico esta funcionando correctamente.")
            print("  El bot genera senales, las registra en base de datos y")
            print("  envia notificaciones a Telegram con los resultados.")
        else:
            print("  [INCOMPLETO] Prueba parcialmente exitosa")
            print("  ")
            print("  Se cumplieron algunos objetivos pero no todos.")
        print("  " + "=" * 85)
    
    def cleanup(self):
        """Limpia recursos"""
        self.running = False
        
        if self.bot_process and self.bot_process.poll() is None:
            print("\n\n[INFO] Deteniendo bot...")
            self.bot_process.terminate()
            try:
                self.bot_process.wait(timeout=5)
            except:
                self.bot_process.kill()
            print("[OK] Bot detenido correctamente")
    
    def run(self):
        """Ejecuta la prueba completa"""
        try:
            self.print_header()
            self.check_requirements()
            self.start_bot()
            self.monitor_progress()
            self.verify_database()
            self.generate_report()
            
        except KeyboardInterrupt:
            print("\n\n[INFO] Prueba interrumpida por usuario")
        except Exception as e:
            print(f"\n[ERROR] Error durante prueba: {e}")
        finally:
            self.cleanup()
        
        print("\n[INFO] Prueba finalizada.")
        print("="*90 + "\n")

if __name__ == "__main__":
    runner = TestRunner()
    runner.run()
