const express = require("express");
const cors = require("cors");
const sqlite3 = require("sqlite3").verbose();

const path = require("path");

const app = express();

const PORT = 5000;

const ML_SERVICE_URL = "http://127.0.0.1:8000";


// ============================================================
// MIDDLEWARE
// ============================================================

app.use(
    cors()
);

app.use(
    express.json()
);


// ============================================================
// DATABASE
// ============================================================

const DATABASE_PATH = path.join(
    __dirname,
    "..",
    "data",
    "retail_sales.db"
);

const db = new sqlite3.Database(
    DATABASE_PATH,
    (error) => {

        if (error) {

            console.error(
                "Database connection failed:",
                error.message
            );

        } else {

            console.log(
                "Connected to SQLite database."
            );
        }
    }
);


// ============================================================
// HELPER: DATABASE ALL
// ============================================================

function dbAll(
    sql,
    params = []
) {

    return new Promise(
        (resolve, reject) => {

            db.all(
                sql,
                params,
                (error, rows) => {

                    if (error) {

                        reject(error);

                    } else {

                        resolve(rows);
                    }
                }
            );
        }
    );
}


// ============================================================
// HELPER: DATABASE GET
// ============================================================

function dbGet(
    sql,
    params = []
) {

    return new Promise(
        (resolve, reject) => {

            db.get(
                sql,
                params,
                (error, row) => {

                    if (error) {

                        reject(error);

                    } else {

                        resolve(row);
                    }
                }
            );
        }
    );
}


// ============================================================
// ROOT
// ============================================================

app.get(
    "/",
    (req, res) => {

        res.json({

            message:
                "Retail Sales Forecasting Backend",

            status:
                "running",

            port:
                PORT,

            ml_service:
                ML_SERVICE_URL
        });
    }
);


// ============================================================
// HEALTH
// ============================================================

app.get(
    "/api/health",
    async (req, res) => {

        try {

            const result = await dbGet(
                `
                SELECT COUNT(*) AS count
                FROM sales_cleaned
                `
            );

            res.json({

                status:
                    "healthy",

                database:
                    "connected",

                sales_records:
                    result.count,

                ml_service:
                    ML_SERVICE_URL
            });

        } catch (error) {

            res.status(500).json({

                status:
                    "unhealthy",

                error:
                    error.message
            });
        }
    }
);


// ============================================================
// DASHBOARD SUMMARY
// ============================================================

app.get(
    "/api/dashboard/summary",
    async (req, res) => {

        try {

            const summary = await dbGet(
                `
                SELECT
                    COUNT(*) AS total_records,
                    SUM(sales) AS total_sales,
                    SUM(revenue) AS total_revenue,
                    AVG(price) AS average_price,
                    COUNT(DISTINCT store_id)
                        AS total_stores,
                    COUNT(DISTINCT item_id)
                        AS total_items
                FROM sales_cleaned
                `
            );

            const topStore = await dbGet(
                `
                SELECT
                    store_id,
                    SUM(revenue) AS revenue
                FROM sales_cleaned
                GROUP BY store_id
                ORDER BY revenue DESC
                LIMIT 1
                `
            );

            const topItem = await dbGet(
                `
                SELECT
                    item_id,
                    SUM(revenue) AS revenue
                FROM sales_cleaned
                GROUP BY item_id
                ORDER BY revenue DESC
                LIMIT 1
                `
            );

            res.json({

                total_records:
                    summary.total_records,

                total_sales:
                    summary.total_sales,

                total_revenue:
                    summary.total_revenue,

                average_price:
                    summary.average_price,

                total_stores:
                    summary.total_stores,

                total_items:
                    summary.total_items,

                top_store:
                    topStore,

                top_item:
                    topItem
            });

        } catch (error) {

            res.status(500).json({

                error:
                    error.message
            });
        }
    }
);


// ============================================================
// MONTHLY SALES
// ============================================================

app.get(
    "/api/insights/monthly-sales",
    async (req, res) => {

        try {

            const rows = await dbAll(
                `
                SELECT
                    date,
                    revenue,
                    sales,
                    average_price,
                    promotion_rate
                FROM monthly_sales_summary
                ORDER BY date
                `
            );

            res.json({

                data:
                    rows
            });

        } catch (error) {

            res.status(500).json({

                error:
                    error.message
            });
        }
    }
);


// ============================================================
// STORE SALES
// ============================================================

app.get(
    "/api/insights/store-sales",
    async (req, res) => {

        try {

            const rows = await dbAll(
                `
                SELECT
                    store_id,
                    SUM(sales) AS total_sales,
                    SUM(revenue) AS total_revenue,
                    AVG(price) AS average_price
                FROM sales_cleaned
                GROUP BY store_id
                ORDER BY total_revenue DESC
                `
            );

            res.json({

                data:
                    rows
            });

        } catch (error) {

            res.status(500).json({

                error:
                    error.message
            });
        }
    }
);


