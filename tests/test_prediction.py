"""Unit and integration tests for delivery-risk prediction."""

from __future__ import annotations

from pathlib import Path

import pytest
from flask import Flask
from sqlalchemy import func, select

import app.services.prediction_service as prediction_module
from app.extensions import db
from app.models import PurchaseOrder
from app.services.prediction_service import (
    PredictionServiceError,
    PredictionValidationError,
    clear_model_cache,
    load_prediction_model,
    predict_delivery_risk,
)


def _valid_form(
    supplier_id: int,
) -> dict[str, str]:
    """
    Return reusable valid prediction input.

    Args:
        supplier_id: Supplier stored in the temporary database.

    Returns:
        Valid prediction-form mapping.
    """
    return {
        "supplier_id": str(supplier_id),
        "product_category": "Testing Equipment",
        "order_quantity": "2500",
        "expected_lead_days": "14",
        "shipping_distance_km": "4500",
        "priority": "Normal",
    }


def test_valid_prediction_probability_is_bounded(
    app: Flask,
    supplier_ids: dict[str, int],
) -> None:
    """Prediction probability must remain between zero and one."""
    with app.app_context():
        result = predict_delivery_risk(
            _valid_form(
                supplier_ids["medium"]
            )
        )

    probability = result["delay_probability"]

    assert 0.0 <= probability <= 1.0
    assert 0.0 <= result["delay_probability_percent"] <= 100.0
    assert result["risk_level"] in {
        "Low",
        "Medium",
        "High",
    }
    assert result["predicted_status"] in {
        "Delayed",
        "On Time",
    }
    assert 3 <= len(result["reasons"]) <= 5


def test_invalid_supplier_is_rejected(
    app: Flask,
) -> None:
    """A supplier absent from the test database must be rejected."""
    with app.app_context():
        with pytest.raises(
            PredictionValidationError
        ) as exception_info:
            predict_delivery_risk(
                _valid_form(999999)
            )

    assert (
        "supplier_id"
        in exception_info.value.errors
    )


def test_prediction_does_not_store_order(
    app: Flask,
    supplier_ids: dict[str, int],
) -> None:
    """
    A hypothetical prediction must not become an actual order.
    """
    with app.app_context():
        count_before = db.session.scalar(
            select(func.count()).select_from(
                PurchaseOrder
            )
        )

        predict_delivery_risk(
            _valid_form(
                supplier_ids["high"]
            )
        )

        count_after = db.session.scalar(
            select(func.count()).select_from(
                PurchaseOrder
            )
        )

    assert count_before == 0
    assert count_after == 0


def test_prediction_model_is_cached() -> None:
    """Repeated loads should return the same cached model object."""
    clear_model_cache()

    first_model = load_prediction_model()
    second_model = load_prediction_model()

    cache_information = (
        load_prediction_model.cache_info()
    )

    assert first_model is second_model
    assert cache_information.hits >= 1
    assert cache_information.currsize == 1


def test_missing_model_is_handled(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """A missing joblib file should raise a service-level error."""
    clear_model_cache()

    missing_model_path = (
        tmp_path / "missing_delay_model.joblib"
    )

    monkeypatch.setattr(
        prediction_module,
        "MODEL_PATH",
        missing_model_path,
    )

    with pytest.raises(
        PredictionServiceError,
        match="unavailable",
    ):
        load_prediction_model()

    clear_model_cache()