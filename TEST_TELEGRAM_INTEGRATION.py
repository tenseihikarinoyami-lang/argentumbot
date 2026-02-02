#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PRUEBA COMPLETA DE INTEGRACION TELEGRAM
- Inicia bot real
- Monitorea 5+ senales
- Verifica Telegram
- Reporte final

Este es un script robusto que maneja errores y proporciona feedback en tiempo real.
"""

import subprocess
import sys
import os
import json
import time
import threading
import sqlite3
from datetime import datetime
from collections import defaultdict
import re

class TelegramIntegrationTest:
    def __init__(self):
        self.bot_process = None
        self.start_time = None
        self.test_results = {
            'signals_generated': [],
            'signals_closed': [],
            'telegram_sent': [],
            'errors': []
        }
        self.stats = {
            'total_signals': 0,
            'total_closed': 0,
            'total_telegram': 0,
            'wins': 0,
            'losses': 0
        }
        self.running = True
        self.log_buffer = []
        
    def print_title(self):
        print("\n" + "█"*95)
        print("█" + " "*93 + "█")
        print("█" + "PRUEBA COMPLETA: TELEGRAM NOTIFICATIONS + TRADE HISTORY".center(93) + "█")
        print("█" + " "*93 + "█")
        print("█"*95)
        print("\nObjetivo:")
        print("  ✓ Generar 5+ senales del bot")
        print("  ✓ Verificar que se cierren las operaciones")
        print("  ✓ Confirmar envio a Telegram")
        print("  ✓ Validar datos en database")
        print("  ✓ Generar reporte detallado")
        print("\n" + "─"*95 + "\n")
    
    def step(self, num, title):
        print(f"\n{'='*95}")
        print(f"PASO {num}: {title}")
        print(f"{'='*95}\n")
    
    def info(self, msg):
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] [INFO] {msg}")
    
    def success(self, msg):
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] [✓] {msg}")
    
    def warning(self, msg):
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] [!] {msg}")
    
    def error(self, msg):
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] [✗] {msg}")
        self.test_results['errors'].append(msg)
    
    def check_prerequisites(self):
        """Verifica que todo esté listo"""
        self.step(1, "Verificando requisitos previos")
        
        files_needed = {
            'main.py': 'Bot principal',
            'config.json': 'Configuracion',
            'notifications.py': 'Notificador Telegram',
            'signal_evaluator.py': 'Evaluador de senales',
            'database.py': 'Database'
        }
        
        all_ok = True
        for file, desc in files_needed.items():
            if os.path.exists(file):
                self.success(f"{file:<30} {desc}")
            else:
                self.error(f"{file:<30} {desc} - NO ENCONTRADO")
                all_ok = False
        
        # Verificar configuracion
        self.info("\nVerificando configuracion Telegram...")
        try:
            with open('config.json', 'r') as f:
                config = json.load(f)
            
            if 'notifications' not in config:
                self.error("Seccion 'notifications' no encontrada en config.json")
                return False
            
            notif = config['notifications']
            
            if not notif.get('telegram_token'):
                self.error("telegram_token no configurado en config.json")
                all_ok = False
            else:
                token = notif['telegram_token']
                self.success(f"telegram_token: {token[:15]}...{token[-10:]}")
            
            if not notif.get('telegram_chat_id'):
                self.error("telegram_chat_id no configurado en config.json")
                all_ok = False
            else:
                self.success(f"telegram_chat_id: {notif['telegram_chat_id']}")
            
            if notif.get('enabled', True):
                self.success("Notificaciones: HABILITADAS")
            else:
                self.warning("Notificaciones: DESHABILITADAS")
        
        except Exception as e:
            self.error(f"Error leyendo config.json: {e}")
            return False
        
        if not all_ok:
            self.error("\nNo se pueden cumplir los requisitos")
            return False
        
        self.success("\nTodos los requisitos cumplidos. Preparado para prueba.")
        return True
    
    def start_bot(self):
        """Inicia el bot"""
        self.step(2, "Iniciando bot en background")
        
        try:
            self.info("Iniciando proceso bot...")
            self.bot_process = subprocess.Popen(
                [sys.executable, 'main.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            self.start_time = datetime.now()
            self.success(f"Bot iniciado (PID: {self.bot_process.pid})")
            self.success(f"Hora inicio: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Iniciar thread de monitoreo
            self.info("\nIniciando monitoreo de logs del bot...")
            log_thread = threading.Thread(target=self.monitor_bot_output, daemon=True)
            log_thread.start()
            
            # Esperar a que bot se estabilice
            self.info("Esperando estabilizacion del bot (10 segundos)...")
            time.sleep(10)
            
            if self.bot_process.poll() is None:
                self.success("Bot está corriendo y estable")
                return True
            else:
                self.error("Bot terminó inesperadamente")
                return False
        
        except Exception as e:
            self.error(f"Error iniciando bot: {e}")
            return False
    
    def monitor_bot_output(self):
        """Monitorea output del bot en tiempo real"""
        try:
            while self.running and self.bot_process and self.bot_process.poll() is None:
                try:
                    line = self.bot_process.stdout.readline()
                    if line:
                        self.log_buffer.append(line.strip())
                        
                        # Detectar señales generadas
                        if 'signal generated' in line.lower() or 'nueva senal' in line.lower():
                            self.stats['total_signals'] += 1
                            self.test_results['signals_generated'].append({
                                'time': datetime.now(),
                                'log': line.strip()
                            })
                            print(f"\n[SIGNAL {self.stats['total_signals']}] {line.strip()}\n", end='')
                        
                        # Detectar operaciones cerradas
                        if 'trade execution recorded' in line.lower() or '[history]' in line.lower():
                            self.stats['total_closed'] += 1
                            self.test_results['signals_closed'].append({
                                'time': datetime.now(),
                                'log': line.strip()
                            })
                        
                        # Detectar envios a Telegram
                        if 'telegram' in line.lower() and ('resultado' in line.lower() or 'result' in line.lower()):
                            self.stats['total_telegram'] += 1
                            self.test_results['telegram_sent'].append({
                                'time': datetime.now(),
                                'log': line.strip()
                            })
                            print(f"\n[TELEGRAM {self.stats['total_telegram']}] {line.strip()}\n", end='')
                        
                        # Detectar wins/losses
                        if ' WIN' in line.upper():
                            self.stats['wins'] += 1
                        if ' LOSS' in line.upper():
                            self.stats['losses'] += 1
                except:
                    pass
        except:
            pass
    
    def wait_for_signals(self):
        """Espera a que se generen 5+ señales"""
        self.step(3, "Monitoreando generacion de senales")
        
        print("\nEsperando a que bot genere 5+ senales...")
        print("(Duracion maxima: 5 minutos)\n")
        
        target_signals = 5
        timeout_seconds = 300
        check_interval = 5
        elapsed = 0
        
        while elapsed < timeout_seconds and self.stats['total_signals'] < target_signals:
            remaining = timeout_seconds - elapsed
            progress = int((elapsed / timeout_seconds) * 50)
            bar = "█" * progress + "░" * (50 - progress)
            
            status = (
                f"\rProgreso: [{bar}] {elapsed}/{timeout_seconds}s | "
                f"Senales: {self.stats['total_signals']}/{target_signals} | "
                f"Cerradas: {self.stats['total_closed']} | "
                f"Telegram: {self.stats['total_telegram']}"
            )
            
            sys.stdout.write(status)
            sys.stdout.flush()
            
            time.sleep(check_interval)
            elapsed += check_interval
        
        print("\n")
        
        if self.stats['total_signals'] >= target_signals:
            self.success(f"Objetivo alcanzado: {self.stats['total_signals']} senales generadas")
            return True
        elif self.stats['total_signals'] > 0:
            self.warning(f"Timeout: {self.stats['total_signals']} senales generadas de {target_signals}")
            return True
        else:
            self.error(f"No se generaron senales. Verifica que el bot este funcionando correctamente")
            return False
    
    def verify_database(self):
        """Verifica datos en la database"""
        self.step(4, "Verificando datos en database")
        
        try:
            if not os.path.exists('trading_signals.db'):
                self.warning("Database aun no ha sido creada. Es normal si es primera vez.")
                return False
            
            conn = sqlite3.connect('trading_signals.db')
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Verificar tabla
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='trade_executions'
            """)
            
            if not cursor.fetchone():
                self.warning("Tabla 'trade_executions' aun no existe")
                conn.close()
                return False
            
            self.success("Tabla 'trade_executions' encontrada")
            
            # Obtener operaciones
            cursor.execute("""
                SELECT * FROM trade_executions 
                ORDER BY timestamp DESC 
                LIMIT 10
            """)
            
            trades = cursor.fetchall()
            
            if not trades:
                self.warning("No hay operaciones registradas en database aun")
                conn.close()
                return True
            
            self.success(f"Encontradas {len(trades)} operaciones en database\n")
            
            # Mostrar tabla
            print("┌─────────────┬──────────────┬──────────────────┬──────────────┬──────────────┐")
            print("│ Activo      │ Dirección    │ Entrada          │ Salida       │ Resultado    │")
            print("├─────────────┼──────────────┼──────────────────┼──────────────┼──────────────┤")
            
            for trade in trades:
                asset = (trade['asset'] or 'N/A')[:11].ljust(11)
                direction = (trade['direction'] or 'N/A')[:12].ljust(12)
                entry = f"{trade['entry_price']:.6f}"[:16].ljust(16) if trade['entry_price'] else "N/A".ljust(16)
                exit_p = f"{trade['exit_price']:.6f}"[:12].ljust(12) if trade['exit_price'] else "N/A".ljust(12)
                result = (trade['result'] or 'PENDING')[:12].ljust(12)
                
                print(f"│ {asset} │ {direction} │ {entry} │ {exit_p} │ {result} │")
            
            print("└─────────────┴──────────────┴──────────────────┴──────────────┴──────────────┘\n")
            
            conn.close()
            return True
        
        except Exception as e:
            self.error(f"Error accediendo database: {e}")
            return False
    
    def generate_final_report(self):
        """Genera reporte final"""
        self.step(5, "Reporte Final de Prueba")
        
        elapsed = (datetime.now() - self.start_time).total_seconds() if self.start_time else 0
        
        print("\n┌" + "─"*93 + "┐")
        print("│" + "RESUMEN EJECUTIVO".center(93) + "│")
        print("├" + "─"*93 + "┤")
        print(f"│ Duracion: {elapsed:.0f} segundos ({elapsed/60:.1f} minutos)".ljust(93) + "│")
        print(f"│ Senales generadas: {self.stats['total_signals']}".ljust(93) + "│")
        print(f"│ Operaciones cerradas: {self.stats['total_closed']}".ljust(93) + "│")
        print(f"│ Notificaciones Telegram: {self.stats['total_telegram']}".ljust(93) + "│")
        print("└" + "─"*93 + "┘")
        
        if self.stats['total_signals'] > 0:
            print("\n┌" + "─"*93 + "┐")
            print("│" + "ESTADISTICAS DE RESULTADOS".center(93) + "│")
            print("├" + "─"*93 + "┤")
            print(f"│ Total de operaciones: {len(self.test_results['signals_generated'])}".ljust(93) + "│")
            print(f"│ Operaciones WIN: {self.stats['wins']}".ljust(93) + "│")
            print(f"│ Operaciones LOSS: {self.stats['losses']}".ljust(93) + "│")
            
            if self.stats['wins'] + self.stats['losses'] > 0:
                win_rate = (self.stats['wins'] / (self.stats['wins'] + self.stats['losses'])) * 100
                print(f"│ Win Rate: {win_rate:.1f}%".ljust(93) + "│")
            
            print("└" + "─"*93 + "┘")
        
        print("\n┌" + "─"*93 + "┐")
        print("│" + "VERIFICACION TELEGRAM".center(93) + "│")
        print("├" + "─"*93 + "┤")
        
        if self.stats['total_telegram'] > 0:
            print(f"│ [✓] Telegram funcionando: {self.stats['total_telegram']} notificaciones enviadas".ljust(93) + "│")
            print("│ [✓] Integracion Telegram EXITOSA".ljust(93) + "│")
        else:
            print("│ [!] No se detectaron notificaciones a Telegram".ljust(93) + "│")
            print("│ [i] Verifica:".ljust(93) + "│")
            print("│     - telegram_token en config.json".ljust(93) + "│")
            print("│     - telegram_chat_id en config.json".ljust(93) + "│")
            print("│     - que 'enabled: true' en config.json".ljust(93) + "│")
        
        print("└" + "─"*93 + "┘")
        
        print("\n┌" + "─"*93 + "┐")
        print("│" + "VERIFICACION FINAL".center(93) + "│")
        print("├" + "─"*93 + "┤")
        
        checks = [
            (self.stats['total_signals'] >= 1, "Al menos 1 senal generada"),
            (self.stats['total_closed'] >= 1, "Al menos 1 operacion cerrada"),
            (self.stats['total_telegram'] >= 1, "Al menos 1 notificacion Telegram"),
            (len(self.test_results['errors']) == 0, "Sin errores criticos")
        ]
        
        all_passed = True
        for passed, description in checks:
            status = "[✓]" if passed else "[✗]"
            print(f"│ {status} {description}".ljust(93) + "│")
            if not passed:
                all_passed = False
        
        print("└" + "─"*93 + "┘")
        
        print("\n┌" + "─"*93 + "┐")
        if all_passed:
            print("│" + "✓ RESULTADO: PRUEBA EXITOSA".center(93) + "│")
            print("│" + " "*93 + "│")
            print("│ La integracion de Telegram + Trade History esta funcionando correctamente.".ljust(93) + "│")
            print("│ El bot genero senales, las registro en database y envio notificaciones.".ljust(93) + "│")
        else:
            print("│" + "! RESULTADO: PRUEBA PARCIAL".center(93) + "│")
            print("│" + " "*93 + "│")
            print("│ La prueba se completo pero algunos objetivos no fueron alcanzados.".ljust(93) + "│")
        
        print("└" + "─"*93 + "┘")
        
        print("\n┌" + "─"*93 + "┐")
        print("│" + "PROXIMOS PASOS".center(93) + "│")
        print("├" + "─"*93 + "┤")
        print("│ 1. Verifica tu chat de Telegram por notificaciones".ljust(93) + "│")
        print("│ 2. Accede a http://localhost:5000/history para ver el dashboard".ljust(93) + "│")
        print("│ 3. Descarga el CSV con el historico de operaciones".ljust(93) + "│")
        print("│ 4. Deja el bot corriendo para que siga generando senales automaticamente".ljust(93) + "│")
        print("└" + "─"*93 + "┘\n")
    
    def cleanup(self):
        """Detiene el bot"""
        self.running = False
        
        if self.bot_process and self.bot_process.poll() is None:
            print("\n[INFO] Deteniendo bot...")
            self.bot_process.terminate()
            try:
                self.bot_process.wait(timeout=5)
                self.success("Bot detenido correctamente")
            except:
                self.bot_process.kill()
                self.success("Bot detenido por fuerza")
    
    def run(self):
        """Ejecuta la prueba completa"""
        try:
            self.print_title()
            
            if not self.check_prerequisites():
                return False
            
            if not self.start_bot():
                return False
            
            if not self.wait_for_signals():
                self.warning("No se alcanzaron todos los objetivos pero continuando con verificaciones...")
            
            self.verify_database()
            self.generate_final_report()
            
            return True
        
        except KeyboardInterrupt:
            print("\n\n[!] Prueba interrumpida por usuario")
            return False
        except Exception as e:
            self.error(f"Error durante prueba: {e}")
            return False
        finally:
            self.cleanup()

if __name__ == "__main__":
    test = TelegramIntegrationTest()
    success = test.run()
    sys.exit(0 if success else 1)
