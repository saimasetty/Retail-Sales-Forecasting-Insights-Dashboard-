from pathlib import Path
from datetime import datetime

import joblib
import numpy as np
import pandas as pd

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


# ============================================================
# PATHS
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

MODEL_PATH = (
    ROOT /
    "models" /
    "best_model.joblib"
)

FEATURE_DATA_PATH = (
    ROOT /
    "data" /
    "processed" /
    "monthly_features.csv"
)

METRICS_PATH = (
    ROOT /
    "outputs" /
    "metrics" /
    "model_comparison.csv"
)


# ============================================================
# LOAD MODEL
# ============================================================

if not MODEL_PATH.exists():

    raise FileNotFoundError(
        f"Model not found: {MODEL_PATH}"
    )

model_package = joblib.load(
    MODEL_PATH
)

MODEL = model_package["model"]

MODEL_NAME = model_package[
    "model_name"
]

FEATURES = model_package[
    "features"
]


# ============================================================
# LOAD FEATURE DATA
# ============================================================

if not FEATURE_DATA_PATH.exists():

    raise FileNotFoundError(
        f"Feature dataset not found: "
        f"{FEATURE_DATA_PATH}"
    )

MONTHLY_DATA = pd.read_csv(
    FEATURE_DATA_PATH,
    parse_dates=["date"]
)


# ============================================================
# LOAD MODEL METRICS
# ============================================================

if METRICS_PATH.exists():

    MODEL_METRICS = pd.read_csv(
        METRICS_PATH
    )

else:

    MODEL_METRICS = pd.DataFrame()


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="Retail Sales Forecasting API",
    description=(
        "Machine learning API for "
        "monthly retail sales forecasting "
        "and business insights."
    ),
    version="1.0.0"
)


# ============================================================
# RESPONSE MODELS
# ============================================================

class ForecastResponse(BaseModel):

    forecast_month: str

    predicted_revenue: float

    model: str

    generated_at: str


# ============================================================
# ROOT ENDPOINT
# ============================================================

@app.get("/")
def root():

    return {

        "message":
            "Retail Sales Forecasting API",

        "status":
            "running",

        "model":
            MODEL_NAME,

        "frequency":
            "monthly"
    }


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health():

    return {

        "status":
            "healthy",

        "model_loaded":
            MODEL is not None,

        "model":
            MODEL_NAME
    }


# ============================================================
# MODEL INFORMATION
# ============================================================

@app.get("/model")
def model_information():

    return {

        "model":
            MODEL_NAME,

        "features":
            FEATURES,

        "forecast_frequency":
            "monthly"
    }


# ============================================================
# MODEL METRICS
# ============================================================

@app.get("/model-metrics")
def model_metrics():

    if MODEL_METRICS.empty:

        raise HTTPException(
            status_code=404,
            detail="Model metrics not available."
        )

    records = (
        MODEL_METRICS
        .replace(
            {
                np.nan:
                    None
            }
        )
        .to_dict(
            orient="records"
        )
    )

    return {

        "metrics":
            records
    }


# ============================================================
# HISTORICAL MONTHLY SALES
# ============================================================

@app.get("/insights/monthly-sales")
def monthly_sales():

    columns = [
        "date",
        "revenue",
        "sales",
        "average_price",
        "promotion_rate"
    ]

    available_columns = [
        column
        for column in columns
        if column in MONTHLY_DATA.columns
    ]

    data = (
        MONTHLY_DATA[
            available_columns
        ]
        .copy()
    )

    data["date"] = (
        data["date"]
        .dt.strftime("%Y-%m-%d")
    )

    return {

        "data":
            data.to_dict(
                orient="records"
            )
    }


# ============================================================
# FORECAST
# ============================================================

