# SupplyGuard AI Architecture

## Architectural Style

SupplyGuard AI uses a layered Flask architecture:

```text
Presentation layer
        ↓
Route/controller layer
        ↓
Business-service layer
        ↓
Database and machine-learning infrastructure
```

Routes are responsible only for:

- Reading HTTP input.
- Calling services.
- Handling service-level exceptions.
- Selecting templates.
- Returning HTTP responses.

Business calculations and database aggregation are kept outside route functions.

---

## Main Components

### Flask Application Factory

`app/__init__.py` creates the Flask application, loads configuration, initializes extensions and registers the main blueprint.

This allows separate development and testing configurations.

### Route Layer

`app/routes.py` contains routes for:

```text
/                       Dashboard
/suppliers              Supplier list
/suppliers/<id>         Supplier detail
/orders                 Purchase-order history
/predict                Delivery-risk prediction
```

The route layer does not calculate supplier risk or directly run model preprocessing.

### Database Layer

`app/models.py` defines:

- `Supplier`
- `PurchaseOrder`

A supplier can have many purchase orders.

SQLite foreign-key enforcement is enabled during database connection setup.

### Dashboard Service

`dashboard_service.py` provides:

- KPI calculations.
- Highest-risk supplier records.
- Recent delayed orders.
- Risk-category distribution.
- Order-status distribution.
- Monthly on-time delivery trend.

### Supplier Service

`supplier_service.py` provides:

- Supplier search.
- Region and risk filtering.
- Supplier sorting.
- Supplier-specific metrics.
- Recent supplier orders.
- Monthly supplier delivery trend.

### Order Service

`order_service.py` provides:

- Purchase-order filtering.
- Status and delivery-outcome classification.
- Pagination.
- Template-ready purchase-order records.

### Prediction Service

`prediction_service.py` provides:

- Form validation.
- Supplier lookup.
- Model-input construction.
- Cached model loading.
- Probability prediction.
- Risk-level classification.
- Explanation and recommendation orchestration.

The model is loaded using an `lru_cache`, preventing repeated joblib deserialization during normal application use.

### Explanation Service

`explanation_service.py` provides transparent business-readable reasons.

Two explanation types are supported:

- Historical supplier-risk factors.
- Supporting reasons for a proposed-order prediction.

The explanations are rule-based and are not presented as exact causal model explanations.

### Recommendation Service

`recommendation_service.py` maps:

- Historical supplier-risk categories.
- Predicted delivery-risk levels.
- Detected reason codes.

to practical procurement recommendations.

---

## Data Flow

### Historical Supplier Analysis

```text
Supplier record
      ↓
Supplier service
      ↓
Historical order aggregation
      ↓
Explanation service
      ↓
Recommendation service
      ↓
Supplier-detail page
```

### Delivery-Risk Prediction

```text
Submitted order form
      ↓
Server-side validation
      ↓
Supplier history loaded from database
      ↓
Pandas DataFrame with pre-delivery features
      ↓
Scikit-learn preprocessing pipeline
      ↓
Random Forest probability
      ↓
Risk-level threshold
      ↓
Business-rule explanations
      ↓
Procurement recommendation
      ↓
Prediction result page
```

The hypothetical prediction is not stored as an actual purchase order.

---

## Model Artifact

The saved model is stored at:

```text
ml/delay_model.joblib
```

It contains:

- Categorical preprocessing.
- Numeric preprocessing.
- Random Forest classifier.

Keeping preprocessing and prediction in one Pipeline reduces training-serving inconsistency.

---

## Test Architecture

pytest creates a separate Flask application using:

```text
sqlite:///:memory:
```

The test fixture:

1. Creates all database tables.
2. Adds three synthetic test suppliers.
3. Runs route and service tests.
4. Drops all temporary tables.

Tests never access the development database.

---

## Error Boundaries

Expected failures are converted into user-friendly responses:

- Database query failures are logged.
- Invalid input produces field-level validation errors.
- Missing or invalid model artifacts produce a service error.
- Unknown resources produce the custom 404 page.
- Unexpected application failures produce the custom 500 page.

Normal users are not shown Python stack traces.