"""Purchase-order query and filtering service for SupplyGuard AI."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import PurchaseOrder, Supplier


VALID_PRIORITIES = {
    "Low",
    "Normal",
    "High",
    "Critical",
}

VALID_STATUSES = {
    "Completed",
    "Pending",
    "Cancelled",
}

VALID_OUTCOMES = {
    "delayed",
    "on_time",
    "not_completed",
}

DEFAULT_PAGE_SIZE = 25
MAXIMUM_PAGE_SIZE = 100


def get_order_filter_options() -> dict[str, Any]:
    """
    Return valid filter values for the order-history page.

    Returns:
        Suppliers, product categories, priorities, statuses,
        and delivery-outcome options.
    """
    supplier_rows = db.session.execute(
        select(
            Supplier.id,
            Supplier.supplier_code,
            Supplier.name,
        ).order_by(
            Supplier.name.asc()
        )
    ).mappings()

    suppliers = [
        {
            "id": int(row["id"]),
            "supplier_code": row["supplier_code"],
            "name": row["name"],
        }
        for row in supplier_rows
    ]

    categories = list(
        db.session.scalars(
            select(
                PurchaseOrder.product_category
            )
            .distinct()
            .order_by(
                PurchaseOrder.product_category.asc()
            )
        )
    )

    return {
        "suppliers": suppliers,
        "product_categories": categories,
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


def _format_order_record(
    order: PurchaseOrder,
) -> dict[str, Any]:
    """
    Convert a purchase-order model into template-ready data.

    Args:
        order: Purchase-order database model.

    Returns:
        Formatted order dictionary.
    """
    if order.status == "Cancelled":
        delivery_outcome = "Cancelled"
        outcome_category = "cancelled"

    elif order.status == "Pending":
        delivery_outcome = "Pending"
        outcome_category = "pending"

    elif order.is_delayed is True:
        delivery_outcome = "Delayed"
        outcome_category = "delayed"

    elif order.is_delayed is False:
        delivery_outcome = "On Time"
        outcome_category = "on_time"

    else:
        delivery_outcome = "Not Available"
        outcome_category = "unknown"

    predicted_probability = (
        round(
            order.predicted_delay_probability * 100.0,
            2,
        )
        if order.predicted_delay_probability is not None
        else None
    )

    return {
        "id": order.id,
        "order_code": order.order_code,
        "supplier_id": order.supplier_id,
        "supplier_code": order.supplier.supplier_code,
        "supplier_name": order.supplier.name,
        "product_category": order.product_category,
        "order_quantity": order.order_quantity,
        "order_date": order.order_date,
        "expected_delivery_date": (
            order.expected_delivery_date
        ),
        "actual_delivery_date": (
            order.actual_delivery_date
        ),
        "expected_lead_days": (
            order.expected_lead_days
        ),
        "actual_lead_days": order.actual_lead_days,
        "shipping_distance_km": (
            order.shipping_distance_km
        ),
        "priority": order.priority,
        "status": order.status,
        "is_delayed": order.is_delayed,
        "delay_days": order.delay_days,
        "delivery_outcome": delivery_outcome,
        "outcome_category": outcome_category,
        "predicted_delay_probability": (
            predicted_probability
        ),
    }


def get_orders(
    supplier_id: int | None = None,
    product_category: str = "",
    priority: str = "",
    status: str = "",
    outcome: str = "",
    page: int = 1,
    per_page: int = DEFAULT_PAGE_SIZE,
) -> dict[str, Any]:
    """
    Retrieve filtered and paginated purchase-order history.

    Args:
        supplier_id: Optional exact supplier ID.
        product_category: Optional exact product-category filter.
        priority: Optional order-priority filter.
        status: Optional operational-status filter.
        outcome: Optional delayed, on-time, or incomplete filter.
        page: Requested result page.
        per_page: Number of records per page.

    Returns:
        Formatted purchase orders and pagination metadata.
    """
    page = max(int(page), 1)

    per_page = max(
        1,
        min(
            int(per_page),
            MAXIMUM_PAGE_SIZE,
        ),
    )

    statement = (
        select(PurchaseOrder)
        .options(
            joinedload(PurchaseOrder.supplier)
        )
    )

    if supplier_id is not None:
        statement = statement.where(
            PurchaseOrder.supplier_id
            == supplier_id
        )

    if product_category:
        statement = statement.where(
            PurchaseOrder.product_category
            == product_category
        )

    if priority in VALID_PRIORITIES:
        statement = statement.where(
            PurchaseOrder.priority == priority
        )

    if status in VALID_STATUSES:
        statement = statement.where(
            PurchaseOrder.status == status
        )

    if outcome == "delayed":
        statement = statement.where(
            PurchaseOrder.status == "Completed",
            PurchaseOrder.is_delayed.is_(True),
        )

    elif outcome == "on_time":
        statement = statement.where(
            PurchaseOrder.status == "Completed",
            PurchaseOrder.is_delayed.is_(False),
        )

    elif outcome == "not_completed":
        statement = statement.where(
            PurchaseOrder.status.in_(
                [
                    "Pending",
                    "Cancelled",
                ]
            )
        )

    statement = statement.order_by(
        PurchaseOrder.order_date.desc(),
        PurchaseOrder.id.desc(),
    )

    pagination = db.paginate(
        statement,
        page=page,
        per_page=per_page,
        error_out=False,
    )

    formatted_orders = [
        _format_order_record(order)
        for order in pagination.items
    ]

    return {
        "orders": formatted_orders,
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "pages": pagination.pages,
            "total": pagination.total,
            "has_prev": pagination.has_prev,
            "has_next": pagination.has_next,
            "prev_num": pagination.prev_num,
            "next_num": pagination.next_num,
        },
    }