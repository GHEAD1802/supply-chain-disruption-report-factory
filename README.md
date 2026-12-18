# Supply-Chain Disruption Early-Warning + Executive Report Factory

> **⚠️ SYNTHETIC DATA ONLY.** This is an independent personal portfolio
> project. Every supplier, purchase order, shipment, disruption signal,
> KPI and dollar estimate is generated locally from a fixed random seed.
> Nothing here is real company data, production scale, measured business
> impact, or causal proof. Dollar figures are estimates under explicitly
> stated synthetic assumptions, included to demonstrate method — not to
> claim savings. Optional dbt/Airflow/Kafka/PySpark files are labelled
> sketches that were **not executed**; the runnable core is Python
> standard library + SQLite.

## The industry problem

Supply-chain teams usually learn about a late shipment *after* it has
already become a stockout, an expedite fee, or a missed customer promise.
The raw signals exist — supplier reliability history, port congestion,
weather, inventory burn — but they live in disconnected systems, arrive
with messy supplier names and drifting schemas, and get rolled up into
dashboards nobody can audit. When an executive asks "why do you believe
this number, and what should we do?", the honest answer is often a shrug
and a screenshot.

This project attacks that last mile: not just computing risk, but
producing a **decision report where every KPI and recommendation traces
back to its evidence**.

## The distinctive angle: evidence-linked Decision Report Factory

Most portfolio pipelines stop at "data in, dashboard out." Here the
report itself is the product, and it is built like an audit trail:

- **Every recommendation carries evidence IDs** — the specific PO,
  shipment and disruption-signal records behind it.
- **Every recommendation carries a confidence score** (bounded below
  1.0; synthetic heuristics never warrant certainty) and the
  **data-quality status** of the run that produced it.
- **Every report ends with a lineage footer**: run ID, stage-by-stage
  row counts (bronze → silver → DQ gates → gold), quarantine counts and
  schema-drift events absorbed.
- **Assumptions are printed next to the money**, not buried in a wiki.

That combination — medallion warehouse + contracts + entity resolution +
risk scoring + evidence-linked executive reporting — is the point of the
project. (No claim of uniqueness is made; it is a design emphasis, not a
patent.)

## Architecture

```mermaid
flowchart LR
    G["Deterministic synthetic generator<br/>seed 42 · ~29k events/run"] --> B["Bronze<br/>raw payloads + ingest metadata"]
    B --> C{"Data contracts<br/>schema-drift mapping<br/>quarantine on violation"}
    C -->|accepted| S["Silver<br/>entity-resolved suppliers<br/>typed POs / shipments /<br/>inventory / signals"]
    C -->|rejected| Q["Quarantine table<br/>+ reason"]
    S --> DQ["Data-quality gates<br/>6 checks → dq_results"]
    S --> GOLD["Gold marts<br/>supplier risk · product cover<br/>weekly KPIs · recommendations"]
    DQ --> GOLD
    GOLD --> R["Executive report<br/>HTML + Markdown<br/>KPI cards · top risks ·<br/>evidence-linked actions"]
    B -. lineage_events .-> R
    S -. lineage_events .-> R
    GOLD -. lineage_events .-> R
```

## Data model

| Layer | Tables | Notes |
|---|---|---|
| Bronze | `bronze_purchase_orders`, `bronze_shipments`, `bronze_signals` | Raw JSON payloads, untouched |
| Silver | `silver_suppliers`, `silver_products`, `silver_purchase_orders`, `silver_shipments`, `silver_inventory`, `silver_signals` | Contract-validated, supplier names resolved to canonical IDs |
| Gold | `gold_supplier_risk`, `gold_product_cover`, `gold_kpi_weekly`, `gold_recommendations` | Marts consumed by the report; recommendations store evidence ID lists |
| Ops | `pipeline_runs`, `lineage_events`, `dq_results`, `quarantine` | Run metadata, lineage, DQ results, rejected records with reasons |

