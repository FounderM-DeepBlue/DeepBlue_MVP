"""
Tests for technical analysis functions.
"""

import numpy as np
import pandas as pd
import pytest

from src.config.constants import DEEP_ENTRY_EXCLUDE_DAYS, MID_ENTRY_EXCLUDE_DAYS
from src.data.technical_analysis import (
    EntryLevels,
    _ensure_float,
    calculate_entry_prices,
    calculate_indicators,
    calculate_price_forecast,
    compute_three_entries,
    find_optimal_exclusion_periods,
    get_deep_entry_price,
    get_early_entry_price,
    get_mid_entry_price,
)


class TestCalculateIndicators:
    """Test calculate_indicators function."""

    def test_calculate_indicators_basic(self, sample_stock_data):
        """Test basic indicator calculation."""
        result = calculate_indicators(sample_stock_data)

        # Check moving averages
        assert "MA20" in result.columns
        assert "MA50" in result.columns
        assert "MA100" in result.columns
        assert "MA200" in result.columns

        # Check RSI
        assert "RSI" in result.columns

        # Check MACD
        assert "MACD" in result.columns
        assert "MACD_Signal" in result.columns
        assert "MACD_Histogram" in result.columns

        # Check Bollinger Bands
        assert "BB_Middle" in result.columns
        assert "BB_Upper" in result.columns
        assert "BB_Lower" in result.columns

        # Check support/resistance
        assert "Support" in result.columns
        assert "Resistance" in result.columns

        # Check volume indicators
        assert "Volume_MA" in result.columns
        assert "Volume_Ratio" in result.columns

    def test_calculate_indicators_moving_averages(self, sample_stock_data):
        """Test moving average calculations."""
        result = calculate_indicators(sample_stock_data)

        # First 19 values should be NaN for MA20
        assert result["MA20"].iloc[:19].isna().all()
        # Last value should be calculated
        assert not pd.isna(result["MA20"].iloc[-1])

        # MA20 should be mean of last 20 closes
        expected_ma20 = sample_stock_data["Close"].iloc[-20:].mean()
        assert result["MA20"].iloc[-1] == pytest.approx(expected_ma20, abs=0.01)

    def test_calculate_indicators_rsi_bounds(self, sample_stock_data):
        """Test RSI is within 0-100 bounds."""
        result = calculate_indicators(sample_stock_data)

        # First 13 values should be NaN
        assert result["RSI"].iloc[:13].isna().all()

        # Valid RSI values should be between 0 and 100
        valid_rsi = result["RSI"].dropna()
        assert (valid_rsi >= 0).all()
        assert (valid_rsi <= 100).all()

    def test_calculate_indicators_bollinger_bands(self, sample_stock_data):
        """Test Bollinger Bands calculation."""
        result = calculate_indicators(sample_stock_data)

        # Upper band should be >= middle band
        valid_indices = ~result["BB_Upper"].isna()
        assert (
            result["BB_Upper"][valid_indices] >= result["BB_Middle"][valid_indices]
        ).all()

        # Lower band should be <= middle band
        assert (
            result["BB_Lower"][valid_indices] <= result["BB_Middle"][valid_indices]
        ).all()

    def test_calculate_indicators_support_resistance(self, sample_stock_data):
        """Test support and resistance calculations."""
        result = calculate_indicators(sample_stock_data)

        # Support should be <= Low
        valid_indices = ~result["Support"].isna()
        assert (result["Support"][valid_indices] <= result["Low"][valid_indices]).all()

        # Resistance should be >= High
        assert (
            result["Resistance"][valid_indices] >= result["High"][valid_indices]
        ).all()

    def test_calculate_indicators_does_not_modify_original(self, sample_stock_data):
        """Test that original DataFrame is not modified."""
        original_close = sample_stock_data["Close"].copy()
        calculate_indicators(sample_stock_data)

        # Original should be unchanged
        pd.testing.assert_series_equal(sample_stock_data["Close"], original_close)


class TestEarlyEntryEdgeCases:
    """Additional edge-case tests for early entry calculation."""

    def test_get_early_entry_returns_nan_without_enough_values(self):
        """Return NaN when neither support nor low data is available."""
        df = pd.DataFrame(
            {
                "Open": [float("nan")] * 25,
                "High": [float("nan")] * 25,
                "Low": [float("nan")] * 25,
                "Close": [float("nan")] * 25,
                "Volume": [float("nan")] * 25,
            }
        )

        result = get_early_entry_price(df)

        assert pd.isna(result)

    def test_get_early_entry_returns_low_when_present(self, sample_stock_data):
        """Use the minimum low when other indicators are missing."""
        short_df = sample_stock_data.head(25).copy()
        short_df["Support"] = float("nan")
        short_df["RSI"] = float("nan")

        result = get_early_entry_price(short_df)

        assert not pd.isna(result)


class TestDeepEntryEdgeCases:
    """Additional deep entry tests."""

    def test_get_deep_entry_uses_early_entry_if_mid_missing(
        self, sample_stock_data_with_indicators
    ):
        """Deep entry should fall back to early entry when mid is NaN."""
        early_entry = 92.0
        result = get_deep_entry_price(
            sample_stock_data_with_indicators, early_entry=early_entry, mid_entry=np.nan
        )

        assert result <= early_entry


