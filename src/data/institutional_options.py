"""
Institutional time frame definitions & grading for options analytics.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from math import inf
from typing import Any, Dict, List, Optional, Tuple


class InstitutionalTimeFrame(Enum):
    """Institutional options time frame categories based on academic research."""

    ULTRA_SHORT = "0-7 days (0DTE + Weekly)"
    SHORT = "8-30 days (Event-driven)"
    MEDIUM = "30-90 days (Standard Hedging)"
    LONG = "3-6 months (Strategic)"
    ULTRA_LONG = "6+ months (LEAPS)"


@dataclass(frozen=True)
class InstitutionalTimeFrameMetrics:
    """Key metrics for each institutional time frame from scholarly research."""

    dte_range: Tuple[int, int]
    institutional_use_case: str
    avg_spread_pct: float
    volume_share_pct: float
    academic_citation: str

    def is_within_range(self, dte: int) -> bool:
        """Check if DTE falls within this time frame."""
        return self.dte_range[0] <= dte <= self.dte_range[1]


class Tier(Enum):
    A = "A Tier (Elite)"
    A_MINUS = "A- Tier (Excellent)"
    B_PLUS = "B+ Tier (Good)"
    B = "B Tier (Acceptable)"
    B_MINUS = "B- Tier (Fair)"


@dataclass(frozen=True)
class TierThreshold:
    """Thresholds required to earn an institutional tier grade."""

    spread_range: Tuple[float, float]
    oi_range: Tuple[int, float]
    volume_range: Tuple[int, float]
    distance_pct: float
    verdict: str


class InstitutionalOptionsStandard:
    """
    Golden standard for institutional options time frames.

    References: Goyal et al. (2025), Johannes et al. (2023), Options Industry Council.
    """

    def __init__(self) -> None:
        self.time_frames: Dict[
            InstitutionalTimeFrame, InstitutionalTimeFrameMetrics
        ] = {
            InstitutionalTimeFrame.ULTRA_SHORT: InstitutionalTimeFrameMetrics(
                dte_range=(0, 7),
                institutional_use_case="Tactical bets, gamma scalping, intraday hedging",
                avg_spread_pct=9.0,
                volume_share_pct=43.0,
                academic_citation="Goyal, Johannes, Kohanbash (2025): 0DTE options dominate volume",
            ),
            InstitutionalTimeFrame.SHORT: InstitutionalTimeFrameMetrics(
                dte_range=(8, 30),
                institutional_use_case="Event-driven strategies, earnings plays",
                avg_spread_pct=6.5,
                volume_share_pct=25.0,
                academic_citation="Johannes et al. (2023): Volume decreases with maturity",
            ),
            InstitutionalTimeFrame.MEDIUM: InstitutionalTimeFrameMetrics(
                dte_range=(30, 90),
                institutional_use_case="Standard institutional hedging (cost-benefit optimal)",
                avg_spread_pct=2.0,
                volume_share_pct=20.0,
                academic_citation="Goyal et al. (2025): 2% spreads in 21-48 day range",
            ),
            InstitutionalTimeFrame.LONG: InstitutionalTimeFrameMetrics(
                dte_range=(90, 180),
                institutional_use_case="Strategic overlays, quarterly rebalancing",
                avg_spread_pct=3.5,
                volume_share_pct=8.0,
                academic_citation="Options Industry Council: Quarterly options for macro hedging",
            ),
            InstitutionalTimeFrame.ULTRA_LONG: InstitutionalTimeFrameMetrics(
                dte_range=(180, 1095),
                institutional_use_case="Long-term portfolio insurance, macro positioning",
                avg_spread_pct=5.0,
                volume_share_pct=4.0,
                academic_citation="Options Industry Council: LEAPS definition and use",
            ),
        }

        self.max_distance_pct = 12.5

        self.tier_thresholds: List[Tuple[Tier, TierThreshold]] = [
            (
                Tier.A,
                TierThreshold(
                    spread_range=(0.0, 5.0),
                    oi_range=(1000, inf),
                    volume_range=(500, inf),
                    distance_pct=5.0,
                    verdict="Execute with confidence; optimal for any strategy",
                ),
            ),
            (
                Tier.A_MINUS,
                TierThreshold(
                    spread_range=(0.0, 6.0),
                    oi_range=(500, 1000),
                    volume_range=(100, 500),
                    distance_pct=5.0,
                    verdict="Very tradeable; minor slippage only on large orders",
                ),
            ),
            (
                Tier.B_PLUS,
                TierThreshold(
                    spread_range=(6.0, 8.0),
                    oi_range=(300, 500),
                    volume_range=(50, 100),
                    distance_pct=7.5,
                    verdict="Acceptable for hedges; monitor spreads intraday",
                ),
            ),
            (
                Tier.B,
                TierThreshold(
                    spread_range=(8.0, 10.0),
                    oi_range=(100, 300),
                    volume_range=(20, 50),
                    distance_pct=10.0,
                    verdict="Retail minimum viable grade; tradeable but not ideal",
                ),
            ),
            (
                Tier.B_MINUS,
                TierThreshold(
                    spread_range=(10.0, 12.5),
                    oi_range=(75, 150),
                    volume_range=(15, 25),
                    distance_pct=12.5,
                    verdict="Only for small positions; exit plan required",
                ),
            ),
        ]

    def classify_time_frame(self, dte: int) -> InstitutionalTimeFrame:
        """
        Classify an option by its days to expiration into institutional time frame.
        """
        for tf, metrics in self.time_frames.items():
            if metrics.is_within_range(dte):
                return tf
        return InstitutionalTimeFrame.ULTRA_LONG

    def evaluate_option(
        self,
        dte: int,
        spread_pct: float,
        volume: int,
        open_interest: int,
        distance_pct: float,
        is_spx: bool = False,
    ) -> Optional[Dict[str, Any]]:
        """
        Evaluate an option against the institutional golden standard.
        """
        tier_result = self._find_tier(
            spread_pct, volume, open_interest, distance_pct, is_spx
        )
        if tier_result is None:
            return None

        tier, threshold = tier_result
        tf = self.classify_time_frame(dte)

        tf_metrics = self.time_frames[tf]

        spread_threshold = threshold.spread_range[1] * (0.7 if is_spx else 1.0)

        institutional_rating = self._institutional_rating(tier)

        return {
            "time_frame_enum": tf,
            "time_frame": tf.value,
            "time_frame_key": tf.name,
            "tier": tier.value,
            "tier_key": tier.name,
            "tier_verdict": threshold.verdict,
            "tier_constraints": {
                "spread_range": threshold.spread_range,
                "oi_range": threshold.oi_range,
                "volume_range": threshold.volume_range,
                "distance_pct": threshold.distance_pct,
            },
            "institutional_rating": institutional_rating,
            "spread_threshold_pct": spread_threshold,
            "academic_rationale": tf_metrics.academic_citation,
            "recommendation": self._generate_recommendation(institutional_rating, tf),
        }

    def _find_tier(
        self,
        spread_pct: float,
        volume: int,
        open_interest: int,
        distance_pct: float,
        is_spx: bool,
    ) -> Optional[Tuple[Tier, TierThreshold]]:
        """
        Identify the highest institutional tier an option satisfies.

        Note: This checks tiers from highest (A) to lowest (B-) and returns
        the first tier where ALL criteria match. An option must meet ALL of:
        - Spread within range
        - Open Interest within range
        - Volume within range
        - Distance <= threshold
        """
        spread_adjustment = 0.7 if is_spx else 1.0
        for tier, threshold in self.tier_thresholds:
            max_spread = threshold.spread_range[1] * spread_adjustment
            if spread_pct >= max_spread:
                continue
            if open_interest < threshold.oi_range[0]:
                continue
            if volume < threshold.volume_range[0]:
                continue
            if distance_pct > threshold.distance_pct:
                continue
            return tier, threshold
        return None

    def _institutional_rating(self, tier: Tier) -> str:
        """Map tiers to institutional-grade labels."""
        if tier in {Tier.A, Tier.A_MINUS}:
            return "INSTITUTIONAL_GRADE"
        if tier == Tier.B_PLUS:
            return "MARGINAL"
        return "RETAIL_ONLY"

    def _generate_recommendation(self, rating: str, tf: InstitutionalTimeFrame) -> str:
        """Generate trading recommendation based on institutional rating."""
        recommendations = {
            "INSTITUTIONAL_GRADE": f"Meets institutional standards for {tf.value}. Safe for large orders.",
            "MARGINAL": "Borderline institutional quality. Reduce size or use limit orders.",
            "RETAIL_ONLY": "Below institutional threshold. Only suitable for small retail positions.",
        }
        return recommendations[rating]

    def get_optimal_hedging_window(self) -> Tuple[int, int]:
        """Academically proven optimal hedging window (30-90 days)."""
        return (30, 90)

    def get_ultra_short_metrics(self) -> Dict[str, Any]:
        """0DTE-specific metrics for the 0-7 day institutional standard."""
        ultra_short = self.time_frames[InstitutionalTimeFrame.ULTRA_SHORT]
        return {
            "dte_range": ultra_short.dte_range,
            "volume_share": ultra_short.volume_share_pct,
            "avg_spread": ultra_short.avg_spread_pct,
            "key_stat": "43% of SPX daily volume is 0DTE (Goyal et al. 2025)",
            "institutional_use": ultra_short.institutional_use_case,
            "academic_citation": ultra_short.academic_citation,
        }
