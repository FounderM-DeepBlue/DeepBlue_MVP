"""Smoke tests for the service layer facades."""

from __future__ import annotations

from typing import Any

from src.services import fundamental_analysis as fundamental_services
from src.services import options_analysis as options_services
from src.services import technical_analysis as technical_services
from src.services import technical_entries as entries_services
from src.services import yahoo_client as yahoo_services


def test_service_exports_exist() -> None:
    """Ensure each service module exposes the expected callables."""
    exports: list[tuple[str, Any]] = [
        (
            "compute_positive_quarterly_revenue_growth",
            fundamental_services.compute_positive_quarterly_revenue_growth,
        ),
        ("fetch_company_data", fundamental_services.fetch_company_data),
        ("fundamental_score", fundamental_services.fundamental_score),
        ("get_upcoming_earnings_call", fundamental_services.get_upcoming_earnings_call),
        ("evaluate_options", options_services.evaluate_options),
        ("calculate_indicators", technical_services.calculate_indicators),
        ("calculate_price_forecast", technical_services.calculate_price_forecast),
        ("compute_entry_prices", entries_services.compute_entry_prices),
        ("YahooClient", yahoo_services.YahooClient),
    ]

    for name, exported in exports:
        assert exported is not None, f"{name} missing from service layer"
