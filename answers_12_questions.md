# Answers to the 12 questions

| # | Question | Answer |
| --- | --- | --- |
| 1 | Delivered orders after cleaning, 16 weeks | 316,981 |
| 2 | Net GMV by city since launch, ranked | Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52 |
| 3 | Night share of orders since launch (%) | 16.89% |
| 4 | Average order value, night and day (Rs) | Night 475.08; Day 575.30 |
| 5 | On-time %, night and day | Night 80.31%; Day 66.58% |
| 6 | Contribution margin per order, night and day (Rs) | Night -21.52; Day 97.17 |
| 7 | Night contribution margin per order by city (Rs) | Hyderabad (-52.14) |
| 8 | Night repeat rate (%) | 85.72% |
| 9 | Refund rate, night and day (%) | Night 2.719%; Day 1.810% |
| 10 | Duplicate order rows removed | 3,702 |
| 11 | Raw rows stamped in UTC | 102,224 |
| 12 | Night orders per assigned user: free vs control, and lift | Free 0.7467; Control 0.6501; lift 14.85% |

## Q1. Delivered orders after cleaning, 16 weeks
**Answer:** 316,981

Count delivered orders after removing duplicates and tests. Refunded orders stay delivered.

```sql
SELECT COUNT(*) AS delivered_orders FROM o WHERE status='DELIVERED';
```
```python
(o.status=='DELIVERED').sum()
```
**Meaning:** This is the base for all order metrics.

## Q2. Net GMV by city since launch, ranked
**Answer:** Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52

GMV minus refunds. A refund counts against its original order's date.

```sql
SELECT city, ROUND(SUM(gmv)-SUM(refund_amount),2) AS net_gmv FROM o
WHERE status='DELIVERED' AND since_launch=1 GROUP BY city ORDER BY net_gmv DESC;
```
```python
d.groupby('city').apply(lambda x: x.gmv.sum()-x.refund_amount.sum()).sort_values(ascending=False)
```
**Meaning:** Bengaluru and Mumbai are much larger than Gurugram and Hyderabad.

## Q3. Night share of orders since launch (%)
**Answer:** 16.89%

Night delivered orders / all delivered orders since launch.

```sql
SELECT ROUND(100.0*AVG(is_night),2) AS night_share_pct FROM o
WHERE status='DELIVERED' AND since_launch=1;
```
```python
100*d.is_night.mean()
```
**Meaning:** About one order in six is at night.

## Q4. Average order value, night and day (Rs)
**Answer:** Night 475.08; Day 575.30

Mean GMV per delivered order, before discount.

```sql
SELECT is_night, ROUND(AVG(gmv),2) AS aov FROM o
WHERE status='DELIVERED' AND since_launch=1 GROUP BY is_night ORDER BY is_night DESC;
```
```python
d.groupby('is_night').gmv.mean()
```
**Meaning:** Night baskets are about Rs 100 smaller.

## Q5. On-time %, night and day
**Answer:** Night 80.31%; Day 66.58%

On time means delivered_minutes <= promised_minutes.

```sql
SELECT is_night, ROUND(100.0*AVG(delivered_minutes<=promised_minutes),2) AS on_time_pct FROM o
WHERE status='DELIVERED' AND since_launch=1 GROUP BY is_night ORDER BY is_night DESC;
```
```python
100*d.groupby('is_night').on_time.mean()
```
**Meaning:** Night service is better than day service.

## Q6. Contribution margin per order, night and day (Rs)
**Answer:** Night -21.52; Day 97.17

22% x (GMV - discount) + fee - rider - packaging - night store cost, averaged over orders.

```sql
WITH b AS (
  SELECT o.*, r.rider_cost_per_order AS rc,
         COUNT(*) OVER (PARTITION BY store_id, order_date, is_night) AS n
  FROM o JOIN rider_cost r ON r.hour=o.hour
  WHERE status='DELIVERED' AND since_launch=1)
SELECT is_night, ROUND(AVG(0.22*(gmv-discount)+delivery_fee-rc-7.0
       - CASE WHEN is_night=1 THEN 2300.0/n ELSE 0 END),2) AS cm_per_order
FROM b GROUP BY is_night ORDER BY is_night DESC;
```
```python
d.groupby('is_night').cm.mean()
```
**Meaning:** Each night order loses money; each day order earns.

