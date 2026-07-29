"""Rule-based procurement recommendation service."""

from __future__ import annotations


def _deduplicate_actions(
    actions: list[str],
) -> list[str]:
    """
    Remove repeated actions while preserving their original order.

    Args:
        actions: Recommendation actions.

    Returns:
        De-duplicated action list.
    """
    unique_actions: list[str] = []

    for action in actions:
        if action not in unique_actions:
            unique_actions.append(action)

    return unique_actions


def get_supplier_recommendation(
    risk_category: str,
    risk_factor_codes: list[str],
) -> dict[str, object]:
    """
    Generate a historical supplier-risk recommendation.

    Args:
        risk_category:
            Low Risk, Medium Risk, or High Risk.
        risk_factor_codes:
            Codes returned by the explanation service.

    Returns:
        Recommendation summary and practical procurement actions.
    """
    factor_codes = set(risk_factor_codes)

    if risk_category == "High Risk":
        summary = (
            "Consider risk-mitigation measures before placing a "
            "critical purchase order with this supplier."
        )

        actions = [
            "Consider an alternate supplier for critical requirements.",
            "Split large orders between multiple qualified suppliers.",
            "Increase safety stock for materials with long recovery times.",
        ]

    elif risk_category == "Medium Risk":
        summary = (
            "Confirm supplier capability and add delivery protection "
            "before placing a time-sensitive order."
        )

        actions = [
            "Confirm supplier inventory and production capacity.",
            "Add an appropriate delivery-time buffer.",
            "Monitor the shipment more frequently.",
        ]

    else:
        summary = (
            "Proceed under normal supplier-monitoring procedures."
        )

        actions = [
            "Proceed with the selected supplier.",
            "Continue normal delivery and quality monitoring.",
        ]

    if {
        "high_defect_rate",
        "moderate_defect_rate",
    } & factor_codes:
        actions.append(
            "Request additional incoming-quality inspection."
        )

    if {
        "high_cancellation_rate",
        "moderate_cancellation_rate",
    } & factor_codes:
        actions.append(
            "Confirm committed capacity before order approval."
        )

    if {
        "high_lead_variability",
        "moderate_lead_variability",
    } & factor_codes:
        actions.append(
            "Add a delivery buffer based on lead-time variability."
        )

    if {
        "high_delay_rate",
        "moderate_delay_rate",
    } & factor_codes:
        actions.append(
            "Use milestone-based shipment tracking for critical orders."
        )

    if "low_completed_volume" in factor_codes:
        actions.append(
            "Avoid relying solely on the limited historical sample."
        )

    return {
        "summary": summary,
        "actions": _deduplicate_actions(actions)[:5],
    }