"""Component for rendering fundamental analysis details."""

from __future__ import annotations

from typing import Any, Dict, Optional

import flet as ft


class FundamentalCard:
    """Render the fundamental analysis section inside a provided card."""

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
        fundamental_data: Optional[Dict[str, Any]],
        fundamental_score: Optional[Dict[str, Any]],
        earnings_date: Optional[str] = None,
    ) -> None:
        """Populate the fundamental card with the latest analysis results."""

        if not self.card:
            if self.logger:
                self.logger.warning("Fundamental card not initialized; skipping update")
            return

        body_container = self._body_container()

        if not fundamental_data or not fundamental_score:
            if self.logger:
                self.logger.info(
                    "Missing fundamental data or score; clearing card content"
                )
            if body_container is not None:
                body_container.content = ft.Text(
                    "Fundamental analysis data not available",
                    size=12,
                    color=ft.Colors.ORANGE,
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=4,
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
                no_wrap=False,
                overflow=ft.TextOverflow.ELLIPSIS,
                max_lines=2,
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
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=3,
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
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=2,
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
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=2,
                )
            )

        if earnings_date:
            metrics_content.append(
                ft.Text(
                    f"📅 Upcoming Earnings: {earnings_date}",
                    size=14,
                    color=ft.Colors.PURPLE_700,
                    no_wrap=False,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    max_lines=2,
                )
            )

        analysis_content = ft.ResponsiveRow(
            controls=[
                ft.Container(
                    content=ft.Column(
                        pillars_content,
                        spacing=8,
                        tight=True,
                        scroll=ft.ScrollMode.ADAPTIVE,
                    ),
                    padding=10,
                    col={"xs": 12, "md": 6},
                    expand=True,
                ),
                ft.Container(
                    content=ft.Column(
                        metrics_content,
                        spacing=8,
                        tight=True,
                        scroll=ft.ScrollMode.ADAPTIVE,
                    ),
                    padding=10,
                    col={"xs": 12, "md": 6},
                    expand=True,
                ),
            ],
            run_spacing=10,
            spacing=10,
        )

        try:
            if body_container is not None:
                body_container.content = analysis_content
            self.page.update()
        except Exception as exc:  # pragma: no cover - UI fallback
            if self.logger:
                self.logger.exception("Failed to update fundamental card: %s", exc)
