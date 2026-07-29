"""Web routes for SupplyGuard AI."""

from __future__ import annotations

from flask import (
    Blueprint,
    abort,
    current_app,
    render_template,
    request,
)
from sqlalchemy.exc import SQLAlchemyError

from app.services.dashboard_service import (
    get_dashboard_data,
    get_empty_dashboard_data,
)
from app.services.supplier_service import (
    get_supplier_detail,
    get_supplier_filter_options,
    get_suppliers,
)


main_blueprint = Blueprint(
    "main",
    __name__,
)


@main_blueprint.get("/")
def dashboard():
    """
    Display the executive supplier-risk dashboard.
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


@main_blueprint.get("/suppliers")
def suppliers():
    """
    Display searchable, filterable supplier analytics.
    """
    name_query = request.args.get(
        "name",
        "",
    ).strip()

    region = request.args.get(
        "region",
        "",
    ).strip()

    risk_category = request.args.get(
        "risk_category",
        "",
    ).strip()

    sort_by = request.args.get(
        "sort",
        "risk_desc",
    ).strip()

    supplier_error: str | None = None

    try:
        supplier_records = get_suppliers(
            name_query=name_query,
            region=region,
            risk_category=risk_category,
            sort_by=sort_by,
        )

        filter_options = (
            get_supplier_filter_options()
        )

    except SQLAlchemyError:
        current_app.logger.exception(
            "Supplier-list database query failed."
        )

        supplier_records = []

        filter_options = {
            "regions": [],
            "risk_categories": [
                "Low Risk",
                "Medium Risk",
                "High Risk",
            ],
        }

        supplier_error = (
            "Supplier data could not be loaded."
        )

    return render_template(
        "suppliers.html",
        suppliers=supplier_records,
        filter_options=filter_options,
        selected_name=name_query,
        selected_region=region,
        selected_risk_category=risk_category,
        selected_sort=sort_by,
        supplier_error=supplier_error,
    )


@main_blueprint.get(
    "/suppliers/<int:supplier_id>"
)
def supplier_detail(supplier_id: int):
    """
    Display detailed analytics for a supplier.
    """
    try:
        detail = get_supplier_detail(
            supplier_id
        )

    except SQLAlchemyError:
        current_app.logger.exception(
            "Supplier-detail query failed for ID %s.",
            supplier_id,
        )
        abort(500)

    if detail is None:
        abort(404)

    return render_template(
        "supplier_detail.html",
        detail=detail,
    )


@main_blueprint.app_errorhandler(404)
def page_not_found(error):
    """Render the custom HTTP 404 page."""
    current_app.logger.info(
        "Page not found: %s",
        request.path,
    )

    return (
        render_template(
            "404.html",
            error=error,
        ),
        404,
    )