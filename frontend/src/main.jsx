import React, {
    useEffect,
    useState
} from "react";

import {
    createRoot
} from "react-dom/client";

import {
    LineChart,
    Line,
    BarChart,
    Bar,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend,
    ResponsiveContainer
} from "recharts";

import "./style.css";


const API_URL =
    "http://localhost:5000/api";


function formatNumber(value) {

    if (
        value === null ||
        value === undefined
    ) {
        return "0";
    }

    return Number(value)
        .toLocaleString(
            "en-IN",
            {
                maximumFractionDigits: 0
            }
        );
}


function formatRevenue(value) {

    if (
        value === null ||
        value === undefined
    ) {
        return "₹0";
    }

    const number =
        Number(value);

    if (
        Math.abs(number) >=
        10000000
    ) {

        return (
            "₹" +
            (
                number / 10000000
            ).toFixed(2) +
            " Cr"
        );
    }

    if (
        Math.abs(number) >=
        100000
    ) {

        return (
            "₹" +
            (
                number / 100000
            ).toFixed(2) +
            " L"
        );
    }

    return (
        "₹" +
        number.toLocaleString(
            "en-IN",
            {
                maximumFractionDigits: 0
            }
        )
    );
}


function App() {

    const [
        activePage,
        setActivePage
    ] = useState("overview");


    const [
        summary,
        setSummary
    ] = useState(null);


    const [
        monthlySales,
        setMonthlySales
    ] = useState([]);


    const [
        stores,
        setStores
    ] = useState([]);


    const [
        items,
        setItems
    ] = useState([]);


    const [
        modelMetrics,
        setModelMetrics
    ] = useState([]);


    const [
        loading,
        setLoading
    ] = useState(true);


    const [
        error,
        setError
    ] = useState("");


    const [
        forecastMonth,
        setForecastMonth
    ] = useState(
        new Date().getMonth() + 1
    );


    const [
        forecastYear,
        setForecastYear
    ] = useState(
        new Date().getFullYear()
    );


    const [
        forecast,
        setForecast
    ] = useState(null);


    const [
        forecastLoading,
        setForecastLoading
    ] = useState(false);


    const [
        forecastError,
        setForecastError
    ] = useState("");


    useEffect(
        () => {

            async function loadDashboard() {

                try {

                    setLoading(true);

                    const [
                        summaryResponse,
                        monthlyResponse,
                        storesResponse,
                        itemsResponse,
                        metricsResponse
                    ] = await Promise.all([

                        fetch(
                            `${API_URL}/dashboard/summary`
                        ),

                        fetch(
                            `${API_URL}/insights/monthly-sales`
                        ),

                        fetch(
                            `${API_URL}/insights/store-sales`
                        ),

                        fetch(
                            `${API_URL}/insights/item-sales`
                        ),

                        fetch(
                            `${API_URL}/model-metrics`
                        )
                    ]);


                    if (
                        !summaryResponse.ok ||
                        !monthlyResponse.ok ||
                        !storesResponse.ok ||
                        !itemsResponse.ok ||
                        !metricsResponse.ok
                    ) {

                        throw new Error(
                            "Unable to load dashboard data."
                        );
                    }


                    const summaryData =
                        await summaryResponse.json();

                    const monthlyData =
                        await monthlyResponse.json();

                    const storesData =
                        await storesResponse.json();

                    const itemsData =
                        await itemsResponse.json();

                    const metricsData =
                        await metricsResponse.json();


                    setSummary(
                        summaryData
                    );

                    setMonthlySales(
                        monthlyData.data || []
                    );

                    setStores(
                        storesData.data || []
                    );

                    setItems(
                        itemsData.data || []
                    );

                    setModelMetrics(
                        metricsData.data || []
                    );

                    setError("");

                } catch (err) {

                    console.error(err);

                    setError(
                        "Could not connect to the backend. Make sure Node.js is running on port 5000."
                    );

                } finally {

                    setLoading(false);
                }
            }


            loadDashboard();

        },
        []
    );


    async function generateForecast() {

        try {

            setForecastLoading(true);

            setForecastError("");

            setForecast(null);


            const response =
                await fetch(
                    `${API_URL}/forecast?month=${forecastMonth}&year=${forecastYear}`
                );


            const data =
                await response.json();


            if (!response.ok) {

                throw new Error(
                    data.error ||
                    "Forecast could not be generated."
                );
            }


            setForecast(data);

        } catch (err) {

            setForecastError(
                err.message
            );

        } finally {

            setForecastLoading(false);
        }
    }


    const chartData =
        monthlySales.map(
            row => ({

                month:
                    row.date
                        ? row.date.substring(
                            0,
                            7
                        )
                        : "",

                revenue:
                    Number(
                        row.revenue
                    ),

                sales:
                    Number(
                        row.sales
                    )
            })
        );


    const topStores =
        stores
            .slice(0, 10)
            .map(
                row => ({

                    store:
                        row.store_id,

                    revenue:
                        Number(
                            row.total_revenue
                        )
                })
            );


    const topItems =
        items
            .slice(0, 10)
            .map(
                row => ({

                    item:
                        row.item_id,

                    revenue:
                        Number(
                            row.total_revenue
                        )
                })
            );


    if (loading) {

        return (

            <div className="loading-screen">

                <div className="loader"></div>

                <h2>
                    Loading Retail Analytics...
                </h2>

                <p>
                    Connecting to the backend
                </p>

            </div>
        );
    }


    return (

        <div className="app">

            {/* =================================================
                SIDEBAR
            ================================================= */}

            <aside className="sidebar">

                <div className="brand">

                    <div className="brand-icon">
                        R
                    </div>

                    <div>

                        <h1>
                            Retail Analytics
                        </h1>

                        <span>
                            Forecasting Platform
                        </span>

                    </div>

                </div>


                <nav>

                    <button
                        className={
                            activePage === "overview"
                                ? "nav-item active"
                                : "nav-item"
                        }
                        onClick={() =>
                            setActivePage(
                                "overview"
                            )
                        }
                    >
                        <span>
                            ▦
                        </span>

                        Overview

                    </button>


                    <button
                        className={
                            activePage === "insights"
                                ? "nav-item active"
                                : "nav-item"
                        }
                        onClick={() =>
                            setActivePage(
                                "insights"
                            )
                        }
                    >
                        <span>
                            ◫
                        </span>

                        Sales Insights

                    </button>


                    <button
                        className={
                            activePage === "forecast"
                                ? "nav-item active"
                                : "nav-item"
                        }
                        onClick={() =>
                            setActivePage(
                                "forecast"
                            )
                        }
                    >
                        <span>
                            ↗
                        </span>

                        Forecast

                    </button>

                </nav>


                <div className="sidebar-footer">

                    <div className="status-dot"></div>

                    <span>
                        Data pipeline connected
                    </span>

                </div>

            </aside>


            {/* =================================================
                MAIN
            ================================================= */}

            <main className="main">

                <header className="topbar">

                    <div>

                        <p className="eyebrow">
                            RETAIL SALES INTELLIGENCE
                        </p>

                        <h2>

                            {activePage === "overview" &&
                                "Business Overview"
                            }

                            {activePage === "insights" &&
                                "Sales Insights"
                            }

                            {activePage === "forecast" &&
                                "Sales Forecast"
                            }

                        </h2>

                    </div>


                    <div className="model-badge">

                        <span className="status-dot"></span>

                        ML Model:
                        <strong>
                            Linear Regression
                        </strong>

                    </div>

                </header>


                {error && (

                    <div className="error-banner">

                        {error}

                    </div>
                )}


                {/* =================================================
                    OVERVIEW
                ================================================= */}

                {activePage === "overview" && (

                    <section>

                        <div className="hero">

                            <div>

                                <p className="hero-label">
                                    DATA SCIENCE DASHBOARD
                                </p>

                                <h3>
                                    Understand your sales.
                                    <br />
                                    Forecast what comes next.
                                </h3>

                                <p>
                                    Historical retail data,
                                    machine learning forecasts,
                                    and business insights in one place.
                                </p>

                            </div>

                            <div className="hero-stat">

                                <span>
                                    DATA PERIOD
                                </span>

                                <strong>
                                    2019 — 2023
                                </strong>

                                <small>
                                    4.56M sales records
                                </small>

                            </div>

                        </div>


                        <div className="kpi-grid">

                            <div className="kpi-card">

                                <span>
                                    TOTAL REVENUE
                                </span>

                                <strong>
                                    {formatRevenue(
                                        summary?.total_revenue
                                    )}
                                </strong>

                                <small>
                                    Across all records
                                </small>

                            </div>


                            <div className="kpi-card">

                                <span>
                                    TOTAL SALES
                                </span>

                                <strong>
                                    {formatNumber(
                                        summary?.total_sales
                                    )}
                                </strong>

                                <small>
                                    Units sold
                                </small>

                            </div>


                            <div className="kpi-card">

                                <span>
                                    STORES
                                </span>

                                <strong>
                                    {formatNumber(
                                        summary?.total_stores
                                    )}
                                </strong>

                                <small>
                                    Active stores
                                </small>

                            </div>


                            <div className="kpi-card">

                                <span>
                                    ITEMS
                                </span>

                                <strong>
                                    {formatNumber(
                                        summary?.total_items
                                    )}
                                </strong>

                                <small>
                                    Product items
                                </small>

                            </div>

                        </div>


                        <div className="content-grid">

                            <div className="panel large-panel">

                                <div className="panel-header">

                                    <div>

                                        <h3>
                                            Monthly Revenue
                                        </h3>

                                        <p>
                                            Historical sales performance
                                        </p>

                                    </div>

                                </div>


                                <div className="chart">

                                    <ResponsiveContainer
                                        width="100%"
                                        height={330}
                                    >

                                        <LineChart
                                            data={chartData}
                                        >

                                            <CartesianGrid
                                                strokeDasharray="3 3"
                                            />

                                            <XAxis
                                                dataKey="month"
                                                minTickGap={35}
                                            />

                                            <YAxis />

                                            <Tooltip
                                                formatter={
                                                    value =>
                                                        formatRevenue(
                                                            value
                                                        )
                                                }
                                            />

                                            <Line
                                                type="monotone"
                                                dataKey="revenue"
                                                strokeWidth={3}
                                                dot={false}
                                            />

                                        </LineChart>

                                    </ResponsiveContainer>

                                </div>

                            </div>


                            <div className="panel">

                                <div className="panel-header">

                                    <div>

                                        <h3>
                                            Model Performance
                                        </h3>

                                        <p>
                                            Test-set evaluation
                                        </p>

                                    </div>

                                </div>


                                <div className="metric-list">

                                    {modelMetrics.map(
                                        (metric, index) => (

                                            <div
                                                className="metric-row"
                                                key={index}
                                            >

                                                <div>

                                                    <strong>
                                                        {metric.model}
                                                    </strong>

                                                    <span>
                                                        MAE
                                                    </span>

                                                </div>

                                                <div className="metric-value">

                                                    {formatNumber(
                                                        metric.MAE
                                                    )}

                                                </div>

                                            </div>
                                        )
                                    )}

                                </div>

                            </div>

                        </div>


                        <div className="content-grid">

                            <div className="panel">

                                <div className="panel-header">

                                    <div>

                                        <h3>
                                            Top Stores
                                        </h3>

                                        <p>
                                            By total revenue
                                        </p>

                                    </div>

                                </div>


                                <div className="mini-chart">

                                    <ResponsiveContainer
                                        width="100%"
                                        height={280}
                                    >

                                        <BarChart
                                            data={topStores}
                                            layout="vertical"
                                            margin={{
                                                left: 10,
                                                right: 20
                                            }}
                                        >

                                            <CartesianGrid
                                                strokeDasharray="3 3"
                                            />

                                            <XAxis
                                                type="number"
                                            />

                                            <YAxis
                                                dataKey="store"
                                                type="category"
                                                width={70}
                                            />

                                            <Tooltip
                                                formatter={
                                                    value =>
                                                        formatRevenue(
                                                            value
                                                        )
                                                }
                                            />

                                            <Bar
                                                dataKey="revenue"
                                                radius={[
                                                    0,
                                                    5,
                                                    5,
                                                    0
                                                ]}
                                            />

                                        </BarChart>

                                    </ResponsiveContainer>

                                </div>

                            </div>


                            <div className="panel">

                                <div className="panel-header">

                                    <div>

                                        <h3>
                                            Top Items
                                        </h3>

                                        <p>
                                            By total revenue
                                        </p>

                                    </div>

                                </div>


                                <div className="table-wrapper">

                                    <table>

                                        <thead>

                                            <tr>

                                                <th>
                                                    Rank
                                                </th>

                                                <th>
                                                    Item
                                                </th>

                                                <th>
                                                    Revenue
                                                </th>

                                            </tr>

                                        </thead>

                                        <tbody>

                                            {items
                                                .slice(
                                                    0,
                                                    8
                                                )
                                                .map(
                                                    (
                                                        item,
                                                        index
                                                    ) => (

                                                        <tr
                                                            key={
                                                                item.item_id
                                                            }
                                                        >

                                                            <td>
                                                                {index + 1}
                                                            </td>

                                                            <td>
                                                                {item.item_id}
                                                            </td>

                                                            <td>
                                                                {formatRevenue(
                                                                    item.total_revenue
                                                                )}
                                                            </td>

                                                        </tr>

                                                    )
                                                )
                                            }

                                        </tbody>

                                    </table>

                                </div>

                            </div>

                        </div>

                    </section>
                )}


                {/* =================================================
                    INSIGHTS
                ================================================= */}

                {activePage === "insights" && (

                    <section>

                        <div className="section-intro">

                            <p>
                                EXPLORE HISTORICAL DATA
                            </p>

                            <h3>
                                Where is revenue coming from?
                            </h3>

                            <span>
                                Use the historical dataset to identify
                                sales patterns across stores and products.
                            </span>

                        </div>


                        <div className="content-grid">

                            <div className="panel large-panel">

                                <div className="panel-header">

                                    <div>

                                        <h3>
                                            Store Revenue
                                        </h3>

                                        <p>
                                            Revenue by store
                                        </p>

                                    </div>

                                </div>


                                <ResponsiveContainer
                                    width="100%"
                                    height={400}
                                >

                                    <BarChart
                                        data={stores}
                                    >

                                        <CartesianGrid
                                            strokeDasharray="3 3"
                                        />

                                        <XAxis
                                            dataKey="store_id"
                                        />

                                        <YAxis />

                                        <Tooltip
                                            formatter={
                                                value =>
                                                    formatRevenue(
                                                        value
                                                    )
                                            }
                                        />

                                        <Bar
                                            dataKey="total_revenue"
                                            name="Revenue"
                                            radius={[
                                                5,
                                                5,
                                                0,
                                                0
                                            ]}
                                        />

                                    </BarChart>

                                </ResponsiveContainer>

                            </div>


                            <div className="panel large-panel">

                                <div className="panel-header">

                                    <div>

                                        <h3>
                                            Item Revenue
                                        </h3>

                                        <p>
                                            Revenue by item
                                        </p>

                                    </div>

                                </div>


                                <ResponsiveContainer
                                    width="100%"
                                    height={400}
                                >

                                    <BarChart
                                        data={
                                            items.slice(
                                                0,
                                                20
                                            )
                                        }
                                    >

                                        <CartesianGrid
                                            strokeDasharray="3 3"
                                        />

                                        <XAxis
                                            dataKey="item_id"
                                            angle={-45}
                                            textAnchor="end"
                                            height={80}
                                        />

                                        <YAxis />

                                        <Tooltip
                                            formatter={
                                                value =>
                                                    formatRevenue(
                                                        value
                                                    )
                                            }
                                        />

                                        <Bar
                                            dataKey="total_revenue"
                                            name="Revenue"
                                            radius={[
                                                5,
                                                5,
                                                0,
                                                0
                                            ]}
                                        />

                                    </BarChart>

                                </ResponsiveContainer>

                            </div>

                        </div>


                        <div className="panel">

                            <div className="panel-header">

                                <div>

                                    <h3>
                                        Monthly Sales Data
                                    </h3>

                                    <p>
                                        Complete monthly historical summary
                                    </p>

                                </div>

                            </div>


                            <div className="table-wrapper">

                                <table>

                                    <thead>

                                        <tr>

                                            <th>
                                                Month
                                            </th>

                                            <th>
                                                Revenue
                                            </th>

                                            <th>
                                                Sales
                                            </th>

                                            <th>
                                                Avg. Price
                                            </th>

                                            <th>
                                                Promotion Rate
                                            </th>

                                        </tr>

                                    </thead>

                                    <tbody>

                                        {monthlySales
                                            .slice()
                                            .reverse()
                                            .map(
                                                row => (

                                                    <tr
                                                        key={
                                                            row.date
                                                        }
                                                    >

                                                        <td>
                                                            {
                                                                row.date
                                                                    ?.substring(
                                                                        0,
                                                                        7
                                                                    )
                                                            }
                                                        </td>

                                                        <td>
                                                            {formatRevenue(
                                                                row.revenue
                                                            )}
                                                        </td>

                                                        <td>
                                                            {formatNumber(
                                                                row.sales
                                                            )}
                                                        </td>

                                                        <td>
                                                            ₹
                                                            {Number(
                                                                row.average_price
                                                            ).toFixed(
                                                                2
                                                            )}
                                                        </td>

                                                        <td>
                                                            {(
                                                                Number(
                                                                    row.promotion_rate
                                                                ) *
                                                                100
                                                            ).toFixed(
                                                                1
                                                            )}
                                                            %
                                                        </td>

                                                    </tr>

                                                )
                                            )
                                        }

                                    </tbody>

                                </table>

                            </div>

                        </div>

                    </section>
                )}


                {/* =================================================
                    FORECAST
                ================================================= */}

                {activePage === "forecast" && (

                    <section>

                        <div className="section-intro">

                            <p>
                                MACHINE LEARNING
                            </p>

                            <h3>
                                Forecast future monthly revenue
                            </h3>

                            <span>
                                The model uses historical sales patterns
                                and lag-based features to estimate future revenue.
                            </span>

                        </div>


                        <div className="forecast-layout">

                            <div className="panel forecast-form">

                                <h3>
                                    Generate Forecast
                                </h3>

                                <p>
                                    Select a month and year.
                                </p>


                                <label>
                                    Forecast month
                                </label>

                                <select
                                    value={
                                        forecastMonth
                                    }
                                    onChange={
                                        event =>
                                            setForecastMonth(
                                                Number(
                                                    event.target.value
                                                )
                                            )
                                    }
                                >

                                    <option value="1">
                                        January
                                    </option>

                                    <option value="2">
                                        February
                                    </option>

                                    <option value="3">
                                        March
                                    </option>

                                    <option value="4">
                                        April
                                    </option>

                                    <option value="5">
                                        May
                                    </option>

                                    <option value="6">
                                        June
                                    </option>

                                    <option value="7">
                                        July
                                    </option>

                                    <option value="8">
                                        August
                                    </option>

                                    <option value="9">
                                        September
                                    </option>

                                    <option value="10">
                                        October
                                    </option>

                                    <option value="11">
                                        November
                                    </option>

                                    <option value="12">
                                        December
                                    </option>

                                </select>


                                <label>
                                    Forecast year
                                </label>

                                <input
                                    type="number"
                                    min="2010"
                                    max="2100"
                                    value={
                                        forecastYear
                                    }
                                    onChange={
                                        event =>
                                            setForecastYear(
                                                Number(
                                                    event.target.value
                                                )
                                            )
                                    }
                                />


                                <button
                                    className="forecast-button"
                                    onClick={
                                        generateForecast
                                    }
                                    disabled={
                                        forecastLoading
                                    }
                                >

                                    {forecastLoading
                                        ? "Generating..."
                                        : "Generate Forecast"
                                    }

                                </button>


                                {forecastError && (

                                    <div className="forecast-error">

                                        {forecastError}

                                    </div>

                                )}

                            </div>


                            <div className="panel forecast-result">

                                {!forecast && (

                                    <div className="empty-forecast">

                                        <div className="forecast-icon">
                                            ↗
                                        </div>

                                        <h3>
                                            No forecast generated
                                        </h3>

                                        <p>
                                            Select a month and year
                                            to generate a prediction.
                                        </p>

                                    </div>
                                )}


                                {forecast && (

                                    <div>

                                        <span className="result-label">
                                            PREDICTED REVENUE
                                        </span>

                                        <div className="forecast-value">

                                            {formatRevenue(
                                                forecast.predicted_revenue
                                            )}

                                        </div>


                                        <div className="forecast-meta">

                                            <div>

                                                <span>
                                                    Forecast period
                                                </span>

                                                <strong>
                                                    {
                                                        forecast.forecast_month
                                                    }
                                                </strong>

                                            </div>


                                            <div>

                                                <span>
                                                    Model
                                                </span>

                                                <strong>
                                                    {
                                                        forecast.model
                                                    }
                                                </strong>

                                            </div>

                                        </div>


                                        <div className="disclaimer">

                                            <strong>
                                                Model-based estimate
                                            </strong>

                                            <p>
                                                This forecast is an estimate
                                                generated from historical
                                                patterns. It is not a guaranteed
                                                future outcome.
                                            </p>

                                        </div>

                                    </div>
                                )}

                            </div>

                        </div>


                        <div className="panel">

                            <div className="panel-header">

                                <div>

                                    <h3>
                                        Historical vs Forecast Context
                                    </h3>

                                    <p>
                                        Historical monthly revenue used
                                        by the forecasting workflow
                                    </p>

                                </div>

                            </div>


                            <ResponsiveContainer
                                width="100%"
                                height={350}
                            >

                                <LineChart
                                    data={chartData}
                                >

                                    <CartesianGrid
                                        strokeDasharray="3 3"
                                    />

                                    <XAxis
                                        dataKey="month"
                                        minTickGap={35}
                                    />

                                    <YAxis />

                                    <Tooltip
                                        formatter={
                                            value =>
                                                formatRevenue(
                                                    value
                                                )
                                        }
                                    />

                                    <Legend />

                                    <Line
                                        type="monotone"
                                        dataKey="revenue"
                                        name="Historical Revenue"
                                        strokeWidth={3}
                                        dot={false}
                                    />

                                </LineChart>

                            </ResponsiveContainer>

                        </div>


                        <div className="panel">

                            <div className="panel-header">

                                <div>

                                    <h3>
                                        Model Evaluation
                                    </h3>

                                    <p>
                                        Results from the held-out test period
                                    </p>

                                </div>

                            </div>


                            <div className="evaluation-grid">

                                {modelMetrics.map(
                                    metric => (

                                        <div
                                            className="evaluation-card"
                                            key={
                                                metric.model
                                            }
                                        >

                                            <span>
                                                {metric.model}
                                            </span>

                                            <strong>
                                                R²{" "}
                                                {Number(
                                                    metric.R2
                                                ).toFixed(
                                                    4
                                                )}
                                            </strong>

                                            <small>
                                                MAE:{" "}
                                                {formatNumber(
                                                    metric.MAE
                                                )}
                                            </small>

                                            <small>
                                                RMSE:{" "}
                                                {formatNumber(
                                                    metric.RMSE
                                                )}
                                            </small>

                                        </div>
                                    )
                                )}

                            </div>

                        </div>

                    </section>
                )}

            </main>

        </div>
    );
}


createRoot(
    document.getElementById(
        "root"
    )
).render(
    <React.StrictMode>
        <App />
    </React.StrictMode>
);