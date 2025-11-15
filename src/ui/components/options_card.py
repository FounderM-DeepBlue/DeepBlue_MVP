"""Component for rendering options analysis details."""

from __future__ import annotations

from typing import Any, Dict, Optional

import flet as ft
import pandas as pd


class OptionsCard:
    """Render the options analysis section inside a provided card."""

    def __init__(
        self, page: ft.Page, card: ft.Card, logger: Optional[Any] = None
    ) -> None:
        self.page = page
        self.card = card
        self.logger = logger

    def _body_container(self) -> Optional[ft.Container]:
        if not self.card or not self.card.content or not self.card.content.content:
            return None

        column = self.card.content.content
        controls = list(getattr(column, "controls", []))

        if len(controls) < 3:
            placeholder = ft.Container(expand=True)
            while len(controls) < 2:
                controls.append(ft.Container())
            controls.append(placeholder)
            column.controls = controls
            return placeholder

        body = controls[2]
        if not isinstance(body, ft.Container):
            body = ft.Container(expand=True)
            controls[2] = body
            column.controls = controls
        return body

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

        body_container = self._body_container()

        if body_container is None:
            if self.logger:
                self.logger.warning(
                    "Options card body container missing; skipping update"
                )
            return

        if not options_data:
            self._set_message(
                "Options analysis data not available", ft.Colors.ORANGE, body_container
            )
            return

        if "error" in options_data:
            error_message = options_data.get("error", "Options analysis error")
            self._set_message(error_message, ft.Colors.RED, body_container)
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
                ft.Text(
                    "📊 Price Range: {}".format(strike_range),
                    size=14,
                    color=ft.Colors.BLUE_700,
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=2,
                )
            )
            options_content.append(
                ft.Text(
                    "(Range represents available strike prices)",
                    size=12,
                    color=ft.Colors.GREY_600,
                    italic=True,
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=2,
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
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=2,
                )
            )
            options_content.append(ft.Container(height=10))

            options_content.extend(expiration_section)

            if not leaps_found:
                options_content.append(
                    ft.Text(
                        "No LEAPS contracts found",
                        size=14,
                        color=ft.Colors.ORANGE,
                        no_wrap=False,
                        overflow=ft.TextOverflow.ELLIPSIS,
                        max_lines=2,
                    )
                )

            options_column = ft.Column(
                options_content,
                spacing=8,
                scroll=ft.ScrollMode.AUTO,
                expand=True,
            )
            body_container.content = options_column

            if self.logger:
                self.logger.info(
                    "OptionsCard.update: body_container now has %d children",
                    len(getattr(options_column, "controls", [])),
                )
            self.page.update()

        except Exception as exc:  # pragma: no cover - UI fallback
            if self.logger:
                self.logger.exception(
                    "Failed to update options card for %s: %s", ticker, exc
                )
            self._set_message(
                "Error rendering options analysis", ft.Colors.RED, body_container
            )

    def _set_message(
        self,
        message: str,
        color: str,
        body_container: Optional[ft.Container],
    ) -> None:
        if body_container is None:
            return

        body_container.content = ft.Text(
            message,
            size=12,
            color=color,
            no_wrap=False,
            overflow=ft.TextOverflow.ELLIPSIS,
            max_lines=4,
        )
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
                ft.ProgressRing(
                    width=20, height=20, stroke_width=2, color=ft.Colors.ORANGE_600
                ),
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
                    else "Bearish"
                    if predicted_price < current_price
                    else "Neutral"
                )

        bias_colors = {
            "Bullish": ft.Colors.GREEN_600,
            "Bearish": ft.Colors.RED_600,
            "Neutral": ft.Colors.GREY_600,
        }
        bias_color = bias_colors.get(bias, ft.Colors.GREY_600)

        return ft.Row(
            [
                ft.Text("💰 Current:", size=11, color=ft.Colors.GREY_600, no_wrap=False),
                ft.Text(
                    f"${current_price:.2f}",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.GREEN_700,
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=1,
                ),
                ft.Container(width=6),
                ft.Text(
                    "🔮 Forecast:", size=11, color=ft.Colors.GREY_600, no_wrap=False
                ),
                ft.Text(
                    f"${predicted_price:.2f}",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.PURPLE_700,
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=1,
                ),
                ft.Container(width=6),
                ft.Text("📈 Change:", size=11, color=ft.Colors.GREY_600, no_wrap=False),
                ft.Text(
                    f"{price_change_pct:+.1f}%",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.GREEN_600
                    if price_change_pct > 0
                    else ft.Colors.RED_600,
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=1,
                ),
                ft.Container(width=6),
                ft.Text("✨ Conf:", size=11, color=ft.Colors.GREY_600, no_wrap=False),
                ft.Text(
                    f"{confidence:.0f}%",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.BLUE_700,
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=1,
                ),
                ft.Container(width=6),
                ft.Text("📊 Bias:", size=11, color=ft.Colors.GREY_600, no_wrap=False),
                ft.Text(
                    bias,
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=bias_color,
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=1,
                ),
            ],
            spacing=4,
            alignment=ft.MainAxisAlignment.START,
            wrap=True,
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
            if self.logger:
                self.logger.info(
                    "OptionsCard: processing expiration key %s (metadata=%s)",
                    exp_key,
                    exp_data.get("expiration"),
                )
            options = exp_data.get("options")

            if not options:
                continue

            if not isinstance(options, list):
                continue

            count = exp_data.get("count", len(options))
            if count <= 0:
                continue

            expiration_date = exp_data.get("expiration") or str(exp_key)

            exp_content: list[ft.Control] = [
                ft.Text(
                    f"📅 {expiration_date}",
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.PURPLE_700,
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=1,
                )
            ]

            def _header_cell(text: str, width: int = 60) -> ft.Control:
                return ft.Container(
                    width=width,
                    alignment=ft.alignment.center,
                    content=ft.Text(
                        text,
                        size=10,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.GREY_800,
                        text_align=ft.TextAlign.CENTER,
                        no_wrap=False,
                        overflow=ft.TextOverflow.ELLIPSIS,
                        max_lines=1,
                    ),
                )

            header_row = ft.Row(
                [
                    _header_cell("Strike"),
                    _header_cell("Bid"),
                    _header_cell("Ask"),
                    _header_cell("IV"),
                    _header_cell("OI", width=70),
                    _header_cell("Vol", width=70),
                ],
                spacing=2,
                alignment=ft.MainAxisAlignment.START,
                wrap=False,
                tight=True,
            )
            exp_content.extend(
                [header_row, ft.Container(height=1, bgcolor=ft.Colors.GREY_400)]
            )

            for option in options:
                strike = option.get("strike", 0)
                bid = option.get("bid", 0)
                ask = option.get("ask", 0)
                iv = option.get("impliedVolatility", 0)
                open_interest = option.get("openInterest", 0)
                volume = option.get("volume", 0)
                strike_color = (
                    ft.Colors.GREEN_700
                    if strike <= current_price
                    else ft.Colors.BLUE_700
                )

                def _cell(
                    text: str,
                    *,
                    width: int = 60,
                    color: str = ft.Colors.GREY_700,
                    weight: Optional[ft.FontWeight] = None,
                ) -> ft.Control:
                    return ft.Container(
                        width=width,
                        alignment=ft.alignment.center,
                        content=ft.Text(
                            text,
                            size=10,
                            weight=weight,
                            color=color,
                            text_align=ft.TextAlign.CENTER,
                            no_wrap=False,
                            overflow=ft.TextOverflow.ELLIPSIS,
                            max_lines=1,
                        ),
                    )

                option_row = ft.Row(
                    [
                        _cell(
                            f"${strike:.0f}",
                            color=strike_color,
                            weight=ft.FontWeight.BOLD,
                        ),
                        _cell(f"${bid:.2f}"),
                        _cell(f"${ask:.2f}"),
                        _cell(
                            f"{iv:.1%}" if iv and iv > 0 else "N/A",
                            color=ft.Colors.ORANGE_700,
                        ),
                        _cell(
                            f"{int(open_interest):,}"
                            if open_interest and open_interest > 0
                            else "0",
                            width=70,
                            color=ft.Colors.BLUE_700,
                        ),
                        _cell(
                            f"{int(volume):,}" if volume and volume > 0 else "0",
                            width=70,
                            color=ft.Colors.GREEN_700,
                        ),
                    ],
                    spacing=2,
                    alignment=ft.MainAxisAlignment.START,
                    wrap=False,
                    tight=True,
                )
                exp_content.append(option_row)

            table_column = ft.Column(exp_content, spacing=4, tight=True)

            table_scroll = ft.Row(
                controls=[table_column],
                scroll=ft.ScrollMode.AUTO,
            )

            expiration_container = ft.Container(
                content=table_scroll,
                padding=10,
                bgcolor=ft.Colors.GREY_50,
                border_radius=10,
                border=ft.border.all(1, ft.Colors.GREY_300),
                expand=True,
            )
            expiration_containers.append(expiration_container)
            leaps_found = True

            if self.logger:
                self.logger.info(
                    "OptionsCard: built container for %s with %d options",
                    expiration_date,
                    len(options),
                )

            if len(expiration_containers) >= 2:
                break

        controls: list[ft.Control] = []
        if expiration_containers:
            controls.append(
                ft.Column(
                    controls=expiration_containers,
                    spacing=12,
                    alignment=ft.MainAxisAlignment.START,
                    expand=True,
                )
            )

        if self.logger:
            self.logger.info(
                "OptionsCard: returning %d containers, leaps_found=%s",
                len(expiration_containers),
                leaps_found,
            )

        return leaps_found, controls
