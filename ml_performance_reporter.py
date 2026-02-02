"""
ML/AI Performance Reporter - Sends hourly ML model performance metrics to Telegram
Monitors learning progress, accuracy, confidence scores, and model health
"""

import threading
import time
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from logger_config import setup_logger

logger = setup_logger(__name__)


class MLPerformanceReporter:
    """
    Monitors and reports ML/AI model performance.
    
    Features:
    - Every 2 hours: sends performance summary to Telegram
    - Tracks win rate, learning progress, accuracy
    - Monitors confidence score distribution
    - Detects model degradation
    - Reports ML vs strategy confidence comparison
    """
    
    def __init__(self, notifier, database, ml_model, check_interval_minutes: int = 120):
        """
        Initialize ML performance reporter.
        
        Args:
            notifier: Notifier instance (from notifications.py)
            database: TradingDatabase instance
            ml_model: ML model instance
            check_interval_minutes: How often to send report (default: 120 = 2 hours)
        """
        self.notifier = notifier
        self.database = database
        self.ml_model = ml_model
        self.check_interval_minutes = check_interval_minutes
        self.running: bool = False
        self.thread: Optional[threading.Thread] = None
        self.last_report_time: Optional[datetime] = None
        self.last_health_assessment: Dict[str, Any] = {'score': 100, 'status': '✅ EXCELENTE', 'emoji': '💚', 'issues': []}
        
        # Track metrics for trend detection
        self.previous_stats: Optional[Dict[str, Any]] = None
        
        logger.info(f"[ML-REPORTER] Initialized with {check_interval_minutes}min report interval")
    
    def start(self) -> None:
        """Start the ML performance reporting thread."""
        if self.running:
            logger.warning("[ML-REPORTER] Already running")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._reporting_loop, daemon=True, name="MLReporter")
        self.thread.start()
        logger.info("[ML-REPORTER] Started ML performance reporting thread")
    
    def stop(self) -> None:
        """Stop the ML performance reporting thread."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("[ML-REPORTER] Stopped ML performance reporting thread")
    
    def _reporting_loop(self) -> None:
        """Main reporting loop - runs in background thread."""
        logger.info("[ML-REPORTER] Reporting loop started")
        
        # Do initial report immediately
        self._generate_and_send_report()
        
        while self.running:
            try:
                # Sleep for configured interval
                time.sleep(self.check_interval_minutes * 60)
                
                if self.running:
                    self._generate_and_send_report()
            
            except Exception as e:
                logger.error(f"[ML-REPORTER] Error in reporting loop: {e}")
                time.sleep(60)  # Sleep before retry on error
    
    def _generate_and_send_report(self) -> None:
        """Generate ML performance report and send to Telegram."""
        try:
            logger.info("[ML-REPORTER] Generating ML performance report...")
            
            # Get statistics from database
            stats = self.database.get_statistics()
            
            # Calculate ML metrics
            ml_metrics = self._calculate_ml_metrics(stats)
            
            # Detect trends
            trends = self._detect_trends(stats)
            
            # Format and send message
            message = self._format_report_message(stats, ml_metrics, trends)
            self.notifier.send_telegram_message(message)
            
            # Update last health assessment for external access
            self.last_health_assessment = ml_metrics.get('model_health', self.last_health_assessment)
            
            self.last_report_time = datetime.now()
            logger.info("[ML-REPORTER] ML performance report sent to Telegram")
        
        except Exception as e:
            logger.error(f"[ML-REPORTER] Error generating report: {e}")

    def get_current_health(self) -> Dict[str, Any]:
        """
        Get the latest model health assessment.
        
        Returns:
            Dictionary with health score and status
        """
        return self.last_health_assessment

    def update_health_now(self) -> Dict[str, Any]:
        """
        Force an immediate health assessment update without sending a report.
        Useful for real-time decision making.
        """
        try:
            stats = self.database.get_statistics()
            health = self._assess_model_health(stats)
            self.last_health_assessment = health
            return health
        except Exception as e:
            logger.error(f"[ML-REPORTER] Error updating health: {e}")
            return self.last_health_assessment
    
    def _calculate_ml_metrics(self, stats: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate ML-specific metrics.
        
        Args:
            stats: Database statistics
            
        Returns:
            Dictionary with ML metrics
        """
        try:
            metrics = {
                'total_signals': stats.get('total', 0),
                'win_rate': stats.get('win_rate', 0),
                'total_profit': stats.get('total_profit', 0),
                'ml_trained': self.ml_model.is_trained if self.ml_model else False,
                'confidence_distribution': self._get_confidence_distribution(stats),
                'recent_win_rate': self.database.get_recent_win_rate(last_n=50),
                'ml_accuracy': self._calculate_ml_accuracy(stats),
                'learning_progress': self._calculate_learning_progress(stats),
                'model_health': self._assess_model_health(stats)
            }
            
            return metrics
        
        except Exception as e:
            logger.warning(f"[ML-REPORTER] Error calculating metrics: {e}")
            return {}
    
    def _get_confidence_distribution(self, stats: Dict[str, Any]) -> Dict[str, int]:
        """
        Get distribution of confidence scores.
        
        Args:
            stats: Database statistics
            
        Returns:
            Dictionary with confidence distribution
        """
        try:
            # Get recent signals
            recent_signals = self.database.get_recent_signals(limit=100)
            
            distribution = {
                'very_high': 0,   # > 80%
                'high': 0,         # 70-80%
                'medium': 0,       # 60-70%
                'low': 0,          # 50-60%
                'very_low': 0      # < 50%
            }
            
            for signal in recent_signals:
                confidence = signal.get('confidence', 0.5)
                if confidence > 0.80:
                    distribution['very_high'] += 1
                elif confidence > 0.70:
                    distribution['high'] += 1
                elif confidence > 0.60:
                    distribution['medium'] += 1
                elif confidence > 0.50:
                    distribution['low'] += 1
                else:
                    distribution['very_low'] += 1
            
            return distribution
        
        except Exception as e:
            logger.debug(f"[ML-REPORTER] Error getting confidence distribution: {e}")
            return {}
    
    def _calculate_ml_accuracy(self, stats: Dict[str, Any]) -> float:
        """
        Calculate ML model accuracy from recent signals.
        
        Args:
            stats: Database statistics
            
        Returns:
            Accuracy percentage (0-1)
        """
        try:
            # Use recent win rate as proxy for ML accuracy
            recent_wr = self.database.get_recent_win_rate(last_n=100)
            return recent_wr if recent_wr else stats.get('win_rate', 0) / 100.0
        except:
            return stats.get('win_rate', 0) / 100.0
    
    def _calculate_learning_progress(self, stats: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate learning progress metrics.
        
        Args:
            stats: Database statistics
            
        Returns:
            Dictionary with learning progress info
        """
        try:
            total_signals = stats.get('total', 0)
            
            # Determine learning phase
            if total_signals < 50:
                phase = "INICIAL"
                progress_pct = (total_signals / 50) * 100
            elif total_signals < 200:
                phase = "ENTRENAMIENTO"
                progress_pct = ((total_signals - 50) / 150) * 100
            elif total_signals < 500:
                phase = "REFINAMIENTO"
                progress_pct = ((total_signals - 200) / 300) * 100
            else:
                phase = "OPTIMIZACIÓN"
                progress_pct = min(100, ((total_signals - 500) / 500) * 100)
            
            return {
                'phase': phase,
                'progress_pct': progress_pct,
                'total_signals': total_signals,
                'signals_to_next_phase': max(0, [50, 200, 500, 1000][min(3, int(total_signals / 250))] - total_signals)
            }
        
        except Exception as e:
            logger.debug(f"[ML-REPORTER] Error calculating learning progress: {e}")
            return {}
    
    def _assess_model_health(self, stats: Dict[str, Any]) -> Dict[str, Any]:
        """
        Assess overall model health.
        
        Args:
            stats: Database statistics
            
        Returns:
            Dictionary with health assessment
        """
        try:
            win_rate = stats.get('win_rate', 0)
            total_signals = stats.get('total', 0)
            recent_wr = self.database.get_recent_win_rate(last_n=50)
            
            health_score = 0
            issues = []
            
            # Check overall win rate
            if win_rate >= 55:
                health_score += 30
            elif win_rate >= 50:
                health_score += 20
            elif win_rate >= 45:
                health_score += 10
            else:
                issues.append("Win rate below 45%")
            
            # Check recent performance
            if recent_wr and recent_wr >= 55:
                health_score += 30
            elif recent_wr and recent_wr >= 50:
                health_score += 20
            else:
                issues.append("Recent win rate declining")
            
            # Check sample size
            if total_signals >= 200:
                health_score += 20
            elif total_signals >= 100:
                health_score += 10
            else:
                issues.append(f"Only {total_signals} signals (limited data)")
            
            # Check consistency
            if recent_wr and win_rate and abs(recent_wr - (win_rate / 100.0)) < 0.10:
                health_score += 20
            else:
                issues.append("Performance inconsistent")
            
            # Determine health status
            if health_score >= 80:
                status = "✅ EXCELENTE"
                emoji = "💚"
            elif health_score >= 60:
                status = "👍 BUENO"
                emoji = "💛"
            elif health_score >= 40:
                status = "⚠️ REGULAR"
                emoji = "🧡"
            else:
                status = "❌ DEFICIENTE"
                emoji = "❤️"
            
            return {
                'score': health_score,
                'status': status,
                'emoji': emoji,
                'issues': issues
            }
        
        except Exception as e:
            logger.debug(f"[ML-REPORTER] Error assessing model health: {e}")
            return {'score': 50, 'status': 'DESCONOCIDO', 'emoji': '❓', 'issues': []}
    
    def _detect_trends(self, stats: Dict[str, Any]) -> Dict[str, str]:
        """
        Detect trends in model performance.
        
        Args:
            stats: Database statistics
            
        Returns:
            Dictionary with trend information
        """
        trends = {
            'overall': '➡️ Estable',
            'recent': '➡️ Estable'
        }
        
        try:
            current_wr = stats.get('win_rate', 0)
            recent_wr = self.database.get_recent_win_rate(last_n=50)
            
            # Determine overall trend
            if current_wr >= 55:
                trends['overall'] = '📈 Mejorando'
            elif current_wr >= 50:
                trends['overall'] = '➡️ Estable'
            else:
                trends['overall'] = '📉 Decayendo'
            
            # Determine recent trend
            if recent_wr and recent_wr >= 55:
                trends['recent'] = '📈 Mejorando'
            elif recent_wr and recent_wr >= 50:
                trends['recent'] = '➡️ Estable'
            elif recent_wr:
                trends['recent'] = '📉 Decayendo'
        
        except Exception as e:
            logger.debug(f"[ML-REPORTER] Error detecting trends: {e}")
        
        return trends
    
    def _format_report_message(self, stats: Dict[str, Any], 
                              ml_metrics: Dict[str, Any],
                              trends: Dict[str, str]) -> str:
        """
        Format ML performance report message.
        
        Args:
            stats: Database statistics
            ml_metrics: ML metrics
            trends: Trend information
            
        Returns:
            Formatted message
        """
        try:
            total_signals = stats.get('total', 0)
            win_rate = stats.get('win_rate', 0)
            profit = stats.get('total_profit', 0)
            recent_wr = ml_metrics.get('recent_win_rate', 0)
            ml_trained = ml_metrics.get('ml_trained', False)
            health = ml_metrics.get('model_health', {})
            learning = ml_metrics.get('learning_progress', {})
            
            message = (
                f"🤖 *REPORTE ML/IA CADA 2 HORAS* 🤖\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"*📊 RENDIMIENTO GENERAL:*\n"
                f"  • Total Señales: {total_signals}\n"
                f"  • Win Rate: {win_rate:.1f}%\n"
                f"  • Ganancia: ${profit:,.2f}\n"
                f"  • Últimas 50: {recent_wr*100:.1f}% ✓\n\n"
            )
            
            # ML Training status
            message += f"*🧠 ESTADO DEL MODELO ML:*\n"
            if ml_trained:
                message += f"  ✅ Modelo Entrenado\n"
            else:
                message += f"  ⏳ Entrenamiento en progreso\n"
            
            # Learning progress
            if learning:
                phase = learning.get('phase', 'DESCONOCIDO')
                progress = learning.get('progress_pct', 0)
                progress_bar = '█' * int(progress / 10) + '░' * (10 - int(progress / 10))
                message += f"  • Fase: {phase}\n"
                message += f"  • Progreso: [{progress_bar}] {progress:.0f}%\n"
                message += f"  • Señales para siguiente fase: {learning.get('signals_to_next_phase', 0)}\n\n"
            else:
                message += "\n"
            
            # Model health
            health_emoji = health.get('emoji', '❓')
            health_status = health.get('status', 'DESCONOCIDO')
            message += f"*{health_emoji} SALUD DEL MODELO:*\n"
            message += f"  • Estado: {health_status}\n"
            message += f"  • Score: {health.get('score', 0)}/100\n"
            
            # Issues if any
            issues = health.get('issues', [])
            if issues:
                message += f"  • Alertas:\n"
                for issue in issues:
                    message += f"    ⚠️ {issue}\n"
            
            message += f"\n"
            
            # Trends
            message += f"*📈 TENDENCIAS:*\n"
            message += f"  • Tendencia General: {trends.get('overall', '➡️ Estable')}\n"
            message += f"  • Tendencia Reciente: {trends.get('recent', '➡️ Estable')}\n\n"
            
            # Confidence distribution
            confidence = ml_metrics.get('confidence_distribution', {})
            if confidence:
                message += f"*📊 DISTRIBUCIÓN DE CONFIANZA:*\n"
                very_high = confidence.get('very_high', 0)
                high = confidence.get('high', 0)
                medium = confidence.get('medium', 0)
                low = confidence.get('low', 0)
                very_low = confidence.get('very_low', 0)
                total = very_high + high + medium + low + very_low
                
                if total > 0:
                    message += f"  • Muy Alta (>80%): {very_high} ({very_high*100//total if total else 0}%)\n"
                    message += f"  • Alta (70-80%): {high} ({high*100//total if total else 0}%)\n"
                    message += f"  • Media (60-70%): {medium} ({medium*100//total if total else 0}%)\n"
                    message += f"  • Baja (50-60%): {low} ({low*100//total if total else 0}%)\n"
                    message += f"  • Muy Baja (<50%): {very_low} ({very_low*100//total if total else 0}%)\n"
            
            message += f"\n⏰ *Reporte:* {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            
            return message
        
        except Exception as e:
            logger.error(f"[ML-REPORTER] Error formatting report: {e}")
            return "❌ Error generando reporte de ML"
