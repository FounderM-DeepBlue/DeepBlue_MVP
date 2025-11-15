"""
Tests for technical analysis functions.
"""

import pytest
import numpy as np
import pandas as pd

from src.data.technical_analysis import (
    calculate_indicators,
    get_early_entry_price,
    get_mid_entry_price,
    get_deep_entry_price,
    calculate_price_forecast,
    _ensure_float
)


class TestCalculateIndicators:
    """Test calculate_indicators function."""
    
    def test_calculate_indicators_basic(self, sample_stock_data):
        """Test basic indicator calculation."""
        result = calculate_indicators(sample_stock_data)
        
        # Check moving averages
        assert 'MA20' in result.columns
        assert 'MA50' in result.columns
        assert 'MA100' in result.columns
        assert 'MA200' in result.columns
        
        # Check RSI
        assert 'RSI' in result.columns
        
        # Check MACD
        assert 'MACD' in result.columns
        assert 'MACD_Signal' in result.columns
        assert 'MACD_Histogram' in result.columns
        
        # Check Bollinger Bands
        assert 'BB_Middle' in result.columns
        assert 'BB_Upper' in result.columns
        assert 'BB_Lower' in result.columns
        
        # Check support/resistance
        assert 'Support' in result.columns
        assert 'Resistance' in result.columns
        
        # Check volume indicators
        assert 'Volume_MA' in result.columns
        assert 'Volume_Ratio' in result.columns
    
    def test_calculate_indicators_moving_averages(self, sample_stock_data):
        """Test moving average calculations."""
        result = calculate_indicators(sample_stock_data)
        
        # First 19 values should be NaN for MA20
        assert result['MA20'].iloc[:19].isna().all()
        # Last value should be calculated
        assert not pd.isna(result['MA20'].iloc[-1])
        
        # MA20 should be mean of last 20 closes
        expected_ma20 = sample_stock_data['Close'].iloc[-20:].mean()
        assert result['MA20'].iloc[-1] == pytest.approx(expected_ma20, abs=0.01)
    
    def test_calculate_indicators_rsi_bounds(self, sample_stock_data):
        """Test RSI is within 0-100 bounds."""
        result = calculate_indicators(sample_stock_data)
        
        # First 13 values should be NaN
        assert result['RSI'].iloc[:13].isna().all()
        
        # Valid RSI values should be between 0 and 100
        valid_rsi = result['RSI'].dropna()
        assert (valid_rsi >= 0).all()
        assert (valid_rsi <= 100).all()
    
    def test_calculate_indicators_bollinger_bands(self, sample_stock_data):
        """Test Bollinger Bands calculation."""
        result = calculate_indicators(sample_stock_data)
        
        # Upper band should be >= middle band
        valid_indices = ~result['BB_Upper'].isna()
        assert (result['BB_Upper'][valid_indices] >= result['BB_Middle'][valid_indices]).all()
        
        # Lower band should be <= middle band
        assert (result['BB_Lower'][valid_indices] <= result['BB_Middle'][valid_indices]).all()
    
    def test_calculate_indicators_support_resistance(self, sample_stock_data):
        """Test support and resistance calculations."""
        result = calculate_indicators(sample_stock_data)
        
        # Support should be <= Low
        valid_indices = ~result['Support'].isna()
        assert (result['Support'][valid_indices] <= result['Low'][valid_indices]).all()
        
        # Resistance should be >= High
        assert (result['Resistance'][valid_indices] >= result['High'][valid_indices]).all()
    
    def test_calculate_indicators_does_not_modify_original(self, sample_stock_data):
        """Test that original DataFrame is not modified."""
        original_close = sample_stock_data['Close'].copy()
        result = calculate_indicators(sample_stock_data)
        
        # Original should be unchanged
        pd.testing.assert_series_equal(sample_stock_data['Close'], original_close)


class TestEarlyEntryEdgeCases:
    """Additional edge-case tests for early entry calculation."""

    def test_get_early_entry_returns_nan_without_enough_values(self):
        """Return NaN when neither support nor low data is available."""
        df = pd.DataFrame({
            'Open': [float('nan')] * 25,
            'High': [float('nan')] * 25,
            'Low': [float('nan')] * 25,
            'Close': [float('nan')] * 25,
            'Volume': [float('nan')] * 25
        })

        result = get_early_entry_price(df)

        assert pd.isna(result)

    def test_get_early_entry_returns_low_when_present(self, sample_stock_data):
        """Use the minimum low when other indicators are missing."""
        short_df = sample_stock_data.head(25).copy()
        short_df['Support'] = float('nan')
        short_df['RSI'] = float('nan')

        result = get_early_entry_price(short_df)

        assert not pd.isna(result)


class TestDeepEntryEdgeCases:
    """Additional deep entry tests."""

    def test_get_deep_entry_uses_early_entry_if_mid_missing(self, sample_stock_data_with_indicators):
        """Deep entry should fall back to early entry when mid is NaN."""
        early_entry = 92.0
        result = get_deep_entry_price(
            sample_stock_data_with_indicators,
            early_entry=early_entry,
            mid_entry=np.nan
        )

        assert result <= early_entry


class TestPriceForecastErrors:
    """Tests around price forecast fallbacks."""

    def test_calculate_price_forecast_handles_exceptions(self, sample_stock_data_with_indicators, monkeypatch):
        """Forecast should fall back if a calculation fails."""
        def raise_polyfit(*args, **kwargs):
            raise ValueError("boom")

        monkeypatch.setattr("src.data.technical_analysis.np.polyfit", raise_polyfit)

        result = calculate_price_forecast(sample_stock_data_with_indicators)

        assert pd.isna(result["predicted_price"])
        assert result["confidence"] == 0


