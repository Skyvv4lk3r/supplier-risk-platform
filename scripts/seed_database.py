"""Create and seed the SupplyGuard AI SQLite database."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any, Final

import pandas as pd
from sqlalchemy import func, select


PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import PurchaseOrder, Supplier  # noqa: E402


SUPPLIERS_PATH: Final[Path] = (
    PROJECT_ROOT / "data" / "suppliers.csv"
)

PURCHASE_ORDERS_PATH: Final[Path] = (
    PROJECT_ROOT / "data" / "purchase_orders.csv"
)

EXPECTED_SUPPLIER_COUNT: Final[int] = 30
MINIMUM_ORDER_COUNT: Final[int] = 2000


def parse_arguments() -> argparse.Namespace:
    """
    Parse command-line arguments.

    Returns:
        Parsed command-line namespace.
    """
    parser = argparse.ArgumentParser(
        description=(
            "Create and seed the SupplyGuard AI SQLite database."
        )
    )

    parser.add_argument(
        "--reset",
        action="store_true",
        help=(
            "Drop existing tables and rebuild the database "
            "before seeding."
        ),
    )

    return parser.parse_args()


def parse_required_date(
    value: Any,
    field_name: str,
) -> date:
    """
    Convert a required CSV value to a Python date.

    Args:
        value: CSV field value.
        field_name: Field name used in validation errors.

    Returns:
        Parsed date.

    Raises:
        ValueError: If the value is missing or invalid.
    """
    if pd.isna(value) or not str(value).strip():
        raise ValueError(
            f"{field_name} cannot be empty."
        )

    return pd.to_datetime(
        value,
        errors="raise",
    ).date()


def parse_optional_date(
    value: Any,
) -> date | None:
    """
    Convert an optional CSV value to a Python date.

    Args:
        value: CSV field value.

    Returns:
        Parsed date or None.
    """
    if pd.isna(value) or not str(value).strip():
        return None

    return pd.to_datetime(
        value,
        errors="raise",
    ).date()


def parse_optional_integer(
    value: Any,
) -> int | None:
    """
    Convert an optional numeric CSV value to an integer.

    Args:
        value: CSV field value.

    Returns:
        Integer or None.
    """
    if pd.isna(value):
        return None

    return int(value)


def parse_optional_boolean(
    value: Any,
) -> bool | None:
    """
    Convert an optional 0/1 CSV value to a Boolean.

    Args:
        value: CSV field value.

    Returns:
        Boolean or None.
    """
    if pd.isna(value):
        return None

    integer_value = int(value)

    if integer_value not in {0, 1}:
        raise ValueError(
            f"Expected a Boolean 0/1 value, received {value}."
        )

    return bool(integer_value)


def parse_required_boolean(
    value: Any,
) -> bool:
    """
    Convert a required 0/1 CSV value to a Boolean.

    Args:
        value: CSV field value.

    Returns:
        Parsed Boolean.

    Raises:
        ValueError: If the value is missing or not 0/1.
    """
    parsed_value = parse_optional_boolean(value)

    if parsed_value is None:
        raise ValueError(
            "Required Boolean value cannot be empty."
        )

    return parsed_value


def load_source_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Load and validate the generated CSV datasets.

    Returns:
        Supplier and purchase-order DataFrames.

    Raises:
        FileNotFoundError: If a source CSV is unavailable.
        ValueError: If source counts do not meet requirements.
    """
    for source_path in (
        SUPPLIERS_PATH,
        PURCHASE_ORDERS_PATH,
    ):
        if not source_path.exists():
            raise FileNotFoundError(
                f"Required source file does not exist: "
                f"{source_path}"
            )

    suppliers = pd.read_csv(SUPPLIERS_PATH)
    purchase_orders = pd.read_csv(
        PURCHASE_ORDERS_PATH
    )

    if len(suppliers) != EXPECTED_SUPPLIER_COUNT:
        raise ValueError(
            f"Expected {EXPECTED_SUPPLIER_COUNT} suppliers, "
            f"found {len(suppliers)}."
        )

    if len(purchase_orders) < MINIMUM_ORDER_COUNT:
        raise ValueError(
            f"Expected at least {MINIMUM_ORDER_COUNT} "
            f"purchase orders, found {len(purchase_orders)}."
        )

    if suppliers["supplier_id"].duplicated().any():
        raise ValueError(
            "Supplier source contains duplicate IDs."
        )

    if purchase_orders["order_id"].duplicated().any():
        raise ValueError(
            "Purchase-order source contains duplicate IDs."
        )

    valid_supplier_ids = set(
        suppliers["supplier_id"]
        .astype(int)
        .tolist()
    )

    order_supplier_ids = set(
        purchase_orders["supplier_id"]
        .astype(int)
        .tolist()
    )

    invalid_supplier_ids = (
        order_supplier_ids - valid_supplier_ids
    )

    if invalid_supplier_ids:
        raise ValueError(
            "Purchase-order source contains invalid supplier "
            f"IDs: {sorted(invalid_supplier_ids)}"
        )

    return suppliers, purchase_orders


