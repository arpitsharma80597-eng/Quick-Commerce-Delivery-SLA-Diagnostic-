-- Question: How does SLA compliance change across the four calendar weeks?
SELECT CAST(STRFTIME('%W', order_ts) AS INTEGER) - 43 AS project_week,
       COUNT(*) AS delivered_orders,
       SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) AS on_time_orders,
       ROUND(100.0 * SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END)/COUNT(*), 3) AS compliance_pct
FROM orders_clean WHERE status='delivered'
GROUP BY STRFTIME('%W', order_ts) ORDER BY project_week;