class TestGetEarlyEntryPrice:
    """Test get_early_entry_price function."""
    
    def test_get_early_entry_price_success(self, sample_stock_data_with_indicators):
        """Test successful early entry price calculation."""
        result = get_early_entry_price(sample_stock_data_with_indicators)
        
        assert not pd.isna(result)
        assert isinstance(result, float)
        assert result > 0
    
    def test_get_early_entry_price_insufficient_data(self):
        """Test with insufficient data."""
        empty_df = pd.DataFrame()
        result = get_early_entry_price(empty_df)
        
        assert pd.isna(result)
    
    def test_get_early_entry_price_short_data(self):
        """Test with data shorter than 20 days."""
        short_data = pd.DataFrame({
            'Open': [100] * 10,
            'High': [101] * 10,
            'Low': [99] * 10,
            'Close': [100.5] * 10,
            'Volume': [1000000] * 10
        })
        result = get_early_entry_price(short_data)
        
        assert pd.isna(result)
    
    def test_get_early_entry_price_uses_minimum(self, sample_stock_data_with_indicators):
        """Test that early entry uses minimum of support, low, and RSI buy."""
        # Modify data to have clear minimum
        df = sample_stock_data_with_indicators.copy()
        df.loc[df.index[-10:], 'Support'] = 95.0
        df.loc[df.index[-10:], 'Low'] = 98.0
        
        result = get_early_entry_price(df)
        
        # Should be minimum of available values
        assert result <= 98.0


class TestGetMidEntryPrice:
    """Test get_mid_entry_price function."""
    
    def test_get_mid_entry_price_success(self, sample_stock_data_with_indicators):
        """Test successful mid entry price calculation."""
        result = get_mid_entry_price(sample_stock_data_with_indicators)
        
        assert not pd.isna(result)
        assert isinstance(result, float)
        assert result > 0
    
    def test_get_mid_entry_price_insufficient_data(self):
        """Test with insufficient data."""
        empty_df = pd.DataFrame()
        result = get_mid_entry_price(empty_df)
        
        assert pd.isna(result)
    
    def test_get_mid_entry_price_with_early_entry_cap(self, sample_stock_data_with_indicators):
        """Test that mid entry is capped by early entry."""
        early_entry = 95.0
        result = get_mid_entry_price(sample_stock_data_with_indicators, early_entry=early_entry)
        
        if not pd.isna(result):
            assert result <= early_entry


class TestGetDeepEntryPrice:
    """Test get_deep_entry_price function."""
    
    def test_get_deep_entry_price_success(self, sample_stock_data_with_indicators):
        """Test successful deep entry price calculation."""
        result = get_deep_entry_price(sample_stock_data_with_indicators)
        
        assert not pd.isna(result)
        assert isinstance(result, float)
        assert result > 0
    
    def test_get_deep_entry_price_insufficient_data(self):
        """Test with insufficient data."""
        empty_df = pd.DataFrame()
        result = get_deep_entry_price(empty_df)
        
        assert pd.isna(result)
    
    def test_get_deep_entry_price_with_caps(self, sample_stock_data_with_indicators):
        """Test that deep entry is capped by mid and early entry."""
        early_entry = 95.0
        mid_entry = 97.0
        result = get_deep_entry_price(
            sample_stock_data_with_indicators,
            early_entry=early_entry,
            mid_entry=mid_entry
        )
        
        if not pd.isna(result):
            assert result <= mid_entry


class TestCalculatePriceForecast:
    """Test calculate_price_forecast function."""
    
    def test_calculate_price_forecast_success(self, sample_stock_data_with_indicators):
        """Test successful price forecast calculation."""
        result = calculate_price_forecast(sample_stock_data_with_indicators)
        
        assert 'predicted_price' in result
        assert 'confidence' in result
        assert 'trend_slope' in result
        assert 'current_ma72' in result
        assert 'current_price' in result
        assert 'bias' in result
        
        assert 0 <= result['confidence'] <= 100
    
    def test_calculate_price_forecast_insufficient_data(self):
        """Test with insufficient data."""
        empty_df = pd.DataFrame()
        result = calculate_price_forecast(empty_df)
        
        assert pd.isna(result['predicted_price'])
        assert result['confidence'] == 0
    
    def test_calculate_price_forecast_short_data(self):
        """Test with data shorter than 72 days."""
        short_data = pd.DataFrame({
            'Close': [100] * 50
        })
        result = calculate_price_forecast(short_data)
        
        assert pd.isna(result['predicted_price']) or result['confidence'] == 0


class TestEnsureFloat:
    """Test _ensure_float helper function."""
    
    def test_ensure_float_valid_inputs(self):
        """Test with valid float inputs."""
        assert _ensure_float(5.5) == 5.5
        assert _ensure_float(5) == 5.0
        assert _ensure_float('5.5') == 5.5
    
    def test_ensure_float_invalid_input(self):
        """Test with invalid input raises TypeError."""
        with pytest.raises(TypeError, match="Cannot convert"):
            _ensure_float("not a number")
    
    def test_ensure_float_nan(self):
        """Test with NaN."""
        result = _ensure_float(np.nan)
        assert pd.isna(result)

