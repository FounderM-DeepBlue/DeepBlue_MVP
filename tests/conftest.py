"""
Pytest configuration and shared fixtures for testing.
"""

from unittest.mock import MagicMock, Mock, patch

import pandas as pd
import pytest


# --- Configuration Fixtures ---
@pytest.fixture
def mock_config():
    """Mock configuration for tests with realistic values."""
    config = {
        "api": {
            "rate_limit": 2,
            "timeout": 30,
            "max_retries": 3,
            "alpha_vantage_key": "test_key_123",
        },
        "cache": {"enabled": True, "ttl": 3600, "directory": "./cache/test"},
        "data": {"min_history_days": 365, "max_stale_days": 7},
    }
    return config


# --- Data Fixtures ---
@pytest.fixture
def sample_stock_data():
    """Realistic stock data for testing."""
    dates = pd.date_range(start="2023-01-01", end="2023-12-31", freq="D")
    # Filter out weekends for more realistic trading data
    dates = dates[dates.weekday < 5]

    data = pd.DataFrame(
        {
            "Open": [100 + i * 0.1 for i in range(len(dates))],
            "High": [101 + i * 0.1 for i in range(len(dates))],
            "Low": [99 + i * 0.1 for i in range(len(dates))],
            "Close": [100.5 + i * 0.1 for i in range(len(dates))],
            "Volume": [1000000 + i * 1000 for i in range(len(dates))],
        },
        index=dates,
    )
    return data


@pytest.fixture
def sample_stock_data_with_indicators(sample_stock_data):
    """Stock data with technical indicators pre-calculated."""
    # Ensure we have enough data for indicators
    if len(sample_stock_data) < 200:
        # Extend data if needed
        dates = pd.date_range(start="2022-01-01", end="2023-12-31", freq="D")
        dates = dates[dates.weekday < 5]
        sample_stock_data = pd.DataFrame(
            {
                "Open": [100 + i * 0.1 for i in range(len(dates))],
                "High": [101 + i * 0.1 for i in range(len(dates))],
                "Low": [99 + i * 0.1 for i in range(len(dates))],
                "Close": [100.5 + i * 0.1 for i in range(len(dates))],
                "Volume": [1000000 + i * 1000 for i in range(len(dates))],
            },
            index=dates,
        )

    from src.data.technical_analysis import calculate_indicators

    return calculate_indicators(sample_stock_data)


@pytest.fixture
def mock_fundamental_data():
    """Mock fundamental analysis data."""
    return {
        "symbol": "AAPL",
        "price": 150.0,
        "market_cap": 2500000000000,
        "pe_ratio": 25.0,
        "eps": 6.0,
        "revenue_growth": 0.08,
        "debt_to_equity": 1.2,
        "roe": 0.25,
        "profit_margin": 0.22,
    }


# --- API Mocking Fixtures ---
@pytest.fixture
def mock_yfinance():
    """Comprehensive yfinance mock."""
    with patch("yfinance.Ticker") as mock_ticker_class:
        mock_ticker = MagicMock()

        # Mock info
        mock_ticker.info = {
            "symbol": "AAPL",
            "longName": "Apple Inc.",
            "currentPrice": 150.0,
            "marketCap": 2500000000000,
            "trailingPE": 25.0,
            "forwardPE": 22.0,
            "trailingEps": 6.0,
            "priceToBook": 8.5,
            "debtToEquity": 120.0,
            "returnOnEquity": 0.25,
            "profitMargins": 0.22,
            "revenueGrowth": 0.08,
            "fiftyTwoWeekHigh": 180.0,
            "fiftyTwoWeekLow": 120.0,
            "operatingMargins": 0.30,
            "totalRevenue": 100000000000,
            "totalDebt": 50000000000,
            "totalCash": 20000000000,
            "sector": "Technology",
            "industry": "Consumer Electronics",
        }

        # Mock history
        dates = pd.date_range(start="2022-01-01", end="2023-12-31", freq="D")
        dates = dates[dates.weekday < 5]  # Trading days only
        mock_history = pd.DataFrame(
            {
                "Open": [100 + i * 0.1 for i in range(len(dates))],
                "High": [101 + i * 0.1 for i in range(len(dates))],
                "Low": [99 + i * 0.1 for i in range(len(dates))],
                "Close": [100.5 + i * 0.1 for i in range(len(dates))],
                "Volume": [1000000 + i * 1000 for i in range(len(dates))],
            },
            index=dates,
        )
        mock_ticker.history.return_value = mock_history

        # Mock financials
        mock_ticker.financials = pd.DataFrame(
            {"Total Revenue": [100e9, 95e9], "Net Income": [25e9, 22e9]},
            columns=pd.date_range("2023-12-31", periods=2, freq="Y"),
        )

        # Mock quarterly financials
        mock_ticker.quarterly_financials = pd.DataFrame(
            {"Total Revenue": [25e9, 24e9, 23e9, 22e9, 21e9, 20e9]},
            columns=pd.date_range("2023-12-31", periods=6, freq="Q"),
        )

        # Mock balance sheet
        mock_ticker.balance_sheet = pd.DataFrame(
            {"Total Debt": [50e9], "Cash And Cash Equivalents": [20e9]},
            columns=pd.date_range("2023-12-31", periods=1, freq="Y"),
        )

        # Mock cash flow
        mock_ticker.cashflow = pd.DataFrame(
            {"Total Cash From Operating Activities": [30e9]},
            columns=pd.date_range("2023-12-31", periods=1, freq="Y"),
        )

        # Mock calendar
        mock_ticker.calendar = {"Earnings Date": [pd.Timestamp("2024-01-25")]}

        # Mock options
        mock_ticker.options = ["2024-01-19", "2024-02-16", "2024-03-15"]

        # Mock option chain
        mock_option_chain = MagicMock()
        mock_calls = pd.DataFrame(
            {
                "strike": [150.0, 155.0, 160.0],
                "bid": [5.0, 3.0, 1.0],
                "ask": [5.5, 3.5, 1.5],
                "lastPrice": [5.25, 3.25, 1.25],
                "impliedVolatility": [0.25, 0.30, 0.35],
                "volume": [1000, 500, 200],
                "openInterest": [5000, 3000, 1000],
                "contractSymbol": [
                    "AAPL240119C00150000",
                    "AAPL240119C00155000",
                    "AAPL240119C00160000",
                ],
            }
        )
        mock_option_chain.calls = mock_calls
        mock_ticker.option_chain.return_value = mock_option_chain

        mock_ticker_class.return_value = mock_ticker
        yield mock_ticker


