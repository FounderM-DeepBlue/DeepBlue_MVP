"""
Main application class for the Stock Analysis Application
"""

import asyncio
import logging
import sys
from concurrent.futures import Executor, ThreadPoolExecutor
from typing import Any, Callable, Dict, Optional, cast

import flet as ft
import pandas as pd

from ..utils.cache import DataCache
from ..utils.logger import setup_logger
from .components import (
    ChartBuilder,
    ChartLegend,
    FundamentalCard,
    OptionsCard,
    StockInfoDisplay,
)
from .handlers import AnalysisHandler, ChartHandler
from .views import InputView, LoadingView, ResultsView


def _safe_run_in_executor(
    self: asyncio.BaseEventLoop,
    executor: Optional[Executor],
    func: Callable[..., Any],
    *args: Any,
) -> asyncio.Future[Any]:
    original = getattr(self.__class__, "_original_run_in_executor", None)
    if original is None:
        original = asyncio.BaseEventLoop.__dict__["run_in_executor"]
    run_callable = cast(
        Callable[..., asyncio.Future[Any]],
        original,
    )
    try:
        return run_callable(self, executor, func, *args)
    except RuntimeError as exc:
        if "cannot schedule new futures after shutdown" in str(exc):
            fut = self.create_future()
            if not fut.done():
                fut.set_result(None)
            return fut
        raise


if not hasattr(asyncio.BaseEventLoop, "_original_run_in_executor"):
    setattr(
        asyncio.BaseEventLoop,
        "_original_run_in_executor",
        asyncio.BaseEventLoop.run_in_executor,
    )
    setattr(asyncio.BaseEventLoop, "run_in_executor", _safe_run_in_executor)


