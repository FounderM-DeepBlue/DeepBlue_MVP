"""
Technical analysis functions for stock evaluation
"""

import math
from dataclasses import dataclass
from typing import Any, Dict, Literal, Optional

import numpy as np
import pandas as pd

from ..config.constants import (
    DEEP_ENTRY_ALPHA,
    DEEP_ENTRY_EXCLUDE_DAYS,
    ENTRY_REGIME_RSI_THRESHOLD,
    ENTRY_STEP_K,
    ENTRY_STEP_MODE,
    ENTRY_STEP_W1,
    ENTRY_STEP_W2,
    ENTRY_TICK_SIZE,
    ENTRY_WEIGHT_PERCENTILE,
    ENTRY_ZSCORE_RMAX,
    ENTRY_ZSCORE_RMIN,
    ENTRY_ZSCORE_ZMAX,
    MID_ENTRY_ALPHA,
    MID_ENTRY_EXCLUDE_DAYS,
)


def _ensure_float(value: Any) -> float:
    """
    Ensure value is a float, raising TypeError if not possible.

    Args:
        value: Value to convert

    Returns:
        Float value

    Raises:
        TypeError: If value cannot be converted to float
    """
    try:
        return float(value)
    except (TypeError, ValueError) as e:
        raise TypeError(f"Cannot convert {value} to float") from e


def in_downturn_regime(
    price: float,
    ma: float,
    ma_slope: float,
    rsi: float,
    rsi_threshold: float = ENTRY_REGIME_RSI_THRESHOLD,
) -> bool:
    """
    Return True when price is below MA, MA slope is non-positive, and RSI is under the threshold.
    """
    return (price < ma) and (ma_slope <= 0) and (rsi < rsi_threshold)


def compute_step_size(
    price: float,
    atr: float,
    ret_vol: float,
    tick: float,
    k: float = 0.8,
    w1: float = 0.7,
    w2: float = 0.3,
) -> float:
    """
    Compute a volatility-weighted step with minimum tick spacing.
    """
    if price <= 0 or tick <= 0:
        return tick

    v = w1 * (atr / price) + w2 * ret_vol
    raw_step = k * v * price
    return max(tick, raw_step)


@dataclass
class EntryLevels:
    early: float
    medium: float
    deep: float


def round_to_tick(value: float, tick: float) -> float:
    if tick <= 0:
        return value
    return round(value / tick) * tick


def enforce_tick_spacing(
    early: float, medium: float, deep: float, tick: float
) -> tuple[float, float, float]:
    if tick <= 0:
        tick = 0.01
    if early - medium <= tick:
        medium = early - tick
    if medium - deep <= tick:
        deep = medium - tick
    return early, medium, deep


def compute_zscore_levels(
    price: float,
    ma: float,
    std_price: float,
    z_max: float = 3.0,
    r_min: float = 0.03,
    r_max: float = 0.15,
) -> float:
    if std_price <= 0:
        return r_min
    z = (price - ma) / std_price
    S = min(1.0, max(0.0, -z / z_max))
    return r_min + S * (r_max - r_min)


