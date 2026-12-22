-- SQLite. Tables: orders_raw (untouched), o (cleaned), rider_cost, assignment.
-- Night = 00:00-04:00 IST. Since launch = since_launch = 1.

-- Q1
SELECT COUNT(*) AS delivered_orders FROM o WHERE status='DELIVERED';

-- Q2
SELECT city, ROUND(SUM(gmv)-SUM(refund_amount),2) AS net_gmv FROM o
WHERE status='DELIVERED' AND since_launch=1 GROUP BY city ORDER BY net_gmv DESC;

-- Q3
SELECT ROUND(100.0*AVG(is_night),2) AS night_share_pct FROM o
WHERE status='DELIVERED' AND since_launch=1;

-- Q4
SELECT is_night, ROUND(AVG(gmv),2) AS aov FROM o
WHERE status='DELIVERED' AND since_launch=1 GROUP BY is_night ORDER BY is_night DESC;

-- Q5
SELECT is_night, ROUND(100.0*AVG(delivered_minutes<=promised_minutes),2) AS on_time_pct FROM o
WHERE status='DELIVERED' AND since_launch=1 GROUP BY is_night ORDER BY is_night DESC;

-- Q6 (store cost: 2300 per store-night; 16 stores x 56 nights, all had orders)
WITH b AS (
  SELECT o.*, r.rider_cost_per_order AS rc,
         COUNT(*) OVER (PARTITION BY store_id, order_date, is_night) AS n
  FROM o JOIN rider_cost r ON r.hour=o.hour
  WHERE status='DELIVERED' AND since_launch=1)
SELECT is_night, ROUND(AVG(0.22*(gmv-discount)+delivery_fee-rc-7.0
       - CASE WHEN is_night=1 THEN 2300.0/n ELSE 0 END),2) AS cm_per_order
FROM b GROUP BY is_night ORDER BY is_night DESC;

-- Q7
WITH b AS (
  SELECT o.*, r.rider_cost_per_order AS rc,
         COUNT(*) OVER (PARTITION BY store_id, order_date) AS n
  FROM o JOIN rider_cost r ON r.hour=o.hour
  WHERE status='DELIVERED' AND since_launch=1 AND is_night=1)
SELECT city, ROUND(AVG(0.22*(gmv-discount)+delivery_fee-rc-7.0-2300.0/n),2) AS night_cm_per_order
FROM b GROUP BY city ORDER BY night_cm_per_order;

-- Q8
WITH c AS (SELECT customer_id, COUNT(*) AS n FROM o
  WHERE status='DELIVERED' AND since_launch=1 AND is_night=1 GROUP BY customer_id)
SELECT ROUND(100.0*AVG(n>=2),2) AS night_repeat_pct FROM c;

-- Q9
SELECT is_night, ROUND(100.0*SUM(refund_amount)/SUM(gmv),3) AS refund_rate_pct FROM o
WHERE status='DELIVERED' AND since_launch=1 GROUP BY is_night ORDER BY is_night DESC;

-- Q10
SELECT COUNT(*)-COUNT(DISTINCT order_id) AS duplicate_rows_removed FROM orders_raw;

-- Q11
SELECT COUNT(*) AS utc_rows FROM orders_raw WHERE created_at LIKE '%Z';

-- Q12
WITH u AS (SELECT experiment_group, COUNT(*) AS users FROM assignment GROUP BY experiment_group),
n AS (SELECT experiment_group, COUNT(*) AS orders FROM o
  WHERE status='DELIVERED' AND since_launch=1 AND is_night=1 GROUP BY experiment_group),
r AS (SELECT u.experiment_group AS g, 1.0*n.orders/u.users AS x FROM u JOIN n USING (experiment_group))
SELECT ROUND(MAX(CASE WHEN g='free_delivery' THEN x END),4) AS free_delivery,
       ROUND(MAX(CASE WHEN g='control' THEN x END),4) AS control,
       ROUND(100.0*(MAX(CASE WHEN g='free_delivery' THEN x END)/MAX(CASE WHEN g='control' THEN x END)-1),2) AS lift_pct
FROM r;
