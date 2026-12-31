-- Question: How do dark-store clusters rank within each city by late-delivery rate?
WITH cluster_stats AS (
 SELECT city, cluster, COUNT(*) orders,
  SUM(CASE WHEN delivery_minutes > 10 THEN 1 ELSE 0 END) late_orders,
  AVG(CASE WHEN delivery_minutes <= 10 THEN 1.0 ELSE 0.0 END) compliance,
  1.0*SUM(CASE WHEN delivery_minutes > 10 THEN 1 ELSE 0 END)/COUNT(*) late_rate
 FROM orders_clean WHERE status='delivered' GROUP BY city, cluster
), ranked AS (
 SELECT *, DENSE_RANK() OVER (PARTITION BY city ORDER BY late_rate DESC) AS worst_to_best_rank
 FROM cluster_stats
)
SELECT city, cluster, orders, late_orders, ROUND(100*compliance,3) compliance_pct, worst_to_best_rank
FROM ranked ORDER BY city, worst_to_best_rank, cluster;
