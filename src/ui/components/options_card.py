"""Component for rendering options analysis details."""

from __future__ import annotations

from typing import Any, Dict, Optional

import pandas as pd
import flet as ft

from ...config.constants import OPTIONS_TABLE_HEIGHT, OPTIONS_TABLE_WIDTH


class OptionsCard:
    """Render the options analysis section inside a provided card."""

    def __init__(self, page: ft.Page, card: ft.Card, logger: Optional[Any] = None) -> None:
        self.page = page
        self.card = card
        self.logger = logger

    def update(
        self,
        ticker: str,
        options_data: Optional[Dict[str, Any]],
        forecast_data: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Populate the options card with the latest analysis results."""

        if not self.card:
            if self.logger:
                self.logger.warning("Options card not initialized; skipping update")
            return

        if not options_data:
            self._set_message("Options analysis data not available", ft.Colors.ORANGE)
            return

        if "error" in options_data:
            error_message = options_data.get("error", "Options analysis error")
            self._set_message(error_message, ft.Colors.RED)
            return

        try:
            options_content: list[ft.Control] = []
            current_price = options_data.get("current_price", 0)
            strike_range = options_data.get("strike_range", "N/A")

            if current_price > 0:
                forecast_row = self._build_forecast_row(current_price, forecast_data)
                if forecast_row is not None:
                    options_content.append(forecast_row)
                else:
                    options_content.append(self._build_loading_indicator())

            options_content.append(
                ft.Text("📊 Price Range: {}".format(strike_range), size=14, color=ft.Colors.BLUE_700)
            )
            options_content.append(
                ft.Text(
                    "(Range represents available strike prices)",
                    size=12,
                    color=ft.Colors.GREY_600,
                    italic=True,
                )
            )
            options_content.append(ft.Divider(height=2))

            leaps_found, expiration_section = self._build_leaps_section(
                options_data.get("expirations", {}),
                current_price,
            )

            options_content.append(
                ft.Text(
                    "🎯 LEAPS (Long-term Options)",
                    size=16,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.BLUE_800,
                )
            )
            options_content.append(ft.Container(height=10))

            options_content.extend(expiration_section)

            if not leaps_found:
                options_content.append(
                    ft.Text("No LEAPS contracts found", size=14, color=ft.Colors.ORANGE)
                )

            options_column = ft.Column(options_content, spacing=8, scroll=ft.ScrollMode.ADAPTIVE)
            self.card.content.content.controls[1] = options_column
            self.page.update()

        except Exception as exc:  # pragma: no cover - UI fallback
            if self.logger:
                self.logger.exception("Failed to update options card for %s: %s", ticker, exc)
            self._set_message("Error rendering options analysis", ft.Colors.RED)

    def _set_message(self, message: str, color: str) -> None:
        content = ft.Text(message, size=12, color=color)
        self.card.content.content.controls[1] = content
        self.page.update()

    def _build_loading_indicator(self) -> ft.Control:
        return ft.Row(
            [
                ft.Text(
                    "🔄 Calculating forecast...",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.ORANGE_600,
                    expand=True,
                ),
                ft.ProgressRing(width=20, height=20, stroke_width=2, color=ft.Colors.ORANGE_600),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
        )

    def _build_forecast_row(
        self,
        current_price: float,
        forecast_data: Optional[Dict[str, Any]],
    ) -> Optional[ft.Control]:
        if not forecast_data:
            return None

        pred_price = forecast_data.get("predicted_price")
        if pred_price is None or pd.isna(pred_price) or pred_price <= 0:
            return None

        predicted_price = float(pred_price)
        confidence = float(forecast_data.get("confidence", 0) or 0)
        trend_slope = float(forecast_data.get("trend_slope", 0) or 0)
        price_change_pct = float(forecast_data.get("price_change_pct", 0) or 0)
        bias = forecast_data.get("bias")

        if not bias:
            if pd.isna(predicted_price) and trend_slope != 0:
                bias = "Bullish" if trend_slope > 0 else "Bearish"
            else:
                bias = (
                    "Bullish"
                    if predicted_price > current_price
                    else "Bearish" if predicted_price < current_price else "Neutral"
                )

        bias_colors = {
            "Bullish": ft.Colors.GREEN_600,
            "Bearish": ft.Colors.RED_600,
            "Neutral": ft.Colors.GREY_600,
        }
        bias_color = bias_colors.get(bias, ft.Colors.GREY_600)

        mid_entry_ratio = forecast_data.get("mid_entry_ratio")
        deep_entry_ratio = forecast_data.get("deep_entry_ratio")

        return ft.Row(
            [
                ft.Text("💰 Current:", size=11, color=ft.Colors.GREY_600),
                ft.Text(
                    f"${current_price:.2f}",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.GREEN_700,
                ),
                ft.Container(width=8),
                ft.Text("🔮 Forecast:", size=11, color=ft.Colors.GREY_600),
                ft.Text(
                    f"${predicted_price:.2f}",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.PURPLE_700,
                ),
                ft.Container(width=8),
                ft.Text("📈 Change:", size=11, color=ft.Colors.GREY_600),
                ft.Text(
                    f"{price_change_pct:+.1f}%",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.GREEN_600 if price_change_pct > 0 else ft.Colors.RED_600,
                ),
                ft.Container(width=8),
                ft.Text("✨ Conf:", size=11, color=ft.Colors.GREY_600),
                ft.Text(
                    f"{confidence:.0f}%",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.BLUE_700,
                ),
                ft.Container(width=8),
                ft.Text("📊", size=11),
                ft.Text(bias, size=14, weight=ft.FontWeight.BOLD, color=bias_color),
                ft.Container(width=8),
                ft.Text("Mid Entry:", size=11, color=ft.Colors.GREY_600),
                ft.Text(
                    f"{float(mid_entry_ratio):.2f}x"
                    if mid_entry_ratio is not None and not pd.isna(mid_entry_ratio)
                    else "N/A",
                    size=12,
                    color=ft.Colors.BLUE_700,
                ),
                ft.Container(width=8),
                ft.Text("Deep Entry:", size=11, color=ft.Colors.GREY_600),
                ft.Text(
                    f"{float(deep_entry_ratio):.2f}x"
                    if deep_entry_ratio is not None and not pd.isna(deep_entry_ratio)
                    else "N/A",
                    size=12,
                    color=ft.Colors.PURPLE_700,
                ),
            ],
            spacing=3,
            alignment=ft.MainAxisAlignment.START,
            tight=True,
        )

    def _build_leaps_section(
        self,
        expirations: Dict[str, Any],
        current_price: float,
    ) -> tuple[bool, list[ft.Control]]:
        leaps_found = False
        expiration_containers: list[ft.Control] = []

        for exp_key, exp_data in expirations.items():
            if exp_key in {"current_year", "next_year"}:
                continue

            expiration_date = exp_data.get("expiration", exp_key)
            options = exp_data.get("options", [])
            count = exp_data.get("count", 0)

            if count <= 0:
                continue

            exp_content: list[ft.Control] = [
                ft.Text(
                    f"📅 {expiration_date}",
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.PURPLE_700,
                )
            ]

            header_row = ft.Row(
                [
                    ft.Text("Strike", size=10, weight=ft.FontWeight.BOLD, width=45),
                    ft.Text("Bid", size=10, weight=ft.FontWeight.BOLD, width=45),
                    ft.Text("Ask", size=10, weight=ft.FontWeight.BOLD, width=45),
                    ft.Text("IV", size=10, weight=ft.FontWeight.BOLD, width=45),
                    ft.Text("OI", size=10, weight=ft.FontWeight.BOLD, width=45),
                    ft.Text("Vol", size=10, weight=ft.FontWeight.BOLD, width=45),
                ],
                spacing=1,
                tight=True,
            )
            exp_content.extend([header_row, ft.Container(height=1, bgcolor=ft.Colors.GREY_400)])

            for option in options:
                strike = option.get("strike", 0)
                bid = option.get("bid", 0)
                ask = option.get("ask", 0)
                iv = option.get("impliedVolatility", 0)
                open_interest = option.get("openInterest", 0)
                volume = option.get("volume", 0)
                strike_color = (
                    ft.Colors.GREEN_700 if strike <= current_price else ft.Colors.BLUE_700
                )

                option_row = ft.Row(
                    [
                        ft.Text(
                            f"${strike:.0f}",
                            size=10,
                            weight=ft.FontWeight.BOLD,
                            color=strike_color,
                            width=45,
                        ),
                        ft.Text(f"${bid:.2f}", size=10, color=ft.Colors.GREY_700, width=45),
                        ft.Text(f"${ask:.2f}", size=10, color=ft.Colors.GREY_700, width=45),
                        ft.Text(
                            f"{iv:.1%}" if iv and iv > 0 else "N/A",
                            size=10,
                            color=ft.Colors.ORANGE_700,
                            width=45,
                        ),
                        ft.Text(
                            f"{int(open_interest):,}"
                            if open_interest and open_interest > 0
                            else "0",
                            size=10,
                            color=ft.Colors.BLUE_700,
                            width=45,
                        ),
                        ft.Text(
                            f"{int(volume):,}" if volume and volume > 0 else "0",
                            size=10,
                            color=ft.Colors.GREEN_700,
                            width=45,
                        ),
                    ],
                    spacing=1,
                    tight=True,
                )
                exp_content.append(option_row)

            expiration_container = ft.Container(
                content=ft.Column(exp_content, spacing=2, scroll=ft.ScrollMode.AUTO),
                padding=4,
                bgcolor=ft.Colors.GREY_50,
                border_radius=8,
                border=ft.border.all(1, ft.Colors.GREY_300),
                width=OPTIONS_TABLE_WIDTH,
                height=OPTIONS_TABLE_HEIGHT,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            )
            expiration_containers.append(expiration_container)
            leaps_found = True

            if len(expiration_containers) >= 2:
                break

        controls: list[ft.Control] = []
        if expiration_containers:
            controls.append(
                ft.Row(
                    expiration_containers,
                    spacing=8,
                    alignment=ft.MainAxisAlignment.CENTER,
                    wrap=True,
                )
            )

        return leaps_found, controls

