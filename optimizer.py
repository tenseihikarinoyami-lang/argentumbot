"""
Parameter Optimization Module - Uses Optuna for hyperparameter optimization.

Type Hints: Phase 3 Implementation
- Objective function properly typed with optuna.Trial parameter
- Return types indicate numerical optimization objectives
- ParameterOptimizer class with comprehensive type hints
- Robust error handling and logging throughout
"""

import optuna
import json
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from logger_config import setup_logger
from database import TradingDatabase
from indicators import TechnicalIndicators
from signal_generator import SignalGenerator

logger = setup_logger(__name__)

# Configuration constants
DEFAULT_DB_PATH: str = 'trading_signals.db'
DEFAULT_CONFIG_PATH: str = 'config.json'
DEFAULT_DAYS_TO_BACKTEST: int = 30
MIN_SIGNALS_REQUIRED: int = 100
MIN_SIGNALS_FOR_OPTIMIZATION: int = 50
DEFAULT_N_TRIALS: int = 300


class ParameterOptimizer:
    """Hyperparameter optimizer using Optuna for trading signal parameters."""

    def __init__(
        self,
        db_path: str = DEFAULT_DB_PATH,
        config_path: str = DEFAULT_CONFIG_PATH,
        days_to_backtest: int = DEFAULT_DAYS_TO_BACKTEST
    ) -> None:
        """
        Initialize parameter optimizer.
        
        Args:
            db_path: Path to trading database
            config_path: Path to configuration JSON file
            days_to_backtest: Number of days of historical data to use
            
        Raises:
            FileNotFoundError: If configuration file not found
            ValueError: If insufficient data available
        """
        self.db_path = db_path
        self.config_path = config_path
        self.days_to_backtest = days_to_backtest
        self.config: Dict[str, Any] = {}
        self.signals_data: List[Dict[str, Any]] = []
        
        self._load_configuration()
        self._load_signals_data()

    def _load_configuration(self) -> None:
        """
        Load configuration from JSON file.
        
        Raises:
            FileNotFoundError: If config file not found
            json.JSONDecodeError: If config JSON is invalid
        """
        try:
            with open(self.config_path, 'r') as f:
                self.config = json.load(f)
            logger.info(f"Configuration loaded from {self.config_path}")
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {self.config_path}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration: {e}")
            raise

    def _load_signals_data(self) -> None:
        """
        Load historical signals from database.
        
        Raises:
            ValueError: If insufficient data available
        """
        try:
            db = TradingDatabase(db_path=self.db_path)
            cutoff_date = datetime.now() - timedelta(days=self.days_to_backtest)
            self.signals_data = db.get_signals_by_date(cutoff_date)
            
            logger.info(f"Loaded {len(self.signals_data)} signals from database")
            
            if len(self.signals_data) < MIN_SIGNALS_REQUIRED:
                raise ValueError(
                    f"Insufficient data: {len(self.signals_data)} signals found, "
                    f"but {MIN_SIGNALS_REQUIRED} required"
                )
        except Exception as e:
            logger.error(f"Error loading signals data: {e}")
            raise

    def objective(self, trial: optuna.Trial) -> float:
        """
        Objective function for Optuna parameter optimization.
        
        Tests parameter combinations and returns profit per signal metric.
        
        Args:
            trial: Optuna trial object for parameter suggestion
            
        Returns:
            Profit-per-signal metric (float) to maximize
        """
        try:
            # Create trial configuration with suggested parameters
            trial_config = self.config.copy()
            trial_config['indicators'] = self.config['indicators'].copy()
            
            # Suggest parameter ranges
            trial_config['indicators']['rsi_period'] = trial.suggest_int('rsi_period', 8, 20)
            trial_config['indicators']['rsi_overbought'] = trial.suggest_int('rsi_overbought', 65, 85)
            trial_config['indicators']['rsi_oversold'] = trial.suggest_int('rsi_oversold', 15, 35)
            trial_config['indicators']['bb_period'] = trial.suggest_int('bb_period', 15, 35)
            trial_config['indicators']['bb_std'] = trial.suggest_float('bb_std', 1.8, 3.0)
            trial_config['indicators']['stochastic_k'] = trial.suggest_int('stochastic_k', 8, 20)
            trial_config['indicators']['adx_min_strength'] = trial.suggest_int('adx_min_strength', 18, 30)

            total_profit: float = 0.0
            signals_generated: int = 0

            # Initialize calculators with trial parameters
            temp_indicators_calculator = TechnicalIndicators(trial_config)
            temp_signal_generator = SignalGenerator(trial_config)

            # Backtest simulation with historical signals
            for signal_record in self.signals_data:
                try:
                    indicators_json = json.loads(signal_record['indicators'])
                    if 'df_data' not in indicators_json:
                        continue
                    
                    # Reconstruct dataframe
                    df = pd.DataFrame(indicators_json['df_data'])
                    df['time'] = pd.to_datetime(df['time'])
                    df.set_index('time', inplace=True)

                    # Recalculate indicators with trial parameters
                    recalculated_indicators = temp_indicators_calculator.calculate_all(df)
                    if not recalculated_indicators:
                        continue

                    # Check if asset is OTC
                    asset_lower = signal_record['asset'].lower()
                    is_otc = '_otc' in asset_lower or '(otc)' in asset_lower
                    
                    # Generate signal with trial parameters
                    new_signal = temp_signal_generator.generate_signal(
                        signal_record['asset'], 
                        recalculated_indicators, 
                        recalculated_indicators,
                        is_otc,
                        is_optimization=True
                    )
                    
                    # Simulate trading outcome
                    if new_signal:
                        signals_generated += 1
                        entry_price: float = signal_record.get('entry_price', 0.0)
                        exit_price: float = signal_record.get('exit_price', 0.0)
                        payout: float = signal_record.get('payout', 85) / 100.0

                        # Calculate profit/loss
                        if new_signal['direction'] == 'CALL' and exit_price > entry_price:
                            total_profit += payout
                        elif new_signal['direction'] == 'PUT' and exit_price < entry_price:
                            total_profit += payout
                        elif exit_price == entry_price:
                            pass  # Draw - no change
                        else:
                            total_profit -= 1.0  # Loss

                except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
                    logger.debug(f"Error processing signal record: {e}")
                    continue

            # Penalize insufficient signal generation
            if signals_generated < MIN_SIGNALS_FOR_OPTIMIZATION:
                logger.debug(f"Trial generated only {signals_generated} signals, penalizing")
                return -1000.0

            # Normalize profit by signal count
            result = total_profit / signals_generated if signals_generated > 0 else -1000.0
            return result
        except Exception as e:
            logger.error(f"Error in objective function: {e}")
            return -1000.0

    def optimize(self, n_trials: int = DEFAULT_N_TRIALS) -> Tuple[float, Dict[str, Any]]:
        """
        Run optimization study.
        
        Args:
            n_trials: Number of trials to run
            
        Returns:
            Tuple of (best_value, best_params)
        """
        try:
            logger.info(f"Starting optimization with {n_trials} trials...")
            study = optuna.create_study(direction='maximize')
            study.optimize(self.objective, n_trials=n_trials, n_jobs=-1)
            
            logger.info(f"Optimization completed. Best value: {study.best_value:.4f}")
            return study.best_value, study.best_params
        except Exception as e:
            logger.error(f"Error during optimization: {e}")
            raise

    def get_suggested_config(self) -> Dict[str, Any]:
        """
        Get full suggested configuration based on best optimization results.
        
        Returns:
            Updated configuration dictionary with optimized parameters
        """
        _, best_params = self.optimize()
        suggested_config = self.config['indicators'].copy()
        suggested_config.update(best_params)
        return suggested_config


