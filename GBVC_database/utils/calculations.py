"""
Business calculations for KPIs.
"""

import logging
import pandas as pd

logger = logging.getLogger(__name__)


def calculate_kpis(df: pd.DataFrame) -> dict:
    """Calculate KPI metrics from dataset."""
    kpis = {}
    
    try:
        # Total Hectares
        hectare_cols = ['Hectaresclearedha', 'HectaresRestored', 'CropAreaHectares']
        existing_hectares = [col for col in hectare_cols if col in df.columns]
        if existing_hectares:
            kpis['total_hectares'] = df[existing_hectares].sum().sum()
        else:
            kpis['total_hectares'] = 0
        
        # Charcoal Production
        if 'CharcoalproducedKgs' in df.columns:
            kpis['total_charcoal_produced'] = df['CharcoalproducedKgs'].sum()
        else:
            kpis['total_charcoal_produced'] = 0
        
        # Total Revenue
        if 'TotalSalesR' in df.columns:
            kpis['total_revenue'] = df['TotalSalesR'].sum()
        else:
            kpis['total_revenue'] = 0
        
        # Profit (Revenue - Expenses)
        # TODO: Add expense columns when available
        kpis['total_profit'] = kpis['total_revenue']  # For now, profit = revenue
        
        logger.info(f"Calculated KPIs: {list(kpis.keys())}")
        
    except Exception as e:
        logger.error(f"Error calculating KPIs: {e}", exc_info=True)
        kpis = {
            'total_hectares': 0,
            'total_charcoal_produced': 0,
            'total_revenue': 0,
            'total_profit': 0
        }
    
    return kpis