"""Executive weekly report generator (HTML + Markdown).

Decision Report Factory principle: every KPI and recommendation carries
its evidence — supporting record IDs, confidence, data-quality status and
lineage (run id + stage row counts) — so a reader can audit any number
back to the silver/bronze records behind it.
"""
from __future__ import annotations

import html
import json

from . import SYNTHETIC_DISCLAIMER
from .scoring import ASSUMPTIONS

KPI_LABELS = [
    ("open_purchase_orders", "Open purchase orders"),
    ("high_risk_suppliers", "High-risk suppliers"),
    ("avg_delay_days", "Avg shipment delay (days)"),
    ("late_shipment_share_pct", "Late shipments >3d (%)"),
    ("critical_cover_products", "Products at critical cover"),
    ("watch_cover_products", "Products on cover watch"),
    ("severe_signals", "Severe disruption signals (≥0.70)"),
    ("est_margin_at_risk_synthetic", "Est. margin at risk (synthetic $)"),
    ("quarantined_records", "Quarantined records (contract failures)"),
]


def _fetch(conn, run_id):
    kpis = {r["metric"]: r["value"] for r in conn.execute(
        "SELECT * FROM gold_kpi_weekly WHERE run_id=?", (run_id,))}
    risks = [dict(r) for r in conn.execute(
        "SELECT g.*, s.canonical_name, s.category, s.home_port "
        "FROM gold_supplier_risk g JOIN silver_suppliers s "
        "ON s.supplier_id=g.supplier_id ORDER BY g.risk_score DESC LIMIT 10")]
    cover = [dict(r) for r in conn.execute(
        "SELECT * FROM gold_product_cover WHERE cover_status!='OK' "
        "ORDER BY days_of_cover LIMIT 10")]
    recs = [dict(r) for r in conn.execute(
        "SELECT * FROM gold_recommendations WHERE run_id=? ORDER BY priority",
        (run_id,))]
    dq = [dict(r) for r in conn.execute(
        "SELECT * FROM dq_results WHERE run_id=?", (run_id,))]
    lineage = [dict(r) for r in conn.execute(
        "SELECT * FROM lineage_events WHERE run_id=?", (run_id,))]
    run = dict(conn.execute("SELECT * FROM pipeline_runs WHERE run_id=?",
                            (run_id,)).fetchone())
    return kpis, risks, cover, recs, dq, lineage, run


def _fmt(v):
    return f"{v:,.1f}" if isinstance(v, float) else f"{v:,}"


