from pathlib import Path
import sqlite3
import json

import pandas as pd
import numpy as np
import joblib

import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


# ============================================================
# PROJECT PATHS
# ============================================================

ROOT = Path(__file__).resolve().parent

RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
OUTPUT_DIR = ROOT / "outputs"
FIGURE_DIR = OUTPUT_DIR / "figures"
METRICS_DIR = OUTPUT_DIR / "metrics"
MODEL_DIR = ROOT / "models"

for folder in [
    PROCESSED_DIR,
    OUTPUT_DIR,
    FIGURE_DIR,
    METRICS_DIR,
    MODEL_DIR
]:
    folder.mkdir(parents=True, exist_ok=True)


# ============================================================
# 1. LOAD DATA
# ============================================================

def load_data():

    print("\n========== DATA LOADING ==========")

    path = RAW_DIR / "retail_sales.csv"

    if not path.exists():
        raise FileNotFoundError(
            "retail_sales.csv was not found in data/raw/"
        )

    print(f"Loading: {path}")

    columns = [
        "date",
        "store_id",
        "item_id",
        "sales",
        "price",
        "promo",
        "weekday",
        "month"
    ]

    df = pd.read_csv(
        path,
        usecols=columns
    )

    print(
        f"Original rows: {len(df):,}"
    )

    print(
        f"Memory usage: "
        f"{df.memory_usage(deep=True).sum() / 1024**2:.2f} MB"
    )

    return df


# ============================================================
# 2. DATA CLEANING
# ============================================================

