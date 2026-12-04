CREATE OR REPLACE VIEW serving.orders_agent AS
SELECT o.order_id, c.region, o.status AS order_status, o.amount_vnd,
       CASE WHEN instr(c.email,'@') > 1 THEN left(c.email,1) || '***' || substr(c.email,instr(c.email,'@')) ELSE '***' END AS masked_email,
       o.delivery_note
FROM silver.orders o JOIN customers c USING (customer_id);
