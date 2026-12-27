-- setup
CREATE TABLE raw AS SELECT * FROM read_csv_auto('orders.csv', types={'created_at':'VARCHAR'});
-- one row per (order_id,status); test orders removed; UTC (legacy_pos) converted to IST
CREATE TABLE clean AS
SELECT * EXCLUDE(city, created_at),
 CASE WHEN lower(trim(city)) IN ('mumbai','bombay') THEN 'Mumbai'
      WHEN lower(trim(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
      WHEN lower(trim(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
      WHEN lower(trim(city)) IN ('hyderabad','hyd') THEN 'Hyderabad' ELSE city END AS city,
 CASE WHEN created_at LIKE '%Z' THEN CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)+INTERVAL 330 MINUTE
      ELSE CAST(created_at AS TIMESTAMP) END AS ts
FROM raw
QUALIFY row_number() OVER (PARTITION BY order_id,status ORDER BY source_system)=1;
DELETE FROM clean WHERE is_test;
CREATE TABLE refunds AS SELECT replace(order_id,'-R','') AS order_id, -sum(gmv) AS refund FROM clean WHERE status='REFUNDED' GROUP BY 1;
CREATE TABLE o AS
SELECT c.order_id,c.customer_id,c.store_id,c.city,c.ts,c.gmv,c.discount,c.delivery_fee,c.promised_minutes,c.delivered_minutes,
 coalesce(r.refund,0) AS refund,
 CASE WHEN hour(ts)<4 THEN 'night' ELSE 'day' END AS period,
 ts>=TIMESTAMP '2026-09-28' AS launched,
 0.22*(c.gmv-c.discount)+c.delivery_fee AS revenue,
 k.rider_cost_per_order+7 AS var_cost,
 e.experiment_group AS grp
FROM clean c LEFT JOIN refunds r USING(order_id)
JOIN read_csv_auto('cost_rider_by_hour.csv') k ON k.hour=hour(c.ts)
LEFT JOIN read_csv_auto('experiment_assignment.csv') e USING(customer_id)
WHERE c.status='DELIVERED';
-- night store cost: every night-enabled store, every night since launch
CREATE TABLE store_cost AS SELECT store_id,city,2300.0*(SELECT date_diff('day',DATE '2026-09-28',max(ts)::DATE)+1 FROM o) AS cost
FROM read_csv_auto('stores.csv') WHERE night_enabled;
-- Q1
SELECT count(*) AS delivered_orders FROM o;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM o WHERE launched GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*avg((period='night')::INT),2) AS night_share_pct FROM o WHERE launched;
-- Q4
SELECT period, round(avg(gmv),2) AS aov FROM o WHERE launched GROUP BY 1 ORDER BY 1;
-- Q5
SELECT period, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM o WHERE launched GROUP BY 1 ORDER BY 1;
-- Q6
SELECT period, round((sum(revenue-var_cost) - CASE WHEN period='night' THEN (SELECT sum(cost) FROM store_cost) ELSE 0 END)/count(*),2) AS cm_per_order FROM o WHERE launched GROUP BY period ORDER BY 1;
-- Q7
SELECT a.city, round((a.m-s.c)/a.n,2) AS night_cm_per_order FROM (SELECT city,sum(revenue-var_cost) m,count(*) n FROM o WHERE launched AND period='night' GROUP BY 1) a JOIN (SELECT city,sum(cost) c FROM store_cost GROUP BY 1) s USING(city) ORDER BY 2;
-- Q8
SELECT round(100.0*avg((n>=2)::INT),2) AS night_repeat_pct FROM (SELECT customer_id,count(*) n FROM o WHERE launched AND period='night' GROUP BY 1);
-- Q9
SELECT period, round(100.0*sum(refund)/sum(gmv),2) AS refund_rate_pct FROM o WHERE launched GROUP BY 1 ORDER BY 1;
-- Q10
SELECT (SELECT count(*) FROM raw)-(SELECT count(*) FROM (SELECT DISTINCT order_id,status FROM raw)) AS duplicate_rows_removed;
-- Q11
SELECT count(*) AS utc_raw_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT experiment_group g, count(*) users FROM read_csv_auto('experiment_assignment.csv') GROUP BY 1),
n AS (SELECT grp g, count(*) orders FROM o WHERE launched AND period='night' GROUP BY 1),
x AS (SELECT g, orders*1.0/users AS per_user FROM u JOIN n USING(g))
SELECT round(max(per_user) FILTER (g='free_delivery'),4) AS free_per_user, round(max(per_user) FILTER (g='control'),4) AS control_per_user,
round(100*(max(per_user) FILTER (g='free_delivery')/max(per_user) FILTER (g='control')-1),2) AS lift_pct FROM x;