def build_supplier_models(
    suppliers: pd.DataFrame,
) -> list[Supplier]:
    """
    Convert supplier rows into SQLAlchemy model instances.

    Args:
        suppliers: Supplier source DataFrame.

    Returns:
        List of Supplier model objects.
    """
    supplier_models: list[Supplier] = []

    for row in suppliers.to_dict(orient="records"):
        created_at = pd.to_datetime(
            row["created_at"],
            errors="raise",
        ).to_pydatetime()

        supplier_models.append(
            Supplier(
                id=int(row["supplier_id"]),
                supplier_code=str(
                    row["supplier_code"]
                ),
                name=str(row["supplier_name"]),
                region=str(row["region"]),
                country=str(row["country"]),
                historical_delay_rate=float(
                    row["historical_delay_rate"]
                ),
                defect_rate=float(
                    row["defect_rate"]
                ),
                cancellation_rate=float(
                    row["cancellation_rate"]
                ),
                average_lead_days=float(
                    row["average_lead_days"]
                ),
                lead_time_variability=float(
                    row["lead_time_variability"]
                ),
                average_order_quantity=int(
                    row["average_order_quantity"]
                ),
                risk_score=float(
                    row["risk_score"]
                ),
                risk_category=str(
                    row["risk_category"]
                ),
                created_at=created_at,
            )
        )

    return supplier_models


def build_purchase_order_models(
    purchase_orders: pd.DataFrame,
) -> list[PurchaseOrder]:
    """
    Convert purchase-order rows into model instances.

    Args:
        purchase_orders: Purchase-order source DataFrame.

    Returns:
        List of PurchaseOrder model objects.
    """
    order_models: list[PurchaseOrder] = []

    for row in purchase_orders.to_dict(
        orient="records"
    ):
        order_models.append(
            PurchaseOrder(
                id=int(row["order_id"]),
                order_code=str(row["order_code"]),
                supplier_id=int(row["supplier_id"]),
                product_category=str(
                    row["product_category"]
                ),
                order_quantity=int(
                    row["order_quantity"]
                ),
                order_date=parse_required_date(
                    row["order_date"],
                    "order_date",
                ),
                expected_delivery_date=(
                    parse_required_date(
                        row["expected_delivery_date"],
                        "expected_delivery_date",
                    )
                ),
                actual_delivery_date=(
                    parse_optional_date(
                        row["actual_delivery_date"]
                    )
                ),
                expected_lead_days=int(
                    row["expected_lead_days"]
                ),
                actual_lead_days=(
                    parse_optional_integer(
                        row["actual_lead_days"]
                    )
                ),
                shipping_distance_km=int(
                    row["shipping_distance_km"]
                ),
                priority=str(row["priority"]),
                status=str(row["status"]),
                is_delayed=parse_optional_boolean(
                    row["is_delayed"]
                ),
                delay_days=parse_optional_integer(
                    row["delay_days"]
                ),
                had_quality_issue=(
                    parse_required_boolean(
                        row["had_quality_issue"]
                    )
                ),
                was_cancelled=(
                    parse_required_boolean(
                        row["was_cancelled"]
                    )
                ),
                predicted_delay_probability=None,
            )
        )

    return order_models


def count_rows(
    model_class: type[Supplier] | type[PurchaseOrder],
) -> int:
    """
    Count database rows for a model.

    Args:
        model_class: SQLAlchemy model being counted.

    Returns:
        Number of persisted records.
    """
    count_value = db.session.scalar(
        select(func.count())
        .select_from(model_class)
    )

    return int(count_value or 0)


def calculate_database_metrics() -> dict[str, float | int]:
    """
    Calculate required database aggregate values.

    Returns:
        Dictionary of supplier and purchase-order metrics.
    """
    total_suppliers = count_rows(Supplier)
    total_purchase_orders = count_rows(PurchaseOrder)

    high_risk_suppliers = int(
        db.session.scalar(
            select(func.count(Supplier.id))
            .where(
                Supplier.risk_category == "High Risk"
            )
        )
        or 0
    )

    completed_orders = int(
        db.session.scalar(
            select(func.count(PurchaseOrder.id))
            .where(
                PurchaseOrder.status == "Completed"
            )
        )
        or 0
    )

    delayed_orders = int(
        db.session.scalar(
            select(func.count(PurchaseOrder.id))
            .where(
                PurchaseOrder.status == "Completed",
                PurchaseOrder.is_delayed.is_(True),
            )
        )
        or 0
    )

    on_time_orders = int(
        db.session.scalar(
            select(func.count(PurchaseOrder.id))
            .where(
                PurchaseOrder.status == "Completed",
                PurchaseOrder.is_delayed.is_(False),
            )
        )
        or 0
    )

    on_time_delivery_rate = (
        (on_time_orders / completed_orders) * 100.0
        if completed_orders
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
        "completed_orders": completed_orders,
        "delayed_orders": delayed_orders,
        "on_time_orders": on_time_orders,
        "on_time_delivery_rate": (
            on_time_delivery_rate
        ),
        "average_supplier_risk_score": (
            average_supplier_risk_score
        ),
    }


