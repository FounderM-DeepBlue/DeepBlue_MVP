"""
Tests for validation utilities.
"""

import pytest
import pandas as pd

from src.utils.validators import SymbolValidator, DataValidator


class TestSymbolValidator:
    """Test SymbolValidator class."""
    
    def test_validate_symbol_valid_stock(self):
        """Test validation of valid stock symbols."""
        valid_symbols = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'AMZN']
        
        for symbol in valid_symbols:
            is_valid, error = SymbolValidator.validate_symbol(symbol)
            assert is_valid is True
            assert error is None
    
    def test_validate_symbol_valid_crypto(self):
        """Test validation of valid crypto symbols."""
        valid_crypto = ['BTC-USD', 'ETH-USD', 'BTC-EUR']
        
        for symbol in valid_crypto:
            is_valid, error = SymbolValidator.validate_symbol(symbol)
            assert is_valid is True
            assert error is None
    
    def test_validate_symbol_empty_string(self):
        """Test validation of empty string."""
        is_valid, error = SymbolValidator.validate_symbol('')
        
        assert is_valid is False
        assert error is not None
        assert 'empty' in error.lower()
    
    def test_validate_symbol_none(self):
        """Test validation of None."""
        is_valid, error = SymbolValidator.validate_symbol(None)
        
        assert is_valid is False
        assert error is not None
    
    def test_validate_symbol_too_long(self):
        """Test validation of symbol that's too long."""
        long_symbol = 'A' * 25  # 25 characters
        
        is_valid, error = SymbolValidator.validate_symbol(long_symbol)
        
        assert is_valid is False
        assert '20' in error or 'length' in error.lower()
    
    def test_validate_symbol_invalid_characters(self):
        """Test validation of symbols with invalid characters."""
        invalid_symbols = ['AAPL@', 'MSFT#', 'GOOGL$', 'TSLA%']
        
        for symbol in invalid_symbols:
            is_valid, error = SymbolValidator.validate_symbol(symbol)
            assert is_valid is False
            assert error is not None
    
    def test_validate_symbol_case_insensitive(self):
        """Test that validation is case-insensitive (converts to upper)."""
        is_valid, error = SymbolValidator.validate_symbol('aapl')
        
        assert is_valid is True
    
    def test_validate_symbol_with_dots(self):
        """Test validation of symbols with dots (e.g., BRK.B)."""
        is_valid, error = SymbolValidator.validate_symbol('BRK.B')
        
        assert is_valid is True
    
    def test_validate_symbol_with_hyphens(self):
        """Test validation of symbols with hyphens."""
        is_valid, error = SymbolValidator.validate_symbol('BTC-USD')
        
        assert is_valid is True


class TestDataValidator:
    """Test DataValidator class."""
    
    def test_validate_price_data_valid(self):
        """Test validation of valid price data."""
        df = pd.DataFrame({
            'Open': [100, 101, 102],
            'High': [105, 106, 107],
            'Low': [95, 96, 97],
            'Close': [103, 104, 105],
            'Volume': [1000000, 1100000, 1200000]
        })
        
        is_valid, error = DataValidator.validate_price_data(df)
        
        assert is_valid is True
        assert error is None
    
    def test_validate_price_data_empty(self):
        """Test validation of empty DataFrame."""
        df = pd.DataFrame()
        
        is_valid, error = DataValidator.validate_price_data(df)
        
        assert is_valid is False
        assert error is not None
        assert 'empty' in error.lower()
    
    def test_validate_price_data_missing_columns(self):
        """Test validation with missing required columns."""
        df = pd.DataFrame({
            'Open': [100, 101],
            'High': [105, 106]
            # Missing Low, Close, Volume
        })
        
        is_valid, error = DataValidator.validate_price_data(df)
        
        assert is_valid is False
        assert error is not None
        assert 'Missing' in error or 'columns' in error.lower()
    
    def test_validate_price_data_negative_prices(self):
        """Test validation with negative prices."""
        df = pd.DataFrame({
            'Open': [100, -101],  # Negative price
            'High': [105, 106],
            'Low': [95, 96],
            'Close': [103, 104],
            'Volume': [1000000, 1100000]
        })
        
        is_valid, error = DataValidator.validate_price_data(df)
        
        assert is_valid is False
        assert error is not None
        assert 'negative' in error.lower() or 'Negative' in error
    
    def test_validate_price_data_zero_prices(self):
        """Test validation with zero prices (should be valid)."""
        df = pd.DataFrame({
            'Open': [0, 101],  # Zero price (edge case)
            'High': [105, 106],
            'Low': [0, 96],
            'Close': [103, 104],
            'Volume': [1000000, 1100000]
        })
        
        is_valid, error = DataValidator.validate_price_data(df)
        
        # Zero prices are technically valid (though unusual)
        assert is_valid is True
    
    def test_validate_price_data_missing_single_column(self):
        """Test validation with one missing column."""
        df = pd.DataFrame({
            'Open': [100, 101],
            'High': [105, 106],
            'Low': [95, 96],
            'Close': [103, 104]
            # Missing Volume
        })
        
        is_valid, error = DataValidator.validate_price_data(df)
        
        assert is_valid is False
        assert 'Volume' in error
    
    def test_validate_price_data_all_columns_present(self):
        """Test that all required columns are checked."""
        required_columns = ['Open', 'High', 'Low', 'Close', 'Volume']
        
        for missing_col in required_columns:
            df = pd.DataFrame({
                col: [100, 101] if col != missing_col else None
                for col in required_columns
            })
            # Remove the missing column
            df = df.drop(columns=[missing_col])
            
            is_valid, error = DataValidator.validate_price_data(df)
            
            assert is_valid is False
            assert missing_col in error

