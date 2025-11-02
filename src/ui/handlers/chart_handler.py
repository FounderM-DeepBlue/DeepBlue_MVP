"""Handlers for chart-related workflows in the Stock Analyzer UI."""

from __future__ import annotations

from typing import Any, Dict, Optional
import inspect

import flet as ft

from ...utils.validators import DataValidator


class ChartHandler:
    """Coordinate chart updates, rendering, and error handling."""

    def __init__(
        self,
        app_state: Dict[str, Any],
        chart_builder: Any,
        chart_legend: Any,
    ) -> None:
        self.app_state = app_state or {}
        self.chart_builder = chart_builder
        self.chart_legend = chart_legend

    def _resolve(self, key: str, default: Any = None) -> Any:
        value = self.app_state.get(key, default)
        if callable(value):
            try:
                signature = inspect.signature(value)
                if len(signature.parameters) == 0:
                    return value()
            except (ValueError, TypeError):  # pragma: no cover - fallback for builtins
                return value
        return value

    def update_chart(self, e: Optional[Any] = None) -> None:
        """Public entry point for refreshing the technical chart."""
        current_symbol = self._resolve("current_symbol")
        if not current_symbol:
            return

        update_button: Optional[ft.ElevatedButton] = self._resolve("update_button")
        page: Optional[ft.Page] = self._resolve("page")

        if update_button is not None:
            update_button.disabled = True
            update_button.text = "Updating..."

        if page is not None:
            page.update()

        if bool(self._resolve("is_closing", False)):
            if update_button is not None:
                update_button.disabled = False
                update_button.text = "Update Chart"
            if page is not None:
                page.update()
            return

        executor_shutdown = bool(self._resolve("executor_shutdown", False))
        if executor_shutdown:
            if update_button is not None:
                update_button.disabled = False
                update_button.text = "Update Chart"
            if page is not None:
                page.update()
            return
        else:
            executor = self._resolve("executor")
            if executor is not None:
                try:
                    executor.submit(self._update_chart_async)
                    return
                except RuntimeError:
                    pass

        self._update_chart_async()

    def _update_chart_async(self) -> None:
        """Background workload to gather data and prepare indicators."""
        try:
            timeframe_dropdown = self._resolve("timeframe_dropdown")
            if timeframe_dropdown is None:
                print("Chart controls not initialized - skipping chart update")
                return

            timeframe_map = self._resolve("timeframe_map", {}) or {}
            period_label = getattr(timeframe_dropdown, "value", None)
            if period_label not in timeframe_map:
                raise ValueError("Invalid timeframe selection")

            period = timeframe_map[period_label]
            current_symbol = self._resolve("current_symbol")
            data_cache = self._resolve("data_cache")

            if data_cache is None:
                raise RuntimeError("Data cache not available")

            df = data_cache.get(current_symbol, period)

            if df is None:
                from ...config.dependencies import YFINANCE_AVAILABLE
                import yfinance as yf
                from ...utils.exceptions import StockDataError

                if not YFINANCE_AVAILABLE:
                    raise ImportError(
                        "yfinance is not available. Please install it with: pip install yfinance"
                    )

                stock = yf.Ticker(current_symbol)
                df = stock.history(period=period)

                if df.empty:
                    raise StockDataError(
                        f"No data for {current_symbol} in '{period}' timeframe."
                    )

                data_cache.set(current_symbol, period, df)

            df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
            df.index.name = "Date"

            is_valid, error_msg = DataValidator.validate_price_data(df)
            if not is_valid:
                logger = self._resolve("logger")
                if logger is not None:
                    logger.error(f"Data validation failed: {error_msg}")
                raise ValueError(f"Invalid price data: {error_msg}")

            from ...data.technical_analysis import calculate_indicators

            df_ind = calculate_indicators(df)
            set_current_df = self._resolve("set_current_df")
            if set_current_df:
                set_current_df(df_ind)

            page = self._resolve("page")
            if page is not None and not bool(self._resolve("is_closing", False)):
                try:
                    page.run_thread(lambda: self._on_chart_success(df_ind, period))
                except RuntimeError as exc:
                    logger = self._resolve("logger")
                    if logger:
                        logger.warning("Unable to schedule chart success callback: %s", exc)

        except Exception as exc:  # pragma: no cover - UI callback
            error_msg = str(exc)
            page = self._resolve("page")
            if page is not None and not bool(self._resolve("is_closing", False)):
                try:
                    page.run_thread(lambda: self._on_chart_error(error_msg))
                except RuntimeError as runner_exc:  # pragma: no cover - shutdown edge
                    logger = self._resolve("logger")
                    if logger:
                        logger.warning(
                            "Unable to schedule chart error callback: %s", runner_exc
                        )
            else:
                self._on_chart_error(error_msg)

    def _on_chart_success(self, df_ind, period: str) -> None:
        """Render chart artefacts and refresh dependent UI pieces."""
        try:
            from ...config.dependencies import PLOTLY_AVAILABLE
            from ...data.technical_analysis import (
                calculate_indicators,
                calculate_price_forecast,
                get_deep_entry_price,
                get_early_entry_price,
                get_mid_entry_price,
            )
            import numpy as np
            import yfinance as yf

            if not PLOTLY_AVAILABLE:
                raise ImportError("Plotly not available. Please install with: pip install plotly")

            early_entry_price = get_early_entry_price(df_ind)
            mid_entry_price = get_mid_entry_price(df_ind, early_entry=early_entry_price)
            deep_entry_price = get_deep_entry_price(
                df_ind, early_entry=early_entry_price, mid_entry=mid_entry_price
            )

            last_support = (
                df_ind["Support"].iloc[-1]
                if "Support" in df_ind and not df_ind.empty
                else np.nan
            )
            last_resistance = (
                df_ind["Resistance"].iloc[-1]
                if "Resistance" in df_ind and not df_ind.empty
                else np.nan
            )
            last_rsi = (
                df_ind["RSI"].iloc[-1]
                if "RSI" in df_ind and not df_ind.empty
                else np.nan
            )
            current_price = df_ind["Close"].iloc[-1]

            forecast_cache_key = f"{self._resolve('current_symbol')}_forecast"
            forecast_data = self._resolve("get_forecast_data")
            last_forecast_key = self._resolve("get_last_forecast_key")
            set_forecast_data = self._resolve("set_forecast_data")
            set_last_forecast_key = self._resolve("set_last_forecast_key")

            if (
                set_forecast_data
                and (forecast_data is None or last_forecast_key != forecast_cache_key)
            ):
                print(
                    f"Calculating price forecast for {self._resolve('current_symbol')} (always using 2y data)..."
                )
                forecast_stock = yf.Ticker(self._resolve("current_symbol"))
                df_2y = forecast_stock.history(period="2y")

                if not df_2y.empty:
                    df_2y = df_2y[["Open", "High", "Low", "Close", "Volume"]].copy()
                    df_2y_ind = calculate_indicators(df_2y)
                    forecast_result = calculate_price_forecast(df_2y_ind)
                    print(f"Forecast calculated (2y data): {forecast_result}")
                else:
                    print("Could not fetch 2y data for forecast, using current timeframe data")
                    forecast_result = calculate_price_forecast(df_ind)

                set_forecast_data(forecast_result)
                if set_last_forecast_key:
                    set_last_forecast_key(forecast_cache_key)
            else:
                print(f"Using cached forecast data for {self._resolve('current_symbol')}")

            print("Creating Plotly chart...")
            chart_image = self.chart_builder.create_chart(df_ind)
            print("Chart image created successfully!")

            print("Creating legend box...")
            legend_box = self.chart_legend.create_legend(
                df_ind, early_entry_price, mid_entry_price, deep_entry_price
            )
            print("Legend box created!")

            chart_and_legend = ft.Row(
                [
                    ft.Container(
                        content=ft.Image(
                            src_base64=chart_image,
                            width=None,
                            height=800,
                            fit=ft.ImageFit.CONTAIN,
                            expand=True,
                        ),
                        expand=True,
                    ),
                    ft.Container(content=legend_box, width=220, padding=10),
                ],
                spacing=10,
            )
            print("Chart and legend row created!")

            chart_card = self._resolve("chart_card")
            if chart_card is not None:
                chart_card.content.content.controls[1] = chart_and_legend
                print("Chart card updated!")

            show_analysis_summary = self._resolve("show_analysis_summary")
            if show_analysis_summary:
                print("Showing analysis summary...")
                try:
                    show_analysis_summary(df_ind, current_price, last_rsi, early_entry_price)
                    print("Analysis summary shown!")
                except Exception as summary_error:  # pragma: no cover - UI logging
                    print(f"ERROR in show_analysis_summary: {summary_error}")
                    import traceback

                    traceback.print_exc()

            options_card = self._resolve("options_card")
            display_options_analysis = self._resolve("display_options_analysis")
            current_symbol = self._resolve("current_symbol")

            if current_symbol and options_card is not None and display_options_analysis:
                print(
                    f"Refreshing options with calculated forecast for {current_symbol}..."
                )
                try:
                    display_options_analysis(current_symbol)
                    print("Options display refreshed successfully!")
                except Exception as refresh_error:  # pragma: no cover - UI logging
                    print(f"Error refreshing options: {refresh_error}")
                    import traceback

                    traceback.print_exc()
            else:
                print("Skipping options refresh - conditions not met")

            update_button: Optional[ft.ElevatedButton] = self._resolve("update_button")
            page: Optional[ft.Page] = self._resolve("page")

            if update_button is not None:
                update_button.disabled = False
                update_button.text = "Update Chart"

            if page is not None:
                page.update()

        except Exception as exc:  # pragma: no cover - UI callback
            self._on_chart_error(f"Chart rendering error: {str(exc)}")

    def _on_chart_error(self, error_msg: str) -> None:
        """Display chart errors and restore control state."""
        page: Optional[ft.Page] = self._resolve("page")
        update_button: Optional[ft.ElevatedButton] = self._resolve("update_button")

        if page is not None:
            snack_bar = ft.SnackBar(content=ft.Text(error_msg), bgcolor=ft.Colors.RED)
            page.overlay.append(snack_bar)
            snack_bar.open = True

        if update_button is not None:
            update_button.disabled = False
            update_button.text = "Update Chart"

        if page is not None:
            page.update()

