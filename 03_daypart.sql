-- Question: Which time-of-day segments have the highest late-delivery rates?
WITH tagged AS (
 SELECT CASE
  WHEN CAST(STRFTIME('%H', order_ts) AS INTEGER) BETWEEN 7 AND 10 THEN 'Morning'
  WHEN CAST(STRFTIME('%H', order_ts) AS INTEGER) BETWEEN 11 AND 14 THEN 'Midday'
  WHEN CAST(STRFTIME('%H', order_ts) AS INTEGER) BETWEEN 15 AND 18 THEN 'Afternoon'
  WHEN CAST(STRFTIME('%H', order_ts) AS INTEGER) BETWEEN 19 AND 21 THEN 'Evening'
  WHEN CAST(STRFTIME('%H', order_ts) AS INTEGER) BETWEEN 22 AND 23 THEN 'Night' END AS daypart,
  delivery_minutes
 FROM orders_clean WHERE status='delivered'
)
SELECT daypart, COUNT(*) orders,
 SUM(CASE WHEN delivery_minutes > 10 THEN 1 ELSE 0 END) late_orders,
 ROUND(100.0*AVG(CASE WHEN delivery_minutes <= 10 THEN 1.0 ELSE 0.0 END),3) compliance_pct
FROM tagged GROUP BY daypart
ORDER BY CASE daypart WHEN 'Morning' THEN 1 WHEN 'Midday' THEN 2 WHEN 'Afternoon' THEN 3 WHEN 'Evening' THEN 4 ELSE 5 END;