def clean(df):

    print("\n========== DATA CLEANING ==========")

    original_rows = len(df)

    # --------------------------------------------------------
    # Standardize column names
    # --------------------------------------------------------

    df.columns = (
        df.columns
        .astype(str)
        .str.strip()
        .str.lower()
        .str.replace(" ", "_", regex=False)
    )

    expected_columns = [
        "date",
        "store_id",
        "item_id",
        "sales",
        "price",
        "promo",
        "weekday",
        "month"
    ]

    missing_columns = [
        column
        for column in expected_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    # --------------------------------------------------------
    # Convert data types
    # --------------------------------------------------------

    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce"
    )

    numeric_columns = [
        "sales",
        "price",
        "promo",
        "weekday",
        "month"
    ]

    for column in numeric_columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # --------------------------------------------------------
    # Missing values
    # --------------------------------------------------------

    missing_before = int(
        df.isna()
        .sum()
        .sum()
    )

    df = df.dropna(
        subset=[
            "date",
            "store_id",
            "item_id",
            "sales",
            "price",
            "promo"
        ]
    )

    print(
        f"Missing values before cleaning: "
        f"{missing_before:,}"
    )

    # --------------------------------------------------------
    # Exact duplicates
    # --------------------------------------------------------

    duplicate_count = int(
        df.duplicated().sum()
    )

    df = df.drop_duplicates()

    print(
        f"Duplicates removed: "
        f"{duplicate_count:,}"
    )

    # --------------------------------------------------------
    # Business-key duplicate check
    # --------------------------------------------------------

    business_key_duplicates = int(
        df.duplicated(
            subset=[
                "date",
                "store_id",
                "item_id"
            ]
        ).sum()
    )

    print(
        "Duplicate date/store/item records: "
        f"{business_key_duplicates:,}"
    )

    # --------------------------------------------------------
    # Invalid values
    # --------------------------------------------------------

    negative_sales = int(
        (df["sales"] < 0).sum()
    )

    zero_sales = int(
        (df["sales"] == 0).sum()
    )

    negative_price = int(
        (df["price"] < 0).sum()
    )

    zero_price = int(
        (df["price"] == 0).sum()
    )

    invalid_promo = int(
        (~df["promo"].isin([0, 1])).sum()
    )

    print(
        f"Negative sales: {negative_sales:,}"
    )

    print(
        f"Zero sales: {zero_sales:,}"
    )

    print(
        f"Negative prices: {negative_price:,}"
    )

    print(
        f"Zero prices: {zero_price:,}"
    )

    print(
        f"Invalid promotion values: "
        f"{invalid_promo:,}"
    )

    # Remove clearly invalid records
    invalid_mask = (
        (df["sales"] < 0) |
        (df["price"] <= 0) |
        (~df["promo"].isin([0, 1]))
    )

    invalid_rows = int(
        invalid_mask.sum()
    )

    if invalid_rows > 0:

        df = df[
            ~invalid_mask
        ].copy()

    # --------------------------------------------------------
    # Date consistency
    # --------------------------------------------------------

    calculated_month = (
        df["date"].dt.month
    )

    month_mismatch = int(
        (
            df["month"] !=
            calculated_month
        ).sum()
    )

    print(
        f"Month/date mismatches: "
        f"{month_mismatch:,}"
    )

    if month_mismatch > 0:

        df["month"] = calculated_month

    calculated_weekday = (
        df["date"].dt.dayofweek + 1
    )

    weekday_mismatch = int(
        (
            df["weekday"] !=
            calculated_weekday
        ).sum()
    )

    print(
        f"Weekday/date mismatches: "
        f"{weekday_mismatch:,}"
    )

    if weekday_mismatch > 0:

        df["weekday"] = (
            calculated_weekday
        )

    # --------------------------------------------------------
    # Store and item information
    # --------------------------------------------------------

    print(
        f"Unique stores: "
        f"{df['store_id'].nunique():,}"
    )

    print(
        f"Unique items: "
        f"{df['item_id'].nunique():,}"
    )

    # --------------------------------------------------------
    # Outlier analysis
    # --------------------------------------------------------

    q1 = df["sales"].quantile(0.25)

    q3 = df["sales"].quantile(0.75)

    iqr = q3 - q1

    lower_bound = (
        q1 - 1.5 * iqr
    )

    upper_bound = (
        q3 + 1.5 * iqr
    )

    outlier_count = int(
        (
            (df["sales"] < lower_bound) |
            (df["sales"] > upper_bound)
        ).sum()
    )

    print(
        f"Sales outliers detected: "
        f"{outlier_count:,}"
    )

    print(
        "Outliers are retained because "
        "they may represent legitimate "
        "high-demand observations."
    )

    # --------------------------------------------------------
    # Feature engineering
    # --------------------------------------------------------

    df["year"] = (
        df["date"].dt.year
    )

    df["month_number"] = (
        df["date"].dt.month
    )

    df["quarter"] = (
        df["date"].dt.quarter
    )

    df["day_of_month"] = (
        df["date"].dt.day
    )

    df["day_of_year"] = (
        df["date"].dt.dayofyear
    )

    df["week_of_year"] = (
        df["date"]
        .dt.isocalendar()
        .week
        .astype(int)
    )

    # Revenue
    df["revenue"] = (
        df["sales"] *
        df["price"]
    )

    # --------------------------------------------------------
    # Sort chronologically
    # --------------------------------------------------------

    df = (
        df
        .sort_values(
            [
                "date",
                "store_id",
                "item_id"
            ]
        )
        .reset_index(drop=True)
    )

    # --------------------------------------------------------
    # Final report
    # --------------------------------------------------------

    final_missing = int(
        df.isna()
        .sum()
        .sum()
    )

    final_duplicates = int(
        df.duplicated().sum()
    )

    removed_rows = (
        original_rows -
        len(df)
    )

    print(
        "\n========== FINAL DATA QUALITY REPORT =========="
    )

    print(
        f"Original rows: "
        f"{original_rows:,}"
    )

    print(
        f"Final rows: "
        f"{len(df):,}"
    )

    print(
        f"Rows removed: "
        f"{removed_rows:,}"
    )

    print(
        f"Remaining missing values: "
        f"{final_missing:,}"
    )

    print(
        f"Remaining duplicates: "
        f"{final_duplicates:,}"
    )

    print(
        f"Date range: "
        f"{df['date'].min().date()} "
        f"→ "
        f"{df['date'].max().date()}"
    )

    # --------------------------------------------------------
    # Save cleaned data
    # --------------------------------------------------------

    cleaned_path = (
        PROCESSED_DIR /
        "retail_sales_cleaned.csv"
    )

    df.to_csv(
        cleaned_path,
        index=False
    )

    print(
        f"Cleaned dataset saved to: "
        f"{cleaned_path}"
    )

    return df, original_rows


# ============================================================
# 3. EXPLORATORY DATA ANALYSIS
# ============================================================

