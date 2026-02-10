"""
Tests for fundamental analysis functions.
"""

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from src.data.fundamental_analysis import (
    compute_positive_quarterly_revenue_growth,
    fetch_company_data,
    fundamental_score,
    get_upcoming_earnings_call,
)


class TestFundamentalScore:
    """Test fundamental_score function."""

    def test_fundamental_score_all_pillars_pass(self):
        """Test fundamental score with all pillars passing."""
        result = fundamental_score(
            ticker_symbol="AAPL",
            current_price=150.0,
            high_52=180.0,
            profit_margin=0.25,  # > MIN_PROFIT_MARGIN (0.10)
            operating_margin=0.20,  # > MIN_OPER_MARGIN (0.10)
            quarterly_revenue_growth=0.08,  # > MIN_QTR_REV_GROWTH (0.05)
            positive_growth_percent=70.0,  # > MIN_POSITIVE_QTRS (60.0)
            revenue_to_debt=3.0,  # > MIN_REV_TO_DEBT (2.0)
            ocf_to_debt=0.75,  # > MIN_OCF_TO_DEBT (0.50)
            earnings_date="2024-01-25",
        )

        assert result["overall_score"] == "PASS"
        assert result["score_breakdown"] == "5/5"
        assert result["current_price"] == 150.0
        assert result["high_52"] == 180.0
        assert result["pillars"]["profitability"]["status"] is True
        assert result["pillars"]["growth"]["status"] is True
        assert result["pillars"]["balance_sheet"]["status"] is True
        assert result["pillars"]["market_position"]["status"] is True
        assert result["pillars"]["forward"]["status"] is True

    def test_fundamental_score_fail_insufficient_pillars(self):
        """Test fundamental score with only 3 pillars passing (needs 4)."""
        result = fundamental_score(
            ticker_symbol="AAPL",
            current_price=150.0,
            high_52=180.0,
            profit_margin=0.05,  # < MIN_PROFIT_MARGIN
            operating_margin=0.05,  # < MIN_OPER_MARGIN
            quarterly_revenue_growth=0.08,  # Pass
            positive_growth_percent=70.0,  # Pass
            revenue_to_debt=3.0,  # Pass
            ocf_to_debt=0.75,  # Pass
            earnings_date=None,  # Fail
        )

        assert result["overall_score"] == "FAIL"
        assert result["score_breakdown"] == "3/5"
        assert result["pillars"]["profitability"]["status"] is False
        assert result["pillars"]["forward"]["status"] is False

    def test_fundamental_score_none_values(self):
        """Test fundamental score with None values."""
        result = fundamental_score(
            ticker_symbol="AAPL",
            current_price=150.0,
            high_52=180.0,
            profit_margin=None,
            operating_margin=None,
            quarterly_revenue_growth=None,
            positive_growth_percent=None,
            revenue_to_debt=None,
            ocf_to_debt=None,
            earnings_date=None,
        )

        assert result["overall_score"] == "FAIL"
        assert "Data not available" in result["pillars"]["profitability"]["details"]
        assert "Data not available" in result["pillars"]["growth"]["details"]

    def test_fundamental_score_market_position_decline(self):
        """Test market position with significant decline from 52w high."""
        # Decline of 40% (exceeds MAX_52W_DECLINE of 30%)
        result = fundamental_score(
            ticker_symbol="AAPL",
            current_price=108.0,  # 40% decline from 180
            high_52=180.0,
            profit_margin=0.25,
            operating_margin=0.20,
            quarterly_revenue_growth=0.08,
            positive_growth_percent=70.0,
            revenue_to_debt=3.0,
            ocf_to_debt=0.75,
            earnings_date="2024-01-25",
        )

        assert result["pillars"]["market_position"]["status"] is False
        assert result["pillars"]["market_position"][
            "decline_from_52w_high"
        ] == pytest.approx(0.40, abs=0.01)

    def test_fundamental_score_market_position_acceptable_decline(self):
        """Test market position with acceptable decline."""
        # Decline of 20% (within MAX_52W_DECLINE of 30%)
        result = fundamental_score(
            ticker_symbol="AAPL",
            current_price=144.0,  # 20% decline from 180
            high_52=180.0,
            profit_margin=0.25,
            operating_margin=0.20,
            quarterly_revenue_growth=0.08,
            positive_growth_percent=70.0,
            revenue_to_debt=3.0,
            ocf_to_debt=0.75,
            earnings_date="2024-01-25",
        )

        assert result["pillars"]["market_position"]["status"] is True

    @pytest.mark.parametrize(
        "profit_margin,operating_margin,expected",
        [
            (0.15, 0.15, True),  # Both above threshold
            (0.05, 0.15, False),  # Profit margin too low
            (0.15, 0.05, False),  # Operating margin too low
            (0.05, 0.05, False),  # Both too low
        ],
    )
    def test_profitability_pillar_parametrized(
        self, profit_margin, operating_margin, expected
    ):
        """Test profitability pillar with various inputs."""
        result = fundamental_score(
            ticker_symbol="AAPL",
            current_price=150.0,
            high_52=180.0,
            profit_margin=profit_margin,
            operating_margin=operating_margin,
            quarterly_revenue_growth=0.08,
            positive_growth_percent=70.0,
            revenue_to_debt=3.0,
            ocf_to_debt=0.75,
            earnings_date="2024-01-25",
        )

        assert result["pillars"]["profitability"]["status"] == expected

    @pytest.mark.parametrize(
        "revenue_growth,positive_percent,expected",
        [
            (0.08, None, True),  # Revenue growth passes
            (0.03, 70.0, True),  # Positive percent passes
            (0.08, 70.0, True),  # Both pass
            (0.03, 50.0, False),  # Both fail
        ],
    )
    def test_growth_pillar_parametrized(
        self, revenue_growth, positive_percent, expected
    ):
        """Test growth pillar with various inputs."""
        result = fundamental_score(
            ticker_symbol="AAPL",
            current_price=150.0,
            high_52=180.0,
            profit_margin=0.25,
            operating_margin=0.20,
            quarterly_revenue_growth=revenue_growth,
            positive_growth_percent=positive_percent,
            revenue_to_debt=3.0,
            ocf_to_debt=0.75,
            earnings_date="2024-01-25",
        )

        assert result["pillars"]["growth"]["status"] == expected


