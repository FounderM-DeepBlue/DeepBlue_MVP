"""Service layer exposing entry price helpers for the UI."""

from __future__ import annotations

from typing import Tuple

import pandas as pd

from ..data.technical_analysis import (
    get_deep_entry_price,
    get_early_entry_price,
    get_mid_entry_price,
)


def compute_entry_prices(df_ind: pd.DataFrame) -> Tuple[float, float, float]:
    """Return early, mid, and deep entry prices for the given indicators."""
    early_entry_price = get_early_entry_price(df_ind)
    mid_entry_price = get_mid_entry_price(df_ind, early_entry=early_entry_price)
    deep_entry_price = get_deep_entry_price(
        df_ind, early_entry=early_entry_price, mid_entry=mid_entry_price
    )

    return early_entry_price, mid_entry_price, deep_entry_price
