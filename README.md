# Retail Sales Forecasting & Insights Dashboard

Final portfolio version: a **Data Science / ML-first** retail forecasting application using the UCI Online Retail dataset.

## Portfolio emphasis
- Data Science / ML: ~60–65%
- SQL / analytics: ~15–20%
- Backend/API: ~8–10%
- Frontend: ~8–10%
- Testing/documentation: ~3–5%

## Dataset
UCI Online Retail Dataset: https://archive.ics.uci.edu/dataset/352/online+retail
541,909 transaction rows from a UK online retailer (Dec 2010–Dec 2011). The project downloads the official ZIP at runtime.

## ML workflow
Raw data → cleaning → EDA → monthly aggregation → lag/rolling feature engineering → chronological holdout → baseline + Linear Regression + Random Forest → MAE/RMSE/R² → feature importance → saved model → API → dashboard.

The forecasting target is **monthly net revenue**. Negative quantities are retained as returns/cancellations, so the target reflects net transaction revenue. Time-series rows are never randomly shuffled.

## Run
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_dataset.py
python scripts/run_pipeline.py
python -m ml_service.app
# in another terminal
cd backend && npm install && npm start
# in another terminal
cd frontend && npm install && npm run dev
```

## Outputs
- `outputs/figures/` EDA and actual-vs-predicted charts
- `outputs/metrics/model_comparison.csv`
- `outputs/metrics/feature_importance.csv`
- `outputs/metrics/run_summary.json`
- `data/retail_sales.db`
- `models/best_model.joblib`

## Interview focus
Be able to explain data quality decisions, why returns are handled, why chronological splitting is required, how lag features avoid future leakage, why MAE/RMSE/R² differ, why the selected model won, and how Python/Node/React communicate.

## Limitation
This is a portfolio forecasting system. The source covers a limited historical period, so forecasts are estimates rather than guaranteed future demand.