def eda(df):

    print(
        "\n========== "
        "EXPLORATORY DATA ANALYSIS "
        "=========="
    )

    # --------------------------------------------------------
    # Monthly revenue
    # --------------------------------------------------------

    monthly = (
        df
        .groupby(
            df["date"].dt.to_period("M")
        )
        .agg(
            revenue=("revenue", "sum"),
            sales=("sales", "sum"),
            average_price=("price", "mean"),
            promotion_rate=("promo", "mean")
        )
        .reset_index()
    )

    monthly["month"] = (
        monthly["date"]
        .dt.to_timestamp()
    )

    monthly = (
        monthly
        .drop(columns=["date"])
        .sort_values("month")
    )

    # --------------------------------------------------------
    # Monthly revenue chart
    # --------------------------------------------------------

    plt.figure(
        figsize=(12, 5)
    )

    plt.plot(
        monthly["month"],
        monthly["revenue"],
        marker="o"
    )

    plt.title(
        "Monthly Revenue Trend"
    )

    plt.xlabel("Month")

    plt.ylabel("Revenue")

    plt.xticks(
        rotation=45
    )

    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR /
        "monthly_revenue.png",
        dpi=160
    )

    plt.close()

    # --------------------------------------------------------
    # Store analysis
    # --------------------------------------------------------

    store_revenue = (
        df
        .groupby("store_id")["revenue"]
        .sum()
        .sort_values(
            ascending=False
        )
        .head(10)
        .reset_index()
    )

    plt.figure(
        figsize=(10, 6)
    )

    sns.barplot(
        data=store_revenue,
        x="revenue",
        y="store_id"
    )

    plt.title(
        "Top Stores by Revenue"
    )

    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR /
        "top_stores.png",
        dpi=160
    )

    plt.close()

    # --------------------------------------------------------
    # Item analysis
    # --------------------------------------------------------

    item_revenue = (
        df
        .groupby("item_id")["revenue"]
        .sum()
        .sort_values(
            ascending=False
        )
        .head(10)
        .reset_index()
    )

    item_revenue.to_csv(
        OUTPUT_DIR /
        "top_items.csv",
        index=False
    )

    # --------------------------------------------------------
    # Promotion analysis
    # --------------------------------------------------------

    promotion_analysis = (
        df
        .groupby("promo")
        .agg(
            average_sales=("sales", "mean"),
            average_revenue=("revenue", "mean"),
            total_sales=("sales", "sum"),
            total_revenue=("revenue", "sum"),
            records=("sales", "count")
        )
        .reset_index()
    )

    promotion_analysis.to_csv(
        OUTPUT_DIR /
        "promotion_analysis.csv",
        index=False
    )

    # --------------------------------------------------------
    # Monthly summary
    # --------------------------------------------------------

    monthly.to_csv(
        PROCESSED_DIR /
        "monthly_sales_summary.csv",
        index=False
    )

    print(
        f"Monthly observations: "
        f"{len(monthly)}"
    )

    print(
        "EDA completed."
    )


# ============================================================
# 4. MONTHLY FEATURE ENGINEERING
# ============================================================

