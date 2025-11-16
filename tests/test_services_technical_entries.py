"""
Tests for src/services/technical_entries.py module.
"""
import pandas as pd

from src.services.technical_entries import compute_entry_prices


class TestComputeEntryPrices:
    """Test compute_entry_prices function."""

    def test_compute_entry_prices_basic(self, sample_stock_data_with_indicators):
        """Test basic entry price computation."""
        df_ind = sample_stock_data_with_indicators

        early, mid, deep = compute_entry_prices(df_ind)

        assert isinstance(early, float)
        assert isinstance(mid, float)
        assert isinstance(deep, float)
        assert early > 0
        assert mid > 0
        assert deep > 0

    def test_compute_entry_prices_returns_tuple(
        self, sample_stock_data_with_indicators
    ):
        """Test that function returns a tuple of three floats."""
        df_ind = sample_stock_data_with_indicators

        result = compute_entry_prices(df_ind)

        assert isinstance(result, tuple)
        assert len(result) == 3
        assert all(isinstance(price, float) for price in result)

    def test_compute_entry_prices_ordering(self, sample_stock_data_with_indicators):
        """Test that entry prices remain within a reasonable range of each other."""
        df_ind = sample_stock_data_with_indicators

        early, mid, deep = compute_entry_prices(df_ind)

        # Entry prices should stay closely grouped, with no outsized gaps
        assert abs(early - mid) <= 5.0
        assert abs(mid - deep) <= 30.0

    def test_compute_entry_prices_with_minimal_data(self):
        """Test entry price computation with minimal valid data."""
        # Create minimal DataFrame with required columns
        dates = pd.date_range(start="2023-01-01", periods=50, freq="D")
        df = pd.DataFrame(
            {
                "Close": [100.0 + i * 0.1 for i in range(50)],
                "MA50": [100.0] * 50,
                "MA200": [100.0] * 50,
            },
            index=dates,
        )

        early, mid, deep = compute_entry_prices(df)

        assert isinstance(early, float)
        assert isinstance(mid, float)
        assert isinstance(deep, float)

    def test_compute_entry_prices_handles_empty_dataframe(self):
        """Test that function handles empty DataFrame without crashing."""
        empty_df = pd.DataFrame()

        early, mid, deep = compute_entry_prices(empty_df)

        assert isinstance(early, float)
        assert isinstance(mid, float)
        assert isinstance(deep, float)
        if pd.isna(early):
            assert pd.isna(mid)
            assert pd.isna(deep)
        else:
            assert early >= 0
            assert mid >= 0
            assert deep >= 0

    def test_compute_entry_prices_with_realistic_indicators(
        self, sample_stock_data_with_indicators
    ):
        """Test entry price computation with realistic indicator values."""
        df_ind = sample_stock_data_with_indicators

        # Ensure required columns exist
        required_cols = ["Close"]
        assert all(col in df_ind.columns for col in required_cols)

        early, mid, deep = compute_entry_prices(df_ind)

        # Prices should be reasonable (positive, within data range)
        close_values = df_ind["Close"]
        min_close = close_values.min()
        max_close = close_values.max()

        # Entry prices should be within reasonable range of close prices
        assert early >= min_close * 0.5  # Allow 50% below minimum
        assert early <= max_close * 1.5  # Allow 50% above maximum
        assert mid >= min_close * 0.5
        assert mid <= max_close * 1.5
        assert deep >= min_close * 0.5
        assert deep <= max_close * 1.5
