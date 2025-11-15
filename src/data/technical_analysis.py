"""
Technical analysis functions for stock evaluation
"""

import math
from typing import Any, Dict

import numpy as np
import pandas as pd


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


def get_mid_entry_price(df: pd.DataFrame, early_entry: float = np.nan) -> float:
    """
    Calculate the Mid Entry price using support levels and RSI oversold conditions
    over a 50-day period (aligned with MA50).

    Args:
        df: DataFrame with indicator data
        early_entry: Pre-computed Early Entry price to avoid recomputation

    Returns:
        Calculated Mid Entry price or NaN if calculation fails
    """
    if df.empty or len(df) < 50:
        return _ensure_float(np.nan)

    try:
        recent = df.tail(50)

        # Primary anchor: minimum low over 50-day lookback period
        # Note: 50-day rolling min on 50-day window equals min_low, so we only use min_low
        min_low = pd.to_numeric(recent["Low"].min(), errors="coerce")

        # RSI anchor: minimum close where RSI < 30
        rsi_buy = np.nan
        if "RSI" in recent.columns:
            oversold = recent[recent["RSI"] < 30]
            if not oversold.empty:
                rsi_close = oversold["Close"].min()
                rsi_buy = pd.to_numeric(rsi_close, errors="coerce")

        # Combine all possibilities and take minimum (not mean)
        possibilities = [p for p in [min_low, rsi_buy] if not pd.isna(p)]

        if not possibilities:
            return _ensure_float(np.nan)

        mid_entry = round(_ensure_float(min(possibilities)), 2)

        # Monotonic cap: Mid Entry should not exceed Early Entry (if provided)
        if not pd.isna(early_entry):
            mid_entry = min(mid_entry, early_entry)

        return mid_entry

    except Exception:
        return _ensure_float(np.nan)


def get_deep_entry_price(
    df: pd.DataFrame, early_entry: float = np.nan, mid_entry: float = np.nan
) -> float:
    """
    Calculate the Deep Entry price using support levels and RSI oversold conditions
    over a 200-day period (aligned with MA200).

    Args:
        df: DataFrame with indicator data
        early_entry: Pre-computed Early Entry price to avoid recomputation
        mid_entry: Pre-computed Mid Entry price to avoid recomputation

    Returns:
        Calculated Deep Entry price or NaN if calculation fails
    """
    if df.empty or len(df) < 200:
        return _ensure_float(np.nan)

    try:
        recent = df.tail(200)

        # Primary anchor: minimum low over 200-day lookback period
        # Note: 200-day rolling min on 200-day window equals min_low, so we only use min_low
        min_low = pd.to_numeric(recent["Low"].min(), errors="coerce")

        # RSI anchor: minimum close where RSI < 30
        rsi_buy = np.nan
        if "RSI" in recent.columns:
            oversold = recent[recent["RSI"] < 30]
            if not oversold.empty:
                rsi_close = oversold["Close"].min()
                rsi_buy = pd.to_numeric(rsi_close, errors="coerce")

        # Combine all possibilities and take minimum (not mean)
        possibilities = [p for p in [min_low, rsi_buy] if not pd.isna(p)]

        if not possibilities:
            return _ensure_float(np.nan)

        deep_entry = round(_ensure_float(min(possibilities)), 2)

        # Monotonic caps: Deep Entry should not exceed Mid Entry or Early Entry
        has_mid_entry = not math.isnan(float(mid_entry))
        if has_mid_entry:
            deep_entry = min(deep_entry, mid_entry)
        elif not math.isnan(float(early_entry)):
            deep_entry = min(deep_entry, early_entry)

        return deep_entry

    except Exception:
        return _ensure_float(np.nan)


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