@pytest.fixture
def mock_yahoo_client():
    """Mock YahooClient for testing."""
    with patch("src.data.yahoo_client.YahooClient") as mock_client_class:
        instance = mock_client_class.return_value
        instance.ticker_symbol = "AAPL"

        # Mock methods
        instance.info.return_value = {
            "symbol": "AAPL",
            "currentPrice": 150.0,
            "marketCap": 2500000000000,
            "trailingPE": 25.0,
            "fiftyTwoWeekHigh": 180.0,
            "fiftyTwoWeekLow": 120.0,
            "profitMargins": 0.22,
            "operatingMargins": 0.30,
            "revenueGrowth": 0.08,
            "totalDebt": 50000000000,
            "totalCash": 20000000000,
            "totalRevenue": 100000000000,
            "longName": "Apple Inc.",
            "sector": "Technology",
            "industry": "Consumer Electronics",
        }

        dates = pd.date_range(start="2022-01-01", end="2023-12-31", freq="D")
        dates = dates[dates.weekday < 5]
        instance.history.return_value = pd.DataFrame(
            {
                "Open": [100 + i * 0.1 for i in range(len(dates))],
                "High": [101 + i * 0.1 for i in range(len(dates))],
                "Low": [99 + i * 0.1 for i in range(len(dates))],
                "Close": [100.5 + i * 0.1 for i in range(len(dates))],
                "Volume": [1000000 + i * 1000 for i in range(len(dates))],
            },
            index=dates,
        )

        instance.options.return_value = ["2024-01-19", "2024-02-16"]

        mock_option_chain = MagicMock()
        mock_calls = pd.DataFrame(
            {
                "strike": [150.0, 155.0],
                "bid": [5.0, 3.0],
                "ask": [5.5, 3.5],
                "lastPrice": [5.25, 3.25],
                "impliedVolatility": [0.25, 0.30],
                "volume": [1000, 500],
                "openInterest": [5000, 3000],
                "contractSymbol": ["AAPL240119C00150000", "AAPL240119C00155000"],
            }
        )
        mock_option_chain.calls = mock_calls
        instance.option_chain.return_value = mock_option_chain

        yield instance


# --- UI Testing Fixtures ---
@pytest.fixture
def mock_flet_page():
    """Mock Flet page for UI testing."""
    page = Mock()
    page.add = Mock()
    page.go = Mock()
    page.update = Mock()
    page.overlay = []
    page.theme = Mock()
    page.window = Mock()
    page.client_storage = Mock()
    return page


@pytest.fixture
def mock_ft():
    """Mock Flet controls."""
    with patch("flet.Column"), patch("flet.Row"), patch("flet.Container"), patch(
        "flet.Text"
    ), patch("flet.Icon"), patch("flet.IconButton"), patch(
        "flet.ElevatedButton"
    ) as mock_btn:
        yield mock_btn


# --- Performance & Reliability Fixtures ---
@pytest.fixture(autouse=True)
def slow_test_marker(request):
    """Mark slow tests."""
    if request.node.get_closest_marker("slow"):
        if not request.config.getoption("--run-slow", default=False):
            pytest.skip("Use --run-slow to run this test")


@pytest.fixture
def temp_cache_dir(tmp_path):
    """Temporary cache directory for tests."""
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    yield cache_dir


@pytest.fixture(autouse=True)
def flake_guard():
    """Auto-retry flaky tests (optional, for demonstration)."""
    # This is a simplified example; use pytest-rerunfailures for production
    yield
