"""
📊 HISTORY SERVICE - Servicio Completo de Historial
════════════════════════════════════════════════════════════

Proporciona datos enriquecidos y validados para:
- Dashboard web (JSON)
- Descarga CSV (archivos legibles en Excel)
- Estadísticas en tiempo real
"""

import sqlite3
import csv
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from io import StringIO
import logging

logger = logging.getLogger(__name__)


class HistoryService:
    """Servicio de historial con enriquecimiento de datos completo"""
    
    def __init__(self, db_path: str = 'timeseries.db'):
        self.db_path = db_path
        self._ensure_table_fields()
    
    def _ensure_table_fields(self):
        """Asegura que la tabla trade_executions tenga todos los campos necesarios"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Obtener campos existentes
            cursor.execute("PRAGMA table_info(trade_executions)")
            existing_fields = {row[1] for row in cursor.fetchall()}
            
            # Campos nuevos requeridos
            new_fields = {
                'model_name': 'TEXT DEFAULT "default"',
                'model_confidence': 'REAL DEFAULT 0.0',
                'duration_seconds': 'INTEGER DEFAULT 0',
                'profit_percent': 'REAL DEFAULT 0.0'
            }
            
            # Agregar campos faltantes
            for field_name, field_def in new_fields.items():
                if field_name not in existing_fields:
                    try:
                        cursor.execute(f"ALTER TABLE trade_executions ADD COLUMN {field_name} {field_def}")
                        logger.info(f"✅ Campo agregado: {field_name}")
                    except sqlite3.OperationalError:
                        pass
            
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Error asegurando campos de tabla: {e}")
    
    def get_enriched_trades(
        self,
        asset: Optional[str] = None,
        status: Optional[str] = None,
        days: int = 30,
        limit: int = 1000
    ) -> List[Dict]:
        """
        Obtiene trades enriquecidos con todos los campos necesarios
        
        Returns:
            Lista de trades con campos formateados para visualización
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Construir query
            query = 'SELECT * FROM trade_executions WHERE 1=1'
            params = []
            
            # Filtro de fecha
            since = datetime.now() - timedelta(days=days)
            query += ' AND timestamp > ?'
            params.append(since.isoformat())
            
            # Filtro de activo
            if asset:
                query += ' AND asset = ?'
                params.append(asset.upper())
            
            # Filtro de estado
            if status:
                query += ' AND status = ?'
                params.append(status.upper())
            
            # Ordenar y limitar
            query += ' ORDER BY timestamp DESC LIMIT ?'
            params.append(limit)
            
            cursor.execute(query, params)
            trades = [dict(row) for row in cursor.fetchall()]
            
            # Enriquecer cada trade
            enriched = []
            for trade in trades:
                enriched.append(self._enrich_trade(trade))
            
            conn.close()
            return enriched
        
        except Exception as e:
            logger.error(f"Error obteniendo trades enriquecidos: {e}")
            return []
    
    def _enrich_trade(self, trade: Dict) -> Dict:
        """
        Enriquece un trade individual con todos los campos formateados
        """
        enriched = dict(trade)
        
        # 1. Formatear fecha/hora
        if enriched.get('timestamp'):
            try:
                dt = datetime.fromisoformat(enriched['timestamp'])
                enriched['timestamp_formatted'] = dt.strftime('%d/%m/%Y, %H:%M:%S %p')
            except:
                enriched['timestamp_formatted'] = enriched.get('timestamp', '')
        
        # 2. Normalizar activo
        if enriched.get('asset'):
            enriched['asset_display'] = enriched['asset'].upper()
        
        # 3. Normalizar dirección
        if enriched.get('direction'):
            direction = enriched['direction'].upper()
            enriched['direction_display'] = direction
            enriched['direction_icon'] = '📈 CALL' if direction == 'CALL' else '📉 PUT'
        
        # 4. Formatear precios de entrada
        if enriched.get('entry_price'):
            enriched['entry_price_formatted'] = f"{float(enriched['entry_price']):.5f}"
        
        # 5. Formatear precios de salida
        if enriched.get('exit_price'):
            enriched['exit_price_formatted'] = f"{float(enriched['exit_price']):.5f}"
        else:
            enriched['exit_price_formatted'] = '-'
        
        # 6. Normalizar resultado
        result = enriched.get('result', '').upper() if enriched.get('result') else 'ABIERTA'
        if result not in ['WIN', 'LOSS', 'DRAW']:
            result = 'ABIERTA'
        
        enriched['result_display'] = result
        enriched['result_icon'] = {
            'WIN': '✅ GANANCIA',
            'LOSS': '❌ PÉRDIDA',
            'DRAW': '↔️ EMPATE',
            'ABIERTA': '🔵 ABIERTA'
        }.get(result, result)
        
        enriched['result_class'] = {
            'WIN': 'win',
            'LOSS': 'loss',
            'DRAW': 'draw',
            'ABIERTA': 'open'
        }.get(result, 'open')
        
        # 7. Formatear ganancia/pérdida
        if enriched.get('profit') is not None:
            profit = float(enriched['profit'])
            enriched['profit_formatted'] = f"{profit:+.2f}"
            enriched['profit_class'] = 'positive' if profit >= 0 else 'negative'
            enriched['profit_symbol'] = '+' if profit >= 0 else ''
        else:
            enriched['profit_formatted'] = '-'
            enriched['profit_class'] = 'neutral'
            enriched['profit_symbol'] = ''
        
        # 8. Formatear porcentaje de ganancia
        if enriched.get('profit_percent') is not None:
            enriched['profit_percent_formatted'] = f"{float(enriched['profit_percent']):.2f}%"
        else:
            enriched['profit_percent_formatted'] = '-'
        
        # 9. Calcular y formatear duración
        if enriched.get('entry_time') and enriched.get('exit_time'):
            try:
                entry = datetime.fromisoformat(enriched['entry_time'])
                exit_t = datetime.fromisoformat(enriched['exit_time'])
                duration = exit_t - entry
                seconds = int(duration.total_seconds())
                enriched['duration_seconds'] = seconds
                enriched['duration_formatted'] = self._format_duration(seconds)
            except:
                enriched['duration_seconds'] = 0
                enriched['duration_formatted'] = '-'
        else:
            enriched['duration_seconds'] = 0
            enriched['duration_formatted'] = '-'
        
        # 10. Modelo utilizado
        enriched['model_name'] = enriched.get('model_name', 'Default Model')
        
        # 11. Confianza del modelo
        if enriched.get('model_confidence') is not None:
            confidence = float(enriched.get('model_confidence', 0)) * 100
            enriched['model_confidence_formatted'] = f"{confidence:.1f}%"
        elif enriched.get('confidence') is not None:
            confidence = float(enriched.get('confidence', 0)) * 100
            enriched['model_confidence_formatted'] = f"{confidence:.1f}%"
        else:
            enriched['model_confidence_formatted'] = '-'
        
        # 12. Estado actual
        status = enriched.get('status', 'OPEN').upper()
        enriched['status_display'] = status
        enriched['status_icon'] = {
            'OPEN': '🔵 ABIERTA',
            'CLOSED': '🟢 CERRADA'
        }.get(status, status)
        
        # 13. ID de operación
        enriched['operation_id'] = f"OP-{enriched.get('id', 0):06d}"
        
        # 14. Timestamp ISO para sorting
        enriched['timestamp_iso'] = enriched.get('timestamp', '')
        
        return enriched
    
    def _format_duration(self, seconds: int) -> str:
        """Formatea duración en segundos a formato legible"""
        if seconds < 60:
            return f"{seconds}s"
        elif seconds < 3600:
            minutes = seconds // 60
            secs = seconds % 60
            return f"{minutes}m {secs}s" if secs > 0 else f"{minutes}m"
        else:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            return f"{hours}h {minutes}m" if minutes > 0 else f"{hours}h"
    
    def export_to_csv(
        self,
        asset: Optional[str] = None,
        status: Optional[str] = None,
        days: int = 30,
        limit: int = 10000
    ) -> str:
        """
        Exporta trades a CSV completamente formateado y compatible con Excel
        
        Returns:
            String con contenido CSV listo para descargar
        """
        try:
            trades = self.get_enriched_trades(asset, status, days, limit)
            
            if not trades:
                return self._create_empty_csv()
            
            # Headers del CSV
            headers = [
                'ID Operación',
                'Fecha y Hora',
                'Activo',
                'Dirección',
                'Precio Entrada',
                'Precio Salida',
                'Resultado',
                'Ganancia/Pérdida',
                'Porcentaje',
                'Duración',
                'Modelo IA',
                'Confianza',
                'Estado',
                'Timestamp'
            ]
            
            # Crear CSV en memoria
            output = StringIO()
            writer = csv.writer(output, lineterminator='\n', quoting=csv.QUOTE_MINIMAL)
            
            # Escribir headers
            writer.writerow(headers)
            
            # Escribir datos
            for trade in trades:
                row = [
                    trade.get('operation_id', ''),
                    trade.get('timestamp_formatted', ''),
                    trade.get('asset_display', ''),
                    trade.get('direction_display', ''),
                    trade.get('entry_price_formatted', ''),
                    trade.get('exit_price_formatted', ''),
                    trade.get('result_display', ''),
                    trade.get('profit_formatted', ''),
                    trade.get('profit_percent_formatted', ''),
                    trade.get('duration_formatted', ''),
                    trade.get('model_name', ''),
                    trade.get('model_confidence_formatted', ''),
                    trade.get('status_display', ''),
                    trade.get('timestamp', '')
                ]
                writer.writerow(row)
            
            # Agregar resumen al final
            stats = self.calculate_statistics(trades)
            writer.writerow([])  # Línea en blanco
            writer.writerow(['RESUMEN ESTADÍSTICO'])
            writer.writerow(['Total Operaciones', stats['total']])
            writer.writerow(['Ganancias', stats['wins']])
            writer.writerow(['Pérdidas', stats['losses']])
            writer.writerow(['Empates', stats['draws']])
            writer.writerow(['Tasa de Acierto', f"{stats['win_rate']:.2f}%"])
            writer.writerow(['Ganancia Total', f"{stats['total_profit']:+.2f}"])
            writer.writerow(['Ganancia Promedio', f"{stats['avg_profit']:+.2f}"])
            
            return output.getvalue()
        
        except Exception as e:
            logger.error(f"Error exportando CSV: {e}")
            return self._create_empty_csv()
    
    def _create_empty_csv(self) -> str:
        """Crea un CSV con headers pero sin datos"""
        headers = [
            'ID Operación',
            'Fecha y Hora',
            'Activo',
            'Dirección',
            'Precio Entrada',
            'Precio Salida',
            'Resultado',
            'Ganancia/Pérdida',
            'Porcentaje',
            'Duración',
            'Modelo IA',
            'Confianza',
            'Estado',
            'Timestamp'
        ]
        
        output = StringIO()
        writer = csv.writer(output, lineterminator='\n')
        writer.writerow(headers)
        
        return output.getvalue()
    
    def calculate_statistics(self, trades: List[Dict]) -> Dict:
        """Calcula estadísticas del historial"""
        if not trades:
            return {
                'total': 0,
                'wins': 0,
                'losses': 0,
                'draws': 0,
                'open': 0,
                'win_rate': 0.0,
                'total_profit': 0.0,
                'avg_profit': 0.0,
                'avg_confidence': 0.0
            }
        
        # Contar resultados
        wins = len([t for t in trades if t.get('result_display') == 'WIN'])
        losses = len([t for t in trades if t.get('result_display') == 'LOSS'])
        draws = len([t for t in trades if t.get('result_display') == 'DRAW'])
        open_trades = len([t for t in trades if t.get('status_display') == 'OPEN'])
        
        # Calcular ganancias
        total_profit = sum(float(t.get('profit', 0)) for t in trades if t.get('profit') is not None)
        
        # Calcular promedio
        closed_trades = len([t for t in trades if t.get('status_display') == 'CLOSED'])
        avg_profit = total_profit / closed_trades if closed_trades > 0 else 0.0
        
        # Calcular tasa de acierto
        completed = wins + losses + draws
        win_rate = (wins / completed * 100) if completed > 0 else 0.0
        
        # Confianza promedio
        confidences = [
            float(t.get('model_confidence', 0)) * 100 if t.get('model_confidence') else 
            float(t.get('confidence', 0)) * 100 if t.get('confidence') else 0
            for t in trades
        ]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        
        return {
            'total': len(trades),
            'wins': wins,
            'losses': losses,
            'draws': draws,
            'open': open_trades,
            'win_rate': win_rate,
            'total_profit': total_profit,
            'avg_profit': avg_profit,
            'avg_confidence': avg_confidence
        }
    
    def get_asset_statistics(self, days: int = 30) -> Dict[str, Dict]:
        """Obtiene estadísticas por activo"""
        try:
            trades = self.get_enriched_trades(days=days, limit=10000)
            
            assets_stats = {}
            for trade in trades:
                asset = trade.get('asset_display', 'UNKNOWN')
                if asset not in assets_stats:
                    assets_stats[asset] = {
                        'total': 0,
                        'wins': 0,
                        'losses': 0,
                        'total_profit': 0.0,
                        'win_rate': 0.0
                    }
                
                stats = assets_stats[asset]
                stats['total'] += 1
                
                if trade.get('result_display') == 'WIN':
                    stats['wins'] += 1
                elif trade.get('result_display') == 'LOSS':
                    stats['losses'] += 1
                
                if trade.get('profit') is not None:
                    stats['total_profit'] += float(trade['profit'])
            
            # Calcular win rates
            for asset in assets_stats:
                completed = assets_stats[asset]['wins'] + assets_stats[asset]['losses']
                if completed > 0:
                    assets_stats[asset]['win_rate'] = (assets_stats[asset]['wins'] / completed * 100)
            
            return assets_stats
        
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas por activo: {e}")
            return {}
