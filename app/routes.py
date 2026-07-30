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

from app.services.order_service import (
    get_order_filter_options,
    get_orders,
)

from app.services.prediction_service import (
    PredictionServiceError,
    PredictionValidationError,
    get_prediction_form_options,
    predict_delivery_risk,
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

@main_blueprint.get("/orders")
def orders():
    """
    Display filterable purchase-order history.
    """
    supplier_id_value = request.args.get(
        "supplier_id",
        "",
    ).strip()

    supplier_id: int | None = None

    if supplier_id_value:
        try:
            supplier_id = int(
                supplier_id_value
            )
        except ValueError:
            supplier_id = None

    product_category = request.args.get(
        "product_category",
        "",
    ).strip()

    priority = request.args.get(
        "priority",
        "",
    ).strip()

    status = request.args.get(
        "status",
        "",
    ).strip()

    outcome = request.args.get(
        "outcome",
        "",
    ).strip()

    page = request.args.get(
        "page",
        default=1,
        type=int,
    )

    if page is None or page < 1:
        page = 1

    order_error: str | None = None

    try:
        order_data = get_orders(
            supplier_id=supplier_id,
            product_category=product_category,
            priority=priority,
            status=status,
            outcome=outcome,
            page=page,
        )

        filter_options = (
            get_order_filter_options()
        )

    except SQLAlchemyError:
        current_app.logger.exception(
            "Purchase-order history query failed."
        )

        order_data = {
            "orders": [],
            "pagination": {
                "page": 1,
                "per_page": 25,
                "pages": 0,
                "total": 0,
                "has_prev": False,
                "has_next": False,
                "prev_num": None,
                "next_num": None,
            },
        }

        filter_options = {
            "suppliers": [],
            "product_categories": [],
            "priorities": [
                "Low",
                "Normal",
                "High",
                "Critical",
            ],
            "statuses": [
                "Completed",
                "Pending",
                "Cancelled",
            ],
            "outcomes": [
                {
                    "value": "delayed",
                    "label": "Delayed",
                },
                {
                    "value": "on_time",
                    "label": "On time",
                },
                {
                    "value": "not_completed",
                    "label": "Pending or cancelled",
                },
            ],
        }

        order_error = (
            "Purchase-order data could not be loaded."
        )

    return render_template(
        "orders.html",
        orders=order_data["orders"],
        pagination=order_data["pagination"],
        filter_options=filter_options,
        selected_supplier_id=supplier_id_value,
        selected_product_category=product_category,
        selected_priority=priority,
        selected_status=status,
        selected_outcome=outcome,
        order_error=order_error,
    )

@main_blueprint.route(
    "/predict",
    methods=[
        "GET",
        "POST",
    ],
)
def predict():
    """
    Display and process the delivery-risk prediction form.
    """
    form_values = {
        "supplier_id": "",
        "product_category": "",
        "order_quantity": "",
        "expected_lead_days": "",
        "shipping_distance_km": "",
        "priority": "",
    }

    validation_errors: dict[str, str] = {}
    prediction_result = None
    prediction_error: str | None = None

    try:
        form_options = get_prediction_form_options()

    except SQLAlchemyError:
        current_app.logger.exception(
            "Prediction-form supplier query failed."
        )

        form_options = {
            "suppliers": [],
            "product_categories": [],
            "priorities": [],
        }

        prediction_error = (
            "Supplier information could not be loaded."
        )

    if request.method == "POST":
        form_values = {
            key: request.form.get(
                key,
                "",
            ).strip()
            for key in form_values
        }

        try:
            prediction_result = predict_delivery_risk(
                form_values
            )

        except PredictionValidationError as error:
            validation_errors = error.errors

        except PredictionServiceError:
            current_app.logger.exception(
                "Delivery-risk model prediction failed."
            )

            prediction_error = (
                "The delivery-risk model is currently unavailable. "
                "Please verify that model training completed successfully."
            )

        except SQLAlchemyError:
            current_app.logger.exception(
                "Prediction supplier lookup failed."
            )

            prediction_error = (
                "The selected supplier could not be loaded."
            )

    return render_template(
        "predict.html",
        form_options=form_options,
        form_values=form_values,
        validation_errors=validation_errors,
        prediction_result=prediction_result,
        prediction_error=prediction_error,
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

@main_blueprint.app_errorhandler(500)
def internal_server_error(error):
    """Render the custom HTTP 500 page."""
    current_app.logger.error(
        "Internal server error while serving %s.",
        request.path,
    )

    return (
        render_template(
            "500.html",
            error=error,
        ),
        500,
    )