class _IgnoreShutdownError(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return "cannot schedule new futures after shutdown" not in record.getMessage()


ASYNCIO_LOGGER = logging.getLogger("asyncio")
ASYNCIO_LOGGER.addFilter(_IgnoreShutdownError())


class MainAppModule:
    class StockAnalyzerApp:
        """
        Main application class for the Stock Analysis Application.
        """

        def __init__(self, page: ft.Page) -> None:
            """Initialize the application."""
            self.page = page

            # Setup logging
            self.logger = setup_logger("stock_analyzer")
            self.logger.info("Stock Analyzer App initialized")

            # Data storage
            self.current_symbol: Optional[str] = None
            self.current_df: Optional[pd.DataFrame] = None
            self.chart_image: Optional[str] = None
            self.executor = ThreadPoolExecutor(max_workers=2)
            self.executor_shutdown = (
                False  # Flag to prevent submitting tasks after shutdown
            )

            # Chart caching for performance
            self.chart_cache: Dict[
                str, str
            ] = {}  # Cache chart images by symbol+timeframe+settings
            self.chart_cache_timestamp: Dict[str, float] = {}
            self.chart_cache_ttl = 60  # Cache for 60 seconds

            # Data cache
            self.data_cache = DataCache(ttl_seconds=300)  # 5 minutes cache

            # Analysis results
            self.fundamental_data: Optional[Dict[str, Any]] = None
            self.social_sentiment: Optional[tuple[float, int, int]] = None
            self.positive_growth_percent: Optional[float] = None
            self.earnings_date: Optional[str] = None
            self.fundamental_score: Optional[Dict[str, Any]] = None
            self.options_data: Optional[Dict[str, Any]] = None
            self.forecast_data: Optional[Dict[str, Any]] = None  # Cache for forecast

            # UI components
            self.symbol_field: Optional[ft.TextField] = None
            self.timeframe_dropdown: Optional[ft.Dropdown] = None
            self.ma_checkboxes: Dict[int, ft.Checkbox] = {}
            self.ma_color_map: Dict[int, str] = {}
            self.analysis_card: Optional[ft.Card] = None
            self.chart_card: Optional[ft.Card] = None
            self.fundamental_card: Optional[ft.Card] = None
            self.options_card: Optional[ft.Card] = None

            # UI state management
            self.current_view = "input"  # input, loading, results
            self.main_column: Optional[ft.Column] = None
            self.loading_container: Optional[ft.Container] = None
            self.results_container: Optional[ft.Container] = None
            self.is_closing: bool = False

            # Validation patterns
            self.symbol_pattern = r"^[A-Za-z0-9\-\.]+$"

            # Component helpers
            self.chart_builder = ChartBuilder(
                {
                    "logger": self.logger,
                    "current_symbol": lambda: self.current_symbol,
                    "ma_checkboxes": lambda: self.ma_checkboxes,
                    "ma_color_map": lambda: self.ma_color_map,
                    "chart_cache": self.chart_cache,
                    "chart_cache_timestamp": self.chart_cache_timestamp,
                    "chart_cache_ttl": self.chart_cache_ttl,
                    "timeframe_dropdown": lambda: self.timeframe_dropdown,
                }
            )
            self.chart_legend = ChartLegend(
                {
                    "ma_checkboxes": lambda: self.ma_checkboxes,
                    "ma_color_map": lambda: self.ma_color_map,
                }
            )
            self.chart_handler = ChartHandler(
                {
                    "page": self.page,
                    "executor": lambda: self.executor,
                    "executor_shutdown": lambda: self.executor_shutdown,
                    "current_symbol": lambda: self.current_symbol,
                    "update_button": lambda: getattr(self, "update_button", None),
                    "timeframe_dropdown": lambda: getattr(
                        self, "timeframe_dropdown", None
                    ),
                    "timeframe_map": lambda: getattr(self, "timeframe_map", {}),
                    "data_cache": self.data_cache,
                    "logger": self.logger,
                    "set_current_df": lambda df: setattr(self, "current_df", df),
                    "show_analysis_summary": self.show_analysis_summary,
                    "display_options_analysis": self.display_options_analysis,
                    "chart_card": lambda: getattr(self, "chart_card", None),
                    "options_card": lambda: getattr(self, "options_card", None),
                    "set_forecast_data": lambda data: setattr(
                        self, "forecast_data", data
                    ),
                    "get_forecast_data": lambda: self.forecast_data,
                    "set_last_forecast_key": lambda key: setattr(
                        self, "_last_forecast_key", key
                    ),
                    "get_last_forecast_key": lambda: getattr(
                        self, "_last_forecast_key", None
                    ),
                    "is_closing": lambda: self.is_closing,
                },
                self.chart_builder,
                self.chart_legend,
            )
            self.stock_info_display = StockInfoDisplay(self.page, logger=self.logger)
            self.fundamental_card_component: Optional[FundamentalCard] = None
            self.options_card_component: Optional[OptionsCard] = None
            self.input_view = InputView(self.page, logger=self.logger)
            self.loading_view = LoadingView(self.page, logger=self.logger)
            self.results_view = ResultsView(self.page, logger=self.logger)
            self.ma_color_map.update(
                {
                    10: "#FF6B6B",
                    20: "#4ECDC4",
                    30: "#45B7D1",
                    50: "#1F77B4",  # bold blue for MA 50
                    72: "#FFEAA7",
                    100: "#DDA0DD",
                    200: "#D62728",  # bold red for MA 200
                    400: "#F7DC6F",
                    420: "#FF9FF3",
                }
            )
            analysis_app_state = {
                "page": self.page,
                "executor_shutdown": lambda: self.executor_shutdown,
                "show_error": self.show_error,
                "show_loading": self.show_loading_screen,
                "show_results": self.show_results_screen,
                "display_stock_info": self.display_stock_info,
                "display_fundamental_analysis": self.display_fundamental_analysis,
                "display_options_analysis": self.display_options_analysis,
                "set_current_symbol": lambda value: setattr(
                    self, "current_symbol", value
                ),
                "reset_forecast_state": self.reset_forecast_state,
                "set_fundamental_data": lambda value: setattr(
                    self, "fundamental_data", value
                ),
                "set_fundamental_score": lambda value: setattr(
                    self, "fundamental_score", value
                ),
                "set_positive_growth": lambda value: setattr(
                    self, "positive_growth_percent", value
                ),
                "set_earnings_date": lambda value: setattr(
                    self, "earnings_date", value
                ),
                "set_options_data": lambda value: setattr(self, "options_data", value),
                "is_closing": lambda: self.is_closing,
            }
            self.analysis_handler = AnalysisHandler(
                analysis_app_state,
                self.executor,
                self.chart_handler,
                logger=self.logger,
            )

            self.setup_page()
            self.setup_ui()

        def setup_page(self) -> None:
            """Setup the main page configuration."""
            self.page.title = "Stock & Crypto Automated Analysis"
            self.page.theme_mode = ft.ThemeMode.LIGHT
            self.page.window_width = 1400
            self.page.window_height = 900
            self.page.window_resizable = True
            # self.page.window_center()  # Removed - deprecated in current Flet version
            self.page.scroll = ft.ScrollMode.AUTO
            self.page.padding = 20
            self.page.bgcolor = ft.Colors.GREY_50
            self.page.fonts = {
                "Roboto Mono": "RobotoMono-Regular.ttf",
            }
            self.page.theme = ft.Theme(font_family="Segoe UI")

            try:
                loop = asyncio.get_event_loop()
                loop.set_exception_handler(self._asyncio_exception_handler)
            except RuntimeError:
                pass

        def setup_ui(self) -> None:
            """Setup the main user interface."""
            # Create main column
            self.main_column = ft.Column(
                spacing=0, scroll=ft.ScrollMode.AUTO, expand=True
            )

            # Show initial input screen
            self.show_input_screen()

            # Add main column to page
            self.page.add(self.main_column)

        def show_input_screen(self) -> None:
            """Show the initial input screen."""
            self.current_view = "input"

            # Clear main column
            column = self.main_column
            if column is None:
                if self.logger:
                    self.logger.error("Main column not initialized; cannot show input")
                return
            column.controls.clear()

            input_screen = self.input_view.create_view(self.analyze_stock)
            self.symbol_field = self.input_view.symbol_field
            self.analyze_button = self.input_view.analyze_button

            column.controls.append(input_screen)
            self.page.update()

        def show_loading_screen(self, symbol: str) -> None:
            """Show loading screen during analysis."""
            self.current_view = "loading"

            # Clear main column
            column = self.main_column
            if column is None:
                if self.logger:
                    self.logger.error(
                        "Main column not initialized; cannot show loading screen"
                    )
                return
            column.controls.clear()

            loading_screen = self.loading_view.create_view(
                symbol, on_back=lambda e=None: self.show_input_screen()
            )
            self.loading_container = loading_screen
            column.controls.append(loading_screen)
            self.page.update()

            # Start animated loading sequence
            self.loading_view.start_animation()

        def reset_forecast_state(self) -> None:
            """Reset cached forecast data when a new symbol is analyzed."""
            self.forecast_data = None
            self._last_forecast_key = None
            self._initial_chart_loaded = False

        def analyze_stock(self, e: Optional[ft.ControlEvent] = None) -> None:
            """Delegate symbol analysis to the AnalysisHandler."""
            symbol = ""
            if e is not None:
                control = getattr(e, "control", None)
                if control is not None and getattr(control, "value", None):
                    symbol = control.value

            if not symbol and self.symbol_field:
                symbol = self.symbol_field.value or ""

            self.analysis_handler.analyze(symbol)

        def cleanup(self) -> None:
            """Cleanup resources when application closes."""
            try:
                print("Starting cleanup process...")
                self.is_closing = True

                # Stop any running threads or background tasks
                if hasattr(self, "executor") and self.executor:
                    try:
                        print("Shutting down thread executor...")
                        self.executor_shutdown = (
                            True  # Set flag to prevent new submissions
                        )
                        self.executor.shutdown(wait=True)
                        print("Thread executor shut down successfully.")
                    except Exception as e:
                        print(f"Error shutting down executor gracefully: {e}")
                        self.executor_shutdown = True  # Set flag even if shutdown fails
                        try:
                            self.executor.shutdown(wait=False)
                            print("Thread executor force-shut down.")
                        except Exception as e2:
                            print(f"Error force-shutting down executor: {e2}")

                # Clear any cached data
                if hasattr(self, "chart_cache"):
                    self.chart_cache.clear()
                    print("Chart cache cleared.")

                if hasattr(self, "chart_cache_timestamp"):
                    self.chart_cache_timestamp.clear()
                    print("Chart cache timestamps cleared.")

                # Reset application state
                self.current_symbol = None
                self.current_df = None
                self.chart_image = None
                self.fundamental_data = None
                self.options_data = None

                print("Application state reset.")
                print("Cleanup completed successfully.")

            except Exception as e:
                print(f"Error during cleanup: {e}")
                # Don't re-raise the exception to avoid crash during shutdown

        def show_results_screen(self, symbol: str) -> None:
            """Show the complete analysis results screen."""
            self.current_view = "results"

            # Clear main column
            column = self.main_column
            if column is None:
                if self.logger:
                    self.logger.error(
                        "Main column not initialized; cannot show results"
                    )
                return
            column.controls.clear()

            results_container = self.results_view.create_view(
                symbol,
                on_back=lambda e: self.show_input_screen(),
                on_update_chart=self.chart_handler.update_chart,
            )

            # Bind controls created in the view back to the app
            self.timeframe_map = self.results_view.timeframe_map
            self.timeframe_dropdown = self.results_view.timeframe_dropdown
            self.ma_checkboxes = self.results_view.ma_checkboxes
            self.update_button = self.results_view.update_button

            self.analysis_card = self.results_view.analysis_card
            self.chart_card = self.results_view.chart_card

            column.controls.append(results_container)
            self.page.update()

        def display_stock_info(self, symbol: str, stock: Any) -> None:
            """Display basic stock information using the StockInfoDisplay component."""
            if self.analysis_card is None:
                if self.logger:
                    self.logger.warning(
                        "Analysis card not initialized; skipping stock info display"
                    )
                return

            result = self.stock_info_display.render(symbol, stock)
            self.fundamental_card = result.fundamental_card
            self.options_card = result.options_card

            # Ensure the fundamental card helper is initialized
            if (
                self.fundamental_card_component is None
                or self.fundamental_card_component.card is not self.fundamental_card
            ):
                self.fundamental_card_component = FundamentalCard(
                    self.page,
                    self.fundamental_card,
                    logger=self.logger,
                )

            # Ensure the options card helper is initialized
            if (
                self.options_card_component is None
                or self.options_card_component.card is not self.options_card
            ):
                self.options_card_component = OptionsCard(
                    self.page,
                    self.options_card,
                    logger=self.logger,
                )

            try:
                analysis_container = cast(ft.Container, self.analysis_card.content)
                analysis_column = cast(ft.Column, analysis_container.content)
                if len(analysis_column.controls) > 1:
                    analysis_column.controls[1] = result.analysis_row
                self.page.update()
            except Exception as exc:  # pragma: no cover - defensive UI fallback
                if self.logger:
                    self.logger.exception("Failed to render stock info row: %s", exc)

        def display_fundamental_analysis(self, ticker: str) -> None:
            """Display fundamental analysis results in the compact UI."""
            if self.fundamental_card_component is None:
                if self.logger:
                    self.logger.warning(
                        "Fundamental card component not initialized; skipping update"
                    )
                return

            self.fundamental_card_component.update(
                self.fundamental_data,
                self.fundamental_score,
                self.earnings_date,
            )

        def display_options_analysis(self, ticker: str) -> None:
            """Display options chain analysis in the right column of the three-panel layout."""
            if self.options_card_component is None:
                if self.logger:
                    self.logger.warning(
                        "Options card component not initialized; skipping update"
                    )
                return

            forecast_data = getattr(self, "forecast_data", None)
            self.options_card_component.update(ticker, self.options_data, forecast_data)

        def show_error(self, message: str) -> None:
            """Show an error message to the user."""
            snack_bar = ft.SnackBar(content=ft.Text(message), bgcolor=ft.Colors.RED)
            self.page.overlay.append(snack_bar)
            snack_bar.open = True
            self.page.update()

        def _asyncio_exception_handler(
            self, loop: asyncio.AbstractEventLoop, context: Dict[str, Any]
        ) -> None:
            exception = context.get("exception")
            if isinstance(
                exception, RuntimeError
            ) and "cannot schedule new futures after shutdown" in str(exception):
                return
            loop.default_exception_handler(context)

        def refresh_options_with_forecast(self, ticker: str) -> None:
            """Refresh the options display with updated forecast data."""
            print(f"refresh_options_with_forecast called for {ticker}")
            if self.options_card is not None:
                print(f"Forecast data available: {self.forecast_data is not None}")
                self.display_options_analysis(ticker)

        def show_analysis_summary(
            self,
            df_ind: pd.DataFrame,
            current_price: float,
            rsi: float,
            early_entry_price: float,
        ) -> None:
            """Show a summary of the technical and fundamental analysis."""
            import numpy as np

            summary = f"\n📊 Comprehensive Analysis Summary for {self.current_symbol}:\n"
            summary += f"Current Price: ${current_price:.2f}\n"

            # Technical Analysis
            summary += "\n🔧 Technical Analysis:\n"
            if not np.isnan(rsi):
                if rsi > 70:
                    summary += f"RSI: {rsi:.1f} (Overbought ⚠️)\n"
                elif rsi < 30:
                    summary += f"RSI: {rsi:.1f} (Oversold ✅)\n"
                else:
                    summary += f"RSI: {rsi:.1f} (Neutral)\n"

            if not np.isnan(early_entry_price):
                if current_price <= early_entry_price:
                    summary += f"Early Entry: ${early_entry_price:.2f} (Below Early Entry - Potential Buy ✅)\n"
                else:
                    summary += (
                        f"Early Entry: ${early_entry_price:.2f} (Above Early Entry)\n"
                    )

            if self.forecast_data:
                bias = self.forecast_data.get("bias")
                if bias:
                    summary += f"Forecast Bias: {bias}\n"

                mid_ratio = self.forecast_data.get("mid_entry_ratio")
                deep_ratio = self.forecast_data.get("deep_entry_ratio")
                if mid_ratio is not None and not np.isnan(mid_ratio):
                    summary += f"Mid Entry Ratio (vs. MA50): {mid_ratio:.2f}x\n"
                if deep_ratio is not None and not np.isnan(deep_ratio):
                    summary += f"Deep Entry Ratio (vs. MA200): {deep_ratio:.2f}x\n"

            # Fundamental Analysis
            if self.fundamental_score:
                summary += "\n💰 Fundamental Analysis:\n"
                summary += f"Overall Score: {self.fundamental_score['overall_score']} ({self.fundamental_score['score_breakdown']})\n"

                for pillar_name, pillar_data in self.fundamental_score[
                    "pillars"
                ].items():
                    status_icon = "✅" if pillar_data["status"] else "❌"
                    summary += (
                        f"{status_icon} {pillar_name.replace('_', ' ').title()}\n"
                    )

            # Social Sentiment
            if self.social_sentiment and self.social_sentiment[0] is not None:
                sentiment, bullish, bearish = self.social_sentiment
                summary += f"\n📱 Social Sentiment: {sentiment*100:.1f}% Bullish ({bullish} bullish, {bearish} bearish)\n"

            # Options Analysis
            if self.options_data and "error" not in self.options_data:
                options_data = self.options_data
                summary += "\n📈 Options Analysis:\n"
                expirations = options_data.get("expirations")
                total_options = 0
                if isinstance(expirations, dict):
                    total_options = sum(
                        exp_data.get("count", 0)
                        for exp_data in expirations.values()
                        if isinstance(exp_data, dict)
                    )
                strike_range = options_data.get("strike_range", "N/A")
                summary += f"Available Options: {total_options} call options in strike range {strike_range}\n"
            elif self.options_data and "error" in self.options_data:
                error_message = self.options_data.get("error", "Unknown error")
                summary += f"\n📈 Options Analysis: {error_message}\n"

            # Print to console safely (avoid UnicodeEncodeError on cp1252)
            encoding = getattr(sys.stdout, "encoding", "utf-8") or "utf-8"
            safe_summary = summary.encode(encoding, errors="replace").decode(
                encoding, errors="replace"
            )
            print(safe_summary)


StockAnalyzerApp = MainAppModule.StockAnalyzerApp
