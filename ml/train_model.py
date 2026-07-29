"""Train and evaluate the SupplyGuard AI delivery-delay model."""

from __future__ import annotations

import json
import platform
from pathlib import Path
from typing import Any, Final

import joblib
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[1]

DATA_DIRECTORY: Final[Path] = PROJECT_ROOT / "data"
ML_DIRECTORY: Final[Path] = PROJECT_ROOT / "ml"

SUPPLIERS_PATH: Final[Path] = DATA_DIRECTORY / "suppliers.csv"
PURCHASE_ORDERS_PATH: Final[Path] = (
    DATA_DIRECTORY / "purchase_orders.csv"
)

MODEL_PATH: Final[Path] = ML_DIRECTORY / "delay_model.joblib"
METRICS_PATH: Final[Path] = ML_DIRECTORY / "model_metrics.json"
CONFUSION_MATRIX_PATH: Final[Path] = (
    ML_DIRECTORY / "confusion_matrix.png"
)
FEATURE_IMPORTANCE_PATH: Final[Path] = (
    ML_DIRECTORY / "feature_importance.csv"
)

RANDOM_STATE: Final[int] = 42
TEST_SIZE: Final[float] = 0.20

NUMERICAL_FEATURES: Final[tuple[str, ...]] = (
    "historical_delay_rate",
    "defect_rate",
    "cancellation_rate",
    "average_lead_days",
    "lead_time_variability",
    "average_order_quantity",
    "order_quantity",
    "expected_lead_days",
    "shipping_distance_km",
)

CATEGORICAL_FEATURES: Final[tuple[str, ...]] = (
    "product_category",
    "priority",
    "region",
)

MODEL_FEATURES: Final[tuple[str, ...]] = (
    *NUMERICAL_FEATURES,
    *CATEGORICAL_FEATURES,
)

SUPPLIER_MODEL_COLUMNS: Final[tuple[str, ...]] = (
    "supplier_id",
    "historical_delay_rate",
    "defect_rate",
    "cancellation_rate",
    "average_lead_days",
    "lead_time_variability",
    "average_order_quantity",
    "region",
)

ORDER_MODEL_COLUMNS: Final[tuple[str, ...]] = (
    "supplier_id",
    "product_category",
    "order_quantity",
    "expected_lead_days",
    "shipping_distance_km",
    "priority",
    "status",
    "is_delayed",
)

FORBIDDEN_PREDICTION_FEATURES: Final[set[str]] = {
    "actual_delivery_date",
    "actual_lead_days",
    "delay_days",
    "status",
    "was_cancelled",
    "had_quality_issue",
    "predicted_delay_probability",
    "is_delayed",
    "risk_score",
    "risk_category",
    "supplier_profile",
}

MODEL_PARAMETERS: Final[dict[str, Any]] = {
    "n_estimators": 200,
    "max_depth": 10,
    "min_samples_split": 5,
    "class_weight": "balanced",
    "random_state": RANDOM_STATE,
    "n_jobs": -1,
}


def require_columns(
    dataframe: pd.DataFrame,
    required_columns: tuple[str, ...],
    dataset_name: str,
) -> None:
    """
    Check that a dataset contains all required columns.

    Args:
        dataframe: DataFrame being validated.
        required_columns: Columns required by the operation.
        dataset_name: Human-readable dataset name.

    Raises:
        ValueError: If one or more columns are missing.
    """
    missing_columns = set(required_columns) - set(
        dataframe.columns
    )

    if missing_columns:
        raise ValueError(
            f"{dataset_name} is missing required columns: "
            f"{sorted(missing_columns)}"
        )


def load_source_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Load supplier and purchase-order CSV files.

    Returns:
        Tuple containing supplier and purchase-order DataFrames.

    Raises:
        FileNotFoundError: If a required CSV does not exist.
        ValueError: If a source file is empty.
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
    purchase_orders = pd.read_csv(PURCHASE_ORDERS_PATH)

    if suppliers.empty:
        raise ValueError("Supplier dataset is empty.")

    if purchase_orders.empty:
        raise ValueError("Purchase-order dataset is empty.")

    require_columns(
        suppliers,
        SUPPLIER_MODEL_COLUMNS,
        "Supplier dataset",
    )

    require_columns(
        purchase_orders,
        ORDER_MODEL_COLUMNS,
        "Purchase-order dataset",
    )

    return suppliers, purchase_orders