def render_markdown(conn, run_id: str) -> str:
    kpis, risks, cover, recs, dq, lineage, run = _fetch(conn, run_id)
    counts = json.loads(run["counts_json"])
    lines = [
        "# Supply-Chain Disruption Early-Warning — Weekly Executive Report",
        "", f"> **{SYNTHETIC_DISCLAIMER}**", "",
        f"Run `{run_id}` · seed {run['seed']} · scale {run['scale']} · "
        f"generated {run['finished_at'] or run['started_at']}",
        "", "## KPI cards", "",
        "| KPI | Value |", "|---|---|",
    ]
    lines += [f"| {label} | {_fmt(kpis.get(key, 0))} |" for key, label in KPI_LABELS]
    lines += ["", f"Dataset generated this run: {counts} — "
              f"**{counts['total_events']:,} total events** (synthetic).",
              "", "## Top supplier risks", "",
              "| Supplier | Category | Port | Risk | Band | Open POs | Avg delay | Evidence POs |",
              "|---|---|---|---|---|---|---|---|"]
    for r in risks:
        ev = ", ".join(json.loads(r["evidence_po_ids"])[:3]) or "—"
        lines.append(f"| {r['canonical_name']} ({r['supplier_id']}) | {r['category']} "
                     f"| {r['home_port']} | {r['risk_score']} | {r['risk_band']} "
                     f"| {r['open_pos']} | {r['avg_delay_days']}d | {ev} |")
    lines += ["", "## Inventory cover alerts (days-of-cover)", "",
              "| Product | On hand | Demand/day | Days of cover | Safety stock | Status | Inbound | Earliest ETA |",
              "|---|---|---|---|---|---|---|---|"]
    for c in cover:
        lines.append(f"| {c['product_id']} | {c['on_hand_units']:,} | "
                     f"{c['avg_daily_demand']:.0f} | {c['days_of_cover']} | "
                     f"{c['safety_stock_days']}d | {c['cover_status']} | "
                     f"{c['inbound_units']:,} | {c['inbound_eta'] or '—'} |")
    lines += ["", "## Recommendations (evidence-linked)", ""]
    for r in recs:
        lines += [
            f"### {r['recommendation_id']} — {r['action']}",
            f"- **Why:** {r['rationale']}",
            f"- **Confidence:** {r['confidence']:.2f} · **Data quality:** {r['dq_status']}",
            f"- **Est. margin at risk:** ${r['est_margin_at_risk']:,.2f} (synthetic) · "
            f"**Est. service impact:** {r['est_service_impact_pct']}%",
            f"- **Evidence POs:** {', '.join(json.loads(r['evidence_po_ids'])) or '—'}",
            f"- **Evidence shipments:** {', '.join(json.loads(r['evidence_shipment_ids'])) or '—'}",
            f"- **Evidence signals:** {', '.join(json.loads(r['evidence_signal_ids'])) or '—'}",
            f"- **Assumptions:** {r['assumptions']}", ""]
    lines += ["## Data-quality gates", "",
              "| Check | Table | Status | Observed | Threshold | Detail |",
              "|---|---|---|---|---|---|"]
    lines += [f"| {d['check_name']} | {d['table_name']} | {d['status']} | "
              f"{d['observed']} | {d['threshold']} | {d['detail']} |" for d in dq]
    lines += ["", "## Lineage footer", "",
              f"Run `{run_id}`. Every figure above traces to these stages:", ""]
    lines += [f"- **{l['stage']}**: {l['source_table']} → {l['target_table']} "
              f"({l['rows_in']:,} in / {l['rows_out']:,} out) — {l['detail']}"
              for l in lineage]
    lines += ["", f"_{ASSUMPTIONS}_", "", f"_{SYNTHETIC_DISCLAIMER}_", ""]
    return "\n".join(lines)


def render_html(conn, run_id: str) -> str:
    kpis, risks, cover, recs, dq, lineage, run = _fetch(conn, run_id)
    counts = json.loads(run["counts_json"])
    e = html.escape
    cards = "".join(
        f'<div class="card"><div class="kpi">{e(_fmt(kpis.get(k, 0)))}</div>'
        f'<div class="label">{e(label)}</div></div>' for k, label in KPI_LABELS)
    risk_rows = "".join(
        f"<tr><td>{e(r['canonical_name'])} ({r['supplier_id']})</td>"
        f"<td>{e(r['category'])}</td><td>{e(r['home_port'])}</td>"
        f"<td>{r['risk_score']}</td><td class='{r['risk_band'].lower()}'>"
        f"{r['risk_band']}</td><td>{r['open_pos']}</td>"
        f"<td>{r['avg_delay_days']}d</td>"
        f"<td class='ev'>{e(', '.join(json.loads(r['evidence_po_ids'])[:3]))}</td></tr>"
        for r in risks)
    cover_rows = "".join(
        f"<tr><td>{c['product_id']}</td><td>{c['on_hand_units']:,}</td>"
        f"<td>{c['days_of_cover']}</td><td>{c['safety_stock_days']}d</td>"
        f"<td class='{c['cover_status'].lower()}'>{c['cover_status']}</td>"
        f"<td>{c['inbound_units']:,}</td><td>{e(c['inbound_eta'] or '—')}</td></tr>"
        for c in cover)
    rec_html = "".join(
        f"<article class='rec'><h3>{r['recommendation_id']} — {e(r['action'])}</h3>"
        f"<p><strong>Why:</strong> {e(r['rationale'])}</p>"
        f"<p><strong>Confidence:</strong> {r['confidence']:.2f} · "
        f"<strong>Data quality:</strong> {e(r['dq_status'])} · "
        f"<strong>Est. margin at risk:</strong> ${r['est_margin_at_risk']:,.2f} "
        f"(synthetic) · <strong>Est. service impact:</strong> "
        f"{r['est_service_impact_pct']}%</p>"
        f"<p class='ev'><strong>Evidence POs:</strong> "
        f"{e(', '.join(json.loads(r['evidence_po_ids'])) or '—')}<br>"
        f"<strong>Evidence shipments:</strong> "
        f"{e(', '.join(json.loads(r['evidence_shipment_ids'])) or '—')}<br>"
        f"<strong>Evidence signals:</strong> "
        f"{e(', '.join(json.loads(r['evidence_signal_ids'])) or '—')}</p>"
        f"<p class='assump'>{e(r['assumptions'])}</p></article>" for r in recs)
    dq_rows = "".join(
        f"<tr><td>{e(d['check_name'])}</td><td>{e(d['table_name'])}</td>"
        f"<td class='{d['status'].lower()}'>{d['status']}</td>"
        f"<td>{d['observed']}</td><td>{d['threshold']}</td>"
        f"<td>{e(d['detail'])}</td></tr>" for d in dq)
    lineage_items = "".join(
        f"<li><strong>{e(l['stage'])}</strong>: {e(l['source_table'])} → "
        f"{e(l['target_table'])} ({l['rows_in']:,} in / {l['rows_out']:,} out)"
        f" — {e(l['detail'])}</li>" for l in lineage)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Supply-Chain Disruption Early-Warning — Weekly Executive Report</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem auto;max-width:1100px;
