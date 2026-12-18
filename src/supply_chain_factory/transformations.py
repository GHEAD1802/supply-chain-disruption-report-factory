"""Medallion (bronze/silver/gold) transformations in SQLite.

Bronze: raw payloads + ingestion metadata. Silver: contract-validated,
entity-resolved, typed tables. Gold: KPI / risk / cover marts consumed by
scoring and the report generator. Every stage writes lineage rows so any
number in the executive report can be traced back to a run, a source
table, and supporting record IDs (the Decision Report Factory idea).
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone

from .contracts import SupplierResolver, apply_po_contract

SCHEMA = """
CREATE TABLE pipeline_runs (
  run_id TEXT PRIMARY KEY, started_at TEXT, finished_at TEXT,
  seed INTEGER, scale TEXT, status TEXT, counts_json TEXT);
CREATE TABLE lineage_events (
  run_id TEXT, stage TEXT, source_table TEXT, target_table TEXT,
  rows_in INTEGER, rows_out INTEGER, detail TEXT, recorded_at TEXT);
CREATE TABLE dq_results (
  run_id TEXT, check_name TEXT, table_name TEXT, status TEXT,
  observed REAL, threshold REAL, detail TEXT);
CREATE TABLE quarantine (
  run_id TEXT, source TEXT, record_id TEXT, reason TEXT, payload_json TEXT);
CREATE TABLE bronze_purchase_orders (po_id TEXT, payload_json TEXT, ingested_at TEXT);
CREATE TABLE bronze_shipments (shipment_id TEXT, payload_json TEXT, ingested_at TEXT);
CREATE TABLE bronze_signals (signal_id TEXT, payload_json TEXT, ingested_at TEXT);
CREATE TABLE silver_suppliers (
  supplier_id TEXT PRIMARY KEY, canonical_name TEXT, category TEXT, region TEXT,
  home_port TEXT, reliability REAL, lead_time_days INTEGER, lead_time_std REAL,
  unit_cost_index REAL, capacity_units_week INTEGER);
CREATE TABLE silver_products (
  product_id TEXT PRIMARY KEY, category TEXT, unit_margin REAL,
  avg_daily_demand REAL, safety_stock_days INTEGER);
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
CREATE TABLE gold_supplier_risk (
  supplier_id TEXT PRIMARY KEY, open_pos INTEGER, open_units INTEGER,
  avg_delay_days REAL, late_share REAL, max_signal_severity REAL,
  risk_score REAL, risk_band TEXT, evidence_po_ids TEXT, evidence_signal_ids TEXT);
CREATE TABLE gold_product_cover (
  product_id TEXT PRIMARY KEY, on_hand_units INTEGER, avg_daily_demand REAL,
  days_of_cover REAL, safety_stock_days INTEGER, cover_status TEXT,
  inbound_units INTEGER, inbound_eta TEXT);
CREATE TABLE gold_kpi_weekly (
  run_id TEXT, metric TEXT, value REAL, unit TEXT, detail TEXT);
CREATE TABLE gold_recommendations (
  recommendation_id TEXT PRIMARY KEY, run_id TEXT, priority INTEGER,
  action TEXT, rationale TEXT, supplier_id TEXT, product_id TEXT,
  alternate_supplier_id TEXT, confidence REAL, dq_status TEXT,
  est_margin_at_risk REAL, est_service_impact_pct REAL,
  evidence_po_ids TEXT, evidence_shipment_ids TEXT, evidence_signal_ids TEXT,
  assumptions TEXT);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _lineage(conn, run_id, stage, src, tgt, rows_in, rows_out, detail=""):
    conn.execute("INSERT INTO lineage_events VALUES (?,?,?,?,?,?,?,?)",
                 (run_id, stage, src, tgt, rows_in, rows_out, detail, _now()))


