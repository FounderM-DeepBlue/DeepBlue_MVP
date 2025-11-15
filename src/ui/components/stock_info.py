"""UI component to render the stock information section."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, cast

import flet as ft


@dataclass
class StockInfoResult:
    """Result bundle returned by `StockInfoDisplay` rendering."""

    fundamental_card: ft.Card
    options_card: ft.Card
    analysis_row: ft.Control


class StockInfoDisplay:
    """Create the three-panel stock information layout."""

    def __init__(self, page: ft.Page, logger: Any = None) -> None:
        self.page = page
        self.logger = logger

    def _create_empty_fundamental_card(self) -> ft.Card:
        body_placeholder = ft.Container(
            content=ft.Column(
                [
                    ft.Text(
                        "Fundamental metrics will appear here soon.",
                        size=12,
                        color=ft.Colors.GREY_600,
                        no_wrap=False,
                        overflow=ft.TextOverflow.ELLIPSIS,
                        max_lines=3,
                    )
                ],
                spacing=6,
                tight=True,
            ),
            expand=True,
            padding=ft.padding.only(top=6),
        )

        return ft.Card(
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Text(
                            "💰 Fundamental Analysis",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.BLUE_800,
                            no_wrap=False,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Divider(height=2),
                        body_placeholder,
                    ],
                    spacing=12,
                    tight=True,
                ),
                padding=20,
            ),
            expand=True,
        )

    def _create_empty_options_card(self) -> ft.Card:
        body_placeholder = ft.Container(
            content=ft.Column(
                [
                    ft.Text(
                        "Options analysis will appear here once data loads.",
                        size=12,
                        color=ft.Colors.GREY_600,
                        no_wrap=False,
                        overflow=ft.TextOverflow.ELLIPSIS,
                        max_lines=3,
                    )
                ],
                spacing=6,
                tight=True,
            ),
            expand=True,
            padding=ft.padding.only(top=6),
        )

        return ft.Card(
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Text(
                            "📈 Options Chain",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.BLUE_800,
                            no_wrap=False,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Divider(height=2),
                        body_placeholder,
                    ],
                    spacing=12,
                    tight=True,
                ),
                padding=20,
            ),
            expand=True,
        )

    def _extract_info(self, stock: Any) -> dict[str, Any]:
        info: Any = {}

        if hasattr(stock, "info"):
            candidate = stock.info
            info = candidate() if callable(candidate) else candidate
        elif hasattr(stock, "_ticker") and hasattr(stock._ticker, "info"):
            info = stock._ticker.info

        if not isinstance(info, dict):
            if self.logger:
                self.logger.warning(
                    "Stock info returned non-dict type %s; attempting conversion",
                    type(info),
                )
            if hasattr(info, "__dict__"):
                info = dict(info.__dict__)
            else:
                info = {}

        return cast(dict[str, Any], info)

    def _build_basic_info_card(self, symbol: str, info: dict[str, Any]) -> ft.Card:
        info_text = f"""
Symbol: {symbol.upper()}
Name: {info.get('longName', 'N/A')}
Sector: {info.get('sector', 'N/A')}
Industry: {info.get('industry', 'N/A')}
Market Cap: ${info.get('marketCap', 0):,}
P/E Ratio: {info.get('trailingPE', 0):.4f}
52W High: ${info.get('fiftyTwoWeekHigh', 0):.2f}
52W Low: ${info.get('fiftyTwoWeekLow', 0):.2f}
""".strip()

        return ft.Card(
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Text(
                            "📊 Basic Information",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.BLUE_800,
                            no_wrap=False,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Divider(height=2),
                        ft.Text(
                            info_text,
                            size=14,
                            color=ft.Colors.GREY_700,
                            no_wrap=False,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                    spacing=10,
                ),
                padding=20,
            ),
            expand=True,
        )

    def _build_error_card(self, symbol: str, message: str, color: str) -> ft.Card:
        return ft.Card(
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Text(
                            "📊 Basic Information",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.BLUE_800,
                        ),
                        ft.Divider(height=2),
                        ft.Text(
                            f"Symbol: {symbol.upper()}\n{message}",
                            size=14,
                            color=color,
                            no_wrap=False,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                    spacing=10,
                ),
                padding=20,
            ),
            expand=True,
        )

    def render(self, symbol: str, stock: Any) -> StockInfoResult:
        """Create the stock information cards and return the composed layout."""

        fundamental_card = self._create_empty_fundamental_card()
        options_card = self._create_empty_options_card()

        try:
            info = self._extract_info(stock)
            basic_info_card = self._build_basic_info_card(symbol, info)
        except AttributeError as exc:
            if self.logger:
                self.logger.error(
                    "UI component error while building stock info: %s", exc
                )
            basic_info_card = self._build_error_card(
                symbol, "UI component error", ft.Colors.ORANGE
            )
        except Exception as exc:  # pragma: no cover - defensive UI fallback
            if self.logger:
                self.logger.exception("Error displaying stock info: %s", exc)
            truncated = str(exc)[:50] + "..." if len(str(exc)) > 50 else str(exc)
            basic_info_card = self._build_error_card(
                symbol, f"Error loading data: {truncated}", ft.Colors.RED
            )

        analysis_row = ft.ResponsiveRow(
            controls=[
                ft.Container(
                    content=basic_info_card,
                    col={"xs": 12, "md": 6, "lg": 4},
                    padding=10,
                ),
                ft.Container(
                    content=fundamental_card,
                    col={"xs": 12, "md": 6, "lg": 4},
                    padding=10,
                ),
                ft.Container(
                    content=options_card,
                    col={"xs": 12, "md": 6, "lg": 4},
                    padding=10,
                ),
            ],
            run_spacing=10,
            spacing=10,
        )

        return StockInfoResult(
            fundamental_card=fundamental_card,
            options_card=options_card,
            analysis_row=analysis_row,
        )