def validate_leakage_prevention() -> None:
    """
    Confirm that no post-outcome field is used as a model feature.

    Raises:
        ValueError: If a forbidden field appears in MODEL_FEATURES.
    """
    leaked_features = (
        set(MODEL_FEATURES)
        & FORBIDDEN_PREDICTION_FEATURES
    )

    if leaked_features:
        raise ValueError(
            "Target leakage detected in model features: "
            f"{sorted(leaked_features)}"
        )


def build_training_dataset(
    suppliers: pd.DataFrame,
    purchase_orders: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.Series, dict[str, int]]:
    """
    Construct the model dataset using completed orders only.

    Pending and cancelled orders are excluded because they do not have a
    completed delivery outcome.

    Args:
        suppliers: Supplier-level historical metrics.
        purchase_orders: Purchase-order history.

    Returns:
        Model features, binary target, and dataset row metadata.

    Raises:
        ValueError: If the merged dataset is invalid.
    """
    if suppliers["supplier_id"].duplicated().any():
        raise ValueError(
            "Supplier IDs must be unique before model training."
        )

    completed_orders = purchase_orders.loc[
        (purchase_orders["status"] == "Completed")
        & purchase_orders["is_delayed"].notna(),
        list(ORDER_MODEL_COLUMNS),
    ].copy()

    if completed_orders.empty:
        raise ValueError(
            "No completed purchase orders are available "
            "for model training."
        )

    supplier_features = suppliers.loc[
        :,
        list(SUPPLIER_MODEL_COLUMNS),
    ].copy()

    model_data = completed_orders.merge(
        supplier_features,
        on="supplier_id",
        how="inner",
        validate="many_to_one",
    )

    if len(model_data) != len(completed_orders):
        raise ValueError(
            "Some completed orders could not be matched "
            "to a supplier."
        )

    target = model_data["is_delayed"].astype(int)

    target_classes = set(target.unique())

    if target_classes != {0, 1}:
        raise ValueError(
            "The target must contain both on-time and delayed "
            f"classes. Found: {sorted(target_classes)}"
        )

    features = model_data.loc[
        :,
        list(MODEL_FEATURES),
    ].copy()

    for feature_name in NUMERICAL_FEATURES:
        features[feature_name] = pd.to_numeric(
            features[feature_name],
            errors="coerce",
        )

    if features.empty:
        raise ValueError(
            "The prepared feature dataset is empty."
        )

    if features.isnull().all().any():
        completely_missing = features.columns[
            features.isnull().all()
        ].tolist()

        raise ValueError(
            "One or more features contain only missing values: "
            f"{completely_missing}"
        )

    metadata = {
        "total_source_orders": int(len(purchase_orders)),
        "completed_orders_used": int(len(model_data)),
        "excluded_pending_orders": int(
            (purchase_orders["status"] == "Pending").sum()
        ),
        "excluded_cancelled_orders": int(
            (purchase_orders["status"] == "Cancelled").sum()
        ),
        "on_time_orders": int((target == 0).sum()),
        "delayed_orders": int((target == 1).sum()),
    }

    return features, target, metadata


def build_model_pipeline() -> Pipeline:
    """
    Build the complete preprocessing and classification pipeline.

    Returns:
        Unfitted scikit-learn Pipeline.
    """
    numerical_transformer = Pipeline(
        steps=[
            (
                "imputer",
                SimpleImputer(strategy="median"),
            ),
        ]
    )

    categorical_transformer = Pipeline(
        steps=[
            (
                "imputer",
                SimpleImputer(
                    strategy="most_frequent"
                ),
            ),
            (
                "one_hot_encoder",
                OneHotEncoder(
                    handle_unknown="ignore",
                    sparse_output=False,
                ),
            ),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "numerical",
                numerical_transformer,
                list(NUMERICAL_FEATURES),
            ),
            (
                "categorical",
                categorical_transformer,
                list(CATEGORICAL_FEATURES),
            ),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )

    classifier = RandomForestClassifier(
        **MODEL_PARAMETERS
    )

    return Pipeline(
        steps=[
            (
                "preprocessor",
                preprocessor,
            ),
            (
                "classifier",
                classifier,
            ),
        ]
    )