SQL models live in `sql/models/` (bronze, silver, gold analytical SQL,
DQ/lineage DDL).

**Generated scale (full run, seed 42):** 60 suppliers, 120 products,
9,000 purchase orders, 8,459 shipments, 7,200 inventory snapshots,
4,500 disruption signals — **29,159 total events**, generated at runtime.
Only 10-row samples (`data/sample/`) and example reports (`examples/`)
are committed; no bulk data lives in the repo.

## How it works

1. **Generator** (`generator.py`) — deterministic (`random.Random(seed)`)
   synthetic suppliers across 8 categories / 6 regions / 8 ports, POs with
   messy supplier-name variants (`NORTH-BRIDGE, Ltd.`, `north bridge llc`,
   …), shipments with reliability-driven delays, 60 days of inventory
   snapshots per product, and weather/port/strike/etc. disruption signals
   with beta-distributed severity. ~6% of POs use legacy field names
   (`qty`, `eta`), ~2% carry unknown extra fields, and a few deterministic
   invalid rows exercise quarantine.
2. **Contracts + entity resolution** (`contracts.py`) — versioned PO data
   contract: legacy fields are mapped (drift absorbed and logged, not
   silently dropped), unknown fields tolerated and recorded, hard
   violations (missing fields, duplicates, non-positive quantity)
   quarantined with reasons. Supplier names are normalized (case,
   punctuation, legal-suffix folding) and resolved to canonical IDs.
3. **Medallion transforms** (`transformations.py`) — bronze → silver in
   SQLite, then 6 data-quality gates: contract acceptance rate, quantity
   validity, PO uniqueness, shipment referential integrity,
   entity-resolution coverage, non-negative inventory. Every stage writes
   `lineage_events`.
4. **Scoring / analytics** (`scoring.py`) — gold marts:
   - **Late-risk score (0–100)**, a transparent weighted heuristic
     (documented weights, not a trained model): supplier reliability
     35%, average delay 25%, late-shipment share 20%, strongest port
     disruption signal 15%, lead-time variability 5%. Bands:
     HIGH ≥ 45, MEDIUM ≥ 28, else LOW.
   - **Days-of-cover** = on-hand ÷ avg daily demand, vs per-product
     safety-stock days → CRITICAL / WATCH / OK.
   - **Alternate-supplier recommendations**: for the riskiest suppliers,
     the lowest-risk same-category alternate (cost index as tiebreaker).
   - **Synthetic impact estimates**: margin at risk and service impact
     under stated assumptions (shortfall × synthetic unit margin; demand
     continues at the synthetic rate). Printed with the assumptions,
     every time.
   - **Confidence**: grows with evidence count and DQ pass rate, capped
     at 0.95.
5. **Report generator** (`report.py`) — weekly executive report in HTML
   (KPI cards, risk/cover tables, recommendation cards) and Markdown,
   each recommendation with rationale, confidence, DQ status, evidence
   PO/shipment/signal IDs, assumptions, plus DQ table and lineage footer.
6. **CLI** (`cli.py`) — one command runs the whole factory.

## Report contents

- Synthetic-data disclaimer banner and run metadata (run ID, seed, scale)
- KPI cards: open POs, high-risk suppliers, avg delay, late share,
  critical/watch cover products, severe signals, synthetic margin at
  risk, quarantined records
- Top-10 supplier risks with evidence PO IDs
- Inventory cover alerts (days-of-cover vs safety stock, inbound, ETA)
- 10 prioritized, evidence-linked recommendations
- Data-quality gate results table
- Lineage footer (stage row counts + drift/quarantine detail)

See committed examples: `examples/weekly_executive_report.html` and
`examples/weekly_executive_report.md`.

## How to run

Requires Python 3.10+. No third-party packages.