def build_warehouse(db_path: str, dataset, seed: int = 42,
                    scale: str = "full") -> tuple[sqlite3.Connection, str]:
    """Run bronze -> silver, DQ gates. Gold marts are built by scoring.py."""
    run_id = f"RUN-{seed}-{uuid.uuid4().hex[:8]}"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript("DROP TABLE IF EXISTS pipeline_runs;" + SCHEMA.replace(
        "CREATE TABLE", "CREATE TABLE IF NOT EXISTS"))
    # Fresh warehouse each run keeps the demo deterministic and inspectable.
    for t in ["lineage_events", "dq_results", "quarantine", "bronze_purchase_orders",
              "bronze_shipments", "bronze_signals", "silver_suppliers",
              "silver_products", "silver_purchase_orders", "silver_shipments",
              "silver_inventory", "silver_signals", "gold_supplier_risk",
              "gold_product_cover", "gold_kpi_weekly", "gold_recommendations"]:
        conn.execute(f"DELETE FROM {t}")
    conn.execute("INSERT INTO pipeline_runs VALUES (?,?,?,?,?,?,?)",
                 (run_id, _now(), None, seed, scale, "running",
                  json.dumps(dataset.counts())))

    # --- Bronze: raw, untouched ---
    ts = _now()
    conn.executemany("INSERT INTO bronze_purchase_orders VALUES (?,?,?)",
                     [(p["po_id"], json.dumps(p), ts) for p in dataset.purchase_orders])
    conn.executemany("INSERT INTO bronze_shipments VALUES (?,?,?)",
                     [(s["shipment_id"], json.dumps(s), ts) for s in dataset.shipments])
    conn.executemany("INSERT INTO bronze_signals VALUES (?,?,?)",
                     [(s["signal_id"], json.dumps(s), ts) for s in dataset.signals])
    _lineage(conn, run_id, "bronze", "generator", "bronze_*",
             dataset.counts()["total_events"], dataset.counts()["total_events"],
             "raw payloads preserved verbatim")

    # --- Silver: contracts + entity resolution ---
    contract = apply_po_contract(dataset.purchase_orders)
    resolver = SupplierResolver(dataset.suppliers)
    for rec, reason in contract.quarantined:
        conn.execute("INSERT INTO quarantine VALUES (?,?,?,?,?)",
                     (run_id, "purchase_orders", rec.get("po_id"), reason,
                      json.dumps(rec)))
    conn.executemany("INSERT INTO silver_suppliers VALUES (?,?,?,?,?,?,?,?,?,?)",
                     [tuple(s[k] for k in ("supplier_id", "canonical_name", "category",
                      "region", "home_port", "reliability", "lead_time_days",
                      "lead_time_std", "unit_cost_index", "capacity_units_week"))
                      for s in dataset.suppliers])
    conn.executemany("INSERT INTO silver_products VALUES (?,?,?,?,?)",
                     [tuple(p[k] for k in ("product_id", "category", "unit_margin",
                      "avg_daily_demand", "safety_stock_days"))
                      for p in dataset.products])
    silver_pos = []
    for rec in contract.accepted:
        sid = resolver.resolve(rec["supplier_name_raw"])
        silver_pos.append((rec["po_id"], sid, rec["supplier_name_raw"],
                           rec["product_id"], int(rec["quantity"]), rec["unit_cost"],
                           rec["order_date"], rec["promised_date"],
                           int(bool(rec.get("expedited"))), rec["schema_version"]))
    conn.executemany("INSERT INTO silver_purchase_orders VALUES (?,?,?,?,?,?,?,?,?,?)",
                     silver_pos)
    accepted_ids = {r[0] for r in silver_pos}
    shipments = [s for s in dataset.shipments if s["po_id"] in accepted_ids]
    conn.executemany("INSERT INTO silver_shipments VALUES (?,?,?,?,?,?,?)",
                     [tuple(s[k] for k in ("shipment_id", "po_id", "port", "ship_date",
                      "eta", "status", "delay_days")) for s in shipments])
    conn.executemany("INSERT INTO silver_inventory VALUES (?,?,?,?)",
                     [tuple(i[k] for k in ("product_id", "snapshot_date",
                      "on_hand_units", "avg_daily_demand")) for i in dataset.inventory])
    conn.executemany("INSERT INTO silver_signals VALUES (?,?,?,?,?,?,?,?)",
                     [tuple(s[k] for k in ("signal_id", "signal_type", "port", "region",
                      "severity", "start_date", "end_date", "source"))
                      for s in dataset.signals])
    _lineage(conn, run_id, "silver", "bronze_purchase_orders",
             "silver_purchase_orders", len(dataset.purchase_orders),
             len(silver_pos),
             f"{len(contract.quarantined)} quarantined; "
             f"{len(contract.drift_events)} schema-drift events absorbed; "
             f"entity resolution {resolver.resolved} resolved / "
             f"{len(resolver.unresolved)} unresolved")
    _lineage(conn, run_id, "silver", "bronze_shipments", "silver_shipments",
             len(dataset.shipments), len(shipments),
             "shipments for quarantined POs excluded")

    run_dq_gates(conn, run_id, resolver)
    conn.execute("UPDATE pipeline_runs SET finished_at=?, status='silver_complete' "
                 "WHERE run_id=?", (_now(), run_id))
    conn.commit()
    return conn, run_id


