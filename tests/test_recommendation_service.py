"""Tests for rule-based procurement recommendations."""

from __future__ import annotations

from app.services.recommendation_service import (
    get_delivery_recommendation,
    get_supplier_recommendation,
)


def test_low_risk_supplier_gets_low_risk_recommendation() -> None:
    """Low historical risk should allow normal monitoring."""
    recommendation = get_supplier_recommendation(
        risk_category="Low Risk",
        risk_factor_codes=[],
    )

    summary = str(
        recommendation["summary"]
    ).lower()

    actions = " ".join(
        recommendation["actions"]
    ).lower()

    assert "normal" in summary
    assert "proceed" in actions


def test_high_risk_prediction_recommends_escalation() -> None:
    """High predicted risk should trigger escalation controls."""
    recommendation = get_delivery_recommendation(
        risk_level="High",
        reason_codes=[
            "critical_priority",
            "large_order_quantity",
        ],
    )

    summary = str(
        recommendation["summary"]
    ).lower()

    actions = " ".join(
        recommendation["actions"]
    ).lower()

    assert "escalate" in summary
    assert (
        "alternate supplier" in actions
        or "split the order" in actions
    )


def test_recommendations_depend_on_detected_reasons() -> None:
    """Reason-specific controls should be added to base actions."""
    recommendation = get_delivery_recommendation(
        risk_level="Medium",
        reason_codes=[
            "compressed_lead_time",
            "long_shipping_distance",
        ],
    )

    actions = " ".join(
        recommendation["actions"]
    ).lower()

    assert (
        "delivery date" in actions
        or "delivery-time buffer" in actions
    )

    assert (
        "expedited shipping" in actions
        or "logistics tracking" in actions
    )