padding:0 1rem;color:#17202a;background:#f7f9fb}}
.disclaimer{{background:#fff3cd;border:1px solid #e6c860;padding:1rem;border-radius:8px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:1rem}}
.card{{background:#fff;border:1px solid #dde3ea;border-radius:10px;padding:1rem}}
.kpi{{font-size:1.8rem;font-weight:700}} .label{{color:#5b6b7a}}
table{{width:100%;border-collapse:collapse;background:#fff;margin:1rem 0}}
th,td{{border:1px solid #dde3ea;padding:.45rem .6rem;text-align:left;font-size:.92rem}}
.high,.critical,.fail{{color:#b00020;font-weight:700}}
.medium,.watch{{color:#b26a00;font-weight:700}} .pass,.ok,.low{{color:#1b7a43}}
.rec{{background:#fff;border:1px solid #dde3ea;border-radius:10px;padding:1rem;margin:1rem 0}}
.ev{{font-family:ui-monospace,monospace;font-size:.82rem;word-break:break-word}}
.assump,footer{{color:#5b6b7a;font-size:.88rem}}
</style></head><body>
<h1>Supply-Chain Disruption Early-Warning — Weekly Executive Report</h1>
<p class="disclaimer"><strong>{e(SYNTHETIC_DISCLAIMER)}</strong></p>
<p>Run <code>{run_id}</code> · seed {run['seed']} · scale {e(run['scale'])} ·
{counts['total_events']:,} synthetic events generated this run.</p>
<h2>KPI cards</h2><section class="cards">{cards}</section>
<h2>Top supplier risks</h2>
<table><tr><th>Supplier</th><th>Category</th><th>Port</th><th>Risk</th><th>Band</th>
<th>Open POs</th><th>Avg delay</th><th>Evidence POs</th></tr>{risk_rows}</table>
<h2>Inventory cover alerts (days-of-cover)</h2>
<table><tr><th>Product</th><th>On hand</th><th>Days of cover</th><th>Safety stock</th>
<th>Status</th><th>Inbound units</th><th>Earliest ETA</th></tr>{cover_rows}</table>
<h2>Recommendations (evidence-linked)</h2>{rec_html}
<h2>Data-quality gates</h2>
<table><tr><th>Check</th><th>Table</th><th>Status</th><th>Observed</th>
<th>Threshold</th><th>Detail</th></tr>{dq_rows}</table>
<footer><h2>Lineage footer</h2>
<p>Run <code>{run_id}</code>. Every figure above traces to these stages:</p>
<ul>{lineage_items}</ul><p>{e(ASSUMPTIONS)}</p>
<p>{e(SYNTHETIC_DISCLAIMER)}</p></footer>
</body></html>
"""