def run_dq_gates(conn, run_id, resolver=None) -> list:
    """Data-quality gates: completeness, validity, uniqueness, referential,
    entity-resolution coverage. Results land in dq_results and the report."""
    def scalar(sql):
        return conn.execute(sql).fetchone()[0]

    checks = []
    total_po = scalar("SELECT COUNT(*) FROM bronze_purchase_orders")
    silver_po = scalar("SELECT COUNT(*) FROM silver_purchase_orders")
    checks.append(("po_contract_acceptance_rate", "silver_purchase_orders",
                   silver_po / total_po if total_po else 0, 0.95,
                   f"{silver_po}/{total_po} POs passed the contract"))
    checks.append(("po_quantity_validity", "silver_purchase_orders",
                   1.0 - scalar("SELECT COUNT(*) FROM silver_purchase_orders "
                                "WHERE quantity<=0") / max(silver_po, 1), 1.0,
                   "no non-positive quantities in silver"))
    dupes = scalar("SELECT COUNT(*) FROM (SELECT po_id FROM silver_purchase_orders "
                   "GROUP BY po_id HAVING COUNT(*)>1)")
    checks.append(("po_uniqueness", "silver_purchase_orders",
                   1.0 if dupes == 0 else 0.0, 1.0, f"{dupes} duplicate po_ids"))
    orphans = scalar("SELECT COUNT(*) FROM silver_shipments s LEFT JOIN "
                     "silver_purchase_orders p ON s.po_id=p.po_id WHERE p.po_id IS NULL")
    ship_total = max(scalar("SELECT COUNT(*) FROM silver_shipments"), 1)
    checks.append(("shipment_referential_integrity", "silver_shipments",
                   1.0 - orphans / ship_total, 0.99, f"{orphans} orphan shipments"))
    unresolved = scalar("SELECT COUNT(*) FROM silver_purchase_orders "
                        "WHERE supplier_id IS NULL")
    checks.append(("supplier_entity_resolution_coverage", "silver_purchase_orders",
                   1.0 - unresolved / max(silver_po, 1), 0.98,
                   f"{unresolved} POs with unresolved supplier"))
    neg_inv = scalar("SELECT COUNT(*) FROM silver_inventory WHERE on_hand_units<0")
    checks.append(("inventory_non_negative", "silver_inventory",
                   1.0 if neg_inv == 0 else 0.0, 1.0,
                   f"{neg_inv} negative inventory snapshots"))

    results = []
    for name, table, observed, threshold, detail in checks:
        status = "PASS" if observed >= threshold else "FAIL"
        conn.execute("INSERT INTO dq_results VALUES (?,?,?,?,?,?,?)",
                     (run_id, name, table, status, round(observed, 4), threshold, detail))
        results.append({"check": name, "table": table, "status": status,
                        "observed": round(observed, 4), "threshold": threshold,
                        "detail": detail})
    _lineage(conn, run_id, "dq_gates", "silver_*", "dq_results",
             len(checks), sum(1 for r in results if r["status"] == "PASS"),
             "data-quality gates evaluated")
    return results
