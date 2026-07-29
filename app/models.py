"""Relational database models for SupplyGuard AI."""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class Supplier(db.Model):
    """Supplier performance and historical-risk information."""

    __tablename__ = "suppliers"

    __table_args__ = (
        Index(
            "ix_suppliers_risk_category",
            "risk_category",
        ),
        Index(
            "ix_suppliers_region",
            "region",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    supplier_code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        unique=True,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        unique=True,
    )

    region: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    country: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
    )

    historical_delay_rate: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    defect_rate: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    cancellation_rate: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    average_lead_days: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    lead_time_variability: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    average_order_quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    risk_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    risk_category: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )

    purchase_orders: Mapped[list["PurchaseOrder"]] = relationship(
        back_populates="supplier",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        """Return a useful debugging representation."""
        return (
            f"<Supplier id={self.id} "
            f"code={self.supplier_code!r} "
            f"risk={self.risk_category!r}>"
        )


class PurchaseOrder(db.Model):
    """Purchase-order history and completed-delivery outcomes."""

    __tablename__ = "purchase_orders"

    __table_args__ = (
        Index(
            "ix_purchase_orders_supplier_id",
            "supplier_id",
        ),
        Index(
            "ix_purchase_orders_status",
            "status",
        ),
        Index(
            "ix_purchase_orders_order_date",
            "order_date",
        ),
        Index(
            "ix_purchase_orders_priority",
            "priority",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    order_code: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        unique=True,
    )

    supplier_id: Mapped[int] = mapped_column(
        ForeignKey(
            "suppliers.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )

    product_category: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    order_quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    order_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    expected_delivery_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    actual_delivery_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )

    expected_lead_days: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    actual_lead_days: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )

    shipping_distance_km: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    priority: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    is_delayed: Mapped[Optional[bool]] = mapped_column(
        Boolean,
        nullable=True,
    )

    delay_days: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )

    had_quality_issue: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    was_cancelled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    predicted_delay_probability: Mapped[
        Optional[float]
    ] = mapped_column(
        Float,
        nullable=True,
    )

    supplier: Mapped[Supplier] = relationship(
        back_populates="purchase_orders",
    )

    def __repr__(self) -> str:
        """Return a useful debugging representation."""
        return (
            f"<PurchaseOrder id={self.id} "
            f"code={self.order_code!r} "
            f"status={self.status!r}>"
        )
