-- Question: What is overall and city-level SLA compliance?
SELECT 'Overall' AS scope, COUNT(*) AS delivered_orders,
       SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) AS on_time_orders,
       ROUND(100.0 * SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END)/COUNT(*), 3) AS compliance_pct
FROM orders_clean WHERE status='delivered';
SELECT city, COUNT(*) AS delivered_orders,
       SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) AS on_time_orders,
       ROUND(100.0 * SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END)/COUNT(*), 3) AS compliance_pct
FROM orders_clean WHERE status='delivered' GROUP BY city ORDER BY city;
