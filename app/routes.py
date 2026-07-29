"""Web routes for SupplyGuard AI."""

from __future__ import annotations

from flask import (
    Blueprint,
    current_app,
    render_template,
)
from sqlalchemy.exc import SQLAlchemyError

from app.services.dashboard_service import (
    get_dashboard_data,
    get_empty_dashboard_data,
)


main_blueprint = Blueprint(
    "main",
    __name__,
)


@main_blueprint.get("/")
def dashboard():
    """
    Display the executive supplier-risk dashboard.

    Database aggregation and business logic are handled by the
    dashboard service rather than directly inside this route.
    """
    dashboard_error: str | None = None

    try:
        dashboard_data = get_dashboard_data()

    except SQLAlchemyError:
        current_app.logger.exception(
            "Dashboard database query failed."
        )

        dashboard_data = get_empty_dashboard_data()

        dashboard_error = (
            "Dashboard data could not be loaded. "
            "Please verify that the database has been seeded."
        )

    return render_template(
        "dashboard.html",
        app_name=current_app.config["APP_NAME"],
        synthetic_data_notice=current_app.config[
            "SYNTHETIC_DATA_NOTICE"
        ],
        dashboard_error=dashboard_error,
        **dashboard_data,
    )