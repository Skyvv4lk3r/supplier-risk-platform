# SupplyGuard AI

An intelligent supplier-risk and delivery-prediction platform built with Flask, SQLAlchemy, scikit-learn, SQLite, Bootstrap and Chart.js.

SupplyGuard AI helps procurement teams evaluate historical supplier reliability, monitor purchase-order outcomes and estimate the delivery-delay risk of proposed orders.

> **Important:** All suppliers, purchase orders, delivery outcomes and model results in this project are based on synthetic data. The project does not use or represent actual Texas Instruments data.

---

## Project Overview

Supply-chain teams frequently need to answer three different questions:

1. How reliable has a supplier been historically?
2. What happened to previous purchase orders?
3. How risky is a proposed future order?

SupplyGuard AI keeps these concepts separate:

- **Historical supplier risk** is calculated using transparent weighted business rules.
- **Actual delivery outcome** records whether a completed order was delayed or delivered on time.
- **Predicted order risk** estimates the probability that a proposed order will be delayed.

This distinction prevents historical scores, actual outcomes and machine-learning predictions from being presented as the same metric.

---

## Screenshots

### Executive Dashboard

![SupplyGuard AI dashboard](docs/screenshots/dashboard.png)

### Supplier Analysis

![Supplier analysis](docs/screenshots/suppliers.png)

### Purchase-Order Monitoring

![Purchase-order monitoring](docs/screenshots/orders.png)

### Delivery-Risk Prediction

![High-risk prediction result](docs/screenshots/prediction-high-risk.png)

---

## Main Features

### Executive Dashboard

- Six procurement and supplier KPIs.
- Historical supplier-risk distribution.
- Purchase-order status distribution.
- Monthly on-time delivery trend.
- Highest-risk supplier table.
- Recent delayed-order table.

### Supplier Analysis

- Search suppliers by name.
- Filter by region and risk category.
- Sort by risk score, on-time rate or total orders.
- Review supplier-specific delivery metrics.
- View monthly delivery trends.
- Inspect transparent historical risk factors.
- Receive supplier-level procurement recommendations.

### Purchase-Order Monitoring

- Browse 2,000 synthetic purchase orders.
- Filter by supplier, category, priority, status and outcome.
- Distinguish operational status from delivery outcome.
- Paginate records using server-side SQLAlchemy queries.
- Link orders directly to supplier-detail pages.

### Delivery-Risk Prediction

- Select a supplier and enter proposed order information.
- Automatically use historical supplier metrics.
- Predict delivery-delay probability.
- Classify the order as Low, Medium or High delivery risk.
- Display three to five business-readable supporting reasons.
- Generate procurement recommendations based on detected risks.
- Validate invalid, negative and unsupported inputs.

### Quality and Reliability

- Application-factory Flask architecture.
- SQLAlchemy service layer.
- Cached scikit-learn model loading.
- Custom 404 and 500 pages.
- User-friendly database and model errors.
- Twenty-two automated pytest tests.
- Isolated in-memory SQLite test database.

---

## Architecture

```mermaid
flowchart LR
    U[Procurement User] --> UI[Flask and Jinja UI]

    UI --> R[Flask Routes]

    R --> DS[Dashboard Service]
    R --> SS[Supplier Service]
    R --> OS[Order Service]
    R --> PS[Prediction Service]

    DS --> DB[(SQLite Database)]
    SS --> DB
    OS --> DB
    PS --> DB

    PS --> MP[Scikit-learn Pipeline]
    MP --> JM[delay_model.joblib]

    SS --> ES[Explanation Service]
    PS --> ES

    SS --> RS[Recommendation Service]
    PS --> RS

    UI --> CJ[Chart.js]
```

A detailed architecture description is available in [docs/architecture.md](docs/architecture.md).

---

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| Database | SQLite |
| ORM | Flask-SQLAlchemy, SQLAlchemy 2 |
| Machine learning | scikit-learn, pandas, NumPy, joblib |
| Frontend | Jinja, Bootstrap, Chart.js |
| Testing | pytest |
| Version control | Git |

---

## Synthetic Dataset

The deterministic data generator creates:

- 30 suppliers.
- 2,000 purchase orders.
- 18 months of order history.
- Four geographic regions.
- Five product categories.
- Four priority levels.

Current generated outcome counts:

| Outcome | Count |
|---|---:|
| Completed orders | 1,811 |
| Delayed completed orders | 460 |
| On-time completed orders | 1,351 |
| Pending orders | 90 |
| Cancelled orders | 99 |

The generator uses fixed random seeds so repeated runs produce reproducible CSV files.

---

## Historical Supplier-Risk Formula

Supplier risk is calculated using four weighted components:

```text
Risk score =
    40 × normalized historical delay rate
  + 25 × normalized defect rate
  + 20 × normalized cancellation rate
  + 15 × normalized lead-time variability
```

Normalization caps:

```text
Historical delay rate:       0.50
Defect rate:                 0.18
Cancellation rate:           0.15
Lead-time variability:      12 days
```

Risk categories:

```text
Low Risk:       score below 30
Medium Risk:    score from 30 to below 60
High Risk:      score of 60 or above
```

These values are transparent project assumptions and are not calibrated against real enterprise procurement policy.

---

## Machine-Learning Model

The delivery-risk model uses a complete scikit-learn Pipeline containing preprocessing and a Random Forest classifier.

### Prediction Target