def make_features(df):

    print(
        "\n========== "
        "MONTHLY FEATURE ENGINEERING "
        "=========="
    )

    # --------------------------------------------------------
    # Aggregate daily records into monthly records
    # --------------------------------------------------------

    monthly = (
        df
        .groupby(
            df["date"].dt.to_period("M")
        )
        .agg(
            revenue=("revenue", "sum"),
            sales=("sales", "sum"),
            average_price=("price", "mean"),
            promotion_rate=("promo", "mean")
        )
        .reset_index()
    )

    monthly["date"] = (
        monthly["date"]
        .dt.to_timestamp()
    )

    monthly = (
        monthly
        .sort_values("date")
        .reset_index(drop=True)
    )

    # --------------------------------------------------------
    # Calendar features
    # --------------------------------------------------------

    monthly["month_number"] = (
        monthly["date"].dt.month
    )

    monthly["year"] = (
        monthly["date"].dt.year
    )

    monthly["quarter"] = (
        monthly["date"].dt.quarter
    )

    monthly["time_index"] = (
        np.arange(len(monthly))
    )

    # --------------------------------------------------------
    # Historical price and promotion features
    #
    # IMPORTANT:
    # These use ONLY previous months.
    # We do not use the current month's values
    # to predict the current month's revenue.
    # --------------------------------------------------------

    monthly["previous_month_price"] = (
        monthly["average_price"]
        .shift(1)
    )

    monthly["previous_month_promotion"] = (
        monthly["promotion_rate"]
        .shift(1)
    )

    # --------------------------------------------------------
    # Revenue lag features
    # --------------------------------------------------------

    monthly["lag_1"] = (
        monthly["revenue"]
        .shift(1)
    )

    monthly["lag_2"] = (
        monthly["revenue"]
        .shift(2)
    )

    monthly["lag_3"] = (
        monthly["revenue"]
        .shift(3)
    )

    monthly["lag_6"] = (
        monthly["revenue"]
        .shift(6)
    )

    monthly["lag_12"] = (
        monthly["revenue"]
        .shift(12)
    )

    # --------------------------------------------------------
    # Rolling statistics
    #
    # shift(1) ensures the current target month
    # is not included in its own rolling features.
    # --------------------------------------------------------

    monthly["rolling_3_mean"] = (
        monthly["revenue"]
        .shift(1)
        .rolling(3)
        .mean()
    )

    monthly["rolling_6_mean"] = (
        monthly["revenue"]
        .shift(1)
        .rolling(6)
        .mean()
    )

    monthly["rolling_3_std"] = (
        monthly["revenue"]
        .shift(1)
        .rolling(3)
        .std()
    )

    # --------------------------------------------------------
    # Seasonal encoding
    # --------------------------------------------------------

    monthly["month_sin"] = (
        np.sin(
            2 * np.pi *
            monthly["month_number"] /
            12
        )
    )

    monthly["month_cos"] = (
        np.cos(
            2 * np.pi *
            monthly["month_number"] /
            12
        )
    )

    # --------------------------------------------------------
    # Save feature dataset
    # --------------------------------------------------------

    feature_path = (
        PROCESSED_DIR /
        "monthly_features.csv"
    )

    monthly.to_csv(
        feature_path,
        index=False
    )

    print(
        f"Monthly observations: "
        f"{len(monthly)}"
    )

    print(
        f"Feature dataset saved: "
        f"{feature_path}"
    )

    return monthly


# ============================================================
# 5. MACHINE LEARNING
# ============================================================

