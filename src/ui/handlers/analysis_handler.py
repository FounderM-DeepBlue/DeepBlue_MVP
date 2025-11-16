"""Handler for orchestrating stock and crypto analysis flows."""

from __future__ import annotations

import traceback
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, Optional, Tuple

from ...config.dependencies import YFINANCE_AVAILABLE
from ...services.fundamental_analysis import (
    compute_positive_quarterly_revenue_growth,
    fetch_company_data,
    fundamental_score,
    get_upcoming_earnings_call,
)
from ...services.options_analysis import evaluate_options
from ...services.yahoo_client import YahooClient
from ...utils.validators import SymbolValidator


class AnalysisHandler:
    """Coordinate the high-level stock analysis workflow."""

    def __init__(
        self,
        app_state: Dict[str, Any],
        executor: ThreadPoolExecutor,
        chart_handler: Any,
        logger: Optional[Any] = None,
    ) -> None:
        self.app_state = app_state or {}
        self.executor = executor
        self.chart_handler = chart_handler
        self.logger = logger

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze(self, symbol: str) -> None:
        symbol = (symbol or "").strip().upper()
        if not symbol:
            self._show_error("Please enter a stock symbol")
            return

        is_valid, error_msg = SymbolValidator.validate_symbol(symbol)
        if not is_valid:
            if self.logger:
                self.logger.warning(
                    "Invalid symbol entered: %s - %s", symbol, error_msg
                )
            self._show_error(error_msg or "Invalid symbol format")
            return

        if self.logger:
            self.logger.info("Starting analysis for symbol: %s", symbol)

        self._call("reset_forecast_state")
        self._call("set_current_symbol", symbol)
        self._call("show_loading", symbol)

        if not self._executor_shutdown():
            try:
                self.executor.submit(self._analyze_async, symbol)
                return
            except RuntimeError as exc:
                if self.logger:
                    self.logger.warning(
                        "Executor rejected task, running synchronously: %s", exc
                    )

        self._analyze_async(symbol)

    # ------------------------------------------------------------------
    # Internal workflow
    # ------------------------------------------------------------------

    def _analyze_async(self, symbol: str) -> None:
        try:
            stock, fundamentals = self._load_fundamentals(symbol)
            positive_growth = compute_positive_quarterly_revenue_growth(symbol)
            earnings_date = get_upcoming_earnings_call(symbol)
            score = fundamental_score(
                symbol,
                fundamentals.get("current_price", 0),
                fundamentals.get("high_52", 0),
                fundamentals.get("profit_margin"),
                fundamentals.get("operating_margin"),
                fundamentals.get("revenue_growth"),
                positive_growth,
                fundamentals.get("revenue_to_debt"),
                fundamentals.get("ocf_to_debt"),
                earnings_date,
            )

            options_data = None
            if fundamentals.get("current_price") and fundamentals.get("high_52"):
                options_data = evaluate_options(
                    symbol,
                    fundamentals["current_price"],
                    fundamentals.get("high_52"),
                )

            self._call("set_fundamental_data", fundamentals)
            self._call("set_fundamental_score", score)
            self._call("set_positive_growth", positive_growth)
            self._call("set_earnings_date", earnings_date)
            self._call("set_options_data", options_data)

            if self._call("is_closing"):
                return

            page = self.app_state.get("page")
            if page is not None:
                page.run_thread(lambda: self._on_success(symbol, stock))
            else:
                self._on_success(symbol, stock)

        except ImportError as exc:
            self._handle_fetch_error(
                f"Missing dependency: {exc}", symbol, is_critical=True
            )
        except ConnectionError as exc:
            self._handle_fetch_error(f"Network error: {exc}", symbol)
        except Exception as exc:  # pragma: no cover - defensive catch
            self._handle_fetch_error(str(exc), symbol)

    def _on_success(self, symbol: str, stock: Any) -> None:
        if self._call("is_closing"):
            return
        self._call("show_results", symbol)

        try:
            self._call("display_stock_info", symbol, stock)
        except Exception as exc:  # pragma: no cover - defensive logging
            self._log_error("display_stock_info", exc)

        try:
            self._call("display_fundamental_analysis", symbol)
        except Exception as exc:
            self._log_error("display_fundamental_analysis", exc)

        try:
            self._call("display_options_analysis", symbol)
        except Exception as exc:
            self._log_error("display_options_analysis", exc)

        self.chart_handler.update_chart()

    # ------------------------------------------------------------------
    # Data loading helpers
    # ------------------------------------------------------------------

    def _load_fundamentals(self, symbol: str) -> Tuple[YahooClient, Dict[str, Any]]:
        if not YFINANCE_AVAILABLE:
            raise ImportError(
                "yfinance is not available. Please install it with: pip install yfinance"
            )

        stock = YahooClient(symbol)
        test_data = stock.history(period="5d")
        if test_data.empty:
            raise RuntimeError(f"No price data found for symbol: {symbol}")

        fundamentals = fetch_company_data(symbol)
        if "error" in fundamentals:
            raise RuntimeError(
                f"Error fetching fundamental data: {fundamentals['error']}"
            )

        return stock, fundamentals

    # ------------------------------------------------------------------
    # Error handling
    # ------------------------------------------------------------------

    def _handle_fetch_error(
        self, message: str, symbol: str, is_critical: bool = False
    ) -> None:
        if self.logger:
            level = "Critical" if is_critical else "Warning"
            self.logger.error(
                "%s error fetching data for %s: %s", level, symbol, message
            )

        error_payload = {"error": message}
        self._call("set_fundamental_data", error_payload)
        self._call("set_options_data", None)
        self._call("set_fundamental_score", None)
        self._call("set_positive_growth", None)
        self._call("set_earnings_date", None)
        self._show_error(message)

    # ------------------------------------------------------------------
    # Utility helpers
    # ------------------------------------------------------------------

    def _call(self, key: str, *args: Any, **kwargs: Any) -> Any:
        func = self.app_state.get(key)
        if callable(func):
            return func(*args, **kwargs)
        return None

    def _executor_shutdown(self) -> bool:
        getter = self.app_state.get("executor_shutdown")
        if callable(getter):
            return bool(getter())
        return bool(getter)

    def _show_error(self, message: str) -> None:
        self._call("show_error", message)

    def _log_error(self, context: str, error: Exception) -> None:
        if self.logger:
            self.logger.error("Error in %s: %s", context, error)
        traceback.print_exc()