def evaluate_model(
    model_pipeline: Pipeline,
    test_features: pd.DataFrame,
    test_target: pd.Series,
) -> tuple[dict[str, Any], np.ndarray, str]:
    """
    Evaluate the fitted model on held-out test data.

    Args:
        model_pipeline: Fitted preprocessing and model pipeline.
        test_features: Held-out model features.
        test_target: Held-out binary targets.

    Returns:
        Evaluation dictionary, confusion matrix, and readable report.
    """
    predicted_labels = model_pipeline.predict(
        test_features
    )

    predicted_probabilities = (
        model_pipeline.predict_proba(
            test_features
        )[:, 1]
    )

    if not np.all(
        (predicted_probabilities >= 0.0)
        & (predicted_probabilities <= 1.0)
    ):
        raise ValueError(
            "Model generated an invalid probability."
        )

    matrix = confusion_matrix(
        test_target,
        predicted_labels,
        labels=[0, 1],
    )

    report_dictionary = classification_report(
        test_target,
        predicted_labels,
        labels=[0, 1],
        target_names=[
            "On Time",
            "Delayed",
        ],
        output_dict=True,
        zero_division=0,
    )

    report_text = classification_report(
        test_target,
        predicted_labels,
        labels=[0, 1],
        target_names=[
            "On Time",
            "Delayed",
        ],
        zero_division=0,
    )

    evaluation = {
        "accuracy": float(
            accuracy_score(
                test_target,
                predicted_labels,
            )
        ),
        "precision": float(
            precision_score(
                test_target,
                predicted_labels,
                zero_division=0,
            )
        ),
        "recall": float(
            recall_score(
                test_target,
                predicted_labels,
                zero_division=0,
            )
        ),
        "f1_score": float(
            f1_score(
                test_target,
                predicted_labels,
                zero_division=0,
            )
        ),
        "roc_auc": float(
            roc_auc_score(
                test_target,
                predicted_probabilities,
            )
        ),
        "confusion_matrix": (
            matrix.astype(int).tolist()
        ),
        "classification_report": (
            report_dictionary
        ),
    }

    return evaluation, matrix, report_text


def extract_feature_importance(
    model_pipeline: Pipeline,
) -> pd.DataFrame:
    """
    Extract feature importance from the fitted Random Forest.

    Args:
        model_pipeline: Fitted preprocessing and model pipeline.

    Returns:
        Feature-importance table ordered from highest to lowest.
    """
    preprocessor: ColumnTransformer = (
        model_pipeline.named_steps["preprocessor"]
    )

    classifier: RandomForestClassifier = (
        model_pipeline.named_steps["classifier"]
    )

    transformed_feature_names = (
        preprocessor.get_feature_names_out()
    )

    feature_importances = (
        classifier.feature_importances_
    )

    if (
        len(transformed_feature_names)
        != len(feature_importances)
    ):
        raise ValueError(
            "Transformed feature names do not match "
            "feature-importance values."
        )

    importance_table = pd.DataFrame(
        {
            "feature": transformed_feature_names,
            "importance": feature_importances,
        }
    )

    importance_table = (
        importance_table
        .sort_values(
            by="importance",
            ascending=False,
        )
        .reset_index(drop=True)
    )

    importance_table.insert(
        loc=0,
        column="rank",
        value=np.arange(
            1,
            len(importance_table) + 1,
        ),
    )

    importance_table["importance"] = (
        importance_table["importance"]
        .round(6)
    )

    return importance_table


def save_confusion_matrix(
    matrix: np.ndarray,
) -> None:
    """
    Save the held-out confusion matrix as a PNG image.

    Args:
        matrix: Two-by-two binary confusion matrix.
    """
    display = ConfusionMatrixDisplay(
        confusion_matrix=matrix,
        display_labels=[
            "On Time",
            "Delayed",
        ],
    )

    figure, axis = plt.subplots(
        figsize=(6, 5)
    )

    display.plot(
        ax=axis,
        values_format="d",
    )

    axis.set_title(
        "SupplyGuard AI Delay Prediction"
    )

    figure.tight_layout()

    figure.savefig(
        CONFUSION_MATRIX_PATH,
        dpi=180,
        bbox_inches="tight",
    )

    plt.close(figure)


