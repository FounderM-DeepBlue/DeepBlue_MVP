"""Component for rendering fundamental analysis details."""

from __future__ import annotations

from typing import Any, Dict, Optional

import flet as ft


class FundamentalCard:
    """Render the fundamental analysis section inside a provided card."""

    def __init__(self, page: ft.Page, card: ft.Card, logger: Optional[Any] = None) -> None:
        self.page = page
        self.card = card
        self.logger = logger

    def update(
        self,
        fundamental_data: Optional[Dict[str, Any]],
        fundamental_score: Optional[Dict[str, Any]],
        earnings_date: Optional[str] = None,
    ) -> None:
        """Populate the fundamental card with the latest analysis results."""

        if not self.card:
            if self.logger:
                self.logger.warning("Fundamental card not initialized; skipping update")
            return

        if not fundamental_data or not fundamental_score:
            if self.logger:
                self.logger.info("Missing fundamental data or score; clearing card content")
            self.card.content.content.controls[1] = ft.Text(
                "Fundamental analysis data not available",
                size=12,
                color=ft.Colors.ORANGE,
            )
            self.page.update()
            return

        pillars_content: list[ft.Control] = []
        overall_score = fundamental_score.get("overall_score", "N/A")
        breakdown = fundamental_score.get("score_breakdown", "")

        pillars_content.append(
            ft.Text(
                f"Overall Score: {overall_score} ({breakdown})",
                size=16,
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.GREEN_600
                if overall_score == "PASS"
                else ft.Colors.RED_600,
            )
        )
        pillars_content.append(ft.Divider(height=1))

        for pillar_name, pillar_data in fundamental_score.get("pillars", {}).items():
            status_icon = "✅" if pillar_data.get("status") else "❌"
            status_color = (
                ft.Colors.GREEN_700 if pillar_data.get("status") else ft.Colors.RED_700
            )
            details = pillar_data.get("details", "")

            pillars_content.append(
                ft.Text(
                    f"{status_icon} {pillar_name.replace('_', ' ').title()}: {details}",
                    size=12,
                    color=status_color,
                )
            )

        metrics_content: list[ft.Control] = []
        profit_margin = fundamental_data.get("profit_margin")
        if profit_margin is not None:
            pm_status = "✅" if profit_margin >= 0.10 else "❌"
            metrics_content.append(
                ft.Text(
                    f"{pm_status} Profit Margin: {profit_margin:.2%}",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.GREEN_700,
                )
            )

        operating_margin = fundamental_data.get("operating_margin")
        if operating_margin is not None:
            om_status = "✅" if operating_margin >= 0.10 else "❌"
            metrics_content.append(
                ft.Text(
                    f"{om_status} Operating Margin: {operating_margin:.2%}",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.BLUE_700,
                )
            )

        if earnings_date:
            metrics_content.append(
                ft.Text(
                    f"📅 Upcoming Earnings: {earnings_date}",
                    size=14,
                    color=ft.Colors.PURPLE_700,
                )
            )

        analysis_content = ft.Row(
            controls=[
                ft.Container(
                    content=ft.Column(pillars_content, spacing=8, scroll=ft.ScrollMode.ADAPTIVE),
                    expand=True,
                    padding=10,
                ),
                ft.Container(
                    content=ft.Column(metrics_content, spacing=8, scroll=ft.ScrollMode.ADAPTIVE),
                    expand=True,
                    padding=10,
                ),
            ],
            spacing=10,
        )

        try:
            self.card.content.content.controls[1] = analysis_content
            self.page.update()
        except Exception as exc:  # pragma: no cover - UI fallback
            if self.logger:
                self.logger.exception("Failed to update fundamental card: %s", exc)

