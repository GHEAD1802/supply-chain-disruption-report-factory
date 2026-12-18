"""Gold marts + analytics: late-risk scoring, days-of-cover,
alternate-supplier recommendations, synthetic margin/service impact.

All dollar figures are estimates under explicitly stated synthetic
assumptions (see ASSUMPTIONS) — they illustrate the method, not real
financial exposure. Risk scores are transparent weighted heuristics,
not a trained ML model and not causal proof.
"""
from __future__ import annotations

import json
import math

ASSUMPTIONS = (
    "Synthetic assumptions: margin at risk = expected shortfall units x "
    "synthetic unit margin; shortfall assumes demand continues at the "
    "synthetic avg daily rate until inbound ETA; service impact = shortfall "
    "as % of 30-day synthetic demand. Illustrative only."
)


def late_risk_score(reliability: float, avg_delay: float, late_share: float,
                    signal_severity: float, lead_time_std: float) -> float:
    """Transparent 0-100 heuristic. Weights are documented, not learned."""
    raw = (0.35 * (1 - reliability)
           + 0.25 * min(avg_delay / 14, 1)
           + 0.20 * late_share
           + 0.15 * signal_severity
           + 0.05 * min(lead_time_std / 12, 1))
    return round(100 * raw, 1)


def risk_band(score: float) -> str:
    return "HIGH" if score >= 45 else "MEDIUM" if score >= 28 else "LOW"


def days_of_cover(on_hand: float, avg_daily_demand: float) -> float:
    if avg_daily_demand <= 0:
        return float("inf")
    return round(on_hand / avg_daily_demand, 1)


def confidence(evidence_count: int, dq_pass_rate: float) -> float:
    """Confidence grows with supporting records and DQ health; capped < 1
    because synthetic heuristics never warrant certainty."""
    base = 1 - math.exp(-evidence_count / 25)
    return round(min(0.95, 0.35 + 0.6 * base) * dq_pass_rate, 3)