def train(monthly):

    print(
        "\n========== "
        "MACHINE LEARNING "
        "=========="
    )

    # --------------------------------------------------------
    # Features known before the forecast month
    # --------------------------------------------------------

    features = [

        "month_number",

        "year",

        "time_index",

        "previous_month_price",

        "previous_month_promotion",

        "lag_1",

        "lag_2",

        "lag_3",

        "lag_6",

        "lag_12",

        "rolling_3_mean",

        "rolling_6_mean",

        "rolling_3_std",

        "month_sin",

        "month_cos"
    ]

    # --------------------------------------------------------
    # Remove rows without enough historical information
    # --------------------------------------------------------

    data = (
        monthly
        .dropna(
            subset=
            features +
            ["revenue"]
        )
        .copy()
    )

    if len(data) < 20:

        raise ValueError(
            "Not enough observations after "
            "feature engineering."
        )

    print(
        f"Usable observations: "
        f"{len(data)}"
    )

    # --------------------------------------------------------
    # Chronological train/test split
    #
    # No random shuffle because this is time-series data.
    # --------------------------------------------------------

    split_index = int(
        len(data) * 0.80
    )

    train_data = (
        data.iloc[:split_index]
        .copy()
    )

    test_data = (
        data.iloc[split_index:]
        .copy()
    )

    X_train = train_data[
        features
    ]

    y_train = train_data[
        "revenue"
    ]

    X_test = test_data[
        features
    ]

    y_test = test_data[
        "revenue"
    ]

    print(
        f"Training observations: "
        f"{len(train_data)}"
    )

    print(
        f"Testing observations: "
        f"{len(test_data)}"
    )

    print(
        f"Training period: "
        f"{train_data['date'].min().date()} "
        f"→ "
        f"{train_data['date'].max().date()}"
    )

    print(
        f"Testing period: "
        f"{test_data['date'].min().date()} "
        f"→ "
        f"{test_data['date'].max().date()}"
    )

    # ========================================================
    # BASELINE
    # ========================================================

    baseline_predictions = (
        test_data["lag_1"]
        .values
    )

    # ========================================================
    # LINEAR REGRESSION
    # ========================================================

    linear_model = (
        LinearRegression()
    )

    linear_model.fit(
        X_train,
        y_train
    )

    linear_predictions = (
        linear_model
        .predict(X_test)
    )

    # ========================================================
    # RANDOM FOREST
    # ========================================================

    random_forest = (
        RandomForestRegressor(
            n_estimators=300,
            max_depth=8,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        )
    )

    random_forest.fit(
        X_train,
        y_train
    )

    random_forest_predictions = (
        random_forest
        .predict(X_test)
    )

    # ========================================================
    # EVALUATION
    # ========================================================

    def evaluate(
        model_name,
        predictions
    ):

        return {

            "model":
                model_name,

            "MAE":
                mean_absolute_error(
                    y_test,
                    predictions
                ),

            "RMSE":
                np.sqrt(
                    mean_squared_error(
                        y_test,
                        predictions
                    )
                ),

            "R2":
                r2_score(
                    y_test,
                    predictions
                )
        }

    results = [

        evaluate(
            "Baseline (Previous Month)",
            baseline_predictions
        ),

        evaluate(
            "Linear Regression",
            linear_predictions
        ),

        evaluate(
            "Random Forest",
            random_forest_predictions
        )
    ]

    metrics = (
        pd.DataFrame(results)
        .sort_values(
            ["MAE", "RMSE"]
        )
        .reset_index(drop=True)
    )

    # --------------------------------------------------------
    # Save model comparison
    # --------------------------------------------------------

    metrics_path = (
        METRICS_DIR /
        "model_comparison.csv"
    )

    metrics.to_csv(
        metrics_path,
        index=False
    )

    # ========================================================
    # SELECT BEST ML MODEL
    # ========================================================

    ml_metrics = metrics[
        metrics["model"]
        !=
        "Baseline (Previous Month)"
    ]

    best_model_name = (
        ml_metrics
        .sort_values(
            ["MAE", "RMSE"]
        )
        .iloc[0]["model"]
    )

    if (
        best_model_name ==
        "Linear Regression"
    ):

        best_model = (
            linear_model
        )

        best_predictions = (
            linear_predictions
        )

    else:

        best_model = (
            random_forest
        )

        best_predictions = (
            random_forest_predictions
        )

    # ========================================================
    # SAVE BEST MODEL
    # ========================================================

    model_path = (
        MODEL_DIR /
        "best_model.joblib"
    )

    joblib.dump(
        {
            "model":
                best_model,

            "model_name":
                best_model_name,

            "features":
                features,

            "frequency":
                "monthly"
        },
        model_path
    )

    # ========================================================
    # ACTUAL VS PREDICTED
    # ========================================================

    plt.figure(
        figsize=(12, 5)
    )

    plt.plot(
        test_data["date"],
        y_test.values,
        marker="o",
        label="Actual"
    )

    plt.plot(
        test_data["date"],
        best_predictions,
        marker="o",
        label="Predicted"
    )

    plt.title(
        "Actual vs Predicted Monthly Revenue"
    )

    plt.xlabel("Month")

    plt.ylabel("Revenue")

    plt.legend()

    plt.xticks(
        rotation=45
    )

    plt.tight_layout()

    plt.savefig(
        FIGURE_DIR /
        "actual_vs_predicted.png",
        dpi=160
    )

    plt.close()

    # ========================================================
    # FEATURE IMPORTANCE
    # ========================================================

    if hasattr(
        best_model,
        "feature_importances_"
    ):

        importance = (
            best_model
            .feature_importances_
        )

    else:

        importance = (
            np.abs(
                best_model.coef_
            )
        )

    feature_importance = (
        pd.DataFrame(
            {
                "feature":
                    features,

                "importance":
                    importance
            }
        )
        .sort_values(
            "importance",
            ascending=False
        )
    )

    feature_importance.to_csv(
        METRICS_DIR /
        "feature_importance.csv",
        index=False
    )

    # ========================================================
    # SAVE RUN SUMMARY
    # ========================================================

    summary = {

        "frequency":
            "monthly",

        "usable_observations":
            int(len(data)),

        "training_rows":
            int(len(train_data)),

        "testing_rows":
            int(len(test_data)),

        "training_start":
            str(
                train_data["date"].min()
            ),

        "training_end":
            str(
                train_data["date"].max()
            ),

        "testing_start":
            str(
                test_data["date"].min()
            ),

        "testing_end":
            str(
                test_data["date"].max()
            ),

        "best_ml_model":
            best_model_name,

        "metrics":
            metrics.to_dict(
                orient="records"
            )
    }

    summary_path = (
        METRICS_DIR /
        "run_summary.json"
    )

    summary_path.write_text(
        json.dumps(
            summary,
            indent=2,
            default=str
        ),
        encoding="utf-8"
    )

    # ========================================================
    # PRINT RESULTS
    # ========================================================

    print(
        "\nModel Results:"
    )

    print(
        metrics.to_string(
            index=False
        )
    )

    print(
        f"\nBest ML model: "
        f"{best_model_name}"
    )

    print(
        f"Saved model: "
        f"{model_path}"
    )

    return (
        metrics,
        best_model_name,
        monthly
    )


