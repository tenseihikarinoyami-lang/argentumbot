"""
Hyperparameter Optimizer - Fase 2
Optimización automática de parámetros del modelo ML y indicadores.
Usa backtesting para evaluar combinaciones de parámetros.
"""

import logging
import json
from typing import Dict, List, Any, Tuple, Optional
from itertools import product
import numpy as np
from datetime import datetime
import pandas as pd

logger = logging.getLogger(__name__)


class HyperparameterOptimizer:
    """
    Optimizador de hiperparámetros usando backtesting.
    
    Características:
    - Grid search / Random search
    - Soporte para múltiples métricas
    - Guardado de configuraciones óptimas
    - Análisis de sensibilidad
    """
    
    def __init__(self, backtest_engine, config: Dict[str, Any]):
        """
        Inicializa el optimizador.
        
        Args:
            backtest_engine: Instancia de BacktestEngine
            config: Configuración base
        """
        self.backtest_engine = backtest_engine
        self.config = config
        self.optimization_history: List[Dict[str, Any]] = []
        self.best_config: Optional[Dict[str, Any]] = None
        
        logger.info("[HYPER-OPT] HyperparameterOptimizer inicializado")
    
    def optimize(
        self,
        asset: str,
        dataframe: pd.DataFrame,
        search_space: Dict[str, List[Any]],
        metric: str = 'win_rate',
        method: str = 'grid'
    ) -> Dict[str, Any]:
        """
        Ejecuta optimización de parámetros.
        
        Args:
            asset: Símbolo del activo
            dataframe: DataFrame histórico
            search_space: Espacio de búsqueda {param: [valores]}
            metric: Métrica a optimizar ('win_rate', 'profit_factor', 'sharpe')
            method: Método de búsqueda ('grid', 'random')
            
        Returns:
            Dict con configuración óptima y resultados
        """
        logger.info(f"[HYPER-OPT] Iniciando optimización {method} para {asset}...")
        logger.info(f"[HYPER-OPT] Espacio de búsqueda: {search_space}")
        
        # Generar combinaciones
        if method == 'grid':
            combinations = self._generate_grid_combinations(search_space)
        elif method == 'random':
            combinations = self._generate_random_combinations(search_space, n_iterations=50)
        else:
            raise ValueError(f"Método desconocido: {method}")
        
        logger.info(f"[HYPER-OPT] Evaluando {len(combinations)} combinaciones...")
        
        best_score = -float('inf')
        best_params = None
        best_stats = None
        
        for i, params in enumerate(combinations, 1):
            try:
                # Aplicar parámetros temporalmente
                original_config = self._save_config()
                self._apply_params(params)
                
                # Ejecutar backtest
                stats = self.backtest_engine.run_backtest(asset, dataframe)
                
                # Calcular métrica
                score = self._calculate_metric(stats, metric)
                
                # Guardar resultado
                result = {
                    'iteration': i,
                    'params': params,
                    'score': score,
                    'stats': {
                        'win_rate': stats.win_rate,
                        'net_profit': stats.net_profit,
                        'profit_factor': stats.profit_factor,
                        'sharpe_ratio': stats.sharpe_ratio,
                        'max_drawdown': stats.max_drawdown,
                        'total_trades': stats.total_trades
                    }
                }
                self.optimization_history.append(result)
                
                # Actualizar mejor
                if score > best_score:
                    best_score = score
                    best_params = params
                    best_stats = result['stats']
                    logger.info(f"[HYPER-OPT] ✅ Nueva mejor config ({i}/{len(combinations)}): {metric}={score:.4f}")
                
                # Restaurar config
                self._restore_config(original_config)
            
            except Exception as e:
                logger.error(f"[HYPER-OPT] Error en iteración {i}: {e}")
                self._restore_config(original_config)
                continue
        
        # Guardar mejor configuración
        self.best_config = {
            'params': best_params,
            'metric': metric,
            'score': best_score,
            'stats': best_stats,
            'timestamp': datetime.now().isoformat()
        }
        
        logger.info(f"[HYPER-OPT] ✅ Optimización completada")
        logger.info(f"[HYPER-OPT] Mejor configuración: {best_params}")
        logger.info(f"[HYPER-OPT] Mejor score ({metric}): {best_score:.4f}")
        
        return self.best_config
    
    def _generate_grid_combinations(self, search_space: Dict[str, List[Any]]) -> List[Dict[str, Any]]:
        """Genera todas las combinaciones (grid search)."""
        params_names = list(search_space.keys())
        params_values = [search_space[name] for name in params_names]
        
        combinations = []
        for values in product(*params_values):
            combinations.append(dict(zip(params_names, values)))
        
        return combinations
    
    def _generate_random_combinations(self, search_space: Dict[str, List[Any]], n_iterations: int) -> List[Dict[str, Any]]:
        """Genera combinaciones aleatorias (random search)."""
        combinations = []
        
        for _ in range(n_iterations):
            params = {}
            for param_name, param_values in search_space.items():
                params[param_name] = np.random.choice(param_values)
            combinations.append(params)
        
        return combinations
    
    def _apply_params(self, params: Dict[str, Any]) -> None:
        """Aplica parámetros a la configuración."""
        for key, value in params.items():
            if '.' in key:
                # Parámetro anidado (ej: ml_settings.min_confidence)
                parts = key.split('.')
                config = self.config
                for part in parts[:-1]:
                    if part not in config:
                        config[part] = {}
                    config = config[part]
                config[parts[-1]] = value
            else:
                self.config[key] = value
    
    def _calculate_metric(self, stats, metric: str) -> float:
        """Calcula métrica de evaluación."""
        if metric == 'win_rate':
            return stats.win_rate
        elif metric == 'profit_factor':
            return stats.profit_factor
        elif metric == 'sharpe':
            return stats.sharpe_ratio
        elif metric == 'net_profit':
            return stats.net_profit
        elif metric == 'roi':
            # Asumir capital inicial de 1000
            return stats.net_profit / 1000.0
        else:
            return stats.win_rate
    
    def _save_config(self) -> Dict[str, Any]:
        """Guarda estado actual de configuración."""
        import copy
        return copy.deepcopy(self.config)
    
    def _restore_config(self, saved_config: Dict[str, Any]) -> None:
        """Restaura configuración guardada."""
        self.config = saved_config
    
    def sensitivity_analysis(
        self,
        asset: str,
        dataframe: pd.DataFrame,
        base_params: Dict[str, Any],
        param_name: str,
        param_range: List[Any]
    ) -> List[Dict[str, Any]]:
        """
        Análisis de sensibilidad para un parámetro.
        
        Args:
            asset: Símbolo del activo
            dataframe: DataFrame histórico
            base_params: Parámetros base
            param_name: Parámetro a variar
            param_range: Rango de valores
            
        Returns:
            Lista de resultados para cada valor
        """
        logger.info(f"[HYPER-OPT] Iniciando análisis de sensibilidad para {param_name}...")
        
        results = []
        
        for value in param_range:
            try:
                params = base_params.copy()
                params[param_name] = value
                
                original_config = self._save_config()
                self._apply_params(params)
                
                stats = self.backtest_engine.run_backtest(asset, dataframe)
                
                result = {
                    'param_value': value,
                    'win_rate': stats.win_rate,
                    'net_profit': stats.net_profit,
                    'sharpe_ratio': stats.sharpe_ratio,
                    'total_trades': stats.total_trades
                }
                results.append(result)
                
                logger.debug(f"[HYPER-OPT] {param_name}={value}: WR={stats.win_rate*100:.1f}%")
                
                self._restore_config(original_config)
            
            except Exception as e:
                logger.error(f"[HYPER-OPT] Error en valor {value}: {e}")
        
        logger.info(f"[HYPER-OPT] ✅ Análisis de sensibilidad completado")
        return results
    
    def export_optimal_config(self, filepath: str) -> None:
        """Exporta configuración óptima a JSON."""
        if not self.best_config:
            logger.warning("[HYPER-OPT] No hay configuración óptima para exportar")
            return
        
        try:
            with open(filepath, 'w') as f:
                json.dump(self.best_config, f, indent=2, default=str)
            
            logger.info(f"[HYPER-OPT] Configuración exportada a {filepath}")
        except Exception as e:
            logger.error(f"[HYPER-OPT] Error exportando: {e}")
    
    def import_optimal_config(self, filepath: str) -> bool:
        """Importa configuración óptima desde JSON."""
        try:
            with open(filepath, 'r') as f:
                self.best_config = json.load(f)
            
            logger.info(f"[HYPER-OPT] Configuración importada desde {filepath}")
            return True
        except Exception as e:
            logger.error(f"[HYPER-OPT] Error importando: {e}")
            return False
    
    def get_optimization_report(self) -> Dict[str, Any]:
        """Obtiene reporte de optimización."""
        if not self.optimization_history:
            return {
                'status': 'No optimization run yet',
                'total_iterations': 0,
                'best_score': 0,
                'best_params': None,
                'top_5': []
            }
        
        # Mejores 5 configuraciones
        sorted_history = sorted(
            self.optimization_history,
            key=lambda x: x['score'],
            reverse=True
        )
        
        first_score = self.optimization_history[0]['score'] if self.optimization_history else 0
        final_score = sorted_history[0]['score'] if sorted_history else 0
        
        # Calcular mejora
        if first_score != 0:
            percent_improvement = ((final_score - first_score) / abs(first_score)) * 100
        else:
            percent_improvement = 0
        
        return {
            'total_iterations': len(self.optimization_history),
            'best_score': final_score,
            'best_params': sorted_history[0]['params'] if sorted_history else None,
            'top_5': [
                {
                    'params': r['params'],
                    'score': r['score'],
                    'stats': r['stats']
                }
                for r in sorted_history[:5]
            ],
            'improvement': {
                'first_score': first_score,
                'final_score': final_score,
                'percent_improvement': percent_improvement
            }
        }


if __name__ == '__main__':
    print("✅ HyperparameterOptimizer module ready")