class TestFetchCompanyData:
    """Test fetch_company_data function."""

    def test_fetch_company_data_success(self, mock_yahoo_client):
        """Test successful company data fetch."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            # Setup mock attributes
            mock_yahoo_client._ticker.balance_sheet = pd.DataFrame(
                {"Total Debt": [50e9], "Cash And Cash Equivalents": [20e9]},
                index=pd.date_range("2023-12-31", periods=1, freq="Y"),
            )

            mock_yahoo_client._ticker.cashflow = pd.DataFrame(
                {"Total Cash From Operating Activities": [30e9]},
                columns=pd.date_range("2023-12-31", periods=1, freq="Y"),
            )

            data = fetch_company_data("AAPL")

            assert "current_price" in data
            assert "market_cap" in data
            assert "pe_ratio" in data
            assert data["current_price"] == 150.0
            assert data["market_cap"] == 2500000000000

    def test_fetch_company_data_error_handling(self, mock_yahoo_client):
        """Test error handling in fetch_company_data."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            mock_yahoo_client.info.side_effect = Exception("API Error")

            data = fetch_company_data("INVALID")

            assert "error" in data
            assert "API Error" in data["error"]

    def test_fetch_company_data_empty_balance_sheet(self, mock_yahoo_client):
        """Test handling of empty balance sheet."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            mock_yahoo_client._ticker.balance_sheet = pd.DataFrame()
            mock_yahoo_client._ticker.cashflow = pd.DataFrame()

            data = fetch_company_data("AAPL")

            assert data.get("total_debt", 0) == 0
            assert data.get("total_cash", 0) == 0

    def test_fetch_company_data_reads_cashflow_and_balance_sheet(self):
        """Ensure balance sheet and cash flow blocks populate new fields."""

        class FakeTicker:
            def __init__(self):
                self.cashflow = pd.DataFrame(
                    {"Total Cash From Operating Activities": [30e9]},
                    index=[pd.Timestamp("2023-12-31")],
                )
                self.balance_sheet = pd.DataFrame(
                    {"Total Debt": [50e9], "Cash And Cash Equivalents": [20e9]},
                    index=[pd.Timestamp("2023-12-31")],
                )
                self.calendar = None

        class FakeYahooClient:
            def __init__(self, symbol):
                self.ticker_symbol = symbol
                self._ticker = FakeTicker()

            def info(self):
                return {
                    "symbol": "AAPL",
                    "currentPrice": 150.0,
                    "marketCap": 2500000000000,
                    "trailingPE": 25.0,
                    "fiftyTwoWeekHigh": 180.0,
                    "fiftyTwoWeekLow": 120.0,
                    "profitMargins": 0.22,
                    "operatingMargins": 0.30,
                    "revenueGrowth": 0.08,
                    "totalRevenue": 100000000000,
                    "totalDebt": 50000000000,
                    "totalCash": 20000000000,
                    "longName": "Apple Inc.",
                    "sector": "Technology",
                    "industry": "Consumer Electronics",
                }

        with patch("src.data.fundamental_analysis.YahooClient", FakeYahooClient):
            data = fetch_company_data("AAPL")

            assert data["enterprise_value"] == pytest.approx(
                data["market_cap"] + 50e9 - 20e9
            )
            assert data["operating_cash_flow"] == pytest.approx(30e9)

    def test_fetch_company_data_zero_total_debt(self, mock_yahoo_client):
        """Test revenue and OCF ratios when total debt is zero."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            zero_debt_balance = pd.DataFrame(
                {"Total Debt": [0], "Cash And Cash Equivalents": [20e9]},
                index=pd.date_range("2023-12-31", periods=1, freq="Y"),
            )
            mock_yahoo_client._ticker.balance_sheet = zero_debt_balance
            mock_yahoo_client._ticker.cashflow = pd.DataFrame(
                {"Total Cash From Operating Activities": [30e9]},
                columns=pd.date_range("2023-12-31", periods=1, freq="Y"),
            )

            data = fetch_company_data("AAPL")

            assert data["revenue_to_debt"] == float("inf")
            assert data["ocf_to_debt"] == float("inf")


