"""Loading view for the Stock Analyzer application."""

from __future__ import annotations

from typing import Any, Optional

import flet as ft


class LoadingView:
    """Build and manage the loading screen."""

    def __init__(self, page: ft.Page, logger: Optional[Any] = None) -> None:
        self.page = page
        self.logger = logger
        self.loading_text: Optional[ft.Text] = None

    def create_view(
        self, symbol: str, on_back: Optional[ft.ControlEventHandler] = None
    ) -> ft.Container:
        """Create the loading screen container for the given symbol."""

        self.loading_text = ft.Text(
            "🔄 Loading price data...",
            size=14,
            color=ft.Colors.BLUE_600,
            text_align=ft.TextAlign.CENTER,
        )

        column_controls: list[ft.Control] = []

        if on_back:
            column_controls.append(
                ft.Row(
                    [
                        ft.IconButton(
                            icon=ft.Icons.ARROW_BACK,
                            tooltip="Cancel and return to search",
                            on_click=on_back,
                        )
                    ],
                    alignment=ft.MainAxisAlignment.START,
                )
            )
            column_controls.append(ft.Container(height=25))

        column_controls.extend(
            [
                ft.Container(height=100),
                ft.ProgressRing(
                    width=50, height=50, stroke_width=4, color=ft.Colors.BLUE_600
                ),
                ft.Container(height=20),
                ft.Text(
                    f"Analyzing {symbol.upper()}...",
                    size=24,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.BLUE_800,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Container(height=10),
                self.loading_text,
            ]
        )

        container = ft.Container(
            content=ft.Column(
                column_controls,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                expand=True,
            ),
            alignment=ft.alignment.center,
            expand=True,
        )

        return container

    def start_animation(self) -> None:
        """Kick off the loading message animation."""

        if self.loading_text is None:
            if self.logger:
                self.logger.warning(
                    "Loading text not initialized; cannot start animation"
                )
            return

        loading_text = self.loading_text

        loading_messages = [
            "🔄 Loading price data...",
            "📊 Fetching fundamentals...",
            "📈 Analyzing options chain...",
            "🔍 Calculating technical indicators...",
            "📋 Generating analysis report...",
        ]

        def animate_loading() -> None:
            import time

            if loading_text is None:
                return
            for message in loading_messages:
                loading_text.value = message
                self.page.update()
                time.sleep(1.5)

        import threading

        threading.Thread(target=animate_loading, daemon=True).start()