def verify_saved_pipeline(
    test_features: pd.DataFrame,
) -> dict[str, Any]:
    """
    Reload the saved pipeline and perform sample inference.

    Args:
        test_features: Held-out feature records.

    Returns:
        Reload-verification details.

    Raises:
        ValueError: If reloaded probabilities are invalid.
    """
    reloaded_pipeline: Pipeline = joblib.load(
        MODEL_PATH
    )

    sample_features = test_features.head(5).copy()

    sample_predictions = reloaded_pipeline.predict(
        sample_features
    )

    sample_probabilities = (
        reloaded_pipeline.predict_proba(
            sample_features
        )[:, 1]
    )

    if not np.all(
        (sample_probabilities >= 0.0)
        & (sample_probabilities <= 1.0)
    ):
        raise ValueError(
            "Reloaded model returned invalid probabilities."
        )

    return {
        "model_reloaded_successfully": True,
        "sample_count": int(len(sample_features)),
        "sample_predictions": [
            int(value)
            for value in sample_predictions
        ],
        "sample_delay_probabilities": [
            round(float(value), 6)
            for value in sample_probabilities
        ],
    }


def json_serializer(value: Any) -> Any:
    """
    Convert NumPy scalar objects for JSON serialization.

    Args:
        value: Object rejected by the standard JSON encoder.

    Returns:
        JSON-compatible Python value.

    Raises:
        TypeError: If the value cannot be converted.
    """
    if isinstance(value, np.integer):
        return int(value)

    if isinstance(value, np.floating):
        return float(value)

    if isinstance(value, np.ndarray):
        return value.tolist()

    raise TypeError(
        f"Object of type {type(value).__name__} "
        "is not JSON serializable."
    )


def save_metrics(
    metrics_payload: dict[str, Any],
) -> None:
    """
    Save model metadata and evaluation metrics as JSON.

    Args:
        metrics_payload: Complete model evaluation information.
    """
    with METRICS_PATH.open(
        mode="w",
        encoding="utf-8",
        newline="\n",
    ) as metrics_file:
        json.dump(
            metrics_payload,
            metrics_file,
            indent=2,
            default=json_serializer,
        )

        metrics_file.write("\n")


def print_training_summary(
    dataset_metadata: dict[str, int],
    train_target: pd.Series,
    test_target: pd.Series,
    evaluation: dict[str, Any],
    report_text: str,
    feature_importance: pd.DataFrame,
    reload_verification: dict[str, Any],
) -> None:
    """
    Print the main training and validation results.

    Args:
        dataset_metadata: Source and filtered row counts.
        train_target: Training target.
        test_target: Test target.
        evaluation: Evaluation metrics.
        report_text: Text classification report.
        feature_importance: Ranked feature table.
        reload_verification: Saved-pipeline check results.
    """
    print("\n" + "=" * 76)
    print("SUPPLYGUARD AI — DELIVERY-DELAY MODEL TRAINING")
    print("=" * 76)

    print("\nDataset:")
    print(
        f"Total source orders: "
        f"{dataset_metadata['total_source_orders']}"
    )
    print(
        f"Completed orders used: "
        f"{dataset_metadata['completed_orders_used']}"
    )
    print(
        f"Pending orders excluded: "
        f"{dataset_metadata['excluded_pending_orders']}"
    )
    print(
        f"Cancelled orders excluded: "
        f"{dataset_metadata['excluded_cancelled_orders']}"
    )
    print(
        f"On-time orders: "
        f"{dataset_metadata['on_time_orders']}"
    )
    print(
        f"Delayed orders: "
        f"{dataset_metadata['delayed_orders']}"
    )

    print("\nSplit:")
    print(f"Training rows: {len(train_target)}")
    print(f"Testing rows: {len(test_target)}")
    print(
        "Training class distribution: "
        f"{train_target.value_counts().sort_index().to_dict()}"
    )
    print(
        "Testing class distribution: "
        f"{test_target.value_counts().sort_index().to_dict()}"
    )

    print("\nLeakage audit:")
    print(
        "Forbidden prediction features used: None"
    )
    print(
        f"Model features: {list(MODEL_FEATURES)}"
    )

    print("\nEvaluation:")
    print(
        f"Accuracy:  "
        f"{evaluation['accuracy']:.4f}"
    )
    print(
        f"Precision: "
        f"{evaluation['precision']:.4f}"
    )
    print(
        f"Recall:    "
        f"{evaluation['recall']:.4f}"
    )
    print(
        f"F1-score:  "
        f"{evaluation['f1_score']:.4f}"
    )
    print(
        f"ROC-AUC:   "
        f"{evaluation['roc_auc']:.4f}"
    )

    print("\nClassification report:")
    print(report_text)

    print("Top 10 transformed feature importances:")
    print(
        feature_importance.head(10).to_string(
            index=False
        )
    )

    print("\nSaved-pipeline verification:")
    print(
        "Model reloaded successfully: "
        f"{reload_verification['model_reloaded_successfully']}"
    )
    print(
        "Sample predictions: "
        f"{reload_verification['sample_predictions']}"
    )
    print(
        "Sample delay probabilities: "
        f"{reload_verification['sample_delay_probabilities']}"
    )

    print("\nSaved files:")
    print(MODEL_PATH)
    print(METRICS_PATH)
    print(CONFUSION_MATRIX_PATH)
    print(FEATURE_IMPORTANCE_PATH)

    print("\nImportant limitation:")
    print(
        "The model was trained using synthetic supplier and "
        "purchase-order data created for project demonstration."
    )
    print(
        "Its performance does not represent expected accuracy "
        "on real enterprise supply-chain data."
    )

    print("=" * 76)


