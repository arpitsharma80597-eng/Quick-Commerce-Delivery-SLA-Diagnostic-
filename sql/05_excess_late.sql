-- Question: Which day-part, cluster and city-category segments contribute the most excess late orders?
WITH base AS (SELECT *, CASE WHEN delivery_minutes > 10 THEN 1 ELSE 0 END late,
 CASE WHEN CAST(STRFTIME('%H',order_ts) AS INTEGER) BETWEEN 7 AND 10 THEN 'Morning'
 WHEN CAST(STRFTIME('%H',order_ts) AS INTEGER) BETWEEN 11 AND 14 THEN 'Midday'
 WHEN CAST(STRFTIME('%H',order_ts) AS INTEGER) BETWEEN 15 AND 18 THEN 'Afternoon'
 WHEN CAST(STRFTIME('%H',order_ts) AS INTEGER) BETWEEN 19 AND 21 THEN 'Evening'
 ELSE 'Night' END daypart
 FROM orders_clean WHERE status='delivered'),
 overall AS (SELECT AVG(late*1.0) late_rate FROM base),
 segments AS (
 SELECT 'daypart' family, daypart segment, COUNT(*) orders, SUM(late) late_orders,
  AVG(1.0-late) compliance FROM base GROUP BY daypart
 UNION ALL SELECT 'cluster', cluster, COUNT(*), SUM(late), AVG(1.0-late) FROM base GROUP BY cluster
 UNION ALL SELECT 'city_category', city||' / '||category, COUNT(*), SUM(late), AVG(1.0-late) FROM base GROUP BY city,category
 )
SELECT family, segment, orders, late_orders, ROUND(100*compliance,3) compliance_pct,
 ROUND(late_orders-orders*overall.late_rate,3) excess_late_orders
FROM segments CROSS JOIN overall ORDER BY family, excess_late_orders DESC;
