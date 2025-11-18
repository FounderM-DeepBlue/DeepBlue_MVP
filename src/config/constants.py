"""
# Configuration constants for the Stock Analysis Application
"""

from typing import Literal

# API Configuration
YAHOO_MAX_RPS = 2.0  # Max requests per second for Yahoo Finance API

# Fundamental Analysis Thresholds
MIN_PROFIT_MARGIN = 0.10  # 10% profit margin
MIN_OPER_MARGIN = 0.10  # 10% operating margin
MIN_QTR_REV_GROWTH = 0.05  # 5% QoQ revenue growth
MIN_POSITIVE_QTRS = 60.0  # 60% of last 5y quarters positive
MIN_REV_TO_DEBT = 2.0  # Revenue / Total Debt
MIN_OCF_TO_DEBT = 0.50  # Operating Cash Flow / Total Debt
MAX_52W_DECLINE = 0.30  # 30% max decline from 52-week high

# Chart Configuration
CHART_CACHE_TTL = 60  # Cache charts for 60 seconds

# Entry price configuration
MID_ENTRY_EXCLUDE_DAYS = 15  # Default exclusion days for mid entry
DEEP_ENTRY_EXCLUDE_DAYS = 0  # Default exclusion days for deep entry
MID_ENTRY_ALPHA = 0.3  # Linear-decay weight for mid entry (recent weight)
DEEP_ENTRY_ALPHA = 0.2  # Linear-decay weight for deep entry (recent weight)
ENTRY_WEIGHT_PERCENTILE = 0.10  # Weighted percentile used to calculate support
ENTRY_TICK_SIZE = 0.01
ENTRY_STEP_K = 0.8
ENTRY_STEP_W1 = 0.7
ENTRY_STEP_W2 = 0.3
ENTRY_STEP_MODE: Literal["step", "zscore"] = "zscore"
ENTRY_ZSCORE_ZMAX = 3.0
ENTRY_ZSCORE_RMIN = 0.15
ENTRY_ZSCORE_RMAX = 0.4
ENTRY_REGIME_RSI_THRESHOLD = 50.0

# UI Configuration
CARD_WIDTH = 320
CARD_HEIGHT = 400
OPTIONS_TABLE_HEIGHT = 120
OPTIONS_TABLE_WIDTH = 280