def main() -> None:
    """Train, evaluate, save, and verify the delay model."""
    validate_leakage_prevention()

    suppliers, purchase_orders = load_source_data()

    features, target, dataset_metadata = (
        build_training_dataset(
            suppliers=suppliers,
            purchase_orders=purchase_orders,
        )
    )

    (
        train_features,
        test_features,
        train_target,
        test_target,
    ) = train_test_split(
        features,
        target,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=target,
    )

    model_pipeline = build_model_pipeline()

    model_pipeline.fit(
        train_features,
        train_target,
    )

    (
        evaluation,
        matrix,
        report_text,
    ) = evaluate_model(
        model_pipeline=model_pipeline,
        test_features=test_features,
        test_target=test_target,
    )

    feature_importance = extract_feature_importance(
        model_pipeline
    )

    ML_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump(
        model_pipeline,
        MODEL_PATH,
        compress=3,
    )

    feature_importance.to_csv(
        FEATURE_IMPORTANCE_PATH,
        index=False,
        encoding="utf-8",
        lineterminator="\n",
    )

    save_confusion_matrix(matrix)

    reload_verification = verify_saved_pipeline(
        test_features=test_features
    )

    metrics_payload = {
        "project": "SupplyGuard AI",
        "model_purpose": (
            "Predict whether a completed purchase order "
            "would be delivered late using pre-delivery "
            "information."
        ),
        "synthetic_data_disclaimer": (
            "The model was trained using synthetic supplier "
            "and purchase-order data created for project "
            "demonstration. Its performance does not represent "
            "expected accuracy on real enterprise supply-chain "
            "data."
        ),
        "random_state": RANDOM_STATE,
        "test_size": TEST_SIZE,
        "dataset": dataset_metadata,
        "training_rows": int(len(train_target)),
        "testing_rows": int(len(test_target)),
        "training_class_distribution": {
            str(class_label): int(count)
            for class_label, count in (
                train_target.value_counts()
                .sort_index()
                .items()
            )
        },
        "testing_class_distribution": {
            str(class_label): int(count)
            for class_label, count in (
                test_target.value_counts()
                .sort_index()
                .items()
            )
        },
        "numerical_features": list(
            NUMERICAL_FEATURES
        ),
        "categorical_features": list(
            CATEGORICAL_FEATURES
        ),
        "forbidden_prediction_features": sorted(
            FORBIDDEN_PREDICTION_FEATURES
        ),
        "target_leakage_detected": False,
        "model": {
            "type": "RandomForestClassifier",
            "parameters": MODEL_PARAMETERS,
            "pipeline_saved_as_single_file": True,
        },
        "evaluation": evaluation,
        "top_feature_importances": (
            feature_importance.head(20)
            .to_dict(orient="records")
        ),
        "reload_verification": reload_verification,
        "library_versions": {
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scikit_learn": sklearn.__version__,
            "joblib": joblib.__version__,
        },
    }

    save_metrics(metrics_payload)

    print_training_summary(
        dataset_metadata=dataset_metadata,
        train_target=train_target,
        test_target=test_target,
        evaluation=evaluation,
        report_text=report_text,
        feature_importance=feature_importance,
        reload_verification=reload_verification,
    )


if __name__ == "__main__":
    main()