-- Silver: contract-validated, entity-resolved, typed entities.
CREATE TABLE silver_purchase_orders (
  po_id TEXT PRIMARY KEY, supplier_id TEXT, supplier_name_raw TEXT,
  product_id TEXT, quantity INTEGER, unit_cost REAL, order_date TEXT,
  promised_date TEXT, expedited INTEGER, schema_version TEXT);
CREATE TABLE silver_shipments (
  shipment_id TEXT PRIMARY KEY, po_id TEXT, port TEXT, ship_date TEXT,
  eta TEXT, status TEXT, delay_days INTEGER);
CREATE TABLE silver_inventory (
  product_id TEXT, snapshot_date TEXT, on_hand_units INTEGER,
  avg_daily_demand REAL, PRIMARY KEY (product_id, snapshot_date));
CREATE TABLE silver_signals (
  signal_id TEXT PRIMARY KEY, signal_type TEXT, port TEXT, region TEXT,
  severity REAL, start_date TEXT, end_date TEXT, source TEXT);
