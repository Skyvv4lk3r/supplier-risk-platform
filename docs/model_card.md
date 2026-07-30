# Delivery-Delay Model Card

## Model Name

SupplyGuard AI Delivery-Delay Classifier

## Model Type

Random Forest binary classifier inside a scikit-learn Pipeline.

## Intended Use

The model estimates the probability that a proposed purchase order will be delivered late.

It is designed for:

- Portfolio demonstration.
- Procurement analytics education.
- Full-stack machine-learning integration.
- Explainable decision-support prototyping.

## Out-of-Scope Use

The model should not be used to:

- Automatically approve or reject suppliers.
- Make production procurement decisions.
- Evaluate real suppliers without retraining and validation.
- Replace procurement professionals.
- Claim performance on Texas Instruments data.

## Dataset

The model uses a deterministic synthetic dataset containing:

```text
30 suppliers
2,000 purchase orders
1,811 completed orders used for eligible outcome analysis
18 months of history
```

Pending and cancelled orders are excluded from model training because they do not have a completed delayed/on-time delivery outcome.

## Target

```text
0 = delivered on time
1 = delivered late
```

## Input Features

### Historical supplier features

- Historical delay rate.
- Defect rate.
- Cancellation rate.
- Average lead time.
- Lead-time variability.
- Average order quantity.
- Region.

### Proposed-order features

- Product category.
- Order quantity.
- Expected lead time.
- Shipping distance.
- Priority.

The model does not use:

- Actual delivery date.
- Actual lead time.
- Delay days.
- Final delivery outcome.

This prevents direct post-delivery target leakage.

## Training Configuration

```text
Model: RandomForestClassifier
Estimators: 200
Maximum depth: 10
Minimum samples split: 5
Class weighting: balanced
Random seed: 42
```

## Current Synthetic Test Metrics

| Metric | Score |
|---|---:|
| Accuracy | 0.6722 |
| Precision | 0.3884 |
| Recall | 0.5109 |
| F1 | 0.4413 |
| ROC-AUC | 0.6740 |

Confusion matrix:

```text
[[197, 74],
 [ 45, 47]]
```

These metrics apply only to the current synthetic test split.

## Risk Thresholds

```text
Probability below 0.30:          Low delivery risk
Probability 0.30 to below 0.60: Medium delivery risk
Probability 0.60 or above:      High delivery risk
```

Binary status:

```text
Probability below 0.50:     Predicted On Time
Probability 0.50 or above:  Predicted Delayed
```

## Explainability

The interface displays rule-based supporting reasons involving:

- Historical delay rate.
- Proposed lead time.
- Order quantity.
- Supplier defect rate.
- Supplier cancellation rate.
- Lead-time variability.
- Priority.
- Shipping distance.

These rules improve business readability but are not exact feature-attribution or causal explanations of the Random Forest prediction.

## Limitations

- Synthetic data may not reproduce real supplier behaviour.
- The test set is relatively small.
- Supplier and order attributes are simplified.
- Probabilities are not calibrated.
- Temporal drift is not measured.
- No external macroeconomic, weather or geopolitical features are included.
- Historical supplier metrics are treated as stable for the prediction.
- Thresholds are manually selected project assumptions.

## Ethical and Operational Considerations

Predictions may reinforce historical patterns in real deployments. A production system would require:

- Data-governance review.
- Supplier fairness analysis.
- Human review.
- Appeal and correction mechanisms.
- Model monitoring.
- Documented approval thresholds.
- Security and access controls.

## Reproducibility

Run:

```powershell
python scripts\generate_data.py
python ml\train_model.py
```

The generator and training workflow use fixed random seeds.

## Model Artifact

```text
ml/delay_model.joblib
```

Associated evaluation files:

```text
ml/model_metrics.json
ml/confusion_matrix.png
ml/feature_importance.csv
```