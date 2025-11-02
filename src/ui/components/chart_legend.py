"""Legend-building utilities for technical analysis charts."""

from __future__ import annotations

from typing import Any, Dict

import pandas as pd


class ChartLegend:
    """Create legend containers for rendered Plotly charts."""

    def __init__(self, app_state: Dict[str, Any]) -> None:
        """Persist references to application state providers."""
        self.app_state = app_state or {}

    def _resolve(self, key: str, default: Any = None) -> Any:
        value = self.app_state.get(key, default)
        return value() if callable(value) else value

    def create_legend(
        self,
        df_ind: pd.DataFrame,
        early_entry_price: float,
        mid_entry_price: float | None = None,
        deep_entry_price: float | None = None,
    ) -> Any:
        """Build a Flet container representing the chart legend."""
        import numpy as np
        import flet as ft

        ma_checkboxes = self._resolve("ma_checkboxes", {}) or {}
        ma_color_map = self._resolve("ma_color_map", {}) or {}

        legend_items: list[ft.Control] = []

        current_price = df_ind["Close"].iloc[-1] if not df_ind.empty else 0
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

        legend_items.append(
            ft.Row(
                [
                    ft.Container(width=20, height=3, bgcolor="black"),
                    ft.Text(
                        f"Current Price: ${current_price:.2f}",
                        size=12,
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
                spacing=8,
            )
        )
        legend_items.append(ft.Divider(height=1))

        last_rsi = (
            df_ind["RSI"].iloc[-1]
            if "RSI" in df_ind and not df_ind.empty
            else np.nan
        )

        if not np.isnan(last_rsi):
            legend_items.append(
                ft.Row(
                    [
                        ft.Container(width=20, height=2, bgcolor="#8e44ad"),
                        ft.Text(f"RSI (14): {last_rsi:.1f}", size=11),
                    ],
                    spacing=8,
                )
            )
            legend_items.append(ft.Divider(height=1))

        mav_list = [
            period
            for period, checkbox in ma_checkboxes.items()
            if getattr(checkbox, "value", False)
        ]
        for ma in mav_list:
            color = ma_color_map.get(ma, "#FF9F43")
            ma_series = df_ind["Close"].rolling(window=ma)
            ma_value = ma_series.mean().iloc[-1] if len(df_ind) >= ma else np.nan
            legend_items.append(
                ft.Row(
                    [
                        ft.Container(width=20, height=3, bgcolor=color),
                        ft.Text(
                            f"{ma}-day MA: ${ma_value:.2f}"
                            if not np.isnan(ma_value)
                            else f"{ma}-day MA: N/A",
                            size=11,
                        ),
                    ],
                    spacing=8,
                )
            )

        if mav_list:
            legend_items.append(ft.Divider(height=1))

        if (
            "Support" in df_ind
            and df_ind["Support"].notna().any()
            and not np.isnan(last_support)
        ):
            legend_items.append(
                ft.Row(
                    [
                        ft.Container(width=20, height=2, bgcolor="green"),
                        ft.Text(f"Support: ${last_support:.2f}", size=11),
                    ],
                    spacing=8,
                )
            )

        if (
            "Resistance" in df_ind
            and df_ind["Resistance"].notna().any()
            and not np.isnan(last_resistance)
        ):
            legend_items.append(
                ft.Row(
                    [
                        ft.Container(width=20, height=2, bgcolor="red"),
                        ft.Text(f"Resistance: ${last_resistance:.2f}", size=11),
                    ],
                    spacing=8,
                )
            )

        if not np.isnan(early_entry_price):
            legend_items.append(
                ft.Row(
                    [
                        ft.Container(width=20, height=2, bgcolor="orange"),
                        ft.Text(
                            f"Early Entry: ${early_entry_price:.2f}",
                            size=11,
                        ),
                    ],
                    spacing=8,
                )
            )

        if mid_entry_price is not None and not np.isnan(mid_entry_price):
            legend_items.append(
                ft.Row(
                    [
                        ft.Container(width=20, height=2, bgcolor="blue"),
                        ft.Text(
                            f"Mid Entry: ${mid_entry_price:.2f}",
                            size=11,
                        ),
                    ],
                    spacing=8,
                )
            )

        if deep_entry_price is not None and not np.isnan(deep_entry_price):
            legend_items.append(
                ft.Row(
                    [
                        ft.Container(width=20, height=2, bgcolor="teal"),
                        ft.Text(
                            f"Deep Entry: ${deep_entry_price:.2f}",
                            size=11,
                        ),
                    ],
                    spacing=8,
                )
            )

        if not np.isnan(early_entry_price):
            legend_items.append(ft.Divider(height=1))

        legend_items.append(
            ft.Row(
                [
                    ft.Container(width=20, height=2, bgcolor="lightgreen"),
                    ft.Text("Volume (Up)", size=11),
                ],
                spacing=8,
            )
        )
        legend_items.append(
            ft.Row(
                [
                    ft.Container(width=20, height=2, bgcolor="lightcoral"),
                    ft.Text("Volume (Down)", size=11),
                ],
                spacing=8,
            )
        )

        return ft.Container(
            content=ft.Column(
                [
                    ft.Text("Legend", size=14, weight=ft.FontWeight.BOLD),
                    ft.Divider(height=1),
                    ft.Column(legend_items, spacing=5),
                ],
                spacing=8,
            ),
            padding=15,
            bgcolor=ft.Colors.GREY_50,
            border_radius=8,
            border=ft.border.all(1, ft.Colors.GREY_300),
        )