def verify_seeded_database(
    expected_supplier_count: int,
    expected_order_count: int,
) -> dict[str, float | int]:
    """
    Verify counts and supplier-order relationship integrity.

    Args:
        expected_supplier_count: Expected number of suppliers.
        expected_order_count: Expected number of purchase orders.

    Returns:
        Calculated database metrics.

    Raises:
        RuntimeError: If stored counts do not match source data.
    """
    metrics = calculate_database_metrics()

    if (
        metrics["total_suppliers"]
        != expected_supplier_count
    ):
        raise RuntimeError(
            "Seeded supplier count does not match "
            "the source dataset."
        )

    if (
        metrics["total_purchase_orders"]
        != expected_order_count
    ):
        raise RuntimeError(
            "Seeded purchase-order count does not match "
            "the source dataset."
        )

    unmatched_order_count = int(
        db.session.scalar(
            select(func.count(PurchaseOrder.id))
            .outerjoin(Supplier)
            .where(Supplier.id.is_(None))
        )
        or 0
    )

    if unmatched_order_count:
        raise RuntimeError(
            f"Found {unmatched_order_count} purchase orders "
            "without a valid supplier."
        )

    supplier_with_orders = db.session.scalar(
        select(Supplier)
        .order_by(Supplier.id)
        .limit(1)
    )

    if supplier_with_orders is None:
        raise RuntimeError(
            "Unable to verify supplier relationship."
        )

    if not supplier_with_orders.purchase_orders:
        raise RuntimeError(
            "Supplier-to-purchase-order relationship "
            "did not return associated orders."
        )

    return metrics


def print_database_summary(
    metrics: dict[str, float | int],
) -> None:
    """
    Print required database aggregate results.

    Args:
        metrics: Calculated database metrics.
    """
    print("\n" + "=" * 72)
    print("SUPPLYGUARD AI — DATABASE SEEDING")
    print("=" * 72)

    print(
        f"Supplier count: "
        f"{metrics['total_suppliers']}"
    )

    print(
        f"Purchase-order count: "
        f"{metrics['total_purchase_orders']}"
    )

    print(
        f"High-risk supplier count: "
        f"{metrics['high_risk_suppliers']}"
    )

    print(
        f"Completed-order count: "
        f"{metrics['completed_orders']}"
    )

    print(
        f"Delayed-order count: "
        f"{metrics['delayed_orders']}"
    )

    print(
        f"On-time order count: "
        f"{metrics['on_time_orders']}"
    )

    print(
        "Overall on-time delivery rate: "
        f"{metrics['on_time_delivery_rate']:.2f}%"
    )

    print(
        "Average supplier-risk score: "
        f"{metrics['average_supplier_risk_score']:.2f}"
    )

    print(
        "Supplier-order relationship verified: True"
    )

    print("=" * 72)


def seed_database(
    reset_database: bool = False,
) -> None:
    """
    Create and seed the application database.

    Args:
        reset_database:
            Drop and recreate all tables before inserting data.

    Raises:
        RuntimeError:
            If data already exists and reset was not requested.
    """
    suppliers, purchase_orders = load_source_data()

    app = create_app("development")

    with app.app_context():
        if reset_database:
            print(
                "Reset requested: dropping existing tables."
            )
            db.drop_all()

        db.create_all()

        existing_supplier_count = count_rows(Supplier)
        existing_order_count = count_rows(PurchaseOrder)

        if (
            existing_supplier_count > 0
            or existing_order_count > 0
        ):
            raise RuntimeError(
                "Database already contains data. "
                "Seeding was stopped to prevent duplicates. "
                "Run `python scripts\\seed_database.py "
                "--reset` only when an intentional rebuild "
                "is required."
            )

        supplier_models = build_supplier_models(
            suppliers
        )

        order_models = build_purchase_order_models(
            purchase_orders
        )

        try:
            db.session.add_all(supplier_models)
            db.session.flush()

            db.session.add_all(order_models)
            db.session.commit()

        except Exception:
            db.session.rollback()
            raise

        metrics = verify_seeded_database(
            expected_supplier_count=len(suppliers),
            expected_order_count=len(
                purchase_orders
            ),
        )

        print_database_summary(metrics)

        print("\nDatabase seeded successfully.")
        print(
            f"Database URI: "
            f"{app.config['SQLALCHEMY_DATABASE_URI']}"
        )


def main() -> None:
    """Run database creation and seeding."""
    arguments = parse_arguments()

    seed_database(
        reset_database=arguments.reset
    )


if __name__ == "__main__":
    main()