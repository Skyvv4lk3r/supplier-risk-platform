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


def main() -> None:
    """Generate, validate, save, and summarize supplier data."""
    suppliers = generate_suppliers(seed=RANDOM_SEED)

    validate_supplier_data(suppliers)
    save_suppliers(suppliers)
    print_supplier_summary(suppliers)

    print(
        "\nSupplier data generated and validated successfully."
    )


if __name__ == "__main__":
    main()