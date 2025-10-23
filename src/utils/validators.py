"""
Input validation utilities for the application.
"""
import re
from typing import Tuple, Optional
import pandas as pd

class SymbolValidator:
    """Validates stock and crypto symbols."""
    
    STOCK_PATTERN = re.compile(r'^[A-Za-z0-9\-\.]+$')
    CRYPTO_PATTERN = re.compile(r'^[A-Za-z0-9]+\-[A-Za-z]+$')
    
    @classmethod
    def validate_symbol(cls, symbol: str) -> Tuple[bool, Optional[str]]:
        """Validate symbol format and return (is_valid, error_message)."""
        if not symbol or not isinstance(symbol, str):
            return False, "Symbol cannot be empty"
        
        symbol = symbol.strip().upper()
        
        if len(symbol) < 1 or len(symbol) > 20:
            return False, "Symbol must be 1-20 characters"
        
        if cls.STOCK_PATTERN.match(symbol) or cls.CRYPTO_PATTERN.match(symbol):
            return True, None
        
        return False, "Invalid symbol format. Use letters, numbers, hyphens, and dots only."

class DataValidator:
    """Validates financial data."""
    
    @staticmethod
    def validate_price_data(df: pd.DataFrame) -> Tuple[bool, Optional[str]]:
        """Validate price data DataFrame."""
        if df.empty:
            return False, "DataFrame is empty"
        
        required_columns = ['Open', 'High', 'Low', 'Close', 'Volume']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            return False, f"Missing required columns: {missing_columns}"
        
        # Check for negative prices
        price_columns = ['Open', 'High', 'Low', 'Close']
        for col in price_columns:
            if (df[col] < 0).any():
                return False, f"Negative prices found in {col} column"
        
        return True, None