```text
1 = completed order was delayed
0 = completed order was delivered on time
```

Pending and cancelled orders are excluded from training.

### Model Features

Supplier-history features:

- Historical delay rate.
- Defect rate.
- Cancellation rate.
- Average lead time.
- Lead-time variability.
- Average order quantity.
- Supplier region.

Proposed-order features:

- Product category.
- Order quantity.
- Expected lead time.
- Shipping distance.
- Priority.

No post-delivery values are used during prediction.

### Current Synthetic Test Metrics

| Metric | Value |
|---|---:|
| Accuracy | 0.6722 |
| Precision | 0.3884 |
| Recall | 0.5109 |
| F1 score | 0.4413 |
| ROC-AUC | 0.6740 |

These modest metrics are reported honestly rather than artificially inflated. They reflect the limitations of a small synthetic dataset.

A detailed model card is available in [docs/model_card.md](docs/model_card.md).

---

## Delivery-Risk Thresholds

```text
Low Risk:       probability below 30%
Medium Risk:    probability from 30% to below 60%
High Risk:      probability of 60% or above
```

The binary display status uses a separate threshold:

```text
Predicted On Time: probability below 50%
Predicted Delayed: probability of 50% or above
```

A Medium-risk order can therefore still have the binary status `On Time`.

---

## Project Structure

```text
supplier-risk-platform/
│
├── app/
│   ├── services/
│   │   ├── dashboard_service.py
│   │   ├── explanation_service.py
│   │   ├── order_service.py
│   │   ├── prediction_service.py
│   │   ├── recommendation_service.py
│   │   ├── risk_service.py
│   │   └── supplier_service.py
│   │
│   ├── static/
│   │   ├── css/styles.css
│   │   ├── js/charts.js
│   │   └── favicon.svg
│   │
│   ├── templates/
│   ├── __init__.py
│   ├── extensions.py
│   ├── models.py
│   └── routes.py
│
├── data/
│   ├── suppliers.csv
│   └── purchase_orders.csv
│
├── docs/
│   ├── screenshots/
│   ├── architecture.md
│   └── model_card.md
│
├── ml/
│   ├── train_model.py
│   ├── delay_model.joblib
│   ├── model_metrics.json
│   ├── feature_importance.csv
│   └── confusion_matrix.png
│
├── scripts/
│   ├── generate_data.py
│   └── seed_database.py
│
├── tests/
├── config.py
├── pytest.ini
├── requirements.txt
└── run.py
```

---

## Local Setup

### 1. Clone the repository

```powershell
git clone <repository-url>
cd supplier-risk-platform
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Generate the synthetic dataset

```powershell
python scripts\generate_data.py
```

### 5. Train the model

```powershell
python ml\train_model.py
```

### 6. Create and seed the database

For a fresh installation:

```powershell
python scripts\seed_database.py
```

For an intentional complete rebuild:

```powershell
python scripts\seed_database.py --reset
```

### 7. Run the application

```powershell
python run.py
```

Open:

```text
http://127.0.0.1:5000
```

---

## Running Tests

```powershell
python -m pytest -v
```

Expected result:

```text
22 passed
```

Tests use:

```text
sqlite:///:memory:
```

They do not read or modify the development database at:

```text
instance/supplyguard.db
```

---

## Example Prediction Scenarios

### Low Delivery Risk

```text
Supplier: Granite Peak Technologies
Product category: Packaging Materials
Quantity: 855
Expected lead time: 20 days
Shipping distance: 300 km
Priority: Low
Example probability: approximately 19.36%
```

### Medium Delivery Risk

```text
Supplier: Granite Peak Technologies
Product category: Semiconductor Components
Quantity: 1,426
Expected lead time: 13 days
Shipping distance: 4,000 km
Priority: Normal
Example probability: approximately 30.56%
```

### High Delivery Risk

```text
Supplier: Formosa Component Works
Product category: Testing Equipment
Quantity: 4,456
Expected lead time: 9 days
Shipping distance: 14,000 km
Priority: Critical
Example probability: approximately 62.88%
```

Exact probabilities depend on the saved model artifact and generated dataset.

---

## Error Handling

The application includes:

- Empty dashboard fallback data.
- Logged SQLAlchemy failures.
- Validation messages beside invalid prediction fields.
- Missing-model handling.
- Custom HTTP 404 page.
- Custom HTTP 500 page.
- No technical traceback displayed to normal users.

---

## Limitations

- All data is synthetic.
- The dataset contains only 30 suppliers and 2,000 orders.
- The model has not been validated on real procurement data.
- Risk thresholds are project assumptions.
- Rule-based explanations are not causal explanations of Random Forest decisions.
- The SQLite database is suitable for an MVP, not large production deployments.
- Authentication and role-based access control are outside the MVP scope.
- Predictions are advisory and should not automatically approve or reject suppliers.

---

## Future Improvements

- Train on real, governed enterprise procurement data.
- Add temporal validation and model-drift monitoring.
- Add calibrated probabilities.
- Add SHAP-based model explanations.
- Add authentication and role-based access.
- Replace SQLite with PostgreSQL.
- Add REST APIs and background scoring jobs.
- Add supplier-document and compliance-risk analysis.
- Deploy through Docker and a production WSGI server.

---

## Disclaimer

SupplyGuard AI is a portfolio and educational project. It is not an official Texas Instruments application and does not use Texas Instruments data, systems, policies or proprietary information.