"""Results view for the Stock Analyzer application."""

from __future__ import annotations

from typing import Any, Dict, Optional

import flet as ft


class ResultsView:
    """Build and manage the results screen layout."""

    def __init__(self, page: ft.Page, logger: Optional[Any] = None) -> None:
        self.page = page
        self.logger = logger
        self.timeframe_map: Dict[str, str] = {}
        self.timeframe_dropdown: Optional[ft.Dropdown] = None
        self.ma_checkboxes: Dict[int, ft.Checkbox] = {}
        self.update_button: Optional[ft.ElevatedButton] = None
        self.analysis_card: Optional[ft.Card] = None
        self.chart_card: Optional[ft.Card] = None

    def create_view(
        self,
        symbol: str,
        on_back: ft.ControlEventHandler,
        on_update_chart: ft.ControlEventHandler,
    ) -> ft.Container:
        """Create the results screen container."""

        header = self._build_header(symbol, on_back)
        controls_card = self._build_controls_card(on_update_chart)
        analysis_card = self._build_analysis_card()
        chart_card = self._build_chart_card()

        content = ft.Column(
            [
                header,
                ft.Container(height=10),
                controls_card,
                ft.Container(height=10),
                analysis_card,
                ft.Container(height=10),
                chart_card,
            ]
        )

        return ft.Container(content=content, expand=True)

    def _build_header(
        self, symbol: str, on_back: ft.ControlEventHandler
    ) -> ft.Container:
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.IconButton(
                        icon=ft.Icons.ARROW_BACK,
                        on_click=on_back,
                        tooltip="Back to search",
                    ),
                    ft.Text(
                        f"Analysis Results: {symbol.upper()}",
                        size=24,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.BLUE_800,
                        expand=True,
                    ),
                    ft.Container(width=48),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            padding=20,
            bgcolor=ft.Colors.BLUE_50,
            border_radius=10,
        )

    def _build_controls_card(self, on_update: ft.ControlEventHandler) -> ft.Card:
        self.timeframe_map = {
            "1 Day": "1d",
            "5 Days": "5d",
            "1 Month": "1mo",
            "3 Months": "3mo",
            "6 Months": "6mo",
            "1 Year": "1y",
            "2 Years": "2y",
            "5 Years": "5y",
            "Max": "max",
        }

        self.timeframe_dropdown = ft.Dropdown(
            label="Timeframe",
            value="2 Years",
            options=[ft.dropdown.Option(key) for key in self.timeframe_map.keys()],
            width=150,
            on_change=on_update,
        )

        ma_periods = [10, 20, 30, 50, 72, 100, 200, 400, 420]
        self.ma_checkboxes = {}

        for period in ma_periods:
            checkbox = ft.Checkbox(
                label=f"{period} MA",
                value=(period in [50, 200]),
            )
            self.ma_checkboxes[period] = checkbox

        self.update_button = ft.ElevatedButton(
            text="Update Chart",
            icon=ft.Icons.REFRESH,
            on_click=on_update,
            style=ft.ButtonStyle(bgcolor=ft.Colors.BLUE_600, color=ft.Colors.WHITE),
        )

        return ft.Card(
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Text("Chart Controls", size=16, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            [
                                ft.Text("Timeframe:", size=14),
                                self.timeframe_dropdown,
                                self.update_button,
                            ],
                            spacing=20,
                            alignment=ft.MainAxisAlignment.START,
                        ),
                        ft.Container(height=10),
                        ft.Text("Moving Averages:", size=14, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            controls=[
                                checkbox for checkbox in self.ma_checkboxes.values()
                            ],
                            spacing=10,
                        ),
                    ],
                    spacing=10,
                ),
                padding=20,
            )
        )

    def _build_analysis_card(self) -> ft.Card:
        self.analysis_card = ft.Card(
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Text(
                            "Stock Analysis, Fundamentals & Options",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                        ),
                        ft.Container(height=200),
                    ],
                    spacing=10,
                ),
                padding=20,
            )
        )
        return self.analysis_card

    def _build_chart_card(self) -> ft.Card:
        self.chart_card = ft.Card(
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Text(
                            "Technical Analysis Chart",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                        ),
                        ft.Container(
                            content=ft.Text("Loading chart...", size=14),
                            height=400,
                            alignment=ft.alignment.center,
                            expand=True,
                        ),
                    ],
                    spacing=10,
                ),
                padding=20,
                expand=True,
            ),
            expand=True,
        )
        return self.chart_card
