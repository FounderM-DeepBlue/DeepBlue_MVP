"""UI component to render the stock information section."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import flet as ft

from ...config.constants import CARD_HEIGHT, CARD_WIDTH


@dataclass
class StockInfoResult:
    """Result bundle returned by `StockInfoDisplay` rendering."""

    fundamental_card: ft.Card
    options_card: ft.Card
    analysis_row: ft.Row


class StockInfoDisplay:
    """Create the three-panel stock information layout."""

    def __init__(self, page: ft.Page, logger: Any = None) -> None:
        self.page = page
        self.logger = logger

    def _create_empty_fundamental_card(self) -> ft.Card:
        return ft.Card(
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Text(
                            "💰 Fundamental Analysis",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.BLUE_800,
                        ),
                        ft.Divider(height=2),
                        ft.Container(height=300),
                    ],
                    spacing=10,
                ),
                padding=20,
                width=CARD_WIDTH,
                height=CARD_HEIGHT,
            ),
            expand=True,
        )

    def _create_empty_options_card(self) -> ft.Card:
        return ft.Card(
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Text(
                            "📈 Options Chain",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.BLUE_800,
                        ),
                        ft.Divider(height=2),
                        ft.Container(height=300),
                    ],
                    spacing=10,
                ),
                padding=20,
                width=CARD_WIDTH,
                height=CARD_HEIGHT,
            ),
            expand=True,
        )

    def _extract_info(self, stock: Any) -> dict[str, Any]:
        info: dict[str, Any] = {}

        if hasattr(stock, "info"):
            candidate = stock.info
            info = candidate() if callable(candidate) else candidate
        elif hasattr(stock, "_ticker") and hasattr(stock._ticker, "info"):
            info = stock._ticker.info

        if not isinstance(info, dict):
            if self.logger:
                self.logger.warning(
                    "Stock info returned non-dict type %s; attempting conversion", type(info)
                )
            if hasattr(info, "__dict__"):
                info = dict(info.__dict__)
            else:
                info = {}

        return info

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
                        ),
                        ft.Divider(height=2),
                        ft.Text(info_text, size=14, color=ft.Colors.GREY_700),
                    ],
                    spacing=10,
                ),
                padding=20,
                width=CARD_WIDTH,
                height=CARD_HEIGHT,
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
                        ),
                    ],
                    spacing=10,
                ),
                padding=20,
                width=CARD_WIDTH,
                height=CARD_HEIGHT,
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
                self.logger.error("UI component error while building stock info: %s", exc)
            basic_info_card = self._build_error_card(symbol, "UI component error", ft.Colors.ORANGE)
        except Exception as exc:  # pragma: no cover - defensive UI fallback
            if self.logger:
                self.logger.exception("Error displaying stock info: %s", exc)
            truncated = str(exc)[:50] + "..." if len(str(exc)) > 50 else str(exc)
            basic_info_card = self._build_error_card(
                symbol, f"Error loading data: {truncated}", ft.Colors.RED
            )

        analysis_row = ft.Row(
            controls=[basic_info_card, fundamental_card, options_card],
            spacing=10,
        )

        return StockInfoResult(
            fundamental_card=fundamental_card,
            options_card=options_card,
            analysis_row=analysis_row,
        )