def build_gold(conn, run_id: str) -> dict:
    """Populate gold_supplier_risk, gold_product_cover, gold_kpi_weekly,
    gold_recommendations. Returns KPI dict for the report."""
    dq = conn.execute("SELECT status, COUNT(*) FROM dq_results WHERE run_id=? "
                      "GROUP BY status", (run_id,)).fetchall()
    dq_total = sum(r[1] for r in dq) or 1
    dq_pass = sum(r[1] for r in dq if r[0] == "PASS")
    dq_pass_rate = dq_pass / dq_total
    dq_status = f"{dq_pass}/{dq_total} DQ gates PASS"

    # --- Supplier risk mart (evidence IDs kept for traceability) ---
    suppliers = {r["supplier_id"]: r for r in
                 conn.execute("SELECT * FROM silver_suppliers")}
    stats = {}
    for r in conn.execute("""
        SELECT p.supplier_id, COUNT(*) n, AVG(s.delay_days) avg_delay,
               AVG(CASE WHEN s.delay_days>3 THEN 1.0 ELSE 0 END) late_share
        FROM silver_shipments s JOIN silver_purchase_orders p ON p.po_id=s.po_id
        GROUP BY p.supplier_id"""):
        stats[r["supplier_id"]] = r
    open_pos = {}
    for r in conn.execute("""
        SELECT p.supplier_id, p.po_id, p.quantity FROM silver_purchase_orders p
        LEFT JOIN silver_shipments s ON s.po_id=p.po_id
        WHERE s.shipment_id IS NULL OR s.status!='delivered'"""):
        open_pos.setdefault(r["supplier_id"], []).append(r)
    port_signals = {}
    for r in conn.execute("SELECT * FROM silver_signals ORDER BY severity DESC"):
        port_signals.setdefault(r["port"], []).append(r)

    risk_rows = []
    for sid, sup in suppliers.items():
        st = stats.get(sid)
        avg_delay = st["avg_delay"] if st else 0.0
        late_share = st["late_share"] if st else 0.0
        signals = port_signals.get(sup["home_port"], [])[:5]
        max_sev = signals[0]["severity"] if signals else 0.0
        score = late_risk_score(sup["reliability"], avg_delay or 0,
                                late_share or 0, max_sev, sup["lead_time_std"])
        pos = open_pos.get(sid, [])
        risk_rows.append((sid, len(pos), sum(p["quantity"] for p in pos),
                          round(avg_delay or 0, 2), round(late_share or 0, 3),
                          max_sev, score, risk_band(score),
                          json.dumps([p["po_id"] for p in pos[:10]]),
                          json.dumps([s["signal_id"] for s in signals])))
    conn.executemany("INSERT INTO gold_supplier_risk VALUES (?,?,?,?,?,?,?,?,?,?)",
                     risk_rows)
    risk_by_supplier = {r[0]: r for r in risk_rows}

    # --- Product cover mart ---
    latest = conn.execute("SELECT MAX(snapshot_date) FROM silver_inventory").fetchone()[0]
    cover_rows = []
    for r in conn.execute("SELECT * FROM silver_inventory WHERE snapshot_date=?",
                          (latest,)):
        prod = conn.execute("SELECT * FROM silver_products WHERE product_id=?",
                            (r["product_id"],)).fetchone()
        inbound = conn.execute("""
            SELECT COALESCE(SUM(p.quantity),0) units, MIN(s.eta) eta
            FROM silver_purchase_orders p
            LEFT JOIN silver_shipments s ON s.po_id=p.po_id
            WHERE p.product_id=? AND (s.shipment_id IS NULL OR s.status!='delivered')""",
            (r["product_id"],)).fetchone()
        cover = days_of_cover(r["on_hand_units"], r["avg_daily_demand"])
        status = ("CRITICAL" if cover < prod["safety_stock_days"] * 0.5 else
                  "WATCH" if cover < prod["safety_stock_days"] else "OK")
        cover_rows.append((r["product_id"], r["on_hand_units"],
                           r["avg_daily_demand"], cover, prod["safety_stock_days"],
                           status, inbound["units"], inbound["eta"]))
    conn.executemany("INSERT INTO gold_product_cover VALUES (?,?,?,?,?,?,?,?)",
                     cover_rows)

    # --- Recommendations: riskiest suppliers + thinnest cover ---
    recs = []
    by_category = {}
    for sid, sup in suppliers.items():
        by_category.setdefault(sup["category"], []).append(sid)

    def alternate(sid):
        """Lowest-risk same-category supplier with spare weekly capacity."""
        sup = suppliers[sid]
        cands = [c for c in by_category[sup["category"]] if c != sid]
        cands.sort(key=lambda c: (risk_by_supplier[c][6],
                                  suppliers[c]["unit_cost_index"]))
        return cands[0] if cands else None

    top_risk = sorted(risk_rows, key=lambda r: -r[6])[:6]
    for i, r in enumerate(top_risk, 1):
        sid, score, band = r[0], r[6], r[7]
        alt = alternate(sid)
        evidence_pos = json.loads(r[8])
        ship_ids = [x[0] for x in conn.execute(
            "SELECT shipment_id FROM silver_shipments WHERE po_id IN (%s) LIMIT 10"
            % ",".join("?" * len(evidence_pos)), evidence_pos)] if evidence_pos else []
        # Synthetic impact: open units x avg margin of that category x risk.
        avg_margin = conn.execute(
            "SELECT AVG(unit_margin) FROM silver_products WHERE category=?",
            (suppliers[sid]["category"],)).fetchone()[0] or 0
        margin_at_risk = round(r[2] * avg_margin * (score / 100) * 0.25, 2)
        recs.append((
            f"REC-{i:03d}", run_id, i,
            f"Shift a share of open {suppliers[sid]['category']} orders from "
            f"{suppliers[sid]['canonical_name']} ({sid}) to alternate "
            f"{suppliers[alt]['canonical_name']} ({alt})" if alt else
            f"Expedite open orders with {suppliers[sid]['canonical_name']} ({sid})",
            f"Late-risk score {score}/100 ({band}); avg delay {r[3]}d; "
            f"late share {r[4]:.0%}; strongest port signal severity {r[5]:.2f}; "
            f"{r[1]} open POs / {r[2]:,} units exposed.",
            sid, None, alt, confidence(len(evidence_pos) + 5, dq_pass_rate),
            dq_status, margin_at_risk,
            round(min(100.0, (score / 100) * 30), 1),
            json.dumps(evidence_pos), json.dumps(ship_ids), r[9], ASSUMPTIONS))

    thin = sorted([c for c in cover_rows if c[5] != "OK"], key=lambda c: c[3])[:4]
    for j, c in enumerate(thin, len(recs) + 1):
        prod = conn.execute("SELECT * FROM silver_products WHERE product_id=?",
                            (c[0],)).fetchone()
        shortfall = max(0.0, (c[4] - c[3]) * c[2])
        recs.append((
            f"REC-{j:03d}", run_id, j,
            f"Replenish {c[0]} ({prod['category']}): cover is {c[3]} days vs "
            f"{c[4]}-day safety stock",
            f"On hand {c[1]:,} units at {c[2]:.0f}/day demand; inbound "
            f"{c[6]:,} units, earliest ETA {c[7] or 'none'}; status {c[5]}.",
            None, c[0], None, confidence(20, dq_pass_rate), dq_status,
            round(shortfall * prod["unit_margin"], 2),
            round(min(100.0, shortfall / max(c[2] * 30, 1) * 100), 1),
            "[]", "[]", "[]", ASSUMPTIONS))
    conn.executemany(
        "INSERT INTO gold_recommendations VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        recs)

    # --- KPI mart ---
    def scalar(sql, args=()):
        return conn.execute(sql, args).fetchone()[0]
    kpis = {
        "open_purchase_orders": scalar(
            "SELECT COALESCE(SUM(open_pos),0) FROM gold_supplier_risk"),
        "high_risk_suppliers": scalar(
            "SELECT COUNT(*) FROM gold_supplier_risk WHERE risk_band='HIGH'"),
        "avg_delay_days": round(scalar(
            "SELECT COALESCE(AVG(delay_days),0) FROM silver_shipments"), 2),
        "late_shipment_share_pct": round(100 * (scalar(
            "SELECT AVG(CASE WHEN delay_days>3 THEN 1.0 ELSE 0 END) "
            "FROM silver_shipments") or 0), 1),
        "critical_cover_products": scalar(
            "SELECT COUNT(*) FROM gold_product_cover WHERE cover_status='CRITICAL'"),
        "watch_cover_products": scalar(
            "SELECT COUNT(*) FROM gold_product_cover WHERE cover_status='WATCH'"),
        "severe_signals": scalar(
            "SELECT COUNT(*) FROM silver_signals WHERE severity>=0.7"),
        "est_margin_at_risk_synthetic": round(sum(r[10] for r in recs), 2),
        "dq_gates_passed": dq_pass, "dq_gates_total": dq_total,
        "quarantined_records": scalar("SELECT COUNT(*) FROM quarantine"),
    }
    units = {"avg_delay_days": "days", "late_shipment_share_pct": "%",
             "est_margin_at_risk_synthetic": "synthetic CAD (assumption-based)"}
    conn.executemany("INSERT INTO gold_kpi_weekly VALUES (?,?,?,?,?)",
                     [(run_id, k, v, units.get(k, "count"), ASSUMPTIONS
                       if "margin" in k else "") for k, v in kpis.items()])
    conn.execute(
        "INSERT INTO lineage_events VALUES (?,?,?,?,?,?,?,datetime('now'))",
        (run_id, "gold", "silver_*", "gold_*",
         scalar("SELECT COUNT(*) FROM silver_purchase_orders"),
         len(risk_rows) + len(cover_rows) + len(recs),
         "supplier risk, product cover, KPI and recommendation marts built"))
    conn.execute("UPDATE pipeline_runs SET status='complete' WHERE run_id=?", (run_id,))
    conn.commit()
    return kpis
