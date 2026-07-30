"""Delivery-delay prediction service for SupplyGuard AI."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Final, Mapping

import joblib
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sqlalchemy import select

from app.extensions import db
from app.models import Supplier
from app.services.explanation_service import (
    explain_delivery_prediction,
)
from app.services.recommendation_service import (
    get_delivery_recommendation,
)


PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[2]

MODEL_PATH: Final[Path] = (
    PROJECT_ROOT / "ml" / "delay_model.joblib"
)

PRODUCT_CATEGORIES: Final[tuple[str, ...]] = (
    "Semiconductor Components",
    "Packaging Materials",
    "Testing Equipment",
    "Electronic Assemblies",
    "Industrial Raw Materials",
)

PRIORITIES: Final[tuple[str, ...]] = (
    "Low",
    "Normal",
    "High",
    "Critical",
)

MODEL_FEATURES: Final[tuple[str, ...]] = (
    "historical_delay_rate",
    "defect_rate",
    "cancellation_rate",
    "average_lead_days",
    "lead_time_variability",
    "average_order_quantity",
    "order_quantity",
    "expected_lead_days",
    "shipping_distance_km",
    "product_category",
    "priority",
    "region",
)


class PredictionValidationError(ValueError):
    """Raised when prediction-form data is invalid."""

    def __init__(
        self,
        errors: dict[str, str],
    ) -> None:
        """
        Initialize the validation exception.

        Args:
            errors: Mapping of form fields to validation messages.
        """
        super().__init__(
            "Prediction form contains invalid input."
        )

        self.errors = errors


class PredictionServiceError(RuntimeError):
    """Raised when model loading or inference fails."""


@lru_cache(maxsize=1)
def load_prediction_model() -> Pipeline:
    """
    Load and cache the complete scikit-learn model pipeline.

    The joblib file contains both preprocessing and the trained
    Random Forest classifier.

    Returns:
        Loaded scikit-learn Pipeline.

    Raises:
        PredictionServiceError:
            If the model is missing, unreadable, or invalid.
    """
    if not MODEL_PATH.exists():
        raise PredictionServiceError(
            "The trained delivery-delay model is unavailable."
        )

    try:
        model_pipeline = joblib.load(MODEL_PATH)

    except Exception as error:
        raise PredictionServiceError(
            "The delivery-delay model could not be loaded."
        ) from error

    if not hasattr(model_pipeline, "predict_proba"):
        raise PredictionServiceError(
            "The loaded model does not support probability prediction."
        )

    return model_pipeline


def clear_model_cache() -> None:
    """
    Clear the cached model.

    This is mainly useful for automated tests or intentional model
    replacement.
    """
    load_prediction_model.cache_clear()


def get_prediction_form_options() -> dict[str, Any]:
    """
    Return suppliers and valid form choices.

    Returns:
        Prediction-form supplier, category, and priority options.
    """
    supplier_rows = db.session.execute(
        select(
            Supplier.id,
            Supplier.supplier_code,
            Supplier.name,
            Supplier.region,
            Supplier.risk_score,
            Supplier.risk_category,
        ).order_by(
            Supplier.name.asc()
        )
    ).mappings()

    suppliers = [
        {
            "id": int(row["id"]),
            "supplier_code": row["supplier_code"],
            "name": row["name"],
            "region": row["region"],
            "risk_score": round(
                float(row["risk_score"]),
                2,
            ),
            "risk_category": row["risk_category"],
        }
        for row in supplier_rows
    ]

    return {
        "suppliers": suppliers,
        "product_categories": list(
            PRODUCT_CATEGORIES
        ),
        "priorities": list(PRIORITIES),
    }


def _parse_positive_integer(
    raw_value: str,
    field_name: str,
    label: str,
    errors: dict[str, str],
) -> int | None:
    """
    Parse a required positive integer form value.

    Args:
        raw_value: Submitted field value.
        field_name: Form field key.
        label: Human-readable field label.
        errors: Validation-error dictionary.

    Returns:
        Parsed integer or None.
    """
    if not raw_value.strip():
        errors[field_name] = (
            f"{label} is required."
        )
        return None

    try:
        parsed_value = int(raw_value)

    except ValueError:
        errors[field_name] = (
            f"{label} must be a whole number."
        )
        return None

    if parsed_value <= 0:
        errors[field_name] = (
            f"{label} must be greater than zero."
        )
        return None

    return parsed_value


def _parse_non_negative_float(
    raw_value: str,
    field_name: str,
    label: str,
    errors: dict[str, str],
) -> float | None:
    """
    Parse a required non-negative numeric field.

    Args:
        raw_value: Submitted field value.
        field_name: Form field key.
        label: Human-readable field label.
        errors: Validation-error dictionary.

    Returns:
        Parsed float or None.
    """
    if not raw_value.strip():
        errors[field_name] = (
            f"{label} is required."
        )
        return None

    try:
        parsed_value = float(raw_value)

    except ValueError:
        errors[field_name] = (
            f"{label} must be numeric."
        )
        return None

    if parsed_value < 0:
        errors[field_name] = (
            f"{label} cannot be negative."
        )
        return None

    return parsed_value


def validate_prediction_form(
    form_data: Mapping[str, str],
) -> dict[str, Any]:
    """
    Validate and normalize submitted prediction data.

    Args:
        form_data: Raw submitted form values.

    Returns:
        Cleaned prediction input.

    Raises:
        PredictionValidationError:
            If one or more fields are invalid.
    """
    errors: dict[str, str] = {}

    supplier_id_raw = str(
        form_data.get("supplier_id", "")
    ).strip()

    supplier_id = _parse_positive_integer(
        raw_value=supplier_id_raw,
        field_name="supplier_id",
        label="Supplier",
        errors=errors,
    )

    order_quantity = _parse_positive_integer(
        raw_value=str(
            form_data.get("order_quantity", "")
        ),
        field_name="order_quantity",
        label="Order quantity",
        errors=errors,
    )

    expected_lead_days = _parse_positive_integer(
        raw_value=str(
            form_data.get(
                "expected_lead_days",
                "",
            )
        ),
        field_name="expected_lead_days",
        label="Expected lead time",
        errors=errors,
    )

    shipping_distance_km = (
        _parse_non_negative_float(
            raw_value=str(
                form_data.get(
                    "shipping_distance_km",
                    "",
                )
            ),
            field_name="shipping_distance_km",
            label="Shipping distance",
            errors=errors,
        )
    )

    product_category = str(
        form_data.get(
            "product_category",
            "",
        )
    ).strip()

    if product_category not in PRODUCT_CATEGORIES:
        errors["product_category"] = (
            "Select a valid product category."
        )

    priority = str(
        form_data.get(
            "priority",
            "",
        )
    ).strip()

    if priority not in PRIORITIES:
        errors["priority"] = (
            "Select a valid order priority."
        )

    if (
        order_quantity is not None
        and order_quantity > 1_000_000
    ):
        errors["order_quantity"] = (
            "Order quantity is outside the supported MVP range."
        )

    if (
        expected_lead_days is not None
        and expected_lead_days > 365
    ):
        errors["expected_lead_days"] = (
            "Expected lead time cannot exceed 365 days."
        )

    if (
        shipping_distance_km is not None
        and shipping_distance_km > 100_000
    ):
        errors["shipping_distance_km"] = (
            "Shipping distance is outside the supported MVP range."
        )

    if errors:
        raise PredictionValidationError(errors)

    return {
        "supplier_id": supplier_id,
        "product_category": product_category,
        "order_quantity": order_quantity,
        "expected_lead_days": expected_lead_days,
        "shipping_distance_km": shipping_distance_km,
        "priority": priority,
    }


def _get_risk_level(
    delay_probability: float,
) -> str:
    """
    Convert prediction probability into delivery-risk level.

    Args:
        delay_probability: Probability between zero and one.

    Returns:
        Low, Medium, or High.
    """
    if delay_probability < 0.30:
        return "Low"

    if delay_probability < 0.60:
        return "Medium"

    return "High"


def _get_delayed_class_index(
    model_pipeline: Pipeline,
) -> int:
    """
    Find the probability-column index representing delayed class 1.

    Args:
        model_pipeline: Loaded scikit-learn pipeline.

    Returns:
        Index of delayed class.

    Raises:
        PredictionServiceError:
            If the fitted classifier does not contain class 1.
    """
    try:
        classifier = model_pipeline.named_steps[
            "classifier"
        ]

        classes = list(classifier.classes_)

        return classes.index(1)

    except (
        AttributeError,
        KeyError,
        ValueError,
    ) as error:
        raise PredictionServiceError(
            "The trained model does not contain the delayed class."
        ) from error


def predict_delivery_risk(
    form_data: Mapping[str, str],
) -> dict[str, Any]:
    """
    Predict delivery-delay risk for a hypothetical purchase order.

    Args:
        form_data: Submitted prediction-form values.

    Returns:
        Prediction, explanations, supplier context, and recommendations.

    Raises:
        PredictionValidationError:
            If submitted values are invalid.
        PredictionServiceError:
            If model inference fails.
    """
    cleaned_input = validate_prediction_form(
        form_data
    )

    supplier_id = int(
        cleaned_input["supplier_id"]
    )

    supplier = db.session.get(
        Supplier,
        supplier_id,
    )

    if supplier is None:
        raise PredictionValidationError(
            {
                "supplier_id": (
                    "The selected supplier does not exist."
                )
            }
        )

    model_input = pd.DataFrame(
        [
            {
                "historical_delay_rate": (
                    supplier.historical_delay_rate
                ),
                "defect_rate": supplier.defect_rate,
                "cancellation_rate": (
                    supplier.cancellation_rate
                ),
                "average_lead_days": (
                    supplier.average_lead_days
                ),
                "lead_time_variability": (
                    supplier.lead_time_variability
                ),
                "average_order_quantity": (
                    supplier.average_order_quantity
                ),
                "order_quantity": (
                    cleaned_input["order_quantity"]
                ),
                "expected_lead_days": (
                    cleaned_input[
                        "expected_lead_days"
                    ]
                ),
                "shipping_distance_km": (
                    cleaned_input[
                        "shipping_distance_km"
                    ]
                ),
                "product_category": (
                    cleaned_input[
                        "product_category"
                    ]
                ),
                "priority": cleaned_input["priority"],
                "region": supplier.region,
            }
        ],
        columns=list(MODEL_FEATURES),
    )

    try:
        model_pipeline = load_prediction_model()

        class_index = _get_delayed_class_index(
            model_pipeline
        )

        probability_matrix = (
            model_pipeline.predict_proba(
                model_input
            )
        )

        delay_probability = float(
            probability_matrix[0][class_index]
        )

    except PredictionServiceError:
        raise

    except Exception as error:
        raise PredictionServiceError(
            "The delivery-risk prediction could not be completed."
        ) from error

    if not np.isfinite(delay_probability):
        raise PredictionServiceError(
            "The model returned a non-finite probability."
        )

    if not 0.0 <= delay_probability <= 1.0:
        raise PredictionServiceError(
            "The model returned an invalid probability."
        )

    risk_level = _get_risk_level(
        delay_probability
    )

    predicted_status = (
        "Delayed"
        if delay_probability >= 0.50
        else "On Time"
    )

    reasons = explain_delivery_prediction(
        historical_delay_rate=(
            supplier.historical_delay_rate
        ),
        defect_rate=supplier.defect_rate,
        cancellation_rate=(
            supplier.cancellation_rate
        ),
        average_lead_days=(
            supplier.average_lead_days
        ),
        lead_time_variability=(
            supplier.lead_time_variability
        ),
        average_order_quantity=(
            supplier.average_order_quantity
        ),
        order_quantity=int(
            cleaned_input["order_quantity"]
        ),
        expected_lead_days=int(
            cleaned_input[
                "expected_lead_days"
            ]
        ),
        shipping_distance_km=float(
            cleaned_input[
                "shipping_distance_km"
            ]
        ),
        priority=str(
            cleaned_input["priority"]
        ),
    )

    recommendation = get_delivery_recommendation(
        risk_level=risk_level,
        reason_codes=[
            reason["code"]
            for reason in reasons
            if reason["kind"] == "risk"
        ],
    )

    return {
        "predicted_status": predicted_status,
        "delay_probability": round(
            delay_probability,
            6,
        ),
        "delay_probability_percent": round(
            delay_probability * 100.0,
            2,
        ),
        "risk_level": risk_level,
        "reasons": reasons,
        "recommendation": recommendation,
        "supplier": {
            "id": supplier.id,
            "supplier_code": supplier.supplier_code,
            "name": supplier.name,
            "region": supplier.region,
            "country": supplier.country,
            "risk_score": round(
                supplier.risk_score,
                2,
            ),
            "risk_category": supplier.risk_category,
            "historical_delay_rate": round(
                supplier.historical_delay_rate
                * 100.0,
                2,
            ),
            "defect_rate": round(
                supplier.defect_rate * 100.0,
                2,
            ),
            "cancellation_rate": round(
                supplier.cancellation_rate
                * 100.0,
                2,
            ),
            "average_lead_days": round(
                supplier.average_lead_days,
                2,
            ),
            "lead_time_variability": round(
                supplier.lead_time_variability,
                2,
            ),
            "average_order_quantity": (
                supplier.average_order_quantity
            ),
        },
        "order_input": cleaned_input,
        "explanation_disclaimer": (
            "The displayed reasons are transparent business-rule "
            "explanations supporting the model result. They are not "
            "exact causal explanations of the Random Forest prediction."
        ),
    }