class TestComputePositiveQuarterlyRevenueGrowth:
    """Test compute_positive_quarterly_revenue_growth function."""

    def test_compute_positive_quarterly_revenue_growth_success(self, mock_yahoo_client):
        """Test successful calculation of positive quarterly revenue growth."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            # Setup quarterly financials with growth
            quarters = pd.date_range("2023-12-31", periods=6, freq="Q")
            quarterly_financials = pd.DataFrame(
                [[25e9, 24e9, 23e9, 22e9, 21e9, 20e9]],
                index=["Total Revenue"],
                columns=quarters,
            )
            mock_yahoo_client._ticker.quarterly_financials = quarterly_financials
            result = compute_positive_quarterly_revenue_growth("AAPL")

            assert result is not None
            assert 0 <= result <= 100

    def test_compute_positive_quarterly_revenue_growth_empty_data(
        self, mock_yahoo_client
    ):
        """Test with empty quarterly financials."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            mock_yahoo_client._ticker.quarterly_financials = pd.DataFrame()

            result = compute_positive_quarterly_revenue_growth("AAPL")

            assert result is None

    def test_compute_positive_quarterly_revenue_growth_error(self, mock_yahoo_client):
        """Test error handling."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            mock_yahoo_client._ticker.quarterly_financials = None

            result = compute_positive_quarterly_revenue_growth("AAPL")

            assert result is None


class TestGetUpcomingEarningsCall:
    """Test get_upcoming_earnings_call function."""

    def test_get_upcoming_earnings_call_dict_format(self, mock_yahoo_client):
        """Test earnings call with dict calendar format."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            mock_yahoo_client._ticker.calendar = {
                "Earnings Date": [pd.Timestamp("2024-01-25")]
            }

            result = get_upcoming_earnings_call("AAPL")

            assert result == "2024-01-25"

    def test_get_upcoming_earnings_call_dataframe_format(self, mock_yahoo_client):
        """Test earnings call with DataFrame calendar format."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            calendar_df = pd.DataFrame(
                {"Earnings Date": ["2024-01-25"]}, index=[pd.Timestamp("2024-01-25")]
            )
            mock_yahoo_client._ticker.calendar = calendar_df

            result = get_upcoming_earnings_call("AAPL")

            assert result == "2024-01-25"

    def test_get_upcoming_earnings_call_scalar_entry(self, mock_yahoo_client):
        """Test earnings call when calendar entry is scalar, not iterable."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ), patch(
            "src.data.fundamental_analysis.pd.Timestamp.now",
            return_value=pd.Timestamp("2025-01-01"),
        ):
            mock_yahoo_client._ticker.calendar = {
                "Earnings Date": pd.Timestamp("2025-03-01")
            }

            result = get_upcoming_earnings_call("AAPL")

            assert result == "2025-03-01"

    def test_get_upcoming_earnings_call_timezone_index(self, mock_yahoo_client):
        """Ensure timezone-aware dates get normalized before selection."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ), patch(
            "src.data.fundamental_analysis.pd.Timestamp.now",
            return_value=pd.Timestamp("2025-01-01"),
        ):
            calendar_df = pd.DataFrame(
                {"Earnings Date": ["2025-05-01"]},
                index=[pd.Timestamp("2025-05-01", tz="UTC")],
            )
            mock_yahoo_client._ticker.calendar = calendar_df

            result = get_upcoming_earnings_call("AAPL")

            assert result == "2025-05-01"

    def test_get_upcoming_earnings_call_selects_future_date(self, mock_yahoo_client):
        """Ensure the next upcoming date is chosen when calendar contains past dates."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ), patch(
            "src.data.fundamental_analysis.pd.Timestamp.now",
            return_value=pd.Timestamp("2025-01-01"),
        ):
            mock_yahoo_client._ticker.calendar = {
                "Earnings Date": [
                    pd.Timestamp("2024-11-20"),
                    pd.Timestamp("2025-02-15"),
                ]
            }

            result = get_upcoming_earnings_call("AAPL")

            assert result == "2025-02-15"

    def test_get_upcoming_earnings_call_none(self, mock_yahoo_client):
        """Test earnings call when no date available."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            mock_yahoo_client._ticker.calendar = None

            result = get_upcoming_earnings_call("AAPL")

            assert result is None

    def test_get_upcoming_earnings_call_error(self, mock_yahoo_client):
        """Test error handling in earnings call."""
        with patch(
            "src.data.fundamental_analysis.YahooClient", return_value=mock_yahoo_client
        ):
            mock_yahoo_client._ticker.calendar = {}
            mock_yahoo_client._ticker.calendar = MagicMock(
                side_effect=Exception("Error")
            )

            result = get_upcoming_earnings_call("AAPL")

            assert result is None