# Script execution
if __name__ == '__main__':
    try:
        print("🚀 INICIANDO OPTIMIZADOR DE PARÁMETROS (VERSIÓN 3.0) 🚀")
        
        # Initialize optimizer
        optimizer = ParameterOptimizer(
            db_path=DEFAULT_DB_PATH,
            config_path=DEFAULT_CONFIG_PATH,
            days_to_backtest=DEFAULT_DAYS_TO_BACKTEST
        )
        
        print(f"✅ {len(optimizer.signals_data)} signals loaded for backtest.")
        
        # Run optimization
        best_value, best_params = optimizer.optimize(n_trials=DEFAULT_N_TRIALS)
        
        print("\n\n🎉 OPTIMIZACIÓN COMPLETADA 🎉")
        print(f"Mejor resultado (profit/señal simulado): {best_value:.4f}")
        print("Parámetros óptimos encontrados:")
        print(json.dumps(best_params, indent=4))
        
        print("\n📋 Copia y pega estos valores en tu archivo `config.json` en la sección `indicators`.")
        
        suggested_config = optimizer.get_suggested_config()
        print("\n--- Configuración sugerida para 'indicators' ---")
        print(json.dumps(suggested_config, indent=2))
        print("---------------------------------------------")
        
    except ValueError as e:
        logger.error(f"Validation error: {e}")
        print(f"❌ Error: {e}")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"❌ Fatal error: {e}")