"""Supplier query and analytics service for SupplyGuard AI."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from statistics import mean
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import PurchaseOrder, Supplier
from app.services.explanation_service import (
    explain_supplier_risk,
)
from app.services.recommendation_service import (
    get_supplier_recommendation,
)


VALID_SORT_OPTIONS = {
    "risk_desc",
    "risk_asc",
    "on_time_desc",
    "on_time_asc",
    "orders_desc",
    "orders_asc",
}


def _build_supplier_summary(
    supplier: Supplier,
) -> dict[str, Any]:
    """
    Build supplier-list metrics from related purchase orders.

    Args:
        supplier: Supplier with purchase orders loaded.

    Returns:
        Supplier summary record.
    """
    all_orders = list(supplier.purchase_orders)

    completed_orders = [
        order
        for order in all_orders
        if (
            order.status == "Completed"
            and order.is_delayed is not None
        )
    ]

    delayed_orders = [
        order
        for order in completed_orders
        if order.is_delayed is True
    ]

    completed_count = len(completed_orders)
    delayed_count = len(delayed_orders)
    on_time_count = completed_count - delayed_count

    on_time_rate = (
        on_time_count / completed_count * 100.0
        if completed_count
        else 0.0
    )

    delay_rate = (
        delayed_count / completed_count * 100.0
        if completed_count
        else 0.0
    )

    return {
        "id": supplier.id,
        "supplier_code": supplier.supplier_code,
        "name": supplier.name,
        "region": supplier.region,
        "country": supplier.country,
        "total_orders": len(all_orders),
        "completed_orders": completed_count,
        "on_time_delivery_rate": round(
            on_time_rate,
            2,
        ),
        "delay_rate": round(
            delay_rate,
            2,
        ),
        "defect_rate": round(
            supplier.defect_rate * 100.0,
            2,
        ),
        "cancellation_rate": round(
            supplier.cancellation_rate * 100.0,
            2,
        ),
        "average_lead_days": round(
            supplier.average_lead_days,
            2,
        ),
        "risk_score": round(
            supplier.risk_score,
            2,
        ),
        "risk_category": supplier.risk_category,
    }


def get_supplier_filter_options() -> dict[str, list[str]]:
    """
    Return filter values available in the supplier dataset.

    Returns:
        Region and risk-category filter options.
    """
    regions = list(
        db.session.scalars(
            select(Supplier.region)
            .distinct()
            .order_by(Supplier.region.asc())
        )
    )

    return {
        "regions": regions,
        "risk_categories": [
            "Low Risk",
            "Medium Risk",
            "High Risk",
        ],
    }


def get_suppliers(
    name_query: str = "",
    region: str = "",
    risk_category: str = "",
    sort_by: str = "risk_desc",
) -> list[dict[str, Any]]:
    """
    Retrieve filtered and sorted supplier summaries.

    Args:
        name_query: Partial supplier-name search.
        region: Exact supplier-region filter.
        risk_category: Exact historical-risk category.
        sort_by: Supported sorting option.

    Returns:
        Supplier summary records.
    """
    statement = (
        select(Supplier)
        .options(
            selectinload(Supplier.purchase_orders)
        )
    )

    if name_query:
        statement = statement.where(
            Supplier.name.ilike(
                f"%{name_query.strip()}%"
            )
        )

    if region:
        statement = statement.where(
            Supplier.region == region
        )

    if risk_category:
        statement = statement.where(
            Supplier.risk_category == risk_category
        )

    statement = statement.order_by(
        Supplier.name.asc()
    )

    suppliers = list(
        db.session.scalars(statement)
    )

    summaries = [
        _build_supplier_summary(supplier)
        for supplier in suppliers
    ]

    if sort_by not in VALID_SORT_OPTIONS:
        sort_by = "risk_desc"

    if sort_by == "risk_asc":
        summaries.sort(
            key=lambda item: (
                item["risk_score"],
                item["name"],
            )
        )
    elif sort_by == "on_time_desc":
        summaries.sort(
            key=lambda item: (
                -item["on_time_delivery_rate"],
                item["name"],
            )
        )
    elif sort_by == "on_time_asc":
        summaries.sort(
            key=lambda item: (
                item["on_time_delivery_rate"],
                item["name"],
            )
        )
    elif sort_by == "orders_desc":
        summaries.sort(
            key=lambda item: (
                -item["total_orders"],
                item["name"],
            )
        )
    elif sort_by == "orders_asc":
        summaries.sort(
            key=lambda item: (
                item["total_orders"],
                item["name"],
            )
        )
    else:
        summaries.sort(
            key=lambda item: (
                -item["risk_score"],
                item["name"],
            )
        )

    return summaries


def _build_monthly_delivery_trend(
    purchase_orders: list[PurchaseOrder],
) -> dict[str, list[Any]]:
    """
    Calculate monthly supplier on-time delivery performance.

    Args:
        purchase_orders: Supplier purchase orders.

    Returns:
        Chart labels, on-time rates, and completed-order counts.
    """
    monthly_counts: dict[str, dict[str, int]] = defaultdict(
        lambda: {
            "completed": 0,
            "on_time": 0,
        }
    )

    for order in purchase_orders:
        if (
            order.status != "Completed"
            or order.actual_delivery_date is None
            or order.is_delayed is None
        ):
            continue

        month_key = order.actual_delivery_date.strftime(
            "%Y-%m"
        )

        monthly_counts[month_key]["completed"] += 1

        if order.is_delayed is False:
            monthly_counts[month_key]["on_time"] += 1

    sorted_months = sorted(monthly_counts)

    labels: list[str] = []
    rates: list[float] = []
    completed_counts: list[int] = []

    for month_key in sorted_months:
        completed_count = monthly_counts[
            month_key
        ]["completed"]

        on_time_count = monthly_counts[
            month_key
        ]["on_time"]

        labels.append(
            datetime.strptime(
                month_key,
                "%Y-%m",
            ).strftime("%b %Y")
        )

        rates.append(
            round(
                on_time_count
                / completed_count
                * 100.0,
                2,
            )
        )

        completed_counts.append(
            completed_count
        )

    return {
        "labels": labels,
        "values": rates,
        "completed_counts": completed_counts,
    }


def get_supplier_detail(
    supplier_id: int,
) -> dict[str, Any] | None:
    """
    Retrieve detailed analytics for one supplier.

    Args:
        supplier_id: Database supplier identifier.

    Returns:
        Supplier detail data, or None when not found.
    """
    supplier = db.session.scalar(
        select(Supplier)
        .options(
            selectinload(Supplier.purchase_orders)
        )
        .where(Supplier.id == supplier_id)
    )

    if supplier is None:
        return None

    all_orders = list(supplier.purchase_orders)

    completed_orders = [
        order
        for order in all_orders
        if (
            order.status == "Completed"
            and order.is_delayed is not None
        )
    ]

    delayed_orders = [
        order
        for order in completed_orders
        if order.is_delayed is True
    ]

    on_time_count = (
        len(completed_orders) - len(delayed_orders)
    )

    on_time_delivery_rate = (
        on_time_count
        / len(completed_orders)
        * 100.0
        if completed_orders
        else 0.0
    )

    average_delay_days = (
        mean(
            order.delay_days or 0
            for order in delayed_orders
        )
        if delayed_orders
        else 0.0
    )

    recent_orders = sorted(
        all_orders,
        key=lambda order: (
            order.order_date,
            order.id,
        ),
        reverse=True,
    )[:10]

    risk_factors = explain_supplier_risk(
        historical_delay_rate=(
            supplier.historical_delay_rate
        ),
        defect_rate=supplier.defect_rate,
        cancellation_rate=(
            supplier.cancellation_rate
        ),
        lead_time_variability=(
            supplier.lead_time_variability
        ),
        completed_order_count=len(
            completed_orders
        ),
    )

    recommendation = get_supplier_recommendation(
        risk_category=supplier.risk_category,
        risk_factor_codes=[
            factor["code"]
            for factor in risk_factors
        ],
    )

    return {
        "supplier": supplier,
        "metrics": {
            "total_orders": len(all_orders),
            "completed_orders": len(
                completed_orders
            ),
            "on_time_delivery_rate": round(
                on_time_delivery_rate,
                2,
            ),
            "average_delay_days": round(
                average_delay_days,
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
        },
        "recent_orders": recent_orders,
        "monthly_trend": (
            _build_monthly_delivery_trend(
                all_orders
            )
        ),
        "risk_factors": risk_factors,
        "recommendation": recommendation,
    }