def compute_three_entries(
    price: float,
    ma: float,
    ma_slope: float,
    rsi: float,
    atr: float,
    ret_vol: float,
    tick: float = ENTRY_TICK_SIZE,
    mode: Literal["step", "zscore"] = ENTRY_STEP_MODE,
    std_price: Optional[float] = None,
    step_k: float = ENTRY_STEP_K,
    step_w1: float = ENTRY_STEP_W1,
    step_w2: float = ENTRY_STEP_W2,
    zscore_zmax: float = ENTRY_ZSCORE_ZMAX,
    zscore_rmin: float = ENTRY_ZSCORE_RMIN,
    zscore_rmax: float = ENTRY_ZSCORE_RMAX,
) -> Optional[EntryLevels]:
    if not in_downturn_regime(price, ma, ma_slope, rsi):
        return None

    if mode == "step":
        step = compute_step_size(
            price=price,
            atr=atr,
            ret_vol=ret_vol,
            tick=tick,
            k=step_k,
            w1=step_w1,
            w2=step_w2,
        )
        early = price - step
        medium = price - 2 * step
        deep = price - 3 * step
    else:
        if std_price is None:
            raise ValueError("std_price is required for zscore mode")
        R = compute_zscore_levels(
            price, ma, std_price, zscore_zmax, zscore_rmin, zscore_rmax
        )
        d_early = 0.30 * R
        d_medium = 0.65 * R
        d_deep = 1.0 * R
        early = price * (1 - d_early)
        medium = price * (1 - d_medium)
        deep = price * (1 - d_deep)

    early = round_to_tick(early, tick)
    medium = round_to_tick(medium, tick)
    deep = round_to_tick(deep, tick)

    early, medium, deep = enforce_tick_spacing(early, medium, deep, tick)

    return EntryLevels(early=float(early), medium=float(medium), deep=float(deep))


def calculate_atr(df: pd.DataFrame, window: int = 14) -> float:
    if (
        df.empty
        or "High" not in df.columns
        or "Low" not in df.columns
        or "Close" not in df.columns
    ):
        return 0.0

    high_low = df["High"] - df["Low"]
    high_close = (df["High"] - df["Close"].shift(1)).abs()
    low_close = (df["Low"] - df["Close"].shift(1)).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    atr = tr.rolling(window=window, min_periods=1).mean()
    return float(atr.iloc[-1]) if not atr.empty else 0.0


def calculate_return_volatility(df: pd.DataFrame, window: int = 14) -> float:
    if df.empty or "Close" not in df.columns:
        return 0.0
    returns = df["Close"] / df["Close"].shift(1)
    log_returns = returns.dropna().apply(np.log)
    if log_returns.empty:
        return 0.0
    return float(log_returns.tail(window).std())


def get_linear_decay_weights(n: int, alpha: float) -> np.ndarray:
    """
    Generate linear decay weights that favor older data.

    Args:
        n: Number of data points
        alpha: Minimum weight for the most recent point (0 < alpha < 1)

    Returns:
        Array of weights where the nth (oldest) point gets weight 1.0.
    """
    if n <= 1:
        return np.array([1.0], dtype=float)
    i = np.arange(n, dtype=float)
    weights = alpha + (1 - alpha) * (i / (n - 1))
    return weights


def calculate_weighted_minimum(
    prices: np.ndarray, weights: np.ndarray, percentile: float
) -> float:
    """
    Select a weighted support price by finding the value at a low percentile
    of the cumulative weight distribution.

    Args:
        prices: Price array
        weights: Weight array (same length as prices)
        percentile: Fraction of total weight to include before taking the price

    Returns:
        Weighted minimum price, preserving NaN if the inputs are invalid
    """
    if len(prices) == 0 or len(weights) == 0:
        return np.nan

    sorted_idx = np.argsort(prices)
    sorted_prices = prices[sorted_idx]
    sorted_weights = weights[sorted_idx]
    cumsum_weights = np.cumsum(sorted_weights)
    if cumsum_weights[-1] == 0:
        return np.nan

    target = cumsum_weights[-1] * percentile
    idx = np.searchsorted(cumsum_weights, target)

    return float(sorted_prices[min(idx, len(sorted_prices) - 1)])


