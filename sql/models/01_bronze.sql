-- Bronze: raw payloads preserved verbatim (mirrors transformations.py).
-- In a warehouse this layer would be append-only with ingestion timestamps.
CREATE TABLE bronze_purchase_orders (po_id TEXT, payload_json TEXT, ingested_at TEXT);
CREATE TABLE bronze_shipments (shipment_id TEXT, payload_json TEXT, ingested_at TEXT);
CREATE TABLE bronze_signals (signal_id TEXT, payload_json TEXT, ingested_at TEXT);
