"""Integration tests for SupplyGuard AI Flask routes."""

from __future__ import annotations

from flask import Flask
from flask.testing import FlaskClient


def test_testing_database_is_in_memory(
    app: Flask,
) -> None:
    """The test suite must never use the production database."""
    database_uri = str(
        app.config["SQLALCHEMY_DATABASE_URI"]
    )

    assert ":memory:" in database_uri
    assert "supplyguard.db" not in database_uri


def test_dashboard_route_returns_200(
    client: FlaskClient,
) -> None:
    """The dashboard should render with temporary data."""
    response = client.get("/")

    assert response.status_code == 200
    assert b"Supplier Risk Dashboard" in response.data


def test_supplier_list_route_returns_200(
    client: FlaskClient,
) -> None:
    """The supplier-list page should render successfully."""
    response = client.get("/suppliers")

    assert response.status_code == 200
    assert b"Supplier records" in response.data
    assert b"Reliable Test Components" in response.data


def test_valid_supplier_detail_returns_200(
    client: FlaskClient,
    supplier_ids: dict[str, int],
) -> None:
    """A stored supplier should have a detail page."""
    response = client.get(
        f"/suppliers/{supplier_ids['high']}"
    )

    assert response.status_code == 200
    assert b"Volatile Test Assemblies" in response.data
    assert b"PROCUREMENT RECOMMENDATION" in response.data


def test_invalid_supplier_returns_404(
    client: FlaskClient,
) -> None:
    """An unknown supplier ID should use the custom 404 page."""
    response = client.get("/suppliers/999999")

    assert response.status_code == 404
    assert b"Page or supplier not found" in response.data
    assert b"Traceback" not in response.data


def test_orders_route_returns_200(
    client: FlaskClient,
) -> None:
    """The order-history page should support an empty test dataset."""
    response = client.get("/orders")

    assert response.status_code == 200
    assert b"Purchase-Order History" in response.data
    assert b"No purchase orders match" in response.data


def test_prediction_get_returns_200(
    client: FlaskClient,
) -> None:
    """The delivery-risk prediction form should render."""
    response = client.get("/predict")

    assert response.status_code == 200
    assert b"Proposed purchase order" in response.data
    assert b"Predict delivery risk" in response.data


def test_valid_prediction_post_returns_result(
    client: FlaskClient,
    supplier_ids: dict[str, int],
) -> None:
    """A valid form submission should render a model result."""
    response = client.post(
        "/predict",
        data={
            "supplier_id": str(
                supplier_ids["high"]
            ),
            "product_category": "Testing Equipment",
            "order_quantity": "4400",
            "expected_lead_days": "10",
            "shipping_distance_km": "12000",
            "priority": "Critical",
        },
    )

    assert response.status_code == 200
    assert b"Delay probability" in response.data
    assert b"MODEL-PREDICTED ORDER RISK" in response.data
    assert b"Major supporting reasons" in response.data
    assert b"PROCUREMENT RECOMMENDATION" in response.data
    assert b"Traceback" not in response.data


def test_negative_quantity_is_rejected(
    client: FlaskClient,
    supplier_ids: dict[str, int],
) -> None:
    """Negative order quantity should produce a form error."""
    response = client.post(
        "/predict",
        data={
            "supplier_id": str(
                supplier_ids["low"]
            ),
            "product_category": "Packaging Materials",
            "order_quantity": "-50",
            "expected_lead_days": "20",
            "shipping_distance_km": "500",
            "priority": "Low",
        },
    )

    assert response.status_code == 200

    assert (
        b"Order quantity must be greater than zero"
        in response.data
    )

    assert b"MODEL-PREDICTED ORDER RISK" not in response.data
    assert b"Traceback" not in response.data