def calculate_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate technical indicators for the given DataFrame.

    Args:
        df: DataFrame with OHLCV data

    Returns:
        DataFrame with added technical indicators
    """
    df = df.copy()
    for column in ["Open", "High", "Low", "Close", "Volume"]:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")

    # Calculate moving averages
    for ma in [20, 50, 100, 200]:
        df[f"MA{ma}"] = df["Close"].rolling(window=ma).mean()

    # Calculate RSI
    delta = pd.to_numeric(df["Close"].diff(), errors="coerce")
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df["RSI"] = 100 - (100 / (1 + rs))

    # Calculate MACD
    ema12 = df["Close"].ewm(span=12).mean()
    ema26 = df["Close"].ewm(span=26).mean()
    df["MACD"] = ema12 - ema26
    df["MACD_Signal"] = df["MACD"].ewm(span=9).mean()
    df["MACD_Histogram"] = df["MACD"] - df["MACD_Signal"]

    # Calculate Bollinger Bands
    df["BB_Middle"] = df["Close"].rolling(window=20).mean()
    bb_std = df["Close"].rolling(window=20).std()
    df["BB_Upper"] = df["BB_Middle"] + (bb_std * 2)
    df["BB_Lower"] = df["BB_Middle"] - (bb_std * 2)

    # Calculate support and resistance levels
    df["Support"] = df["Low"].rolling(window=20).min()
    df["Resistance"] = df["High"].rolling(window=20).max()

    # Calculate volume indicators
    df["Volume_MA"] = df["Volume"].rolling(window=20).mean()
    df["Volume_Ratio"] = df["Volume"] / df["Volume_MA"]

    return df


def get_early_entry_price(df: pd.DataFrame) -> float:
    """
    Calculate the Early Entry price using support levels and RSI oversold conditions.

    Args:
        df: DataFrame with indicator data

    Returns:
        Calculated Early Entry price or NaN if calculation fails
    """
    if df.empty or len(df) < 20:
        return _ensure_float(np.nan)

    try:
        recent = df.tail(20)

        # Get current support (latest value, not mean)
        current_support = np.nan
        if "Support" in recent.columns and not recent["Support"].empty:
            support_val = recent["Support"].iloc[-1]
            current_support = pd.to_numeric(support_val, errors="coerce")

        # Primary anchor: minimum low over lookback period
        min_low = pd.to_numeric(recent["Low"].min(), errors="coerce")

        # RSI anchor: minimum close where RSI < 30
        rsi_buy = np.nan
        if "RSI" in recent.columns:
            oversold = recent[recent["RSI"] < 30]
            if not oversold.empty:
                rsi_close = oversold["Close"].min()
                rsi_buy = pd.to_numeric(rsi_close, errors="coerce")

        # Combine all possibilities and take minimum (not mean)
        possibilities = [
            p for p in [current_support, min_low, rsi_buy] if not pd.isna(p)
        ]

        if not possibilities:
            return _ensure_float(np.nan)

        return round(_ensure_float(min(possibilities)), 2)

    except Exception:
        return _ensure_float(np.nan)


def get_mid_entry_price(
    df: pd.DataFrame,
    early_entry: float = np.nan,
    exclude_recent_days: int = MID_ENTRY_EXCLUDE_DAYS,
    alpha: float = MID_ENTRY_ALPHA,
    percentile: float = ENTRY_WEIGHT_PERCENTILE,
) -> float:
    """
    Calculate the Mid Entry price using support levels and RSI oversold conditions
    over a 50-day period (aligned with MA50).

    Args:
        df: DataFrame with indicator data
        early_entry: Pre-computed Early Entry price to avoid recomputation
        exclude_recent_days: Number of most recent trading days to ignore before
            computing the 50-day lookback. Using defaults keeps mid entry around
            the ~$91,800 target.

    Returns:
        Calculated Mid Entry price or NaN if calculation fails
    """
    if df.empty or len(df) < 50:
        return _ensure_float(np.nan)

    try:
        working_df = df.iloc[:-exclude_recent_days] if exclude_recent_days > 0 else df

        if len(working_df) < 50:
            return _ensure_float(np.nan)

        recent = working_df.tail(50)

        # Primary anchor: minimum low over 50-day lookback period
        weights = get_linear_decay_weights(len(recent), alpha)
        min_low = calculate_weighted_minimum(
            recent["Low"].to_numpy(dtype=float, copy=True), weights, percentile
        )

        # RSI anchor: minimum close where RSI < 30
        rsi_buy = np.nan
        if "RSI" in recent.columns:
            oversold = recent[recent["RSI"] < 30]
            if not oversold.empty:
                mask = recent["RSI"] < 30
                rsi_weights = weights[mask.to_numpy()]
                rsi_closes = oversold["Close"].to_numpy(dtype=float, copy=True)
                rsi_buy = calculate_weighted_minimum(
                    rsi_closes, rsi_weights, percentile
                )

        # Combine all possibilities and take minimum (not mean)
        possibilities = [p for p in [min_low, rsi_buy] if not pd.isna(p)]

        if not possibilities:
            return _ensure_float(np.nan)

        mid_entry = round(_ensure_float(min(possibilities)), 2)

        # Monotonic cap: Mid Entry should not exceed Early Entry (if provided)
        if not pd.isna(early_entry) and mid_entry > early_entry:
            mid_entry = early_entry

        return mid_entry

    except Exception:
        return _ensure_float(np.nan)


def get_deep_entry_price(
    df: pd.DataFrame,
    early_entry: float = np.nan,
    mid_entry: float = np.nan,
    exclude_recent_days: int = DEEP_ENTRY_EXCLUDE_DAYS,
    alpha: float = DEEP_ENTRY_ALPHA,
    percentile: float = ENTRY_WEIGHT_PERCENTILE,
) -> float:
    """
    Calculate the Deep Entry price using support levels and RSI oversold conditions
    over a 200-day period (aligned with MA200).

    Args:
        df: DataFrame with indicator data
        early_entry: Pre-computed Early Entry price to avoid recomputation
        mid_entry: Pre-computed Mid Entry price to avoid recomputation
        exclude_recent_days: Number of most recent trading days to ignore before
            computing the 200-day lookback. Defaults to 0 for the ~$87,000 target.

    Returns:
        Calculated Deep Entry price or NaN if calculation fails
    """
    if df.empty or len(df) < 200:
        return _ensure_float(np.nan)

    try:
        working_df = df.iloc[:-exclude_recent_days] if exclude_recent_days > 0 else df

        if len(working_df) < 200:
            return _ensure_float(np.nan)

        recent = working_df.tail(200)

        weights = get_linear_decay_weights(len(recent), alpha)
        min_low = calculate_weighted_minimum(
            recent["Low"].to_numpy(dtype=float, copy=True), weights, percentile
        )

        # RSI anchor: minimum close where RSI < 30
        rsi_buy = np.nan
        if "RSI" in recent.columns:
            oversold = recent[recent["RSI"] < 30]
            if not oversold.empty:
                mask = recent["RSI"] < 30
                rsi_weights = weights[mask.to_numpy()]
                rsi_closes = oversold["Close"].to_numpy(dtype=float, copy=True)
                rsi_buy = calculate_weighted_minimum(
                    rsi_closes, rsi_weights, percentile
                )

        # Combine all possibilities and take minimum (not mean)
        possibilities = [p for p in [min_low, rsi_buy] if not pd.isna(p)]

        if not possibilities:
            return _ensure_float(np.nan)

        deep_entry = round(_ensure_float(min(possibilities)), 2)

        # Monotonic caps: Deep Entry should not exceed Mid Entry or Early Entry
        has_mid_entry = not math.isnan(float(mid_entry))
        if has_mid_entry and deep_entry > mid_entry:
            deep_entry = min(deep_entry, mid_entry)
        elif not math.isnan(float(early_entry)) and deep_entry > early_entry:
            deep_entry = min(deep_entry, early_entry)

        return deep_entry

    except Exception:
        return _ensure_float(np.nan)


def calculate_entry_prices(
    df: pd.DataFrame,
    early_entry: float = np.nan,
    mid_exclude_days: int = MID_ENTRY_EXCLUDE_DAYS,
    deep_exclude_days: int = DEEP_ENTRY_EXCLUDE_DAYS,
    mid_alpha: float = MID_ENTRY_ALPHA,
    deep_alpha: float = DEEP_ENTRY_ALPHA,
    weight_percentile: float = ENTRY_WEIGHT_PERCENTILE,
) -> Dict[str, float | Dict[str, float]]:
    """
    Calculate all entry prices using the configured exclusion periods.

    Args:
        df: DataFrame with OHLC and RSI data
        early_entry: Optional pre-computed early entry price
        mid_exclude_days: Exclusion days to pass through to mid entry calculation
        deep_exclude_days: Exclusion days to pass through to deep entry calculation

    Returns:
        Dictionary containing early, mid, deep entries and the exclusion config
    """
    mid_entry = get_mid_entry_price(
        df,
        early_entry=early_entry,
        exclude_recent_days=mid_exclude_days,
        alpha=mid_alpha,
        percentile=weight_percentile,
    )

    deep_entry = get_deep_entry_price(
        df,
        early_entry=early_entry,
        mid_entry=mid_entry,
        exclude_recent_days=deep_exclude_days,
        alpha=deep_alpha,
        percentile=weight_percentile,
    )

    return {
        "early_entry": early_entry,
        "mid_entry": mid_entry,
        "deep_entry": deep_entry,
        "config": {
            "mid_exclude_days": mid_exclude_days,
            "deep_exclude_days": deep_exclude_days,
        },
    }


def find_optimal_exclusion_periods(
    df: pd.DataFrame,
    target_mid: float = 91800,
    target_deep: float = 87000,
    early_entry: float = np.nan,
    max_exclude: int = 150,
) -> Dict[str, Dict[str, float | int]]:
    """
    Automatically find the best exclusion periods to match the target entry values.

    Args:
        df: DataFrame with OHLC and RSI data
        target_mid: Target Mid Entry price
        target_deep: Target Deep Entry price
        early_entry: Optional early entry price
        max_exclude: Maximum exclusion days to test (step size 5)

    Returns:
        Dictionary describing the optimal exclusion days and resulting entries
    """
    step = 5
    best_mid_diff = float("inf")
    best_mid_exclude = 0
    best_mid_value = np.nan

    for exclude in range(0, max_exclude + step, step):
        mid_val_any: Any = get_mid_entry_price(
            df,
            early_entry=early_entry,
            exclude_recent_days=exclude,
        )
        if pd.isna(mid_val_any):
            continue
        mid_val = float(mid_val_any)
        diff = abs(mid_val - target_mid)
        if diff < best_mid_diff:
            best_mid_diff = diff
            best_mid_exclude = exclude
            best_mid_value = mid_val

    best_deep_diff = float("inf")
    best_deep_exclude = 0
    best_deep_value = np.nan

    mid_for_deep = get_mid_entry_price(
        df,
        early_entry=early_entry,
        exclude_recent_days=best_mid_exclude,
    )

    for exclude in range(0, max_exclude + step, step):
        deep_val_any: Any = get_deep_entry_price(
            df,
            early_entry=early_entry,
            mid_entry=mid_for_deep,
            exclude_recent_days=exclude,
        )
        if pd.isna(deep_val_any):
            continue
        deep_val = float(deep_val_any)
        diff = abs(deep_val - target_deep)
        if diff < best_deep_diff:
            best_deep_diff = diff
            best_deep_exclude = exclude
            best_deep_value = deep_val

    return {
        "mid_entry": {
            "optimal_exclude_days": best_mid_exclude,
            "resulting_value": best_mid_value,
            "target_value": target_mid,
            "difference": best_mid_diff,
        },
        "deep_entry": {
            "optimal_exclude_days": best_deep_exclude,
            "resulting_value": best_deep_value,
            "target_value": target_deep,
            "difference": best_deep_diff,
        },
    }


def calculate_price_forecast(df_ind: pd.DataFrame) -> Dict[str, float | str]:
    """
    Calculate 1-year price forecast based on 72-day MA trend from past 2 years.

    Args:
        df_ind: DataFrame with OHLCV data

    Returns:
        Dictionary with forecast data including predicted price and confidence
    """
    try:
        df_numeric = df_ind.copy()
        df_numeric["Close"] = pd.to_numeric(df_numeric["Close"], errors="coerce")

        # Quick validation
        if df_numeric.empty or len(df_numeric) < 72:
            return {
                "predicted_price": np.nan,
                "confidence": 0,
                "trend_slope": 0,
                "current_ma72": np.nan,
            }

        # Use last 500 days (approximately 2 years) for trend analysis
        lookback_days = min(500, len(df_numeric))
        recent_data = df_numeric.tail(lookback_days)

        # Calculate 72-day moving average
        if len(recent_data) >= 72:
            ma72_values = recent_data["Close"].rolling(window=72, min_periods=36).mean()
        else:
            # For short data, use what we have
            ma72_values = recent_data["Close"].expanding(min_periods=1).mean()

        # Remove NaN values
        valid_indices = ~ma72_values.isna()
        if valid_indices.sum() < 20:
            return {
                "predicted_price": np.nan,
                "confidence": 0,
                "trend_slope": 0,
                "current_ma72": np.nan,
            }

        # Get valid data - vectorized operations
        x = np.arange(valid_indices.sum(), dtype=float)
        y = ma72_values[valid_indices].to_numpy(dtype=float, copy=True)

        # Use numpy polyfit for linear regression (faster than scipy)
        coeffs = np.polyfit(x, y, 1)
        slope = coeffs[0]
        intercept = coeffs[1]

        # Quick R-squared calculation
        y_pred = slope * x + intercept
        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

        # Get current MA72 value
        current_ma72 = float(ma72_values.iloc[-1])

        # Get current price
        current_price = float(df_numeric["Close"].iloc[-1])

        # Calculate price to MA72 ratio
        price_to_ma_ratio = current_price / current_ma72 if current_ma72 > 0 else 1.0

        # Calculate additional entry ratios
        mid_entry_ratio = np.nan
        if "MA50" in df_ind.columns:
            ma50_value = df_ind["MA50"].iloc[-1]
            if not pd.isna(ma50_value) and ma50_value != 0:
                mid_entry_ratio = current_price / float(ma50_value)

        deep_entry_ratio = np.nan
        if "MA200" in df_ind.columns:
            ma200_value = df_ind["MA200"].iloc[-1]
            if not pd.isna(ma200_value) and ma200_value != 0:
                deep_entry_ratio = current_price / float(ma200_value)

        # Project 252 trading days (1 year) into the future for MA72
        predicted_ma72 = slope * (len(x) + 252) + intercept

        # Apply the ratio to get predicted price
        predicted_price = predicted_ma72 * price_to_ma_ratio

        # Determine directional bias
        bias = "Neutral"
        if not np.isnan(predicted_price):
            if predicted_price > current_price:
                bias = "Bullish"
            elif predicted_price < current_price:
                bias = "Bearish"

        # Calculate confidence based on R-squared
        confidence = min(95.0, max(10.0, r_squared * 100))

        return {
            "predicted_price": float(predicted_price),
            "confidence": float(confidence),
            "trend_slope": float(slope),
            "current_ma72": float(current_ma72),
            "current_price": float(current_price),
            "price_change_pct": float(
                ((predicted_price - current_price) / current_price) * 100
            ),
            "mid_entry_ratio": float(mid_entry_ratio),
            "deep_entry_ratio": float(deep_entry_ratio),
            "bias": bias,
        }

    except Exception as e:
        print(f"Forecast calculation error: {e}")
        return {
            "predicted_price": _ensure_float(np.nan),
            "confidence": 0.0,
            "trend_slope": 0.0,
            "current_ma72": _ensure_float(np.nan),
            "bias": "Unknown",
        }
