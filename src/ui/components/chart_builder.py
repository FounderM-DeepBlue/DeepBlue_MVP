"""Chart building utilities for the Stock Analyzer application."""

from __future__ import annotations

from typing import Any, Dict, cast

import pandas as pd


class ChartBuilder:
    """Create Plotly charts for technical analysis visualizations."""

    def __init__(self, app_state: Dict[str, Any]) -> None:
        """Store the application state references used while rendering charts."""
        self.app_state = app_state or {}

    def _resolve(self, key: str, default: Any = None) -> Any:
        """Return the value for *key*, evaluating callables on demand."""
        value = self.app_state.get(key, default)
        return value() if callable(value) else value

    def create_chart(self, df_ind: pd.DataFrame) -> str:
        """Create a Plotly chart image encoded as base64."""
        import base64
        import time

        import numpy as np
        import plotly.graph_objects as go
        import plotly.io as pio
        from plotly.subplots import make_subplots

        from ...data.technical_analysis import (
            get_deep_entry_price,
            get_early_entry_price,
            get_mid_entry_price,
        )

        if df_ind is None or df_ind.empty:
            raise ValueError("Indicator dataframe is empty; cannot build chart.")

        logger = self._resolve("logger")
        raw_cache = self._resolve("chart_cache", {}) or {}
        chart_cache: Dict[str, str] = dict(cast(Dict[str, str], raw_cache))
        raw_cache_ts = self._resolve("chart_cache_timestamp", {}) or {}
        chart_cache_timestamp: Dict[str, float] = dict(
            cast(Dict[str, float], raw_cache_ts)
        )
        chart_cache_ttl = float(self._resolve("chart_cache_ttl", 60) or 60)
        ma_checkboxes = self._resolve("ma_checkboxes", {}) or {}
        ma_color_map = self._resolve("ma_color_map", {}) or {}
        symbol = self._resolve("current_symbol", "")
        timeframe_dropdown = self._resolve("timeframe_dropdown")

        # Create cache key based on symbol, timeframe, and MA settings.
        mav_list = [
            period
            for period, checkbox in ma_checkboxes.items()
            if getattr(checkbox, "value", False)
        ]
        timeframe = getattr(timeframe_dropdown, "value", "1d")
        cache_key = f"{symbol}_{timeframe}_{sorted(mav_list)}"

        current_time = time.time()
        if (
            cache_key in chart_cache
            and cache_key in chart_cache_timestamp
            and current_time - chart_cache_timestamp[cache_key] < chart_cache_ttl
        ):
            return chart_cache[cache_key]

        # Calculate entry prices.
        early_entry_price = get_early_entry_price(df_ind)
        mid_entry_price = get_mid_entry_price(df_ind, early_entry=early_entry_price)
        deep_entry_price = get_deep_entry_price(
            df_ind, early_entry=early_entry_price, mid_entry=mid_entry_price
        )

        # Last indicator values for display.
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
            df_ind["RSI"].iloc[-1] if "RSI" in df_ind and not df_ind.empty else np.nan
        )
        close_prices = df_ind["Close"].astype("float64")
        current_price = float(close_prices.iloc[-1])

        # Pre-calculate moving averages for performance.
        ma_data_dict: Dict[int, pd.Series] = {}
        for ma in mav_list:
            ma_data_dict[ma] = close_prices.rolling(window=ma, min_periods=1).mean()

        # Optimized volume color calculation using vectorized operations.
        volume_colors = ["rgba(158,202,225,0.6)"]
        if len(df_ind) > 1:
            price_changes = close_prices.diff()
            up_mask = price_changes > 0
            volume_colors.extend(
                [
                    "rgba(0,255,0,0.6)" if up else "rgba(255,0,0,0.6)"
                    for up in up_mask.iloc[1:]
                ]
            )

        # Create subplots with secondary y-axis for volume.
        fig = make_subplots(
            rows=2,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            subplot_titles=(
                f"{symbol} - ${current_price:.2f} | RSI: {last_rsi:.1f}"
                if not np.isnan(last_rsi)
                else f"{symbol} - ${current_price:.2f}",
                "Volume",
            ),
            row_heights=[0.75, 0.25],
        )

        # Add candlestick chart with enhanced hover info.
        fig.add_trace(
            go.Candlestick(
                x=df_ind.index,
                open=df_ind["Open"],
                high=df_ind["High"],
                low=df_ind["Low"],
                close=df_ind["Close"],
                name="Price",
                showlegend=False,
            ),
            row=1,
            col=1,
        )

        # Add moving averages with hover info showing MA values.
        for ma in mav_list:
            color = ma_color_map.get(ma, "#FF9F43")
            ma_data = ma_data_dict[ma]
            hover_template = (
                f"<b>%{{x}}</b><br>{ma}-day MA: $%{{y:.2f}}<br><extra></extra>"
            )

            fig.add_trace(
                go.Scatter(
                    x=df_ind.index,
                    y=ma_data,
                    mode="lines",
                    name=f"{ma}-day MA",
                    line=dict(color=color, width=2),
                    showlegend=True,
                    hovertemplate=hover_template,
                ),
                row=1,
                col=1,
            )

        # Add support and resistance lines with hover info.
        if "Support" in df_ind and df_ind["Support"].notna().any():
            fig.add_trace(
                go.Scatter(
                    x=df_ind.index,
                    y=df_ind["Support"],
                    mode="lines",
                    name=(
                        f"Support (20d): ${last_support:.2f}"
                        if not np.isnan(last_support)
                        else "Support (20d)"
                    ),
                    line=dict(color="green", dash="dash", width=1.5),
                    showlegend=True,
                    hovertemplate="<b>%{x}</b><br>Support: $%{y:.2f}<br><extra></extra>",
                ),
                row=1,
                col=1,
            )

        if "Resistance" in df_ind and df_ind["Resistance"].notna().any():
            fig.add_trace(
                go.Scatter(
                    x=df_ind.index,
                    y=df_ind["Resistance"],
                    mode="lines",
                    name=(
                        f"Resistance (20d): ${last_resistance:.2f}"
                        if not np.isnan(last_resistance)
                        else "Resistance (20d)"
                    ),
                    line=dict(color="red", dash="dash", width=1.5),
                    showlegend=True,
                    hovertemplate="<b>%{x}</b><br>Resistance: $%{y:.2f}<br><extra></extra>",
                ),
                row=1,
                col=1,
            )

        # Entry price lines with hover info.
        if not np.isnan(early_entry_price):
            fig.add_trace(
                go.Scatter(
                    x=df_ind.index,
                    y=[early_entry_price] * len(df_ind),
                    mode="lines",
                    name=f"Early Entry: ${early_entry_price:.2f}",
                    line=dict(color="orange", dash="dash", width=1.5),
                    showlegend=True,
                    hovertemplate="<b>%{x}</b><br>Early Entry: $%{y:.2f}<br><extra></extra>",
                ),
                row=1,
                col=1,
            )

        if not np.isnan(mid_entry_price):
            fig.add_trace(
                go.Scatter(
                    x=df_ind.index,
                    y=[mid_entry_price] * len(df_ind),
                    mode="lines",
                    name=f"Mid Entry: ${mid_entry_price:.2f}",
                    line=dict(color="blue", dash="dash", width=1.5),
                    showlegend=True,
                    hovertemplate="<b>%{x}</b><br>Mid Entry: $%{y:.2f}<br><extra></extra>",
                ),
                row=1,
                col=1,
            )

        if not np.isnan(deep_entry_price):
            fig.add_trace(
                go.Scatter(
                    x=df_ind.index,
                    y=[deep_entry_price] * len(df_ind),
                    mode="lines",
                    name=f"Deep Entry: ${deep_entry_price:.2f}",
                    line=dict(color="teal", dash="dash", width=1.5),
                    showlegend=True,
                    hovertemplate="<b>%{x}</b><br>Deep Entry: $%{y:.2f}<br><extra></extra>",
                ),
                row=1,
                col=1,
            )

        # Volume chart with optimized colors.
        fig.add_trace(
            go.Bar(
                x=df_ind.index,
                y=df_ind["Volume"],
                name="Volume",
                marker_color=volume_colors,
                showlegend=False,
                hovertemplate="<b>%{x}</b><br>Volume: %{y:,.0f}<br><extra></extra>",
            ),
            row=2,
            col=1,
        )

        # Layout tweaks for readability.
        fig.update_layout(
            title=f"{symbol} Technical Analysis",
            xaxis_rangeslider_visible=False,
            plot_bgcolor="white",
            paper_bgcolor="white",
            font=dict(size=14),
            height=800,
            showlegend=False,
            margin=dict(l=50, r=50, t=80, b=50),
        )

        fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor="lightgray")
        fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor="lightgray")

        chart_width = 2400
        chart_height = 800

        try:
            img_bytes = pio.to_image(
                fig, format="png", width=chart_width, height=chart_height, scale=1
            )
            chart_image = base64.b64encode(img_bytes).decode()
        except Exception as exc:  # pragma: no cover - delegated to caller for handling
            if logger:
                logger.error("Error generating chart image: %s", exc)
            placeholder_png = (
                "iVBORw0KGgoAAAANSUhEUgAAAMgAAABkCAYAAABgG26kAAAABHNCSVQICAgIfAhkiAAAAAlwSFlzAAAL"
                "EwAACxMBAJqcGAAAABl0RVh0U29mdHdhcmUAZ2QgdjEuMCAodXNpbmcgR05VIGxpYnJhcnkp6KMXAAAD"
                "gElEQVR4nO2dP2gTcRjH/9+rC4QJntSaHANTaiEk0cMEohtC4mJCYoOwMTcXstwDGslJIK5AMWkpJI/Kz"
                "B4CQ1SxDUQkUiEkSIvlCGsTr61vZvvvdmT3f7fPzn1nvz9fvcsHh/f7r33Hufc25nfFQgghhBBCCCGEEE"
                "IIIYT+s0nuBL7edaNrrysOVBGQxKCMwTUAmQ0oIzBNQCLau+VVlrUfAKrX5EGa8XeYHfV8n8Z5WKW/aVa"
                "WkR9BvD3gMv7tLb7lD9fImGyKTZChrG5L0qSPCOBqwR0ZbDPP6nS2e5oWEMpOZmqKr2Z2yQBq1ZW5KHw1"
                "OWso9gNv6zCR9nHrM2yY/kG9cRUuqe0zwW3+BR9FHMf9m9wADe2FDo7Z7wLdi+eL9DyWIcldnRLgTP4Ks"
                "0drO7Jd4F3ORy005Zt0S4Fz2KyYv6UI9kHdXWG6D8Ej+UTYv5E/5BeBT/UtYvw+J6zSrBP6SzzHZsFUw1"
                "v9qm+9g5qnuoVVXxBfrURWZ7kgsu/AVV5q7So2w3v1hFu9Ct3nVZkf0Y34D1eYMreHPVvA7drMYL25CWv"
                "FfB7dZuRK+SS70NsZA+5aqVSurdRk9g9T29unL2cT/528UiAW7WkLngkB9hV9pjhHqXloGvQ+v4tRCcZA"
                "33bzGf5fu0AHe1pCugl80g/eF3bZAI92UAhva0wPNg32VFpx3g9Nxl7pguake0l2/p92bBHgW3yacoC16"
                "g9zHzg8Y0XRqtGo9K0nWffvDn6uCfAo4i7hXFABe4K7wHSuB9d3NzpEkbifxxPpfAu4u3cxCim9wg4J8V"
                "XSV0/eF1aqPGyS3udZfLpY9QN7sPV89uzswStulZRXHipW1oNfAFt6kU2aXiQIL6P17iY7VfgT1aLk3dY"
                "huBzW57aXEBtXG26A2RRwF7pqxfoem0/8IvNMB7bDJdatpNy0s5vz4H15pSbrra127wCvd3XUw9ebUy6t"
                "Q5+lbXqXJdN2Su/oU3c+4DXvJhQ2bXsaK8vj7vy0pGqHojQpGKHojQpKIfhNn2s3nYt7bYAAAAASUVORK5"
                "CYII="
            )
            chart_image = placeholder_png

        chart_cache[cache_key] = chart_image
        chart_cache_timestamp[cache_key] = current_time

        expired_keys = [
            key
            for key, timestamp in chart_cache_timestamp.items()
            if current_time - timestamp > chart_cache_ttl
        ]
        for key in expired_keys:
            chart_cache.pop(key, None)
            chart_cache_timestamp.pop(key, None)

        return chart_image