@app.get(
    "/forecast",
    response_model=ForecastResponse
)
def forecast(
    month: int,
    year: int
):

    # --------------------------------------------------------
    # Validate month
    # --------------------------------------------------------

    if month < 1 or month > 12:

        raise HTTPException(
            status_code=400,
            detail=(
                "Month must be between 1 and 12."
            )
        )

    # --------------------------------------------------------
    # Validate year
    # --------------------------------------------------------

    if year < 2010 or year > 2100:

        raise HTTPException(
            status_code=400,
            detail=(
                "Year must be between 2010 and 2100."
            )
        )

    # --------------------------------------------------------
    # Create target date
    # --------------------------------------------------------

    target_date = pd.Timestamp(
        year=year,
        month=month,
        day=1
    )

    # --------------------------------------------------------
    # We need historical data before target month
    # --------------------------------------------------------

    historical = (
        MONTHLY_DATA[
            MONTHLY_DATA["date"]
            < target_date
        ]
        .sort_values("date")
        .copy()
    )

    if len(historical) < 13:

        raise HTTPException(
            status_code=400,
            detail=(
                "Not enough historical data "
                "to generate this forecast."
            )
        )

    # --------------------------------------------------------
    # Create forecasting row
    # --------------------------------------------------------

    row = {}

    row["month_number"] = month

    row["year"] = year

    row["time_index"] = (
        len(MONTHLY_DATA)
    )

    # --------------------------------------------------------
    # Previous month information
    # --------------------------------------------------------

    previous = (
        historical
        .iloc[-1]
    )

    row[
        "previous_month_price"
    ] = previous[
        "average_price"
    ]

    row[
        "previous_month_promotion"
    ] = previous[
        "promotion_rate"
    ]

    # --------------------------------------------------------
    # Lag features
    # --------------------------------------------------------

    revenue_values = (
        historical[
            "revenue"
        ]
        .values
    )

    row["lag_1"] = (
        revenue_values[-1]
    )

    row["lag_2"] = (
        revenue_values[-2]
    )

    row["lag_3"] = (
        revenue_values[-3]
    )

    row["lag_6"] = (
        revenue_values[-6]
    )

    row["lag_12"] = (
        revenue_values[-12]
    )

    # --------------------------------------------------------
    # Rolling features
    # --------------------------------------------------------

    last_3 = (
        historical[
            "revenue"
        ]
        .tail(3)
    )

    last_6 = (
        historical[
            "revenue"
        ]
        .tail(6)
    )

    row[
        "rolling_3_mean"
    ] = last_3.mean()

    row[
        "rolling_6_mean"
    ] = last_6.mean()

    row[
        "rolling_3_std"
    ] = last_3.std()

    # --------------------------------------------------------
    # Seasonal encoding
    # --------------------------------------------------------

    row["month_sin"] = (
        np.sin(
            2 *
            np.pi *
            month /
            12
        )
    )

    row["month_cos"] = (
        np.cos(
            2 *
            np.pi *
            month /
            12
        )
    )

    # --------------------------------------------------------
    # Convert to DataFrame
    # --------------------------------------------------------

    input_data = pd.DataFrame(
        [row]
    )

    # --------------------------------------------------------
    # Ensure exact feature order
    # --------------------------------------------------------

    missing_features = [
        feature
        for feature in FEATURES
        if feature not in input_data.columns
    ]

    if missing_features:

        raise HTTPException(
            status_code=500,
            detail=(
                "Missing model features: "
                f"{missing_features}"
            )
        )

    input_data = (
        input_data[
            FEATURES
        ]
    )

    # --------------------------------------------------------
    # Prediction
    # --------------------------------------------------------

    prediction = MODEL.predict(
        input_data
    )[0]

    prediction = max(
        0,
        float(prediction)
    )

    # --------------------------------------------------------
    # Response
    # --------------------------------------------------------

    return {

        "forecast_month":
            target_date.strftime(
                "%Y-%m"
            ),

        "predicted_revenue":
            round(
                prediction,
                2
            ),

        "model":
            MODEL_NAME,

        "generated_at":
            datetime.utcnow()
            .isoformat() +
            "Z"
    }


# ============================================================
# STARTUP INFORMATION
# ============================================================

@app.on_event("startup")
def startup_event():

    print(
        "\n============================================"
    )

    print(
        " RETAIL SALES FORECASTING ML API"
    )

    print(
        "============================================"
    )

    print(
        f"Model: {MODEL_NAME}"
    )

    print(
        f"Features: {len(FEATURES)}"
    )

    print(
        f"Model path: {MODEL_PATH}"
    )

    print(
        "API ready."
    )

    print(
        "============================================\n"
    )