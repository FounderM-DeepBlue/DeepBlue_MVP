"""Input view for the Stock Analyzer application."""

from __future__ import annotations

from typing import Any, Callable, Optional

import flet as ft


class InputView:
    """Build and manage the initial input screen."""

    def __init__(self, page: ft.Page, logger: Optional[Any] = None) -> None:
        self.page = page
        self.logger = logger
        self.symbol_field: Optional[ft.TextField] = None
        self.analyze_button: Optional[ft.ElevatedButton] = None

    def create_view(
        self, on_analyze: Callable[[Optional[ft.Control]], None]
    ) -> ft.Container:
        """Create the input screen container and wire callbacks."""

        self.symbol_field = ft.TextField(
            label="Stock/Crypto Symbol",
            hint_text="e.g., AAPL, BTC-USD, ETH-USD",
            prefix_icon=ft.Icons.SEARCH,
            border=ft.InputBorder.OUTLINE,
            width=400,
            text_size=16,
            on_submit=on_analyze,
        )

        self.analyze_button = ft.ElevatedButton(
            text="Analyze Stock",
            icon=ft.Icons.ANALYTICS,
            on_click=on_analyze,
            style=ft.ButtonStyle(bgcolor=ft.Colors.BLUE_600, color=ft.Colors.WHITE),
        )

        return ft.Container(
            content=ft.Column(
                [
                    ft.Container(height=50),
                    ft.Text(
                        "Stock & Crypto Automated Analysis",
                        size=32,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.BLUE_800,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        "Comprehensive analysis with fundamentals, options, and technical indicators",
                        size=16,
                        color=ft.Colors.GREY_600,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Container(height=30),
                    ft.Row(
                        [self.symbol_field, self.analyze_button],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    ft.Container(height=30),
                    ft.Text(
                        "Enter a stock or crypto symbol to get started",
                        size=14,
                        color=ft.Colors.GREY_500,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Container(height=100),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                expand=True,
            ),
            alignment=ft.alignment.center,
            expand=True,
        )
