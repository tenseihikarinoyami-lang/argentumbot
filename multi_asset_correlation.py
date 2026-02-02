"""
Multi-Asset Correlation Analysis - Phase 4 Implementation
Análisis de correlaciones entre múltiples activos para decisiones más informadas.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
from scipy import stats
from scipy.cluster.hierarchy import dendrogram, linkage, fcluster
from scipy.spatial.distance import pdist, squareform
import logging
import json
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class MultiAssetCorrelationAnalyzer:
    """
    Analizador de correlaciones entre múltiples activos.
    
    Detecta:
    - Correlaciones positivas/negativas
    - Cambios de correlación en el tiempo
    - Clustering de activos similares
    - Factores de riesgo compartidos
    """
    
    def __init__(self, window_size: int = 60, min_assets: int = 2):
        """
        Inicializa el analizador.
        
        Args:
            window_size: Ventana móvil para cálculo de correlación (períodos)
            min_assets: Mínimo de activos para análisis
        """
        self.window_size = window_size
        self.min_assets = min_assets
        self.asset_prices: Dict[str, List[float]] = {}
        self.correlation_matrix: Optional[pd.DataFrame] = None
        self.last_update: Optional[datetime] = None
    
    def add_asset_price(self, asset_name: str, price: float) -> None:
        """Añade un nuevo precio a la serie de un activo."""
        if asset_name not in self.asset_prices:
            self.asset_prices[asset_name] = []
        
        self.asset_prices[asset_name].append(price)
        
        # Mantener tamaño de ventana
        if len(self.asset_prices[asset_name]) > self.window_size * 10:
            self.asset_prices[asset_name] = self.asset_prices[asset_name][-self.window_size * 10:]
    
    def add_asset_prices(self, asset_name: str, prices: List[float]) -> None:
        """Añade una lista de precios a un activo."""
        self.asset_prices[asset_name] = prices[-self.window_size * 10:]
    
    def calculate_correlations(self, method: str = 'pearson') -> Dict[str, Dict[str, float]]:
        """
        Calcula matriz de correlaciones entre todos los activos.
        
        Args:
            method: 'pearson', 'spearman', o 'kendall'
            
        Returns:
            Matriz de correlaciones como diccionario
        """
        if len(self.asset_prices) < self.min_assets:
            logger.warning(f"Se necesitan al menos {self.min_assets} activos. Actual: {len(self.asset_prices)}")
            return {}
        
        # Crear DataFrame con retornos
        returns_data = {}
        for asset, prices in self.asset_prices.items():
            if len(prices) > 1:
                prices_array = np.array(prices)
                returns = np.diff(prices_array) / prices_array[:-1]  # Retornos porcentuales
                returns_data[asset] = returns
        
        if not returns_data:
            return {}
        
        # Alinear longitudes (usar la más corta)
        min_len = min(len(r) for r in returns_data.values())
        returns_data = {k: v[-min_len:] for k, v in returns_data.items()}
        
        df_returns = pd.DataFrame(returns_data)
        
        # Calcular correlación
        self.correlation_matrix = df_returns.corr(method=method)
        self.last_update = datetime.now()
        
        # Convertir a diccionario
        return self.correlation_matrix.to_dict()
    
    def get_correlation(self, asset1: str, asset2: str) -> Optional[float]:
        """Obtiene correlación entre dos activos específicos."""
        if self.correlation_matrix is None:
            return None
        
        try:
            return float(self.correlation_matrix.loc[asset1, asset2])
        except (KeyError, ValueError):
            return None
    
    def find_correlated_assets(self, target_asset: str, min_correlation: float = 0.5,
                              exclude_self: bool = True) -> Dict[str, float]:
        """
        Encuentra activos correlacionados con uno específico.
        
        Args:
            target_asset: Activo de referencia
            min_correlation: Umbral mínimo de correlación (en valor absoluto)
            exclude_self: Excluir correlación consigo mismo
            
        Returns:
            Dict con activos correlacionados y sus valores
        """
        if self.correlation_matrix is None:
            return {}
        
        if target_asset not in self.correlation_matrix.index:
            logger.warning(f"Activo {target_asset} no encontrado")
            return {}
        
        correlations = self.correlation_matrix[target_asset].copy()
        
        if exclude_self:
            correlations = correlations.drop(target_asset, errors='ignore')
        
        # Filtrar por umbral
        correlated = correlations[abs(correlations) >= min_correlation]
        return correlated.to_dict()
    
    def detect_divergence(self, asset1: str, asset2: str, window: int = 20) -> Dict[str, Any]:
        """
        Detecta divergencia entre dos activos correlacionados.
        
        Útil para identificar oportunidades de reversión a la media.
        
        Args:
            asset1, asset2: Nombres de activos
            window: Ventana para cálculo de divergencia
            
        Returns:
            Dict con métricas de divergencia
        """
        if asset1 not in self.asset_prices or asset2 not in self.asset_prices:
            return {'error': 'Uno o ambos activos no encontrados'}
        
        prices1 = np.array(self.asset_prices[asset1][-window:])
        prices2 = np.array(self.asset_prices[asset2][-window:])
        
        if len(prices1) < 2 or len(prices2) < 2:
            return {'error': 'Datos insuficientes'}
        
        # Normalizar precios al rango [0, 1]
        norm1 = (prices1 - prices1.min()) / (prices1.max() - prices1.min()) if prices1.max() > prices1.min() else prices1
        norm2 = (prices2 - prices2.min()) / (prices2.max() - prices2.min()) if prices2.max() > prices2.min() else prices2
        
        # Calcular divergencia
        divergence = np.abs(norm1 - norm2)
        
        return {
            'mean_divergence': float(np.mean(divergence)),
            'max_divergence': float(np.max(divergence)),
            'current_divergence': float(divergence[-1]),
            'divergence_trend': 'increasing' if divergence[-1] > divergence[-5] else 'decreasing',
            'mean_reversion_probability': float(1 - divergence[-1])
        }
    
    def cluster_assets(self, method: str = 'ward') -> Dict[str, Any]:
        """
        Agrupa activos en clusters basado en correlaciones.
        
        Activos en el mismo cluster se mueven juntos.
        
        Args:
            method: Método de linkage ('ward', 'complete', 'average')
            
        Returns:
            Información de clusters
        """
        if self.correlation_matrix is None or self.correlation_matrix.shape[0] < 2:
            return {'error': 'Datos insuficientes para clustering'}
        
        # Convertir correlación a distancia
        distance_matrix = 1 - self.correlation_matrix.abs()
        
        # Jerarquical clustering
        condensed_dist = pdist(distance_matrix, metric='euclidean')
        Z = linkage(condensed_dist, method=method)
        
        # Cortar árbol a nivel de 3 clusters
        clusters = fcluster(Z, t=3, criterion='maxclust')
        
        # Agrupar activos
        cluster_groups = {}
        for asset, cluster_id in zip(self.correlation_matrix.index, clusters):
            if cluster_id not in cluster_groups:
                cluster_groups[cluster_id] = []
            cluster_groups[cluster_id].append(asset)
        
        return {
            'clusters': cluster_groups,
            'num_clusters': len(cluster_groups),
            'cluster_interpretation': {
                1: 'Activos con movimientos fuertes similares',
                2: 'Activos con movimientos moderados',
                3: 'Activos defensivos/anticíclicos'
            }
        }
    
    def calculate_portfolio_diversification(self, weights: Dict[str, float]) -> Dict[str, Any]:
        """
        Calcula métrica de diversificación del portafolio.
        
        Args:
            weights: Dict con pesos de cada activo
            
        Returns:
            Métricas de diversificación
        """
        if self.correlation_matrix is None:
            return {'error': 'Matriz de correlación no disponible'}
        
        assets = list(weights.keys())
        w = np.array([weights.get(a, 0) for a in self.correlation_matrix.index])
        
        # Matriz de correlación
        corr_matrix = self.correlation_matrix.values
        
        # Volatilidad del portafolio
        portfolio_variance = w.T @ corr_matrix @ w
        portfolio_volatility = np.sqrt(portfolio_variance)
        
        # Índice de diversificación
        num_assets = len([w_i for w_i in w if w_i > 0])
        diversification_ratio = num_assets / (num_assets if num_assets > 0 else 1)
        
        # Correlación promedio
        mask = ~np.eye(len(corr_matrix), dtype=bool)
        avg_correlation = np.mean(corr_matrix[mask])
        
        return {
            'portfolio_volatility': float(portfolio_volatility),
            'num_holdings': num_assets,
            'diversification_ratio': float(diversification_ratio),
            'average_correlation': float(avg_correlation),
            'diversification_quality': 'good' if avg_correlation < 0.3 else 'moderate' if avg_correlation < 0.6 else 'poor'
        }
    
    def identify_risk_factors(self, variance_explained_threshold: float = 0.7) -> Dict[str, Any]:
        """
        Identifica factores de riesgo comunes mediante PCA.
        
        Args:
            variance_explained_threshold: Umbral de varianza explicada
            
        Returns:
            Componentes principales e interpretación
        """
        try:
            from sklearn.decomposition import PCA
        except ImportError:
            return {'error': 'scikit-learn no disponible. Instala con: pip install scikit-learn'}
        
        if len(self.asset_prices) < 2:
            return {'error': 'Datos insuficientes'}
        
        # Preparar datos
        returns_data = {}
        for asset, prices in self.asset_prices.items():
            if len(prices) > 1:
                prices_array = np.array(prices)
                returns = np.diff(prices_array) / prices_array[:-1]
                returns_data[asset] = returns
        
        min_len = min(len(r) for r in returns_data.values())
        returns_data = {k: v[-min_len:] for k, v in returns_data.items()}
        
        X = np.array(list(returns_data.values())).T
        
        # PCA
        pca = PCA()
        pca.fit(X)
        
        # Encontrar número de componentes para explicar la varianza
        cumsum = np.cumsum(pca.explained_variance_ratio_)
        n_components = np.argmax(cumsum >= variance_explained_threshold) + 1
        
        return {
            'risk_factors': int(n_components),
            'variance_explained': float(cumsum[n_components - 1]),
            'principal_components': pca.explained_variance_ratio_[:n_components].tolist(),
            'factor_interpretation': 'La mayoría del riesgo viene de ' + str(n_components) + ' factor(es) común(es)'
        }
    
    def get_summary(self) -> Dict[str, Any]:
        """Obtiene resumen completo del análisis."""
        if not self.asset_prices:
            return {'error': 'No hay datos de activos'}
        
        correlations = self.calculate_correlations()
        
        summary = {
            'num_assets': len(self.asset_prices),
            'assets': list(self.asset_prices.keys()),
            'data_points_per_asset': {k: len(v) for k, v in self.asset_prices.items()},
            'correlation_analysis': correlations if correlations else 'Insuficientes datos',
            'last_update': self.last_update.isoformat() if self.last_update else None,
            'asset_clusters': self.cluster_assets(),
            'risk_factors': self.identify_risk_factors()
        }
        
        return summary
