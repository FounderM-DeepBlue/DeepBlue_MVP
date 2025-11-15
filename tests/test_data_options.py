"""
Tests for options analysis functions.
"""

from unittest.mock import MagicMock, patch

import pandas as pd

from src.data.options_analysis import evaluate_options


class TestEvaluateOptions:
    """Test evaluate_options function."""

    def test_evaluate_options_success(self, mock_yahoo_client):
        """Test successful options evaluation."""
        with patch(
            "src.data.options_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            result = evaluate_options("AAPL", 150.0, 180.0)

            assert "current_price" in result
            assert "strike_range" in result
            assert "expirations" in result
            assert result["current_price"] == 150.0

    def test_evaluate_options_no_options_available(self, mock_yahoo_client):
        """Test when no options are available."""
        with patch(
            "src.data.options_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            mock_yahoo_client.options.return_value = []

            result = evaluate_options("AAPL", 150.0, 180.0)

            assert "error" in result
            assert "No options available" in result["error"]

    def test_evaluate_options_error_handling(self, mock_yahoo_client):
        """Test error handling in options evaluation."""
        with patch(
            "src.data.options_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            mock_yahoo_client.options.side_effect = Exception("API Error")

            result = evaluate_options("AAPL", 150.0, 180.0)

            assert "error" in result
            assert "API Error" in result["error"]

    def test_evaluate_options_filters_by_strike(self, mock_yahoo_client):
        """Test that options are filtered by strike price range."""
        with patch(
            "src.data.options_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            # Create options with various strikes
            mock_option_chain = MagicMock()
            mock_calls = pd.DataFrame(
                {
                    "strike": [145.0, 150.0, 155.0, 160.0, 165.0],  # Some outside range
                    "bid": [5.0, 5.0, 3.0, 1.0, 0.5],
                    "ask": [5.5, 5.5, 3.5, 1.5, 1.0],
                    "lastPrice": [5.25, 5.25, 3.25, 1.25, 0.75],
                    "impliedVolatility": [0.25, 0.25, 0.30, 0.35, 0.40],
                    "volume": [1000, 1000, 500, 200, 100],
                    "openInterest": [5000, 5000, 3000, 1000, 500],
                    "contractSymbol": [
                        "AAPL240119C00145000",
                        "AAPL240119C00150000",
                        "AAPL240119C00155000",
                        "AAPL240119C00160000",
                        "AAPL240119C00165000",
                    ],
                }
            )
            mock_option_chain.calls = mock_calls
            mock_yahoo_client.option_chain.return_value = mock_option_chain

            result = evaluate_options("AAPL", 150.0, 180.0)

            # Should only include strikes between 150 and 160
            for exp_key, exp_data in result["expirations"].items():
                if "options" in exp_data and exp_data["options"]:
                    for option in exp_data["options"]:
                        assert 150.0 <= option["strike"] <= 160.0

    def test_evaluate_options_handles_nan_values(self, mock_yahoo_client):
        """Test handling of NaN values in options data."""
        with patch(
            "src.data.options_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            mock_option_chain = MagicMock()
            mock_calls = pd.DataFrame(
                {
                    "strike": [150.0],
                    "bid": [pd.NA],  # NaN bid
                    "ask": [pd.NA],  # NaN ask
                    "lastPrice": [5.25],  # Has lastPrice
                    "impliedVolatility": [0.25],
                    "volume": [1000],
                    "openInterest": [5000],
                    "contractSymbol": ["AAPL240119C00150000"],
                }
            )
            mock_option_chain.calls = mock_calls
            mock_yahoo_client.option_chain.return_value = mock_option_chain

            result = evaluate_options("AAPL", 150.0, 180.0)

            # Should use lastPrice to estimate bid/ask
            for exp_key, exp_data in result["expirations"].items():
                if "options" in exp_data and exp_data["options"]:
                    for option in exp_data["options"]:
                        assert option["bid"] > 0
                        assert option["ask"] > 0

    def test_evaluate_options_expiration_selection(self, mock_yahoo_client):
        """Test that correct expirations are selected."""
        with patch(
            "src.data.options_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            # Set up multiple expiration dates
            mock_yahoo_client.options.return_value = [
                "2024-01-19",
                "2024-02-16",
                "2024-03-15",
                "2024-06-21",
                "2024-12-20",
            ]

            result = evaluate_options("AAPL", 150.0, 180.0)

            # Should have mid_term and long_term expirations
            assert "mid_term" in result["expirations"]
            assert "long_term" in result["expirations"]

    def test_evaluate_options_expiration_error_handling(self, mock_yahoo_client):
        """Test error handling when processing expiration."""
        with patch(
            "src.data.options_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            mock_yahoo_client.options.return_value = ["2024-01-19"]
            mock_yahoo_client.option_chain.side_effect = Exception("Chain Error")

            result = evaluate_options("AAPL", 150.0, 180.0)

            # Should handle error gracefully
            for exp_key, exp_data in result["expirations"].items():
                if "error" in exp_data:
                    assert "Chain Error" in exp_data["error"]