# ============================================================
# 6. SQLITE DATABASE
# ============================================================

def create_database(
    df,
    monthly,
    metrics
):

    print(
        "\n========== "
        "SQL DATABASE "
        "=========="
    )

    database_path = (
        ROOT /
        "data" /
        "retail_sales.db"
    )

    connection = sqlite3.connect(
        database_path
    )

    # --------------------------------------------------------
    # Cleaned sales
    # --------------------------------------------------------

    df.to_sql(
        "sales_cleaned",
        connection,
        if_exists="replace",
        index=False
    )

    # --------------------------------------------------------
    # Monthly summary
    # --------------------------------------------------------

    monthly.to_sql(
        "monthly_sales_summary",
        connection,
        if_exists="replace",
        index=False
    )

    # --------------------------------------------------------
    # Model results
    # --------------------------------------------------------

    metrics.to_sql(
        "model_runs",
        connection,
        if_exists="replace",
        index=False
    )

    # --------------------------------------------------------
    # Index
    # --------------------------------------------------------

    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS
        idx_sales_date
        ON sales_cleaned(date)
        """
    )

    connection.commit()

    connection.close()

    print(
        f"Database created: "
        f"{database_path}"
    )


# ============================================================
# 7. MAIN PIPELINE
# ============================================================

def main():

    print(
        "\n"
        "====================================================\n"
        " RETAIL SALES FORECASTING & INSIGHTS\n"
        " FINAL MONTHLY DATA SCIENCE / ML PIPELINE\n"
        "===================================================="
    )

    # --------------------------------------------------------
    # 1. Load data
    # --------------------------------------------------------

    df = load_data()

    # --------------------------------------------------------
    # 2. Clean data
    # --------------------------------------------------------

    df, original_rows = clean(df)

    # --------------------------------------------------------
    # 3. Exploratory Data Analysis
    # --------------------------------------------------------

    eda(df)

    # --------------------------------------------------------
    # 4. Feature engineering
    # --------------------------------------------------------

    monthly = make_features(df)

    # --------------------------------------------------------
    # 5. Machine learning
    # --------------------------------------------------------

    metrics, best_model, monthly = train(
        monthly
    )

    # --------------------------------------------------------
    # 6. SQLite database
    # --------------------------------------------------------

    create_database(
        df,
        monthly,
        metrics
    )

    # --------------------------------------------------------
    # Final summary
    # --------------------------------------------------------

    print(
        "\n===================================================="
    )

    print(
        " PIPELINE COMPLETED SUCCESSFULLY"
    )

    print(
        "===================================================="
    )

    print(
        f"Original rows : "
        f"{original_rows:,}"
    )

    print(
        f"Cleaned rows  : "
        f"{len(df):,}"
    )

    print(
        f"Monthly observations : "
        f"{len(monthly)}"
    )

    print(
        f"Best ML model : "
        f"{best_model}"
    )

    print(
        "\nGenerated:"
    )

    print("✓ Cleaned dataset")
    print("✓ Data quality validation")
    print("✓ EDA visualizations")
    print("✓ Monthly aggregation")
    print("✓ Lag features")
    print("✓ Rolling features")
    print("✓ Historical price/promotion features")
    print("✓ Seasonal features")
    print("✓ Baseline model")
    print("✓ Linear Regression")
    print("✓ Random Forest")
    print("✓ MAE / RMSE / R²")
    print("✓ Feature importance")
    print("✓ Actual vs predicted chart")
    print("✓ Saved ML model")
    print("✓ SQLite database")


if __name__ == "__main__":
    main()