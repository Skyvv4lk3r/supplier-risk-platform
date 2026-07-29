"""Dashboard analytics service for SupplyGuard AI."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import case, func, select

from app.extensions import db
from app.models import PurchaseOrder, Supplier


def _count_rows(model_class: type[Supplier] | type[PurchaseOrder]) -> int:
    """
    Count all rows for a SQLAlchemy model.

    Args:
        model_class: Model whose rows should be counted.

    Returns:
        Number of stored rows.
    """
    count_value = db.session.scalar(
        select(func.count()).select_from(model_class)
    )

    return int(count_value or 0)


def get_summary_metrics() -> dict[str, float | int]:
    """
    Calculate the six dashboard KPI values.

    Returns:
        Dashboard summary metrics.
    """
    total_suppliers = _count_rows(Supplier)
    total_purchase_orders = _count_rows(PurchaseOrder)

    high_risk_suppliers = int(
        db.session.scalar(
            select(func.count(Supplier.id)).where(
                Supplier.risk_category == "High Risk"
            )
        )
        or 0
    )

    delayed_purchase_orders = int(
        db.session.scalar(
            select(func.count(PurchaseOrder.id)).where(
                PurchaseOrder.status == "Completed",
                PurchaseOrder.is_delayed.is_(True),
            )
        )
        or 0
    )

    completed_purchase_orders = int(
        db.session.scalar(
            select(func.count(PurchaseOrder.id)).where(
                PurchaseOrder.status == "Completed"
            )
        )
        or 0
    )

    on_time_purchase_orders = int(
        db.session.scalar(
            select(func.count(PurchaseOrder.id)).where(
                PurchaseOrder.status == "Completed",
                PurchaseOrder.is_delayed.is_(False),
            )
        )
        or 0
    )

    on_time_delivery_rate = (
        on_time_purchase_orders / completed_purchase_orders * 100.0
        if completed_purchase_orders
        else 0.0
    )

    average_supplier_risk_score = float(
        db.session.scalar(
            select(func.avg(Supplier.risk_score))
        )
        or 0.0
    )

    return {
        "total_suppliers": total_suppliers,
        "total_purchase_orders": total_purchase_orders,
        "high_risk_suppliers": high_risk_suppliers,
        "delayed_purchase_orders": delayed_purchase_orders,
        "on_time_delivery_rate": round(
            on_time_delivery_rate,
            2,
        ),
        "average_supplier_risk_score": round(
            average_supplier_risk_score,
            2,
        ),
    }


def get_top_risk_suppliers(
    limit: int = 5,
) -> list[dict[str, Any]]:
    """
    Return suppliers with the highest historical risk scores.

    Args:
        limit: Maximum number of suppliers to return.

    Returns:
        Ranked supplier summary records.
    """
    rows = db.session.execute(
        select(
            Supplier.id,
            Supplier.supplier_code,
            Supplier.name,
            Supplier.region,
            Supplier.country,
            Supplier.risk_score,
            Supplier.risk_category,
        )
        .order_by(
            Supplier.risk_score.desc(),
            Supplier.name.asc(),
        )
        .limit(limit)
    ).mappings()

    return [
        {
            "id": int(row["id"]),
            "supplier_code": row["supplier_code"],
            "name": row["name"],
            "region": row["region"],
            "country": row["country"],
            "risk_score": round(
                float(row["risk_score"]),
                2,
            ),
            "risk_category": row["risk_category"],
        }
        for row in rows
    ]


def get_recent_delayed_orders(
    limit: int = 5,
) -> list[dict[str, Any]]:
    """
    Return the most recently delivered delayed orders.

    Args:
        limit: Maximum number of orders to return.

    Returns:
        Recent delayed-order records.
    """
    rows = db.session.execute(
        select(
            PurchaseOrder.id,
            PurchaseOrder.order_code,
            PurchaseOrder.product_category,
            PurchaseOrder.priority,
            PurchaseOrder.actual_delivery_date,
            PurchaseOrder.delay_days,
            Supplier.name.label("supplier_name"),
        )
        .join(
            Supplier,
            PurchaseOrder.supplier_id == Supplier.id,
        )
        .where(
            PurchaseOrder.status == "Completed",
            PurchaseOrder.is_delayed.is_(True),
        )
        .order_by(
            PurchaseOrder.actual_delivery_date.desc(),
            PurchaseOrder.id.desc(),
        )
        .limit(limit)
    ).mappings()

    delayed_orders: list[dict[str, Any]] = []

    for row in rows:
        actual_delivery_date = row[
            "actual_delivery_date"
        ]

        delayed_orders.append(
            {
                "id": int(row["id"]),
                "order_code": row["order_code"],
                "supplier_name": row["supplier_name"],
                "product_category": row[
                    "product_category"
                ],
                "priority": row["priority"],
                "actual_delivery_date": (
                    actual_delivery_date.strftime(
                        "%d %b %Y"
                    )
                    if actual_delivery_date
                    else "Not available"
                ),
                "delay_days": int(
                    row["delay_days"] or 0
                ),
            }
        )

    return delayed_orders


def get_risk_distribution() -> dict[str, list[Any]]:
    """
    Calculate supplier counts by historical-risk category.

    Returns:
        Chart labels and values.
    """
    raw_counts = {
        row.risk_category: int(row.supplier_count)
        for row in db.session.execute(
            select(
                Supplier.risk_category,
                func.count(Supplier.id).label(
                    "supplier_count"
                ),
            ).group_by(Supplier.risk_category)
        )
    }

    categories = [
        "Low Risk",
        "Medium Risk",
        "High Risk",
    ]

    return {
        "labels": categories,
        "values": [
            raw_counts.get(category, 0)
            for category in categories
        ],
    }


def get_order_status_distribution() -> dict[str, list[Any]]:
    """
    Calculate purchase-order counts by operational status.

    Returns:
        Chart labels and values.
    """
    raw_counts = {
        row.status: int(row.order_count)
        for row in db.session.execute(
            select(
                PurchaseOrder.status,
                func.count(PurchaseOrder.id).label(
                    "order_count"
                ),
            ).group_by(PurchaseOrder.status)
        )
    }

    statuses = [
        "Completed",
        "Pending",
        "Cancelled",
    ]

    return {
        "labels": statuses,
        "values": [
            raw_counts.get(status, 0)
            for status in statuses
        ],
    }


def get_monthly_on_time_trend() -> dict[str, list[Any]]:
    """
    Calculate monthly on-time delivery rates for completed orders.

    The month is based on actual delivery date, because the chart
    describes when delivery performance was realized.

    Returns:
        Chronological month labels and on-time percentages.
    """
    month_expression = func.strftime(
        "%Y-%m",
        PurchaseOrder.actual_delivery_date,
    )

    on_time_count_expression = func.sum(
        case(
            (
                PurchaseOrder.is_delayed.is_(False),
                1,
            ),
            else_=0,
        )
    )

    rows = db.session.execute(
        select(
            month_expression.label("delivery_month"),
            func.count(PurchaseOrder.id).label(
                "completed_count"
            ),
            on_time_count_expression.label(
                "on_time_count"
            ),
        )
        .where(
            PurchaseOrder.status == "Completed",
            PurchaseOrder.actual_delivery_date.is_not(
                None
            ),
        )
        .group_by(month_expression)
        .order_by(month_expression.asc())
    ).mappings()

    month_labels: list[str] = []
    on_time_rates: list[float] = []
    completed_counts: list[int] = []

    for row in rows:
        delivery_month = row["delivery_month"]

        if not delivery_month:
            continue

        completed_count = int(
            row["completed_count"] or 0
        )
        on_time_count = int(
            row["on_time_count"] or 0
        )

        on_time_rate = (
            on_time_count / completed_count * 100.0
            if completed_count
            else 0.0
        )

        month_labels.append(
            datetime.strptime(
                delivery_month,
                "%Y-%m",
            ).strftime("%b %Y")
        )

        on_time_rates.append(
            round(on_time_rate, 2)
        )

        completed_counts.append(
            completed_count
        )

    return {
        "labels": month_labels,
        "values": on_time_rates,
        "completed_counts": completed_counts,
    }


def get_dashboard_data() -> dict[str, Any]:
    """
    Build all data required by the executive dashboard.

    Returns:
        Dashboard metrics, tables, and chart datasets.
    """
    return {
        "summary": get_summary_metrics(),
        "top_risk_suppliers": (
            get_top_risk_suppliers()
        ),
        "recent_delayed_orders": (
            get_recent_delayed_orders()
        ),
        "chart_data": {
            "risk_distribution": (
                get_risk_distribution()
            ),
            "order_status_distribution": (
                get_order_status_distribution()
            ),
            "monthly_on_time_trend": (
                get_monthly_on_time_trend()
            ),
        },
    }


def get_empty_dashboard_data() -> dict[str, Any]:
    """
    Return safe fallback dashboard data after a query failure.

    Returns:
        Empty but template-compatible dashboard data.
    """
    return {
        "summary": {
            "total_suppliers": 0,
            "total_purchase_orders": 0,
            "high_risk_suppliers": 0,
            "delayed_purchase_orders": 0,
            "on_time_delivery_rate": 0.0,
            "average_supplier_risk_score": 0.0,
        },
        "top_risk_suppliers": [],
        "recent_delayed_orders": [],
        "chart_data": {
            "risk_distribution": {
                "labels": [
                    "Low Risk",
                    "Medium Risk",
                    "High Risk",
                ],
                "values": [0, 0, 0],
            },
            "order_status_distribution": {
                "labels": [
                    "Completed",
                    "Pending",
                    "Cancelled",
                ],
                "values": [0, 0, 0],
            },
            "monthly_on_time_trend": {
                "labels": [],
                "values": [],
                "completed_counts": [],
            },
        },
    }