```bash
# Full run (~29k synthetic events) -> output/warehouse.sqlite + reports
PYTHONPATH=src python -m supply_chain_factory.cli --output-dir output

# Smaller/faster run, different seed
PYTHONPATH=src python -m supply_chain_factory.cli --output-dir output --scale small --seed 7

# Tests (14 unit + end-to-end)
PYTHONPATH=src python -m unittest discover -s tests -v

# Docker
docker build -t supply-chain-report-factory .
docker run --rm supply-chain-report-factory
```

GitHub Actions CI (`.github/workflows/ci.yml`) runs the tests and a
small-scale smoke pipeline on push/PR.

## Project layout

```
src/supply_chain_factory/
  generator.py        deterministic synthetic data
  contracts.py        data contracts, schema drift, entity resolution
  transformations.py  bronze/silver medallion + DQ gates + lineage
  scoring.py          gold marts, risk/cover/alternate/impact analytics
  report.py           HTML + Markdown executive report
  cli.py              end-to-end entry point
sql/models/           bronze / silver / gold / DQ-lineage SQL
data/sample/          10-row committed samples (full data generated at runtime)
examples/             committed example HTML + Markdown reports
optional_examples/    dbt/Airflow/Kafka/PySpark sketches — NOT executed
tests/                14 unittest tests
```

## Limitations (honest list)

- **Synthetic everything.** Distributions are invented; risk weights are
  hand-set heuristics, not learned or validated against real outcomes.
  Nothing here proves the approach works on real supply-chain data.
- **Batch, single-node, SQLite.** Sized for a laptop demo (~29k events),
  not production volume, streaming, or concurrency.
- **Entity resolution is rule-based** name normalization — no fuzzy/ML
  matching, no handling of genuinely ambiguous supplier identities.
- **Impact estimates are assumption arithmetic**, sensitive to the
  invented margins/demand; treat them as method illustration only.
- **Signals are joined by port only** — no geospatial, temporal-decay or
  causal modelling of disruption propagation.
- Optional dbt/Airflow/Kafka/PySpark files are unexecuted sketches
  showing how the design maps to those tools; they are not evidence of
  hands-on production use of them in this project.

## Resume bullets (truthful, portfolio-scoped)

- Built an end-to-end supply-chain disruption early-warning pipeline
  (Python stdlib + SQLite) generating ~29k deterministic synthetic events
  per run across suppliers, POs, shipments, inventory and disruption
  signals.
- Implemented medallion (bronze/silver/gold) architecture with versioned
  data contracts, schema-drift field mapping, quarantine with reasons,
  rule-based supplier entity resolution, 6 data-quality gates and
  stage-level lineage tables.
- Designed transparent late-risk scoring, days-of-cover analytics and
  alternate-supplier recommendations, with assumption-labelled synthetic
  margin/service impact estimates.
- Generated evidence-linked executive reports (HTML + Markdown) where
  every recommendation carries supporting record IDs, confidence, DQ
  status and a lineage footer; 14 passing unit/end-to-end tests, Docker
  image and GitHub Actions CI.

## LinkedIn post draft

> I built a supply-chain disruption early-warning system — but the part I
> care about most isn't the risk score. It's the audit trail.
>
> Most dashboards can't answer "why do you believe this number?" So I
> built a Decision Report Factory: a medallion pipeline (bronze/silver/
> gold in SQLite) with data contracts, schema-drift handling, supplier
> entity resolution and data-quality gates, feeding a weekly executive
> report where every recommendation links to its evidence — the exact
> POs, shipments and disruption signals behind it — plus a confidence
> score, DQ status and a lineage footer.
>
> All data is synthetic and generated deterministically (~29k events per
> run), Python stdlib only, 14 tests, Docker + CI. The honest
> limitations are in the README too — heuristics, not ML; method
> illustration, not claimed savings.
>
> Happy to walk through the design choices. What would you want an
> executive report to prove before you acted on it?
>
> #DataEngineering #SupplyChain #DataQuality #Python
