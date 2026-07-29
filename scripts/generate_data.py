"""Generate reproducible synthetic supplier data for SupplyGuard AI."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import numpy as np
import pandas as pd


PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[1]

# Allow the script to import the app package when executed directly using:
# python scripts\generate_data.py
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.risk_service import (  # noqa: E402
    calculate_risk_score,
    categorize_risk,
)


RANDOM_SEED: Final[int] = 42
SUPPLIER_COUNT: Final[int] = 30

DATA_DIRECTORY: Final[Path] = PROJECT_ROOT / "data"
SUPPLIERS_OUTPUT_PATH: Final[Path] = DATA_DIRECTORY / "suppliers.csv"

PROFILE_COUNTS: Final[dict[str, int]] = {
    "Reliable": 12,
    "Average": 10,
    "High-Risk": 8,
}

REGION_COUNTS: Final[dict[str, int]] = {
    "India": 8,
    "East Asia": 8,
    "Europe": 7,
    "North America": 7,
}

COUNTRIES_BY_REGION: Final[dict[str, tuple[str, ...]]] = {
    "India": (
        "India",
    ),
    "East Asia": (
        "Japan",
        "South Korea",
        "Taiwan",
        "Singapore",
    ),
    "Europe": (
        "Germany",
        "Netherlands",
        "France",
        "Sweden",
        "Poland",
    ),
    "North America": (
        "United States",
        "Canada",
        "Mexico",
    ),
}

SUPPLIER_NAMES: Final[tuple[str, ...]] = (
    "Apex Semiconductor Supply",
    "Aranya Precision Components",
    "Atlas Industrial Materials",
    "Aurora Electronic Assemblies",
    "BluePeak Packaging Systems",
    "Cedar Ridge Components",
    "CoreLink Manufacturing",
    "Crescent Testing Solutions",
    "DeltaWave Electronics",
    "Evergreen Industrial Supply",
    "Formosa Component Works",
    "Frontier Packaging Group",
    "GlobalCircuit Materials",
    "Granite Peak Technologies",
    "Han River Electronics",
    "Helios Assembly Systems",
    "Kaveri Industrial Components",
    "Liberty Micro Devices",
    "Meridian Raw Materials",
    "Nordic Test Equipment",
    "Nova Precision Supply",
    "Orion Component Systems",
    "Pacific Circuit Partners",
    "Pioneer Industrial Technologies",
    "Rhine Valley Materials",
    "Sakura Micro Devices",
    "Sierra Testing Equipment",
    "Summit Electronic Supply",
    "Vector Assembly Solutions",
    "Zenith Packaging Materials",
)

SUPPLIER_COLUMNS: Final[tuple[str, ...]] = (
    "supplier_id",
    "supplier_code",
    "supplier_name",
    "region",
    "country",
    "supplier_profile",
    "historical_delay_rate",
    "defect_rate",
    "cancellation_rate",
    "average_lead_days",
    "lead_time_variability",
    "average_order_quantity",
    "risk_score",
    "risk_category",
    "created_at",
)


@dataclass(frozen=True)
class SupplierProfileConfig:
    """Generation ranges for a synthetic supplier profile."""

    delay_rate_range: tuple[float, float]
    defect_rate_range: tuple[float, float]
    cancellation_rate_range: tuple[float, float]
    average_lead_days_range: tuple[float, float]
    lead_time_variability_range: tuple[float, float]
    average_order_quantity_range: tuple[int, int]


PROFILE_CONFIGS: Final[dict[str, SupplierProfileConfig]] = {
    "Reliable": SupplierProfileConfig(
        delay_rate_range=(0.03, 0.12),
        defect_rate_range=(0.01, 0.05),
        cancellation_rate_range=(0.00, 0.03),
        average_lead_days_range=(7.0, 18.0),
        lead_time_variability_range=(0.8, 3.0),
        average_order_quantity_range=(500, 2500),
    ),
    "Average": SupplierProfileConfig(
        delay_rate_range=(0.08, 0.28),
        defect_rate_range=(0.025, 0.10),
        cancellation_rate_range=(0.01, 0.07),
        average_lead_days_range=(12.0, 30.0),
        lead_time_variability_range=(2.0, 6.5),
        average_order_quantity_range=(800, 4000),
    ),
    "High-Risk": SupplierProfileConfig(
        delay_rate_range=(0.20, 0.50),
        defect_rate_range=(0.06, 0.18),
        cancellation_rate_range=(0.04, 0.15),
        average_lead_days_range=(20.0, 45.0),
        lead_time_variability_range=(4.5, 12.0),
        average_order_quantity_range=(1000, 6000),
    ),
}
PURCHASE_ORDER_COUNT: Final[int] = 2000

PURCHASE_ORDERS_OUTPUT_PATH: Final[Path] = (
    DATA_DIRECTORY / "purchase_orders.csv"
)

ORDER_HISTORY_START: Final[pd.Timestamp] = pd.Timestamp(
    "2025-01-01"
)

ORDER_HISTORY_END: Final[pd.Timestamp] = pd.Timestamp(
    "2026-06-30"
)

PRODUCT_CATEGORIES: Final[tuple[str, ...]] = (
    "Semiconductor Components",
    "Packaging Materials",
    "Testing Equipment",
    "Electronic Assemblies",
    "Industrial Raw Materials",
)

PRIORITIES: Final[tuple[str, ...]] = (
    "Low",
    "Normal",
    "High",
    "Critical",
)

PRIORITY_PROBABILITIES: Final[tuple[float, ...]] = (
    0.15,
    0.55,
    0.22,
    0.08,
)

REGION_DISTANCE_RANGES: Final[
    dict[str, tuple[int, int]]
] = {
    "India": (100, 2500),
    "East Asia": (1800, 6500),
    "Europe": (3500, 9500),
    "North America": (7000, 15000),
}

CATEGORY_LEAD_ADJUSTMENTS: Final[dict[str, float]] = {
    "Semiconductor Components": 1.0,
    "Packaging Materials": -1.5,
    "Testing Equipment": 4.0,
    "Electronic Assemblies": 2.0,
    "Industrial Raw Materials": 1.5,
}

CATEGORY_QUANTITY_FACTORS: Final[dict[str, float]] = {
    "Semiconductor Components": 1.10,
    "Packaging Materials": 1.25,
    "Testing Equipment": 0.45,
    "Electronic Assemblies": 0.90,
    "Industrial Raw Materials": 1.30,
}

PRIORITY_LEAD_ADJUSTMENTS: Final[dict[str, float]] = {
    "Low": 2.0,
    "Normal": 0.0,
    "High": -1.5,
    "Critical": -3.0,
}

PRIORITY_DELAY_EFFECTS: Final[dict[str, float]] = {
    "Low": -0.03,
    "Normal": 0.00,
    "High": 0.04,
    "Critical": 0.08,
}

CATEGORY_DELAY_EFFECTS: Final[dict[str, float]] = {
    "Semiconductor Components": 0.015,
    "Packaging Materials": -0.015,
    "Testing Equipment": 0.030,
    "Electronic Assemblies": 0.020,
    "Industrial Raw Materials": 0.010,
}

PURCHASE_ORDER_COLUMNS: Final[tuple[str, ...]] = (
    "order_id",
    "order_code",
    "supplier_id",
    "product_category",
    "order_quantity",
    "order_date",
    "expected_delivery_date",
    "actual_delivery_date",
    "expected_lead_days",
    "actual_lead_days",
    "shipping_distance_km",
    "priority",
    "status",
    "is_delayed",
    "delay_days",
    "had_quality_issue",
    "was_cancelled",
)


def create_assignments(
    counts: dict[str, int],
    random_generator: np.random.Generator,
) -> list[str]:
    """
    Build and shuffle labels according to configured counts.

    Args:
        counts: Mapping of label names to required counts.
        random_generator: Seeded NumPy random generator.

    Returns:
        Shuffled list of labels.
    """
    assignments = [
        label
        for label, count in counts.items()
        for _ in range(count)
    ]

    random_generator.shuffle(assignments)

    return assignments


def sample_float(
    random_generator: np.random.Generator,
    value_range: tuple[float, float],
    decimal_places: int,
) -> float:
    """
    Sample and round a floating-point value.

    Args:
        random_generator: Seeded NumPy random generator.
        value_range: Lower and upper generation bounds.
        decimal_places: Number of decimal places to retain.

    Returns:
        Rounded sampled value.
    """
    lower_bound, upper_bound = value_range

    sampled_value = random_generator.uniform(
        lower_bound,
        upper_bound,
    )

    return round(float(sampled_value), decimal_places)


def generate_suppliers(
    seed: int = RANDOM_SEED,
) -> pd.DataFrame:
    """
    Generate exactly 30 reproducible synthetic suppliers.

    Args:
        seed: Random seed used for reproducible generation.

    Returns:
        Supplier DataFrame containing profile, location, performance,
        and explainable risk information.
    """
    random_generator = np.random.default_rng(seed)

    profile_assignments = create_assignments(
        PROFILE_COUNTS,
        random_generator,
    )

    region_assignments = create_assignments(
        REGION_COUNTS,
        random_generator,
    )

    supplier_records: list[dict[str, object]] = []

    # A fixed timestamp ensures that the CSV remains byte-identical
    # across repeated runs with the same random seed.
    created_at = "2025-01-01T00:00:00"

    for index in range(SUPPLIER_COUNT):
        supplier_id = index + 1
        supplier_profile = profile_assignments[index]
        region = region_assignments[index]

        profile_config = PROFILE_CONFIGS[supplier_profile]

        country = str(
            random_generator.choice(
                COUNTRIES_BY_REGION[region]
            )
        )

        historical_delay_rate = sample_float(
            random_generator,
            profile_config.delay_rate_range,
            decimal_places=4,
        )

        defect_rate = sample_float(
            random_generator,
            profile_config.defect_rate_range,
            decimal_places=4,
        )

        cancellation_rate = sample_float(
            random_generator,
            profile_config.cancellation_rate_range,
            decimal_places=4,
        )

        average_lead_days = sample_float(
            random_generator,
            profile_config.average_lead_days_range,
            decimal_places=2,
        )

        lead_time_variability = sample_float(
            random_generator,
            profile_config.lead_time_variability_range,
            decimal_places=2,
        )

        quantity_lower, quantity_upper = (
            profile_config.average_order_quantity_range
        )

        average_order_quantity = int(
            random_generator.integers(
                quantity_lower,
                quantity_upper + 1,
            )
        )

        risk_score = calculate_risk_score(
            historical_delay_rate=historical_delay_rate,
            defect_rate=defect_rate,
            cancellation_rate=cancellation_rate,
            lead_time_variability=lead_time_variability,
        )

        risk_category = categorize_risk(risk_score)

        supplier_records.append(
            {
                "supplier_id": supplier_id,
                "supplier_code": f"SUP-{supplier_id:03d}",
                "supplier_name": SUPPLIER_NAMES[index],
                "region": region,
                "country": country,
                "supplier_profile": supplier_profile,
                "historical_delay_rate": historical_delay_rate,
                "defect_rate": defect_rate,
                "cancellation_rate": cancellation_rate,
                "average_lead_days": average_lead_days,
                "lead_time_variability": lead_time_variability,
                "average_order_quantity": average_order_quantity,
                "risk_score": risk_score,
                "risk_category": risk_category,
                "created_at": created_at,
            }
        )

    suppliers = pd.DataFrame(
        supplier_records,
        columns=SUPPLIER_COLUMNS,
    )

    return suppliers


def validate_supplier_data(
    suppliers: pd.DataFrame,
) -> None:
    """
    Validate generated supplier data before saving it.

    Args:
        suppliers: Generated supplier DataFrame.

    Raises:
        ValueError: If any required validation fails.
    """
    missing_columns = set(SUPPLIER_COLUMNS) - set(
        suppliers.columns
    )

    if missing_columns:
        raise ValueError(
            "Supplier data is missing required columns: "
            f"{sorted(missing_columns)}"
        )

    if len(suppliers) != SUPPLIER_COUNT:
        raise ValueError(
            f"Expected {SUPPLIER_COUNT} suppliers, "
            f"but found {len(suppliers)}."
        )

    if suppliers["supplier_id"].duplicated().any():
        raise ValueError("Supplier IDs must be unique.")

    if suppliers["supplier_code"].duplicated().any():
        raise ValueError("Supplier codes must be unique.")

    if suppliers["supplier_name"].duplicated().any():
        raise ValueError("Supplier names must be unique.")

    if suppliers[list(SUPPLIER_COLUMNS)].isnull().any().any():
        null_counts = suppliers.isnull().sum()

        raise ValueError(
            "Required supplier values cannot be null. "
            f"Null counts: {null_counts.to_dict()}"
        )

    rate_columns = (
        "historical_delay_rate",
        "defect_rate",
        "cancellation_rate",
    )

    for column in rate_columns:
        if not suppliers[column].between(0.0, 1.0).all():
            raise ValueError(
                f"All values in {column} must be between 0 and 1."
            )

    if not suppliers["risk_score"].between(0.0, 100.0).all():
        raise ValueError(
            "Supplier risk scores must remain between 0 and 100."
        )

    if not (suppliers["average_lead_days"] > 0).all():
        raise ValueError(
            "Average lead days must be positive."
        )

    if not (suppliers["lead_time_variability"] >= 0).all():
        raise ValueError(
            "Lead-time variability cannot be negative."
        )

    if not (suppliers["average_order_quantity"] > 0).all():
        raise ValueError(
            "Average order quantity must be positive."
        )

    actual_profile_counts = (
        suppliers["supplier_profile"]
        .value_counts()
        .to_dict()
    )

    if actual_profile_counts != PROFILE_COUNTS:
        raise ValueError(
            "Supplier profile counts do not match the configured "
            f"counts. Expected {PROFILE_COUNTS}, "
            f"found {actual_profile_counts}."
        )

    actual_region_counts = (
        suppliers["region"]
        .value_counts()
        .to_dict()
    )

    if actual_region_counts != REGION_COUNTS:
        raise ValueError(
            "Supplier region counts do not match the configured "
            f"counts. Expected {REGION_COUNTS}, "
            f"found {actual_region_counts}."
        )

    required_risk_categories = {
        "Low Risk",
        "Medium Risk",
        "High Risk",
    }

    generated_risk_categories = set(
        suppliers["risk_category"].unique()
    )

    if generated_risk_categories != required_risk_categories:
        raise ValueError(
            "Generated suppliers must contain all three risk "
            "categories. Found: "
            f"{sorted(generated_risk_categories)}"
        )


def save_suppliers(
    suppliers: pd.DataFrame,
) -> None:
    """
    Save supplier data using deterministic CSV formatting.

    Args:
        suppliers: Validated supplier DataFrame.
    """
    DATA_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    suppliers.to_csv(
        SUPPLIERS_OUTPUT_PATH,
        index=False,
        encoding="utf-8",
        lineterminator="\n",
        float_format="%.4f",
    )


def print_supplier_summary(
    suppliers: pd.DataFrame,
) -> None:
    """
    Print useful validation and distribution statistics.

    Args:
        suppliers: Generated and validated supplier DataFrame.
    """
    print("\n" + "=" * 72)
    print("SUPPLYGUARD AI — SYNTHETIC SUPPLIER DATA")
    print("=" * 72)

    print(f"Random seed: {RANDOM_SEED}")
    print(f"Supplier count: {len(suppliers)}")
    print(
        "Unique supplier IDs: "
        f"{suppliers['supplier_id'].nunique()}"
    )
    print(
        "Unique supplier codes: "
        f"{suppliers['supplier_code'].nunique()}"
    )

    print("\nSupplier-profile distribution:")
    print(
        suppliers["supplier_profile"]
        .value_counts()
        .reindex(
            ["Reliable", "Average", "High-Risk"],
            fill_value=0,
        )
        .to_string()
    )

    print("\nRisk-category distribution:")
    print(
        suppliers["risk_category"]
        .value_counts()
        .reindex(
            ["Low Risk", "Medium Risk", "High Risk"],
            fill_value=0,
        )
        .to_string()
    )

    print("\nRegion distribution:")
    print(
        suppliers["region"]
        .value_counts()
        .reindex(
            ["India", "East Asia", "Europe", "North America"],
            fill_value=0,
        )
        .to_string()
    )

    print("\nRisk-score statistics:")
    print(
        suppliers["risk_score"]
        .describe()
        .round(2)
        .to_string()
    )

    print("\nRate statistics:")
    print(
        suppliers[
            [
                "historical_delay_rate",
                "defect_rate",
                "cancellation_rate",
            ]
        ]
        .agg(["min", "max", "mean"])
        .round(4)
        .to_string()
    )

    print("\nMissing values:")
    print(
        suppliers.isnull()
        .sum()
        .to_string()
    )

    print("\nOutput file:")
    print(SUPPLIERS_OUTPUT_PATH)

    print("=" * 72)

def generate_supplier_id_assignments(
    suppliers: pd.DataFrame,
    random_generator: np.random.Generator,
    order_count: int,
) -> np.ndarray:
    """
    Create supplier assignments for purchase orders.

    Every supplier receives at least one order. Remaining orders are
    distributed using reproducible supplier-usage weights.

    Args:
        suppliers: Generated supplier data.
        random_generator: Seeded NumPy random generator.
        order_count: Number of purchase orders to assign.

    Returns:
        Shuffled array of valid supplier IDs.
    """
    supplier_ids = (
        suppliers["supplier_id"]
        .astype(int)
        .to_numpy()
    )

    if order_count < len(supplier_ids):
        raise ValueError(
            "Order count cannot be smaller than supplier count."
        )

    usage_weights = random_generator.dirichlet(
        np.full(
            shape=len(supplier_ids),
            fill_value=3.0,
        )
    )

    remaining_count = order_count - len(supplier_ids)

    remaining_assignments = random_generator.choice(
        supplier_ids,
        size=remaining_count,
        replace=True,
        p=usage_weights,
    )

    assignments = np.concatenate(
        [
            supplier_ids,
            remaining_assignments,
        ]
    )

    random_generator.shuffle(assignments)

    return assignments.astype(int)


def generate_order_dates(
    random_generator: np.random.Generator,
    order_count: int,
) -> list[pd.Timestamp]:
    """
    Generate order dates over the fixed 18-month history window.

    Args:
        random_generator: Seeded NumPy random generator.
        order_count: Number of dates to create.

    Returns:
        List of reproducible pandas timestamps.
    """
    total_days = (
        ORDER_HISTORY_END - ORDER_HISTORY_START
    ).days

    offsets = random_generator.integers(
        low=0,
        high=total_days + 1,
        size=order_count,
    )

    return [
        ORDER_HISTORY_START + pd.Timedelta(days=int(offset))
        for offset in offsets
    ]


def calculate_delay_probability(
    supplier: pd.Series,
    order_quantity: int,
    expected_lead_days: int,
    shipping_distance_km: int,
    product_category: str,
    priority: str,
    random_generator: np.random.Generator,
) -> float:
    """
    Calculate the latent probability used to simulate delay outcomes.

    This value is used only to create realistic synthetic outcomes. It is
    not saved as an input feature or exposed as a trained-model result.

    Controlled randomness and overlapping behaviour prevent the target
    from becoming perfectly predictable.

    Args:
        supplier: Supplier performance record.
        order_quantity: Quantity requested in the order.
        expected_lead_days: Planned delivery lead time.
        shipping_distance_km: Approximate shipping distance.
        product_category: Synthetic product category.
        priority: Business priority of the purchase order.
        random_generator: Seeded NumPy random generator.

    Returns:
        Delay probability clipped between 2% and 85%.
    """
    historical_delay_rate = float(
        supplier["historical_delay_rate"]
    )
    defect_rate = float(supplier["defect_rate"])
    cancellation_rate = float(
        supplier["cancellation_rate"]
    )
    average_lead_days = float(
        supplier["average_lead_days"]
    )
    lead_time_variability = float(
        supplier["lead_time_variability"]
    )
    average_order_quantity = float(
        supplier["average_order_quantity"]
    )

    quantity_ratio = (
        order_quantity / max(average_order_quantity, 1.0)
    )

    quantity_pressure = min(
        max(quantity_ratio - 1.0, 0.0),
        2.0,
    )

    lead_time_pressure = max(
        (
            average_lead_days - expected_lead_days
        )
        / max(average_lead_days, 1.0),
        0.0,
    )

    distance_pressure = min(
        max(
            (shipping_distance_km - 2500) / 12500,
            0.0,
        ),
        1.0,
    )

    random_noise = float(
        random_generator.normal(
            loc=0.0,
            scale=0.06,
        )
    )

    raw_probability = (
        0.01
        + 0.70 * historical_delay_rate
        + 0.35 * defect_rate
        + 0.25 * cancellation_rate
        + 0.008 * min(lead_time_variability, 12.0)
        + 0.06 * quantity_pressure
        + 0.15 * lead_time_pressure
        + 0.04 * distance_pressure
        + PRIORITY_DELAY_EFFECTS[priority]
        + CATEGORY_DELAY_EFFECTS[product_category]
        + random_noise
    )

    return round(
        float(
            np.clip(
                raw_probability,
                0.02,
                0.85,
            )
        ),
        6,
    )


def generate_purchase_orders(
    suppliers: pd.DataFrame,
    seed: int = RANDOM_SEED + 1,
) -> pd.DataFrame:
    """
    Generate reproducible synthetic purchase-order history.

    Cancelled and pending orders do not receive delivery outcomes.
    Completed orders receive either an on-time or delayed outcome.

    Args:
        suppliers: Validated synthetic supplier data.
        seed: Random seed used for purchase-order generation.

    Returns:
        Purchase-order DataFrame containing exactly 2,000 rows.
    """
    random_generator = np.random.default_rng(seed)

    supplier_assignments = generate_supplier_id_assignments(
        suppliers=suppliers,
        random_generator=random_generator,
        order_count=PURCHASE_ORDER_COUNT,
    )

    order_dates = generate_order_dates(
        random_generator=random_generator,
        order_count=PURCHASE_ORDER_COUNT,
    )

    supplier_lookup = suppliers.set_index("supplier_id")

    order_records: list[dict[str, object]] = []

    for supplier_id, order_date in zip(
        supplier_assignments,
        order_dates,
        strict=True,
    ):
        supplier = supplier_lookup.loc[int(supplier_id)]

        product_category = str(
            random_generator.choice(
                PRODUCT_CATEGORIES
            )
        )

        priority = str(
            random_generator.choice(
                PRIORITIES,
                p=PRIORITY_PROBABILITIES,
            )
        )

        average_order_quantity = float(
            supplier["average_order_quantity"]
        )

        quantity_multiplier = float(
            random_generator.lognormal(
                mean=0.0,
                sigma=0.45,
            )
        )

        quantity_factor = CATEGORY_QUANTITY_FACTORS[
            product_category
        ]

        order_quantity = int(
            round(
                average_order_quantity
                * quantity_multiplier
                * quantity_factor
            )
        )

        order_quantity = max(
            25,
            min(order_quantity, 25000),
        )

        region = str(supplier["region"])
        distance_lower, distance_upper = (
            REGION_DISTANCE_RANGES[region]
        )

        shipping_distance_km = int(
            random_generator.integers(
                distance_lower,
                distance_upper + 1,
            )
        )

        lead_time_noise = float(
            random_generator.normal(
                loc=0.0,
                scale=max(
                    1.0,
                    float(
                        supplier[
                            "lead_time_variability"
                        ]
                    )
                    * 0.35,
                ),
            )
        )

        expected_lead_value = (
            float(supplier["average_lead_days"])
            + CATEGORY_LEAD_ADJUSTMENTS[
                product_category
            ]
            + PRIORITY_LEAD_ADJUSTMENTS[priority]
            + lead_time_noise
        )

        expected_lead_days = max(
            2,
            int(round(expected_lead_value)),
        )

        expected_delivery_date = (
            order_date
            + pd.Timedelta(
                days=expected_lead_days
            )
        )

        cancellation_probability = float(
            np.clip(
                float(
                    supplier[
                        "cancellation_rate"
                    ]
                )
                + (
                    0.015
                    if priority == "Critical"
                    else 0.005
                    if priority == "High"
                    else 0.0
                )
                + random_generator.normal(
                    loc=0.0,
                    scale=0.008,
                ),
                0.002,
                0.25,
            )
        )

        was_cancelled = int(
            random_generator.random()
            < cancellation_probability
        )

        status: str
        actual_delivery_date: pd.Timestamp | pd.NaT
        actual_lead_days: int | None
        is_delayed: int | None
        delay_days: int | None
        had_quality_issue: int

        if was_cancelled:
            status = "Cancelled"
            actual_delivery_date = pd.NaT
            actual_lead_days = None
            is_delayed = None
            delay_days = None
            had_quality_issue = 0

        elif expected_delivery_date > ORDER_HISTORY_END:
            # The order had not reached its expected delivery date by
            # the synthetic reporting cutoff.
            status = "Pending"
            actual_delivery_date = pd.NaT
            actual_lead_days = None
            is_delayed = None
            delay_days = None
            had_quality_issue = 0

        else:
            delay_probability = calculate_delay_probability(
                supplier=supplier,
                order_quantity=order_quantity,
                expected_lead_days=expected_lead_days,
                shipping_distance_km=shipping_distance_km,
                product_category=product_category,
                priority=priority,
                random_generator=random_generator,
            )

            delayed_outcome = int(
                random_generator.random()
                < delay_probability
            )

            if delayed_outcome:
                delay_scale = max(
                    1.0,
                    float(
                        supplier[
                            "lead_time_variability"
                        ]
                    )
                    / 2.5,
                )

                generated_delay_days = int(
                    round(
                        random_generator.gamma(
                            shape=2.0,
                            scale=delay_scale,
                        )
                    )
                )

                delay_days = max(
                    1,
                    min(generated_delay_days, 45),
                )

                actual_lead_days = (
                    expected_lead_days
                    + delay_days
                )

            else:
                maximum_early_days = min(
                    4,
                    expected_lead_days - 1,
                )

                early_days = int(
                    random_generator.integers(
                        0,
                        maximum_early_days + 1,
                    )
                )

                actual_lead_days = (
                    expected_lead_days
                    - early_days
                )

                delay_days = 0

            actual_delivery_date = (
                order_date
                + pd.Timedelta(
                    days=actual_lead_days
                )
            )

            if actual_delivery_date > ORDER_HISTORY_END:
                # The simulated delivery had not occurred by the
                # reporting cutoff, so this remains a pending order.
                status = "Pending"
                actual_delivery_date = pd.NaT
                actual_lead_days = None
                is_delayed = None
                delay_days = None
                had_quality_issue = 0

            else:
                status = "Completed"
                is_delayed = delayed_outcome

                quality_probability = float(
                    np.clip(
                        float(
                            supplier["defect_rate"]
                        )
                        + (
                            0.01
                            if product_category
                            == "Industrial Raw Materials"
                            else 0.0
                        ),
                        0.0,
                        0.30,
                    )
                )

                had_quality_issue = int(
                    random_generator.random()
                    < quality_probability
                )

        order_records.append(
            {
                "supplier_id": int(supplier_id),
                "product_category": product_category,
                "order_quantity": order_quantity,
                "order_date": order_date,
                "expected_delivery_date": (
                    expected_delivery_date
                ),
                "actual_delivery_date": (
                    actual_delivery_date
                ),
                "expected_lead_days": (
                    expected_lead_days
                ),
                "actual_lead_days": actual_lead_days,
                "shipping_distance_km": (
                    shipping_distance_km
                ),
                "priority": priority,
                "status": status,
                "is_delayed": is_delayed,
                "delay_days": delay_days,
                "had_quality_issue": (
                    had_quality_issue
                ),
                "was_cancelled": was_cancelled,
            }
        )

    purchase_orders = pd.DataFrame(order_records)

    purchase_orders = (
        purchase_orders
        .sort_values(
            by=[
                "order_date",
                "supplier_id",
            ],
            kind="mergesort",
        )
        .reset_index(drop=True)
    )

    purchase_orders.insert(
        loc=0,
        column="order_id",
        value=np.arange(
            1,
            len(purchase_orders) + 1,
        ),
    )

    purchase_orders.insert(
        loc=1,
        column="order_code",
        value=[
            f"PO-{order_id:05d}"
            for order_id in purchase_orders[
                "order_id"
            ]
        ],
    )

    nullable_integer_columns = (
        "actual_lead_days",
        "is_delayed",
        "delay_days",
    )

    for column in nullable_integer_columns:
        purchase_orders[column] = (
            purchase_orders[column]
            .astype("Int64")
        )

    purchase_orders["had_quality_issue"] = (
        purchase_orders["had_quality_issue"]
        .astype("int64")
    )

    purchase_orders["was_cancelled"] = (
        purchase_orders["was_cancelled"]
        .astype("int64")
    )

    return purchase_orders[
        list(PURCHASE_ORDER_COLUMNS)
    ]


def validate_purchase_order_data(
    purchase_orders: pd.DataFrame,
    suppliers: pd.DataFrame,
) -> None:
    """
    Validate generated purchase-order data.

    Args:
        purchase_orders: Generated purchase-order history.
        suppliers: Validated supplier data.

    Raises:
        ValueError: If a required data rule is violated.
    """
    missing_columns = set(
        PURCHASE_ORDER_COLUMNS
    ) - set(purchase_orders.columns)

    if missing_columns:
        raise ValueError(
            "Purchase-order data is missing columns: "
            f"{sorted(missing_columns)}"
        )

    if len(purchase_orders) != PURCHASE_ORDER_COUNT:
        raise ValueError(
            f"Expected {PURCHASE_ORDER_COUNT} orders, "
            f"but found {len(purchase_orders)}."
        )

    if purchase_orders["order_id"].duplicated().any():
        raise ValueError(
            "Purchase-order IDs must be unique."
        )

    if purchase_orders["order_code"].duplicated().any():
        raise ValueError(
            "Purchase-order codes must be unique."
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
            "Purchase orders contain invalid supplier IDs: "
            f"{sorted(invalid_supplier_ids)}"
        )

    if order_supplier_ids != valid_supplier_ids:
        missing_supplier_orders = (
            valid_supplier_ids - order_supplier_ids
        )

        raise ValueError(
            "Every supplier must receive at least one order. "
            "Missing suppliers: "
            f"{sorted(missing_supplier_orders)}"
        )

    valid_categories = set(PRODUCT_CATEGORIES)

    if not set(
        purchase_orders[
            "product_category"
        ].unique()
    ).issubset(valid_categories):
        raise ValueError(
            "Invalid product category detected."
        )

    valid_priorities = set(PRIORITIES)

    if not set(
        purchase_orders["priority"].unique()
    ).issubset(valid_priorities):
        raise ValueError(
            "Invalid order priority detected."
        )

    valid_statuses = {
        "Completed",
        "Pending",
        "Cancelled",
    }

    generated_statuses = set(
        purchase_orders["status"].unique()
    )

    if generated_statuses != valid_statuses:
        raise ValueError(
            "Completed, pending, and cancelled orders must "
            "all exist. Found: "
            f"{sorted(generated_statuses)}"
        )

    always_required_columns = (
        "order_id",
        "order_code",
        "supplier_id",
        "product_category",
        "order_quantity",
        "order_date",
        "expected_delivery_date",
        "expected_lead_days",
        "shipping_distance_km",
        "priority",
        "status",
        "had_quality_issue",
        "was_cancelled",
    )

    if (
        purchase_orders[
            list(always_required_columns)
        ]
        .isnull()
        .any()
        .any()
    ):
        raise ValueError(
            "Required purchase-order fields cannot be null."
        )

    if not (
        purchase_orders["order_quantity"] > 0
    ).all():
        raise ValueError(
            "Order quantity must be positive."
        )

    if not (
        purchase_orders["expected_lead_days"] > 0
    ).all():
        raise ValueError(
            "Expected lead days must be positive."
        )

    if not (
        purchase_orders["shipping_distance_km"] >= 0
    ).all():
        raise ValueError(
            "Shipping distance cannot be negative."
        )

    if (
        purchase_orders["order_date"].min()
        < ORDER_HISTORY_START
    ):
        raise ValueError(
            "An order date falls before the history start."
        )

    if (
        purchase_orders["order_date"].max()
        > ORDER_HISTORY_END
    ):
        raise ValueError(
            "An order date falls after the history end."
        )

    expected_dates = (
        purchase_orders["order_date"]
        + pd.to_timedelta(
            purchase_orders["expected_lead_days"],
            unit="D",
        )
    )

    if not (
        expected_dates
        == purchase_orders[
            "expected_delivery_date"
        ]
    ).all():
        raise ValueError(
            "Expected delivery dates do not match "
            "order dates and expected lead times."
        )

    completed_orders = purchase_orders[
        purchase_orders["status"] == "Completed"
    ].copy()

    pending_orders = purchase_orders[
        purchase_orders["status"] == "Pending"
    ].copy()

    cancelled_orders = purchase_orders[
        purchase_orders["status"] == "Cancelled"
    ].copy()

    completed_required_columns = (
        "actual_delivery_date",
        "actual_lead_days",
        "is_delayed",
        "delay_days",
    )

    if (
        completed_orders[
            list(completed_required_columns)
        ]
        .isnull()
        .any()
        .any()
    ):
        raise ValueError(
            "Completed orders require delivery outcomes."
        )

    outcome_columns = (
        "actual_delivery_date",
        "actual_lead_days",
        "is_delayed",
        "delay_days",
    )

    if not (
        pending_orders[
            list(outcome_columns)
        ]
        .isnull()
        .all()
        .all()
    ):
        raise ValueError(
            "Pending orders cannot contain final outcomes."
        )

    if not (
        cancelled_orders[
            list(outcome_columns)
        ]
        .isnull()
        .all()
        .all()
    ):
        raise ValueError(
            "Cancelled orders cannot contain delivery outcomes."
        )

    if not (
        completed_orders["was_cancelled"] == 0
    ).all():
        raise ValueError(
            "Completed orders cannot be marked cancelled."
        )

    if not (
        pending_orders["was_cancelled"] == 0
    ).all():
        raise ValueError(
            "Pending orders cannot be marked cancelled."
        )

    if not (
        cancelled_orders["was_cancelled"] == 1
    ).all():
        raise ValueError(
            "Cancelled orders must have was_cancelled=1."
        )

    actual_dates = (
        completed_orders["order_date"]
        + pd.to_timedelta(
            completed_orders[
                "actual_lead_days"
            ].astype(int),
            unit="D",
        )
    )

    if not (
        actual_dates
        == completed_orders[
            "actual_delivery_date"
        ]
    ).all():
        raise ValueError(
            "Actual delivery dates do not match actual "
            "lead times."
        )

    delayed_by_date = (
        completed_orders[
            "actual_delivery_date"
        ]
        > completed_orders[
            "expected_delivery_date"
        ]
    ).astype(int)

    stored_delay_outcome = (
        completed_orders["is_delayed"]
        .astype(int)
    )

    if not (
        delayed_by_date.to_numpy()
        == stored_delay_outcome.to_numpy()
    ).all():
        raise ValueError(
            "Stored delay labels do not match delivery dates."
        )

    calculated_delay_days = (
        completed_orders[
            "actual_lead_days"
        ].astype(int)
        - completed_orders[
            "expected_lead_days"
        ].astype(int)
    ).clip(lower=0)

    if not (
        calculated_delay_days.to_numpy()
        == completed_orders[
            "delay_days"
        ].astype(int).to_numpy()
    ).all():
        raise ValueError(
            "Stored delay days are inconsistent."
        )

    delayed_count = int(
        completed_orders["is_delayed"]
        .astype(int)
        .sum()
    )

    on_time_count = (
        len(completed_orders) - delayed_count
    )

    if delayed_count == 0 or on_time_count == 0:
        raise ValueError(
            "Completed orders must include both delayed "
            "and on-time outcomes."
        )


def save_purchase_orders(
    purchase_orders: pd.DataFrame,
) -> None:
    """
    Save purchase orders with deterministic formatting.

    Args:
        purchase_orders: Validated purchase-order data.
    """
    DATA_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    purchase_orders.to_csv(
        PURCHASE_ORDERS_OUTPUT_PATH,
        index=False,
        encoding="utf-8",
        lineterminator="\n",
        date_format="%Y-%m-%d",
        na_rep="",
    )


def print_purchase_order_summary(
    purchase_orders: pd.DataFrame,
) -> None:
    """
    Print purchase-order validation statistics.

    Args:
        purchase_orders: Generated purchase-order history.
    """
    completed_orders = purchase_orders[
        purchase_orders["status"] == "Completed"
    ]

    delayed_count = int(
        completed_orders["is_delayed"]
        .astype(int)
        .sum()
    )

    on_time_count = (
        len(completed_orders) - delayed_count
    )

    delayed_rate = (
        delayed_count / len(completed_orders)
        if len(completed_orders)
        else 0.0
    )

    cancelled_count = int(
        (
            purchase_orders["status"]
            == "Cancelled"
        ).sum()
    )

    pending_count = int(
        (
            purchase_orders["status"]
            == "Pending"
        ).sum()
    )

    print("\n" + "=" * 72)
    print("SUPPLYGUARD AI — SYNTHETIC PURCHASE-ORDER DATA")
    print("=" * 72)

    print(f"Purchase-order seed: {RANDOM_SEED + 1}")
    print(
        f"Purchase-order count: "
        f"{len(purchase_orders)}"
    )
    print(
        "Unique order IDs: "
        f"{purchase_orders['order_id'].nunique()}"
    )
    print(
        "Unique order codes: "
        f"{purchase_orders['order_code'].nunique()}"
    )

    print("\nOrder-status distribution:")
    print(
        purchase_orders["status"]
        .value_counts()
        .reindex(
            ["Completed", "Pending", "Cancelled"],
            fill_value=0,
        )
        .to_string()
    )

    print("\nCompleted-order outcomes:")
    print(f"Delayed: {delayed_count}")
    print(f"On time: {on_time_count}")
    print(
        f"Delay rate among completed orders: "
        f"{delayed_rate:.2%}"
    )

    print(
        f"Cancellation rate: "
        f"{cancelled_count / len(purchase_orders):.2%}"
    )

    print(
        f"Pending rate: "
        f"{pending_count / len(purchase_orders):.2%}"
    )

    print("\nOrder-date range:")
    print(
        f"{purchase_orders['order_date'].min().date()} "
        f"to "
        f"{purchase_orders['order_date'].max().date()}"
    )

    print("\nProduct-category distribution:")
    print(
        purchase_orders["product_category"]
        .value_counts()
        .sort_index()
        .to_string()
    )

    print("\nPriority distribution:")
    print(
        purchase_orders["priority"]
        .value_counts()
        .reindex(
            ["Low", "Normal", "High", "Critical"],
            fill_value=0,
        )
        .to_string()
    )

    print("\nOrders per supplier:")
    print(
        purchase_orders["supplier_id"]
        .value_counts()
        .describe()
        .round(2)
        .to_string()
    )

    print("\nMissing values:")
    print(
        purchase_orders.isnull()
        .sum()
        .to_string()
    )

    print("\nOutput file:")
    print(PURCHASE_ORDERS_OUTPUT_PATH)

    print("=" * 72)

def main() -> None:
    """
    Generate, validate, save, and summarize all synthetic data.
    """
    suppliers = generate_suppliers(
        seed=RANDOM_SEED
    )

    validate_supplier_data(suppliers)

    purchase_orders = generate_purchase_orders(
        suppliers=suppliers,
        seed=RANDOM_SEED + 1,
    )

    validate_purchase_order_data(
        purchase_orders=purchase_orders,
        suppliers=suppliers,
    )

    save_suppliers(suppliers)
    save_purchase_orders(purchase_orders)

    print_supplier_summary(suppliers)
    print_purchase_order_summary(purchase_orders)

    print(
        "\nAll synthetic SupplyGuard AI data generated "
        "and validated successfully."
    )


if __name__ == "__main__":
    main()