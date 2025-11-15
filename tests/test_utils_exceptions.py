"""
Tests for custom exceptions.
"""

import pytest

from src.utils.exceptions import StockDataError, ValidationError


class TestStockDataError:
    """Test StockDataError exception."""
    
    def test_stock_data_error_creation(self):
        """Test creating StockDataError."""
        error = StockDataError("Test error message")
        
        assert isinstance(error, Exception)
        assert str(error) == "Test error message"
    
    def test_stock_data_error_inheritance(self):
        """Test that StockDataError inherits from Exception."""
        error = StockDataError("Test")
        
        assert isinstance(error, Exception)
    
    def test_stock_data_error_raising(self):
        """Test raising StockDataError."""
        with pytest.raises(StockDataError, match="Test error"):
            raise StockDataError("Test error message")


class TestValidationError:
    """Test ValidationError exception."""
    
    def test_validation_error_creation(self):
        """Test creating ValidationError."""
        error = ValidationError("Invalid input")
        
        assert isinstance(error, Exception)
        assert str(error) == "Invalid input"
    
    def test_validation_error_inheritance(self):
        """Test that ValidationError inherits from Exception."""
        error = ValidationError("Test")
        
        assert isinstance(error, Exception)
    
    def test_validation_error_raising(self):
        """Test raising ValidationError."""
        with pytest.raises(ValidationError, match="Invalid"):
            raise ValidationError("Invalid input")

