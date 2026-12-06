-- Monthly revenue
SELECT month, ROUND(SUM(revenue),2) revenue FROM sales_cleaned GROUP BY month ORDER BY month;
-- Top countries
SELECT country, ROUND(SUM(revenue),2) revenue FROM sales_cleaned GROUP BY country ORDER BY revenue DESC LIMIT 5;
-- Top products
SELECT description, ROUND(SUM(revenue),2) revenue FROM sales_cleaned GROUP BY description ORDER BY revenue DESC LIMIT 10;
-- Return-row percentage
SELECT ROUND(100.0*SUM(CASE WHEN quantity<0 THEN 1 ELSE 0 END)/COUNT(*),2) return_row_pct FROM sales_cleaned;
-- Average order value
SELECT ROUND(SUM(revenue)/COUNT(DISTINCT invoice_no),2) average_order_value FROM sales_cleaned;