## Q7. Night contribution margin per order by city (Rs)
**Answer:** Hyderabad (-52.14)

Same formula, night orders only. Lowest value is the answer.

```sql
WITH b AS (
  SELECT o.*, r.rider_cost_per_order AS rc,
         COUNT(*) OVER (PARTITION BY store_id, order_date) AS n
  FROM o JOIN rider_cost r ON r.hour=o.hour
  WHERE status='DELIVERED' AND since_launch=1 AND is_night=1)
SELECT city, ROUND(AVG(0.22*(gmv-discount)+delivery_fee-rc-7.0-2300.0/n),2) AS night_cm_per_order
FROM b GROUP BY city ORDER BY night_cm_per_order;
```
```python
n.groupby('city').cm.mean().sort_values()
```
**Meaning:** Hyderabad is worst, closely followed by Gurugram.

## Q8. Night repeat rate (%)
**Answer:** 85.72%

Customers with 2+ night orders / customers with 1+.

```sql
WITH c AS (SELECT customer_id, COUNT(*) AS n FROM o
  WHERE status='DELIVERED' AND since_launch=1 AND is_night=1 GROUP BY customer_id)
SELECT ROUND(100.0*AVG(n>=2),2) AS night_repeat_pct FROM c;
```
```python
100*(n.customer_id.value_counts()>=2).mean()
```
**Meaning:** Night users return often, but this alone does not show the launch created a habit.

## Q9. Refund rate, night and day (%)
**Answer:** Night 2.719%; Day 1.810%

Refunded GMV / GMV of delivered orders.

```sql
SELECT is_night, ROUND(100.0*SUM(refund_amount)/SUM(gmv),3) AS refund_rate_pct FROM o
WHERE status='DELIVERED' AND since_launch=1 GROUP BY is_night ORDER BY is_night DESC;
```
```python
100*d.groupby('is_night').refund_amount.sum()/d.groupby('is_night').gmv.sum()
```
**Meaning:** Night refunds are about 50% higher than day.

## Q10. Duplicate order rows removed
**Answer:** 3,702

Extra rows sharing an order_id, after confirming the rows match once time and city are fixed.

```sql
SELECT COUNT(*)-COUNT(DISTINCT order_id) AS duplicate_rows_removed FROM orders_raw;
```
```python
len(raw)-raw.order_id.nunique()
```
**Meaning:** Removing only exact copies would miss most duplicates.

## Q11. Raw rows stamped in UTC
**Answer:** 102,224

Raw timestamps ending in Z, counted before cleaning.

```sql
SELECT COUNT(*) AS utc_rows FROM orders_raw WHERE created_at LIKE '%Z';
```
```python
raw.created_at.str.endswith('Z').sum()
```
**Meaning:** Without conversion these would be 5.5 hours wrong.

## Q12. Night orders per assigned user: free vs control, and lift
**Answer:** Free 0.7467; Control 0.6501; lift 14.85%

Intention to treat: every assigned user is in the denominator, including those with no orders.

```sql
WITH u AS (SELECT experiment_group, COUNT(*) AS users FROM assignment GROUP BY experiment_group),
n AS (SELECT experiment_group, COUNT(*) AS orders FROM o
  WHERE status='DELIVERED' AND since_launch=1 AND is_night=1 GROUP BY experiment_group),
r AS (SELECT u.experiment_group AS g, 1.0*n.orders/u.users AS x FROM u JOIN n USING (experiment_group))
SELECT ROUND(MAX(CASE WHEN g='free_delivery' THEN x END),4) AS free_delivery,
       ROUND(MAX(CASE WHEN g='control' THEN x END),4) AS control,
       ROUND(100.0*(MAX(CASE WHEN g='free_delivery' THEN x END)/MAX(CASE WHEN g='control' THEN x END)-1),2) AS lift_pct
FROM r;
```
```python
(n.experiment_group.value_counts()/a.experiment_group.value_counts()); (_['free_delivery']/_['control']-1)*100
```
**Meaning:** Free delivery raised night orders overall, but the effect faded to zero.