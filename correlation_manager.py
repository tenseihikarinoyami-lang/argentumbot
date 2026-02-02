"""
Correlation Manager - Manages currency correlations for asset grouping and trading strategies.

Type Hints: Phase 3 Implementation
- All methods have proper type annotations
- Supports multi-currency asset correlation tracking
"""

import json
from typing import Dict, List, Optional, Set
from logger_config import setup_logger

logger = setup_logger(__name__)


class CorrelationManager:
    """Manages correlation groups for currency pairs and related assets."""
    
    def __init__(self, correlations_path: str = 'asset_correlations.json') -> None:
        """
        Initialize correlation manager from JSON configuration.
        
        Args:
            correlations_path: Path to asset correlations JSON file
        """
        try:
            with open(correlations_path, 'r') as f:
                self.correlations: Dict[str, List[str]] = json.load(f)
            self.currency_to_group: Dict[str, str] = self._build_currency_map()
            logger.info(f"Loaded correlation groups from {correlations_path}")
        except FileNotFoundError:
            logger.error(f"Correlations file not found: {correlations_path}")
            self.correlations = {}
            self.currency_to_group = {}
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in correlations file: {e}")
            self.correlations = {}
            self.currency_to_group = {}

    def _build_currency_map(self) -> Dict[str, str]:
        """
        Build map of each asset to its primary correlation group.
        
        An asset can belong to multiple groups (e.g., EUR/USD is in EUR and USD)
        but is assigned to the first group found for simplicity.
        
        Returns:
            Dictionary mapping assets to their correlation group
        """
        mapping: Dict[str, str] = {}
        for group, assets in self.correlations.items():
            for asset in assets:
                # Assign to first group found; complex logic could handle multiple memberships
                if asset not in mapping:
                    mapping[asset] = group
        return mapping

    def get_correlation_group(self, asset: str) -> Optional[str]:
        """
        Get correlation group for a given asset.
        
        Handles special cases for OTC asset names with space-separated suffixes.
        Searches by full name, clean name, and base/quote currencies.
        
        Args:
            asset: Asset symbol (e.g., 'EUR/USD', 'EUR/USD (OTC)')
            
        Returns:
            Correlation group name or None if not found
        """
        # Handle OTC asset names like "EUR/USD (OTC)"
        clean_asset = asset.split(' ')[0]
        
        # Search by full asset name first
        if asset in self.currency_to_group:
            return self.currency_to_group[asset]
        if clean_asset in self.currency_to_group:
            return self.currency_to_group[clean_asset]
            
        # Search by base/quote currencies
        parts = clean_asset.split('/')
        if len(parts) == 2:
            base, quote = parts
            if base in self.correlations:
                return base
            if quote in self.correlations:
                return quote
        
        logger.debug(f"No correlation group found for asset: {asset}")
        return None
    
    def get_correlated_assets(self, asset: str) -> List[str]:
        """
        Get list of assets correlated with the given asset.
        
        Args:
            asset: Asset symbol
            
        Returns:
            List of correlated assets, empty list if not found
        """
        group = self.get_correlation_group(asset)
        if group and group in self.correlations:
            return self.correlations[group]
        return []
    
    def is_correlated(self, asset1: str, asset2: str) -> bool:
        """
        Check if two assets are in the same correlation group.
        
        Args:
            asset1: First asset symbol
            asset2: Second asset symbol
            
        Returns:
            True if assets are in the same correlation group
        """
        group1 = self.get_correlation_group(asset1)
        group2 = self.get_correlation_group(asset2)
        return group1 is not None and group1 == group2