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
def get_delivery_recommendation(
    risk_level: str,
    reason_codes: list[str],
) -> dict[str, object]:
    """
    Generate procurement recommendations for a predicted order.

    Recommendations depend on both the final delivery-risk level and
    the business-rule reasons supporting it.

    Args:
        risk_level: Low, Medium, or High.
        reason_codes: Risk reason codes from the explanation service.

    Returns:
        Recommendation summary and actionable procurement steps.
    """
    detected_reasons = set(reason_codes)

    if risk_level == "High":
        summary = (
            "Escalate this order before approval and apply multiple "
            "delivery-risk controls."
        )

        actions = [
            "Consider an alternate supplier for the requirement.",
            "Split the order between multiple qualified suppliers.",
            "Increase safety stock for production-critical material.",
            "Escalate the order to the procurement manager.",
        ]

    elif risk_level == "Medium":
        summary = (
            "Proceed only after confirming supplier capability and "
            "adding delivery protection."
        )

        actions = [
            "Confirm supplier inventory and production capacity.",
            "Add a delivery-time buffer before final approval.",
            "Monitor shipment milestones more frequently.",
            "Consider partial order splitting.",
        ]

    else:
        summary = (
            "Proceed with the selected supplier under normal "
            "monitoring procedures."
        )

        actions = [
            "Proceed with the selected supplier.",
            "Continue normal delivery and quality monitoring.",
        ]

    if {
        "severely_compressed_lead_time",
        "compressed_lead_time",
    } & detected_reasons:
        actions.append(
            "Renegotiate the expected delivery date or add a buffer."
        )

    if {
        "large_order_quantity",
        "elevated_order_quantity",
    } & detected_reasons:
        actions.append(
            "Confirm capacity and consider splitting the order."
        )

    if {
        "high_defect_exposure",
        "moderate_defect_exposure",
    } & detected_reasons:
        actions.append(
            "Request additional incoming-quality inspection."
        )

    if {
        "high_cancellation_exposure",
        "moderate_cancellation_exposure",
    } & detected_reasons:
        actions.append(
            "Obtain written capacity and fulfilment confirmation."
        )

    if {
        "high_lead_variability",
        "moderate_lead_variability",
    } & detected_reasons:
        actions.append(
            "Increase the delivery buffer based on lead-time variability."
        )

    if {
        "long_shipping_distance",
        "moderate_shipping_distance",
    } & detected_reasons:
        actions.append(
            "Use expedited shipping or enhanced logistics tracking."
        )

    if "critical_priority" in detected_reasons:
        actions.append(
            "Create milestone alerts and management escalation points."
        )

    return {
        "summary": summary,
        "actions": _deduplicate_actions(actions)[:6],
    }

def get_delivery_recommendation(
    risk_level: str,
    reason_codes: list[str],
) -> dict[str, object]:
    """
    Generate procurement recommendations for a predicted order.

    Recommendations depend on both the final delivery-risk level and
    the business-rule reasons supporting it.

    Args:
        risk_level: Low, Medium, or High.
        reason_codes: Risk reason codes from the explanation service.

    Returns:
        Recommendation summary and actionable procurement steps.
    """
    detected_reasons = set(reason_codes)

    if risk_level == "High":
        summary = (
            "Escalate this order before approval and apply multiple "
            "delivery-risk controls."
        )

        actions = [
            "Consider an alternate supplier for the requirement.",
            "Split the order between multiple qualified suppliers.",
            "Increase safety stock for production-critical material.",
            "Escalate the order to the procurement manager.",
        ]

    elif risk_level == "Medium":
        summary = (
            "Proceed only after confirming supplier capability and "
            "adding delivery protection."
        )

        actions = [
            "Confirm supplier inventory and production capacity.",
            "Add a delivery-time buffer before final approval.",
            "Monitor shipment milestones more frequently.",
            "Consider partial order splitting.",
        ]

    else:
        summary = (
            "Proceed with the selected supplier under normal "
            "monitoring procedures."
        )

        actions = [
            "Proceed with the selected supplier.",
            "Continue normal delivery and quality monitoring.",
        ]

    if {
        "severely_compressed_lead_time",
        "compressed_lead_time",
    } & detected_reasons:
        actions.append(
            "Renegotiate the expected delivery date or add a buffer."
        )

    if {
        "large_order_quantity",
        "elevated_order_quantity",
    } & detected_reasons:
        actions.append(
            "Confirm capacity and consider splitting the order."
        )

    if {
        "high_defect_exposure",
        "moderate_defect_exposure",
    } & detected_reasons:
        actions.append(
            "Request additional incoming-quality inspection."
        )

    if {
        "high_cancellation_exposure",
        "moderate_cancellation_exposure",
    } & detected_reasons:
        actions.append(
            "Obtain written capacity and fulfilment confirmation."
        )

    if {
        "high_lead_variability",
        "moderate_lead_variability",
    } & detected_reasons:
        actions.append(
            "Increase the delivery buffer based on lead-time variability."
        )

    if {
        "long_shipping_distance",
        "moderate_shipping_distance",
    } & detected_reasons:
        actions.append(
            "Use expedited shipping or enhanced logistics tracking."
        )

    if "critical_priority" in detected_reasons:
        actions.append(
            "Create milestone alerts and management escalation points."
        )

    return {
        "summary": summary,
        "actions": _deduplicate_actions(actions)[:6],
    }
