-- Gold marts consumed by scoring + the executive report generator.
-- Example analytical SQL (SQLite dialect) over the silver layer:

-- Supplier lateness profile
SELECT p.supplier_id,
       COUNT(*) AS shipments,
       ROUND(AVG(s.delay_days), 2) AS avg_delay_days,
       ROUND(AVG(CASE WHEN s.delay_days > 3 THEN 1.0 ELSE 0 END), 3) AS late_share
FROM silver_shipments s
JOIN silver_purchase_orders p ON p.po_id = s.po_id
GROUP BY p.supplier_id;

-- Latest inventory snapshot per product (for days-of-cover)
SELECT i.product_id, i.on_hand_units, i.avg_daily_demand,
       ROUND(i.on_hand_units * 1.0 / i.avg_daily_demand, 1) AS days_of_cover
FROM silver_inventory i
WHERE i.snapshot_date = (SELECT MAX(snapshot_date) FROM silver_inventory);

-- Strongest active disruption signal per port
SELECT port, MAX(severity) AS max_severity, COUNT(*) AS signal_count
FROM silver_signals
GROUP BY port;
