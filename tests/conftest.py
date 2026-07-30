"""Shared pytest fixtures for SupplyGuard AI."""

from __future__ import annotations

from collections.abc import Generator

import pytest
from flask import Flask
from flask.testing import FlaskClient

from app import create_app
from app.extensions import db
from app.models import Supplier


@pytest.fixture()
def app() -> Generator[Flask, None, None]:
    """
    Create an application backed only by an in-memory test database.

    The fixture deliberately refuses to run when the testing
    configuration points to a persistent SQLite database.
    """
    test_app = create_app("testing")

    database_uri = str(
        test_app.config.get(
            "SQLALCHEMY_DATABASE_URI",
            "",
        )
    )

    if ":memory:" not in database_uri:
        raise RuntimeError(
            "Tests must use an in-memory SQLite database. "
            f"Current URI: {database_uri}"
        )

    test_app.config.update(
        TESTING=True,
        PROPAGATE_EXCEPTIONS=True,
    )

    with test_app.app_context():
        db.create_all()

        low_risk_supplier = Supplier(
            supplier_code="TEST-LOW-001",
            name="Reliable Test Components",
            region="India",
            country="India",
            historical_delay_rate=0.05,
            defect_rate=0.02,
            cancellation_rate=0.01,
            average_lead_days=14.0,
            lead_time_variability=1.5,
            average_order_quantity=1200,
            risk_score=12.50,
            risk_category="Low Risk",
        )

        medium_risk_supplier = Supplier(
            supplier_code="TEST-MED-001",
            name="Balanced Test Materials",
            region="Europe",
            country="Germany",
            historical_delay_rate=0.18,
            defect_rate=0.06,
            cancellation_rate=0.04,
            average_lead_days=18.0,
            lead_time_variability=4.5,
            average_order_quantity=1800,
            risk_score=44.00,
            risk_category="Medium Risk",
        )

        high_risk_supplier = Supplier(
            supplier_code="TEST-HIGH-001",
            name="Volatile Test Assemblies",
            region="East Asia",
            country="Taiwan",
            historical_delay_rate=0.42,
            defect_rate=0.14,
            cancellation_rate=0.11,
            average_lead_days=24.0,
            lead_time_variability=9.0,
            average_order_quantity=2200,
            risk_score=82.00,
            risk_category="High Risk",
        )

        db.session.add_all(
            [
                low_risk_supplier,
                medium_risk_supplier,
                high_risk_supplier,
            ]
        )

        db.session.commit()

        test_app.config["TEST_SUPPLIER_IDS"] = {
            "low": low_risk_supplier.id,
            "medium": medium_risk_supplier.id,
            "high": high_risk_supplier.id,
        }

    yield test_app

    with test_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app: Flask) -> FlaskClient:
    """Return the Flask test client."""
    return app.test_client()


@pytest.fixture()
def supplier_ids(
    app: Flask,
) -> dict[str, int]:
    """Return IDs of suppliers stored in the temporary database."""
    return dict(
        app.config["TEST_SUPPLIER_IDS"]
    )