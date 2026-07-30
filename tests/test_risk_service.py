"""Tests for the transparent supplier-risk formula."""

from __future__ import annotations

import pytest

from app.services.risk_service import (
    calculate_risk_components,
)


def _risk_score(
    historical_delay_rate: float,
    defect_rate: float,
    cancellation_rate: float,
    lead_time_variability: float,
) -> float:
    """
    Calculate total score from the service's weighted components.
    """
    components = calculate_risk_components(
        historical_delay_rate=historical_delay_rate,
        defect_rate=defect_rate,
        cancellation_rate=cancellation_rate,
        lead_time_variability=lead_time_variability,
    )

    return float(sum(components.values()))


@pytest.mark.parametrize(
    (
        "delay_rate",
        "defect_rate",
        "cancellation_rate",
        "variability",
    ),
    [
        (0.00, 0.00, 0.00, 0.0),
        (0.20, 0.07, 0.04, 4.0),
        (0.50, 0.18, 0.15, 12.0),
    ],
)
def test_risk_score_stays_between_zero_and_one_hundred(
    delay_rate: float,
    defect_rate: float,
    cancellation_rate: float,
    variability: float,
) -> None:
    """Valid supplier metrics must produce a bounded score."""
    score = _risk_score(
        historical_delay_rate=delay_rate,
        defect_rate=defect_rate,
        cancellation_rate=cancellation_rate,
        lead_time_variability=variability,
    )

    assert 0.0 <= score <= 100.0


def test_high_delay_and_defect_rates_produce_high_risk() -> None:
    """High delay and defect exposure should exceed 60 points."""
    score = _risk_score(
        historical_delay_rate=0.50,
        defect_rate=0.18,
        cancellation_rate=0.00,
        lead_time_variability=0.0,
    )

    assert score >= 60.0


def test_low_metrics_produce_low_risk() -> None:
    """Near-zero negative metrics should remain below 30 points."""
    score = _risk_score(
        historical_delay_rate=0.03,
        defect_rate=0.01,
        cancellation_rate=0.00,
        lead_time_variability=1.0,
    )

    assert score < 30.0