class TestPriceForecastErrors:
    """Tests around price forecast fallbacks."""

    def test_calculate_price_forecast_handles_exceptions(
        self, sample_stock_data_with_indicators, monkeypatch
    ):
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
        short_data = pd.DataFrame(
            {
                "Open": [100] * 10,
                "High": [101] * 10,
                "Low": [99] * 10,
                "Close": [100.5] * 10,
                "Volume": [1000000] * 10,
            }
        )
        result = get_early_entry_price(short_data)

        assert pd.isna(result)

    def test_get_early_entry_price_uses_minimum(
        self, sample_stock_data_with_indicators
    ):
        """Test that early entry uses minimum of support, low, and RSI buy."""
        # Modify data to have clear minimum
        df = sample_stock_data_with_indicators.copy()
        df.loc[df.index[-10:], "Support"] = 95.0
        df.loc[df.index[-10:], "Low"] = 98.0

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

    def test_get_mid_entry_price_with_early_entry_cap(
        self, sample_stock_data_with_indicators
    ):
        """Test that mid entry is capped by early entry."""
        early_entry = 95.0
        result = get_mid_entry_price(
            sample_stock_data_with_indicators, early_entry=early_entry
        )

        if not pd.isna(result):
            assert result <= early_entry

    def test_get_mid_entry_price_with_exclusion(self):
        """Excluding recent days should pull the mid entry lower."""
        total_days = 120
        low_values = np.linspace(90, 150, total_days)
        df = pd.DataFrame(
            {
                "Open": [100.0] * total_days,
                "High": [101.0] * total_days,
                "Low": low_values,
                "Close": low_values,
                "Volume": [1_000_000.0] * total_days,
                "RSI": [55.0] * total_days,
            }
        )

        baseline = get_mid_entry_price(df)
        excluded = get_mid_entry_price(df, exclude_recent_days=10)

        assert not pd.isna(baseline)
        assert not pd.isna(excluded)
        assert excluded != baseline

    def test_get_mid_entry_price_insufficient_data_after_exclusion(self):
        """Return NaN when exclusion removes too many days."""
        df = pd.DataFrame(
            {
                "Open": [100.0] * 55,
                "High": [101.0] * 55,
                "Low": [99.0] * 55,
                "Close": [100.5] * 55,
                "Volume": [1_000_000.0] * 55,
                "RSI": [40.0] * 55,
            }
        )

        result = get_mid_entry_price(df, exclude_recent_days=10)

        assert pd.isna(result)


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
            mid_entry=mid_entry,
        )

        if not pd.isna(result):
            assert result <= mid_entry

    def test_get_deep_entry_price_with_exclusion(self):
        """Excluding recent days should pull the deep entry lower."""
        total_days = 260
        low_values = np.linspace(80, 160, total_days)
        df = pd.DataFrame(
            {
                "Open": [100.0] * total_days,
                "High": [101.0] * total_days,
                "Low": low_values,
                "Close": low_values,
                "Volume": [1_000_000.0] * total_days,
                "RSI": [60.0] * total_days,
            }
        )

        baseline = get_deep_entry_price(df)
        excluded = get_deep_entry_price(df, exclude_recent_days=20)

        assert not pd.isna(baseline)
        assert not pd.isna(excluded)
        assert excluded < baseline

    def test_get_deep_entry_price_insufficient_data_after_exclusion(self):
        """Return NaN when exclusion removes too many days."""
        df = pd.DataFrame(
            {
                "Open": [100.0] * 205,
                "High": [101.0] * 205,
                "Low": [90.0] * 205,
                "Close": [100.0] * 205,
                "Volume": [1_000_000.0] * 205,
                "RSI": [45.0] * 205,
            }
        )

        result = get_deep_entry_price(df, exclude_recent_days=10)

        assert pd.isna(result)


class TestCalculatePriceForecast:
    """Test calculate_price_forecast function."""

    def test_calculate_price_forecast_success(self, sample_stock_data_with_indicators):
        """Test successful price forecast calculation."""
        result = calculate_price_forecast(sample_stock_data_with_indicators)

        assert "predicted_price" in result
        assert "confidence" in result
        assert "trend_slope" in result
        assert "current_ma72" in result
        assert "current_price" in result
        assert "bias" in result

        assert 0 <= result["confidence"] <= 100

    def test_calculate_price_forecast_insufficient_data(self):
        """Test with insufficient data."""
        empty_df = pd.DataFrame()
        result = calculate_price_forecast(empty_df)

        assert pd.isna(result["predicted_price"])
        assert result["confidence"] == 0

    def test_calculate_price_forecast_short_data(self):
        """Test with data shorter than 72 days."""
        short_data = pd.DataFrame({"Close": [100] * 50})
        result = calculate_price_forecast(short_data)

        assert pd.isna(result["predicted_price"]) or result["confidence"] == 0


