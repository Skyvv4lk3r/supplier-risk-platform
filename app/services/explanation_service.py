"""Business-readable explanation services for SupplyGuard AI."""

from __future__ import annotations

from typing import Any

from app.services.risk_service import calculate_risk_components


def explain_supplier_risk(
    historical_delay_rate: float,
    defect_rate: float,
    cancellation_rate: float,
    lead_time_variability: float,
    completed_order_count: int,
) -> list[dict[str, Any]]:
    """
    Explain the main historical supplier-risk factors.

    The explanations describe transparent business rules and weighted
    score components. They are not causal explanations.

    Args:
        historical_delay_rate:
            Supplier historical delayed-order rate as a decimal.
        defect_rate:
            Supplier historical material-defect rate as a decimal.
        cancellation_rate:
            Supplier historical cancellation rate as a decimal.
        lead_time_variability:
            Historical lead-time variability measured in days.
        completed_order_count:
            Number of successfully completed orders in the database.

    Returns:
        Up to five major historical risk-factor records.
    """
    components = calculate_risk_components(
        historical_delay_rate=historical_delay_rate,
        defect_rate=defect_rate,
        cancellation_rate=cancellation_rate,
        lead_time_variability=lead_time_variability,
    )

    factors: list[dict[str, Any]] = []

    if historical_delay_rate >= 0.25:
        factors.append(
            {
                "code": "high_delay_rate",
                "title": "High historical delivery-delay rate",
                "description": (
                    f"{historical_delay_rate:.1%} of historical orders "
                    "are associated with delayed delivery behaviour."
                ),
                "contribution": round(
                    components["delay_rate"],
                    2,
                ),
                "severity": "high",
            }
        )
    elif historical_delay_rate >= 0.10:
        factors.append(
            {
                "code": "moderate_delay_rate",
                "title": "Elevated historical delivery-delay rate",
                "description": (
                    f"The historical delay rate is "
                    f"{historical_delay_rate:.1%}, requiring closer "
                    "delivery monitoring."
                ),
                "contribution": round(
                    components["delay_rate"],
                    2,
                ),
                "severity": "medium",
            }
        )

    if defect_rate >= 0.10:
        factors.append(
            {
                "code": "high_defect_rate",
                "title": "High material-defect rate",
                "description": (
                    f"The supplier defect rate is {defect_rate:.1%}, "
                    "which may require additional incoming-quality "
                    "inspection."
                ),
                "contribution": round(
                    components["defect_rate"],
                    2,
                ),
                "severity": "high",
            }
        )
    elif defect_rate >= 0.04:
        factors.append(
            {
                "code": "moderate_defect_rate",
                "title": "Elevated material-defect rate",
                "description": (
                    f"The supplier defect rate is {defect_rate:.1%}, "
                    "above the preferred low-risk range."
                ),
                "contribution": round(
                    components["defect_rate"],
                    2,
                ),
                "severity": "medium",
            }
        )

    if cancellation_rate >= 0.08:
        factors.append(
            {
                "code": "high_cancellation_rate",
                "title": "High cancellation rate",
                "description": (
                    f"The supplier cancellation rate is "
                    f"{cancellation_rate:.1%}, indicating possible "
                    "capacity or fulfilment constraints."
                ),
                "contribution": round(
                    components["cancellation_rate"],
                    2,
                ),
                "severity": "high",
            }
        )
    elif cancellation_rate >= 0.03:
        factors.append(
            {
                "code": "moderate_cancellation_rate",
                "title": "Elevated cancellation rate",
                "description": (
                    f"The supplier cancellation rate is "
                    f"{cancellation_rate:.1%}."
                ),
                "contribution": round(
                    components["cancellation_rate"],
                    2,
                ),
                "severity": "medium",
            }
        )

    if lead_time_variability >= 6.0:
        factors.append(
            {
                "code": "high_lead_variability",
                "title": "Inconsistent lead times",
                "description": (
                    f"Lead time varies by approximately "
                    f"{lead_time_variability:.1f} days, reducing "
                    "delivery predictability."
                ),
                "contribution": round(
                    components["lead_time_variability"],
                    2,
                ),
                "severity": "high",
            }
        )
    elif lead_time_variability >= 3.0:
        factors.append(
            {
                "code": "moderate_lead_variability",
                "title": "Moderate lead-time variability",
                "description": (
                    f"Lead time varies by approximately "
                    f"{lead_time_variability:.1f} days."
                ),
                "contribution": round(
                    components["lead_time_variability"],
                    2,
                ),
                "severity": "medium",
            }
        )

    if completed_order_count < 20:
        factors.append(
            {
                "code": "low_completed_volume",
                "title": "Limited completed-order history",
                "description": (
                    f"Only {completed_order_count} completed orders "
                    "are available, so reliability estimates should "
                    "be interpreted cautiously."
                ),
                "contribution": 0.0,
                "severity": "medium",
            }
        )

    factors.sort(
        key=lambda factor: (
            factor["contribution"],
            factor["severity"] == "high",
        ),
        reverse=True,
    )

    return factors[:5]

