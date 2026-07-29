"""Explainable supplier-risk scoring service."""

from __future__ import annotations

from typing import Final


RISK_WEIGHTS: Final[dict[str, float]] = {
    "delay_rate": 40.0,
    "defect_rate": 25.0,
    "cancellation_rate": 20.0,
    "lead_time_variability": 15.0,
}

# Domain reference values used to normalize each risk metric.
#
# A value equal to or above its cap receives the maximum weighted
# contribution for that component. Values are clipped to prevent the
# final score from exceeding 100.
NORMALIZATION_CAPS: Final[dict[str, float]] = {
    "delay_rate": 0.50,
    "defect_rate": 0.18,
    "cancellation_rate": 0.15,
    "lead_time_variability": 12.0,
}


def _validate_rate(name: str, value: float) -> None:
    """
    Validate a percentage-like value represented as a decimal.

    Args:
        name: Human-readable metric name.
        value: Decimal value expected between 0 and 1.

    Raises:
        ValueError: If the value falls outside the valid range.
    """
    if not 0.0 <= value <= 1.0:
        raise ValueError(
            f"{name} must be between 0 and 1. Received: {value}"
        )


def _normalize(value: float, upper_reference: float) -> float:
    """
    Normalize and clip a non-negative value to the range 0–1.

    Args:
        value: Raw metric value.
        upper_reference: Value treated as the maximum risk reference.

    Returns:
        Normalized value between 0 and 1.

    Raises:
        ValueError: If the value is negative or the reference is invalid.
    """
    if value < 0:
        raise ValueError(
            f"Risk metric cannot be negative. Received: {value}"
        )

    if upper_reference <= 0:
        raise ValueError(
            "Normalization reference must be greater than zero."
        )

    return min(value / upper_reference, 1.0)


def calculate_risk_components(
    historical_delay_rate: float,
    defect_rate: float,
    cancellation_rate: float,
    lead_time_variability: float,
) -> dict[str, float]:
    """
    Calculate each weighted component of the supplier-risk score.

    The returned values are points on the final 0–100 scale:

    - Delivery-delay contribution: maximum 40 points
    - Defect contribution: maximum 25 points
    - Cancellation contribution: maximum 20 points
    - Lead-time variability contribution: maximum 15 points

    Args:
        historical_delay_rate: Historical delayed-order rate as a decimal.
        defect_rate: Historical material-defect rate as a decimal.
        cancellation_rate: Historical cancellation rate as a decimal.
        lead_time_variability: Standard deviation-like lead-time variation
            measured in days.

    Returns:
        Dictionary containing the weighted risk contributions.

    Raises:
        ValueError: If an input is outside its valid domain.
    """
    _validate_rate(
        "Historical delay rate",
        historical_delay_rate,
    )
    _validate_rate(
        "Defect rate",
        defect_rate,
    )
    _validate_rate(
        "Cancellation rate",
        cancellation_rate,
    )

    if lead_time_variability < 0:
        raise ValueError(
            "Lead-time variability cannot be negative."
        )

    return {
        "delay_rate": (
            _normalize(
                historical_delay_rate,
                NORMALIZATION_CAPS["delay_rate"],
            )
            * RISK_WEIGHTS["delay_rate"]
        ),
        "defect_rate": (
            _normalize(
                defect_rate,
                NORMALIZATION_CAPS["defect_rate"],
            )
            * RISK_WEIGHTS["defect_rate"]
        ),
        "cancellation_rate": (
            _normalize(
                cancellation_rate,
                NORMALIZATION_CAPS["cancellation_rate"],
            )
            * RISK_WEIGHTS["cancellation_rate"]
        ),
        "lead_time_variability": (
            _normalize(
                lead_time_variability,
                NORMALIZATION_CAPS["lead_time_variability"],
            )
            * RISK_WEIGHTS["lead_time_variability"]
        ),
    }


def calculate_risk_score(
    historical_delay_rate: float,
    defect_rate: float,
    cancellation_rate: float,
    lead_time_variability: float,
) -> float:
    """
    Calculate the explainable supplier-risk score from 0 to 100.

    Formula:

    Risk score =
        40% × normalized delay rate
        + 25% × normalized defect rate
        + 20% × normalized cancellation rate
        + 15% × normalized lead-time variability

    Returns:
        Risk score rounded to two decimal places.
    """
    components = calculate_risk_components(
        historical_delay_rate=historical_delay_rate,
        defect_rate=defect_rate,
        cancellation_rate=cancellation_rate,
        lead_time_variability=lead_time_variability,
    )

    score = sum(components.values())

    return round(max(0.0, min(score, 100.0)), 2)


def categorize_risk(risk_score: float) -> str:
    """
    Convert a numeric supplier-risk score into a business category.

    Categories:

    - 0 to below 30: Low Risk
    - 30 to below 60: Medium Risk
    - 60 to 100: High Risk

    Args:
        risk_score: Supplier-risk score on a 0–100 scale.

    Returns:
        Low Risk, Medium Risk, or High Risk.

    Raises:
        ValueError: If the score is outside 0–100.
    """
    if not 0.0 <= risk_score <= 100.0:
        raise ValueError(
            f"Risk score must be between 0 and 100. "
            f"Received: {risk_score}"
        )

    if risk_score < 30.0:
        return "Low Risk"

    if risk_score < 60.0:
        return "Medium Risk"

    return "High Risk"