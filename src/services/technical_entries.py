"""Service layer exposing entry price helpers for the UI."""

from __future__ import annotations

from typing import Tuple

import numpy as np
import pandas as pd

from ..config.constants import (
    DEEP_ENTRY_EXCLUDE_DAYS,
    ENTRY_STEP_K,
    ENTRY_STEP_MODE,
    ENTRY_STEP_W1,
    ENTRY_STEP_W2,
    ENTRY_TICK_SIZE,
    ENTRY_ZSCORE_RMAX,
    ENTRY_ZSCORE_RMIN,
    ENTRY_ZSCORE_ZMAX,
    MID_ENTRY_EXCLUDE_DAYS,
)
from ..data.technical_analysis import (
    calculate_atr,
    calculate_return_volatility,
    compute_three_entries,
    get_deep_entry_price,
    get_early_entry_price,
    get_mid_entry_price,
)


def compute_entry_prices(df_ind: pd.DataFrame) -> Tuple[float, float, float]:
    """Return early, mid, and deep entry prices for the given indicators."""
    early_entry_price = get_early_entry_price(df_ind)
    if "Close" not in df_ind:
        return early_entry_price, np.nan, np.nan

    close_values = df_ind["Close"].dropna()
    if close_values.empty:
        return early_entry_price, np.nan, np.nan

    price = float(close_values.iloc[-1])
    ma_series = df_ind["MA50"].dropna() if "MA50" in df_ind else close_values
    ma = float(ma_series.iloc[-1]) if not ma_series.empty else price
    ma_slope = float(
        ma_series.iloc[-1] - ma_series.iloc[-2] if len(ma_series) >= 2 else 0.0
    )
    rsi = (
        float(df_ind["RSI"].dropna().iloc[-1])
        if "RSI" in df_ind and not df_ind["RSI"].dropna().empty
        else 50.0
    )
    atr = calculate_atr(df_ind)
    ret_vol = calculate_return_volatility(df_ind)
    std_price = float(close_values.tail(14).std()) if len(close_values) >= 2 else 0.0

    entry_levels = compute_three_entries(
        price=price,
        ma=ma,
        ma_slope=ma_slope,
        rsi=rsi,
        atr=atr,
        ret_vol=ret_vol,
        tick=ENTRY_TICK_SIZE,
        mode=ENTRY_STEP_MODE,
        std_price=std_price,
        step_k=ENTRY_STEP_K,
        step_w1=ENTRY_STEP_W1,
        step_w2=ENTRY_STEP_W2,
        zscore_zmax=ENTRY_ZSCORE_ZMAX,
        zscore_rmin=ENTRY_ZSCORE_RMIN,
        zscore_rmax=ENTRY_ZSCORE_RMAX,
    )

    if entry_levels is not None:
        return entry_levels.early, entry_levels.medium, entry_levels.deep

    mid_entry_price = get_mid_entry_price(
        df_ind,
        early_entry=early_entry_price,
        exclude_recent_days=MID_ENTRY_EXCLUDE_DAYS,
    )
    deep_entry_price = get_deep_entry_price(
        df_ind,
        early_entry=early_entry_price,
        mid_entry=mid_entry_price,
        exclude_recent_days=DEEP_ENTRY_EXCLUDE_DAYS,
    )

    return early_entry_price, mid_entry_price, deep_entry_price
