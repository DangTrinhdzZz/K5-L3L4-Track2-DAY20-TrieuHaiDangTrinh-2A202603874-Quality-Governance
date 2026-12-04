-- Q01
SELECT e.unit_id FROM scope e
LEFT JOIN ledger l USING (order_id, source_seq)
WHERE l.order_id IS NULL OR e.amount_vnd IS DISTINCT FROM l.amount_vnd
ORDER BY CASE WHEN l.order_id IS NULL THEN 0 ELSE 1 END, e.unit_id
-- Q02
SELECT e.unit_id FROM scope e
LEFT JOIN status_snapshot s USING (order_id, cutoff_utc)
WHERE s.order_id IS NULL OR e.status IS DISTINCT FROM s.status
ORDER BY CASE WHEN s.order_id IS NOT NULL AND e.status IS DISTINCT FROM s.status THEN 1 ELSE 0 END, e.unit_id
-- Q03
SELECT unit_id FROM scope
WHERE customer_id IS NULL OR trim(customer_id) = ''
ORDER BY CASE WHEN trim(customer_id) = '' THEN 0 ELSE 1 END, unit_id
-- Q04
SELECT unit_id FROM scope
WHERE NOT amount_is_integer OR amount_vnd IS NULL OR amount_vnd < 0
   OR status NOT IN ('pending','paid','cancelled','refunded')
ORDER BY CASE WHEN amount_vnd < 0 THEN 0 WHEN status NOT IN ('pending','paid','cancelled','refunded') THEN 1 ELSE 2 END, unit_id
-- Q05
SELECT unit_id FROM scope
GROUP BY order_id, source_seq, unit_id
HAVING count(*) > 1
-- Q06
SELECT unit_id FROM scope
WHERE date_diff('second', event_at, ingest_ts) > 300