class TestEntryPriceHelpers:
    """Test helper functions for entry price configuration."""

    def test_calculate_entry_prices_helper(self, sample_stock_data_with_indicators):
        """Helper should return expected structure."""
        early_entry = get_early_entry_price(sample_stock_data_with_indicators)
        result = calculate_entry_prices(
            sample_stock_data_with_indicators,
            early_entry=early_entry,
        )

        assert result["early_entry"] == early_entry
        assert "mid_entry" in result
        assert "deep_entry" in result
        assert result["config"]["mid_exclude_days"] == MID_ENTRY_EXCLUDE_DAYS
        assert result["config"]["deep_exclude_days"] == DEEP_ENTRY_EXCLUDE_DAYS

    def test_find_optimal_exclusion_periods(self, sample_stock_data_with_indicators):
        """Auto tuning should return near-zero difference for known targets."""
        early_entry = get_early_entry_price(sample_stock_data_with_indicators)
        mid_value = get_mid_entry_price(
            sample_stock_data_with_indicators,
            early_entry=early_entry,
            exclude_recent_days=0,
        )
        deep_value = get_deep_entry_price(
            sample_stock_data_with_indicators,
            early_entry=early_entry,
            mid_entry=mid_value,
            exclude_recent_days=0,
        )

        optimal = find_optimal_exclusion_periods(
            sample_stock_data_with_indicators,
            target_mid=mid_value,
            target_deep=deep_value,
            early_entry=early_entry,
            max_exclude=20,
        )

        assert optimal["mid_entry"]["difference"] == pytest.approx(0, abs=1e-6)
        assert optimal["deep_entry"]["difference"] == pytest.approx(0, abs=1e-6)
        assert isinstance(optimal["mid_entry"]["optimal_exclude_days"], int)
        assert isinstance(optimal["deep_entry"]["optimal_exclude_days"], int)


class TestWeightedEntryPrices:
    """Ensure the weighted entry logic favors older lows below the early entry."""

    @staticmethod
    def _build_price_df(lows: list[float]) -> pd.DataFrame:
        length = len(lows)
        return pd.DataFrame(
            {
                "Open": [100.0] * length,
                "High": [101.0] * length,
                "Low": lows,
                "Close": lows,
                "Volume": [1_000_000.0] * length,
                "RSI": [50.0] * length,
            }
        )

    def test_mid_entry_weighted_prefers_older_lows(self):
        """Mid should be pulled down toward older lows even when recent lows are higher."""
        lows = [80.0] * 30 + [120.0] * 20
        df = self._build_price_df(lows)

        early = get_early_entry_price(df)
        mid = get_mid_entry_price(df, early_entry=early, exclude_recent_days=0)

        assert early == 120.0
        assert mid <= 80.0
        assert mid < early

    def test_deep_entry_weighted_prefers_older_lows(self):
        """Deep should fall below mid when older lows are the lowest in the 200-day window."""
        lows = [70.0] * 190 + [130.0] * 20
        df = self._build_price_df(lows)

        early = get_early_entry_price(df)
        mid = get_mid_entry_price(df, early_entry=early, exclude_recent_days=0)
        deep = get_deep_entry_price(
            df, early_entry=early, mid_entry=mid, exclude_recent_days=0
        )

        assert early == 130.0
        assert mid <= 70.0
        assert deep <= 70.0
        assert deep <= mid


class TestComputeThreeEntries:
    """New downturn-regime entry generator."""

    def test_step_mode_enforces_strict_separation(self):
        levels = compute_three_entries(
            price=90.0,
            ma=100.0,
            ma_slope=-0.2,
            rsi=30.0,
            atr=2.5,
            ret_vol=0.02,
            tick=0.05,
            mode="step",
        )

        assert isinstance(levels, EntryLevels)
        assert levels.early > levels.medium > levels.deep
        assert levels.early - levels.medium >= 0.05
        assert levels.medium - levels.deep >= 0.05

    def test_zscore_mode_needs_std(self):
        levels = compute_three_entries(
            price=80.0,
            ma=90.0,
            ma_slope=-0.1,
            rsi=25.0,
            atr=1.0,
            ret_vol=0.01,
            tick=0.1,
            mode="zscore",
            std_price=5.0,
        )

        assert isinstance(levels, EntryLevels)
        assert levels.early > levels.medium > levels.deep

    def test_regime_filter_blocks_updates(self):
        assert (
            compute_three_entries(
                price=120.0,
                ma=100.0,
                ma_slope=0.5,
                rsi=60.0,
                atr=2.0,
                ret_vol=0.02,
            )
            is None
        )


class TestEnsureFloat:
    """Test _ensure_float helper function."""

    def test_ensure_float_valid_inputs(self):
        """Test with valid float inputs."""
        assert _ensure_float(5.5) == 5.5
        assert _ensure_float(5) == 5.0
        assert _ensure_float("5.5") == 5.5

    def test_ensure_float_invalid_input(self):
        """Test with invalid input raises TypeError."""
        with pytest.raises(TypeError, match="Cannot convert"):
            _ensure_float("not a number")

    def test_ensure_float_nan(self):
        """Test with NaN."""
        result = _ensure_float(np.nan)
        assert pd.isna(result)