// ============================================================
// ITEM SALES
// ============================================================

app.get(
    "/api/insights/item-sales",
    async (req, res) => {

        try {

            const rows = await dbAll(
                `
                SELECT
                    item_id,
                    SUM(sales) AS total_sales,
                    SUM(revenue) AS total_revenue,
                    AVG(price) AS average_price
                FROM sales_cleaned
                GROUP BY item_id
                ORDER BY total_revenue DESC
                `
            );

            res.json({

                data:
                    rows
            });

        } catch (error) {

            res.status(500).json({

                error:
                    error.message
            });
        }
    }
);


// ============================================================
// PROMOTION ANALYSIS
// ============================================================

app.get(
    "/api/insights/promotion",
    async (req, res) => {

        try {

            const rows = await dbAll(
                `
                SELECT
                    promo,
                    COUNT(*) AS records,
                    AVG(sales) AS average_sales,
                    SUM(sales) AS total_sales,
                    AVG(revenue) AS average_revenue,
                    SUM(revenue) AS total_revenue
                FROM sales_cleaned
                GROUP BY promo
                ORDER BY promo
                `
            );

            res.json({

                data:
                    rows
            });

        } catch (error) {

            res.status(500).json({

                error:
                    error.message
            });
        }
    }
);


// ============================================================
// MODEL METRICS
// ============================================================

app.get(
    "/api/model-metrics",
    async (req, res) => {

        try {

            const rows = await dbAll(
                `
                SELECT
                    model,
                    MAE,
                    RMSE,
                    R2
                FROM model_runs
                `
            );

            res.json({

                data:
                    rows
            });

        } catch (error) {

            res.status(500).json({

                error:
                    error.message
            });
        }
    }
);


// ============================================================
// ML MODEL INFORMATION
// ============================================================

app.get(
    "/api/model",
    async (req, res) => {

        try {

            const response =
                await fetch(
                    `${ML_SERVICE_URL}/model`
                );

            if (!response.ok) {

                throw new Error(
                    "ML service returned an error."
                );
            }

            const data =
                await response.json();

            res.json(data);

        } catch (error) {

            res.status(503).json({

                error:
                    "ML service is unavailable.",

                details:
                    error.message
            });
        }
    }
);


// ============================================================
// FORECAST
// ============================================================

app.get(
    "/api/forecast",
    async (req, res) => {

        try {

            const month =
                Number(req.query.month);

            const year =
                Number(req.query.year);

            if (
                !Number.isInteger(month) ||
                month < 1 ||
                month > 12
            ) {

                return res.status(400).json({

                    error:
                        "Month must be an integer between 1 and 12."
                });
            }

            if (
                !Number.isInteger(year) ||
                year < 2010 ||
                year > 2100
            ) {

                return res.status(400).json({

                    error:
                        "Year must be an integer between 2010 and 2100."
                });
            }

            const url =
                `${ML_SERVICE_URL}/forecast` +
                `?month=${month}` +
                `&year=${year}`;

            const response =
                await fetch(url);

            const data =
                await response.json();

            if (!response.ok) {

                return res.status(
                    response.status
                ).json(data);
            }

            res.json(data);

        } catch (error) {

            res.status(503).json({

                error:
                    "Unable to connect to ML service.",

                details:
                    error.message
            });
        }
    }
);


// ============================================================
// RECENT MONTHS
// ============================================================

app.get(
    "/api/insights/recent",
    async (req, res) => {

        try {

            const rows = await dbAll(
                `
                SELECT
                    date,
                    revenue,
                    sales
                FROM monthly_sales_summary
                ORDER BY date DESC
                LIMIT 12
                `
            );

            res.json({

                data:
                    rows.reverse()
            });

        } catch (error) {

            res.status(500).json({

                error:
                    error.message
            });
        }
    }
);


// ============================================================
// ERROR HANDLER
// ============================================================

app.use(
    (error, req, res, next) => {

        console.error(error);

        res.status(500).json({

            error:
                "Internal server error."
        });
    }
);


// ============================================================
// START SERVER
// ============================================================

app.listen(
    PORT,
    () => {

        console.log(
            "\n=========================================="
        );

        console.log(
            " RETAIL SALES FORECASTING BACKEND"
        );

        console.log(
            "=========================================="
        );

        console.log(
            `Server running at http://localhost:${PORT}`
        );

        console.log(
            `ML service: ${ML_SERVICE_URL}`
        );

        console.log(
            `Database: ${DATABASE_PATH}`
        );

        console.log(
            "==========================================\n"
        );
    }
);