def explain_delivery_prediction(
    historical_delay_rate: float,
    defect_rate: float,
    cancellation_rate: float,
    average_lead_days: float,
    lead_time_variability: float,
    average_order_quantity: float,
    order_quantity: int,
    expected_lead_days: int,
    shipping_distance_km: float,
    priority: str,
) -> list[dict[str, Any]]:
    """
    Generate business-readable reasons supporting a prediction.

    These rules support interpretation but are not exact causal
    explanations of individual Random Forest decisions.

    Args:
        historical_delay_rate: Supplier historical delay rate.
        defect_rate: Supplier defect rate.
        cancellation_rate: Supplier cancellation rate.
        average_lead_days: Supplier average historical lead time.
        lead_time_variability: Supplier lead-time variability.
        average_order_quantity: Supplier average order quantity.
        order_quantity: Proposed order quantity.
        expected_lead_days: Proposed expected lead time.
        shipping_distance_km: Proposed shipping distance.
        priority: Proposed order priority.

    Returns:
        Three to five major risk or protective factors.
    """
    factors: list[dict[str, Any]] = []

    quantity_ratio = (
        order_quantity
        / max(average_order_quantity, 1.0)
    )

    lead_ratio = (
        expected_lead_days
        / max(average_lead_days, 1.0)
    )

    if historical_delay_rate >= 0.25:
        factors.append(
            {
                "code": "high_historical_delay",
                "title": "High historical delay rate",
                "description": (
                    f"This supplier has a "
                    f"{historical_delay_rate:.1%} historical "
                    "delay rate."
                ),
                "severity": "high",
                "kind": "risk",
                "rank": 100,
            }
        )
    elif historical_delay_rate >= 0.10:
        factors.append(
            {
                "code": "moderate_historical_delay",
                "title": "Elevated historical delay rate",
                "description": (
                    f"The supplier's historical delay rate is "
                    f"{historical_delay_rate:.1%}."
                ),
                "severity": "medium",
                "kind": "risk",
                "rank": 72,
            }
        )
    else:
        factors.append(
            {
                "code": "low_historical_delay",
                "title": "Relatively stable delivery history",
                "description": (
                    f"The historical delay rate is comparatively "
                    f"low at {historical_delay_rate:.1%}."
                ),
                "severity": "low",
                "kind": "protective",
                "rank": 28,
            }
        )

    if lead_ratio < 0.70:
        factors.append(
            {
                "code": "severely_compressed_lead_time",
                "title": "Expected lead time is highly compressed",
                "description": (
                    f"The requested {expected_lead_days}-day lead "
                    f"time is substantially shorter than the "
                    f"supplier average of "
                    f"{average_lead_days:.1f} days."
                ),
                "severity": "high",
                "kind": "risk",
                "rank": 96,
            }
        )
    elif expected_lead_days < average_lead_days:
        factors.append(
            {
                "code": "compressed_lead_time",
                "title": "Expected lead time is below supplier average",
                "description": (
                    f"The requested lead time is "
                    f"{expected_lead_days} days compared with the "
                    f"historical average of "
                    f"{average_lead_days:.1f} days."
                ),
                "severity": "medium",
                "kind": "risk",
                "rank": 76,
            }
        )
    else:
        factors.append(
            {
                "code": "adequate_lead_time",
                "title": "Expected lead time includes reasonable capacity",
                "description": (
                    f"The requested {expected_lead_days}-day lead "
                    f"time is not shorter than the supplier's "
                    f"{average_lead_days:.1f}-day average."
                ),
                "severity": "low",
                "kind": "protective",
                "rank": 26,
            }
        )

    if quantity_ratio > 1.50:
        factors.append(
            {
                "code": "large_order_quantity",
                "title": "Order quantity is unusually large",
                "description": (
                    f"The proposed quantity is "
                    f"{quantity_ratio:.1f} times the supplier's "
                    "historical average order quantity."
                ),
                "severity": "high",
                "kind": "risk",
                "rank": 92,
            }
        )
    elif quantity_ratio > 1.20:
        factors.append(
            {
                "code": "elevated_order_quantity",
                "title": "Order quantity is above normal",
                "description": (
                    f"The proposed quantity is "
                    f"{quantity_ratio:.1f} times the supplier's "
                    "historical average."
                ),
                "severity": "medium",
                "kind": "risk",
                "rank": 67,
            }
        )
    else:
        factors.append(
            {
                "code": "typical_order_quantity",
                "title": "Order quantity is within the normal range",
                "description": (
                    "The proposed quantity is close to or below "
                    "the supplier's historical average."
                ),
                "severity": "low",
                "kind": "protective",
                "rank": 22,
            }
        )

    if defect_rate >= 0.10:
        factors.append(
            {
                "code": "high_defect_exposure",
                "title": "High historical defect exposure",
                "description": (
                    f"The supplier's defect rate is "
                    f"{defect_rate:.1%}."
                ),
                "severity": "high",
                "kind": "risk",
                "rank": 86,
            }
        )
    elif defect_rate >= 0.04:
        factors.append(
            {
                "code": "moderate_defect_exposure",
                "title": "Elevated historical defect exposure",
                "description": (
                    f"The supplier defect rate is "
                    f"{defect_rate:.1%}."
                ),
                "severity": "medium",
                "kind": "risk",
                "rank": 57,
            }
        )

    if cancellation_rate >= 0.08:
        factors.append(
            {
                "code": "high_cancellation_exposure",
                "title": "High historical cancellation rate",
                "description": (
                    f"The supplier cancellation rate is "
                    f"{cancellation_rate:.1%}."
                ),
                "severity": "high",
                "kind": "risk",
                "rank": 82,
            }
        )
    elif cancellation_rate >= 0.03:
        factors.append(
            {
                "code": "moderate_cancellation_exposure",
                "title": "Elevated cancellation exposure",
                "description": (
                    f"The supplier cancellation rate is "
                    f"{cancellation_rate:.1%}."
                ),
                "severity": "medium",
                "kind": "risk",
                "rank": 54,
            }
        )

    if lead_time_variability >= 6.0:
        factors.append(
            {
                "code": "high_lead_variability",
                "title": "Inconsistent historical lead times",
                "description": (
                    f"Historical lead time varies by approximately "
                    f"{lead_time_variability:.1f} days."
                ),
                "severity": "high",
                "kind": "risk",
                "rank": 79,
            }
        )
    elif lead_time_variability >= 3.0:
        factors.append(
            {
                "code": "moderate_lead_variability",
                "title": "Moderate lead-time variability",
                "description": (
                    f"Historical lead time varies by approximately "
                    f"{lead_time_variability:.1f} days."
                ),
                "severity": "medium",
                "kind": "risk",
                "rank": 49,
            }
        )

    if priority == "Critical":
        factors.append(
            {
                "code": "critical_priority",
                "title": "Critical order has limited delivery tolerance",
                "description": (
                    "A critical-priority order provides little "
                    "operational tolerance for delay."
                ),
                "severity": "high",
                "kind": "risk",
                "rank": 70,
            }
        )
    elif priority == "High":
        factors.append(
            {
                "code": "high_priority",
                "title": "High-priority delivery requirement",
                "description": (
                    "A high-priority order requires closer "
                    "shipment monitoring."
                ),
                "severity": "medium",
                "kind": "risk",
                "rank": 43,
            }
        )

    if shipping_distance_km >= 8_000:
        factors.append(
            {
                "code": "long_shipping_distance",
                "title": "Long shipping distance",
                "description": (
                    f"The proposed shipping distance is "
                    f"{shipping_distance_km:,.0f} km, increasing "
                    "logistics exposure."
                ),
                "severity": "high",
                "kind": "risk",
                "rank": 64,
            }
        )
    elif shipping_distance_km >= 5_000:
        factors.append(
            {
                "code": "moderate_shipping_distance",
                "title": "Extended shipping distance",
                "description": (
                    f"The proposed shipping distance is "
                    f"{shipping_distance_km:,.0f} km."
                ),
                "severity": "medium",
                "kind": "risk",
                "rank": 41,
            }
        )

    risk_factors = sorted(
        (
            factor
            for factor in factors
            if factor["kind"] == "risk"
        ),
        key=lambda factor: factor["rank"],
        reverse=True,
    )

    protective_factors = sorted(
        (
            factor
            for factor in factors
            if factor["kind"] == "protective"
        ),
        key=lambda factor: factor["rank"],
        reverse=True,
    )

    selected_factors = risk_factors[:5]

    if len(selected_factors) < 3:
        selected_factors.extend(
            protective_factors[
                : 3 - len(selected_factors)
            ]
        )

    return selected_factors[:5]