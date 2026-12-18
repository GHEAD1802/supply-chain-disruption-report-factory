# Supply-Chain Disruption Early-Warning — Weekly Executive Report

> **SYNTHETIC DATA ONLY: every supplier, order, shipment, signal, KPI and dollar estimate in this project is generated locally from a fixed seed. Nothing here is real company data, production scale, or proof of impact.**

Run `RUN-42-37b1cec3` · seed 42 · scale full · generated 2026-12-17T23:51:36+00:00

## KPI cards

| KPI | Value |
|---|---|
| Open purchase orders | 3,377.0 |
| High-risk suppliers | 23.0 |
| Avg shipment delay (days) | 5.0 |
| Late shipments >3d (%) | 50.0 |
| Products at critical cover | 6.0 |
| Products on cover watch | 6.0 |
| Severe disruption signals (≥0.70) | 44.0 |
| Est. margin at risk (synthetic $) | 4,357,815.3 |
| Quarantined records (contract failures) | 6.0 |

Dataset generated this run: {'suppliers': 60, 'products': 120, 'purchase_orders': 9000, 'shipments': 8459, 'inventory_snapshots': 7200, 'disruption_signals': 4500, 'total_events': 29159} — **29,159 total events** (synthetic).

## Top supplier risks

| Supplier | Category | Port | Risk | Band | Open POs | Avg delay | Evidence POs |
|---|---|---|---|---|---|---|---|
| Silver Path (SUP-052) | chemicals | Port Cobalt | 65.6 | HIGH | 59 | 10.7d | PO-000040, PO-000152, PO-000420 |
| Nova Peak (SUP-027) | textiles | Port Granite | 62.0 | HIGH | 64 | 8.46d | PO-000092, PO-000255, PO-000836 |
| Prime Port (SUP-002) | packaging | Port Aurora | 61.4 | HIGH | 58 | 8.1d | PO-000077, PO-000116, PO-000531 |
| North Star (SUP-033) | semiconductors | Port Beacon | 59.4 | HIGH | 44 | 8.34d | PO-000111, PO-000173, PO-000277 |
| Cedar Peak (SUP-017) | semiconductors | Port Beacon | 59.3 | HIGH | 80 | 8.8d | PO-000022, PO-000031, PO-000239 |
| Golden Stone (SUP-014) | food_ingredients | Port Granite | 59.1 | HIGH | 27 | 9.15d | PO-000786, PO-001204, PO-001656 |
| Summit Port (SUP-045) | auto_parts | Port Aurora | 58.4 | HIGH | 69 | 7.71d | PO-000078, PO-000112, PO-000128 |
| Golden Hill (SUP-058) | packaging | Port Cobalt | 56.6 | HIGH | 62 | 8.3d | PO-000081, PO-000143, PO-000242 |
| Ever Star (SUP-020) | chemicals | Port Delta | 56.4 | HIGH | 47 | 6.37d | PO-000139, PO-000167, PO-000824 |
| Silver Gate (SUP-028) | chemicals | Port Harbor | 56.4 | HIGH | 54 | 6.95d | PO-000019, PO-000024, PO-000033 |

## Inventory cover alerts (days-of-cover)

| Product | On hand | Demand/day | Days of cover | Safety stock | Status | Inbound | Earliest ETA |
|---|---|---|---|---|---|---|---|
| SKU-0108 | 203 | 240 | 0.8 | 21d | CRITICAL | 68,283 | 2026-12-17 |
| SKU-0038 | 843 | 354 | 2.4 | 14d | CRITICAL | 55,620 | 2026-12-15 |
| SKU-0109 | 1,157 | 190 | 6.1 | 21d | CRITICAL | 80,904 | 2026-12-17 |
| SKU-0021 | 2,712 | 365 | 7.4 | 21d | CRITICAL | 67,911 | 2026-12-15 |
| SKU-0044 | 1,859 | 241 | 7.7 | 21d | CRITICAL | 53,610 | 2026-12-18 |
| SKU-0041 | 863 | 111 | 7.8 | 21d | CRITICAL | 43,292 | 2026-12-15 |
| SKU-0020 | 351 | 30 | 11.8 | 14d | WATCH | 62,528 | 2026-12-15 |
| SKU-0076 | 3,860 | 321 | 12.0 | 14d | WATCH | 42,263 | 2026-12-15 |
| SKU-0114 | 2,709 | 200 | 13.6 | 21d | WATCH | 44,124 | 2026-12-18 |
| SKU-0077 | 2,736 | 198 | 13.8 | 14d | WATCH | 79,418 | 2026-12-18 |

## Recommendations (evidence-linked)

### REC-001 — Shift a share of open chemicals orders from Silver Path (SUP-052) to alternate Golden Core (SUP-004)
- **Why:** Late-risk score 65.6/100 (HIGH); avg delay 10.7d; late share 72%; strongest port signal severity 0.79; 59 open POs / 138,287 units exposed.
- **Confidence:** 0.62 · **Data quality:** 6/6 DQ gates PASS
- **Est. margin at risk:** $643,133.01 (synthetic) · **Est. service impact:** 19.7%
- **Evidence POs:** PO-000040, PO-000152, PO-000420, PO-000627, PO-000990, PO-001055, PO-001292, PO-001420, PO-001821, PO-001900
- **Evidence shipments:** SHP-000138, SHP-000389, SHP-000584, SHP-000925, SHP-001326, SHP-001702, SHP-001780
- **Evidence signals:** SIG-001769, SIG-004065, SIG-004192, SIG-002531, SIG-001114
- **Assumptions:** Synthetic assumptions: margin at risk = expected shortfall units x synthetic unit margin; shortfall assumes demand continues at the synthetic avg daily rate until inbound ETA; service impact = shortfall as % of 30-day synthetic demand. Illustrative only.

### REC-002 — Shift a share of open textiles orders from Nova Peak (SUP-027) to alternate North Hill (SUP-035)
- **Why:** Late-risk score 62.0/100 (HIGH); avg delay 8.46d; late share 88%; strongest port signal severity 0.80; 64 open POs / 181,956 units exposed.
- **Confidence:** 0.62 · **Data quality:** 6/6 DQ gates PASS
- **Est. margin at risk:** $917,957.10 (synthetic) · **Est. service impact:** 18.6%
- **Evidence POs:** PO-000092, PO-000255, PO-000836, PO-000852, PO-000859, PO-001095, PO-001134, PO-001311, PO-001397, PO-001421
- **Evidence shipments:** SHP-000082, SHP-000233, SHP-000781, SHP-000794, SHP-000801, SHP-001023, SHP-001058, SHP-001223, SHP-001327
- **Evidence signals:** SIG-001399, SIG-003817, SIG-002342, SIG-003204, SIG-002521
- **Assumptions:** Synthetic assumptions: margin at risk = expected shortfall units x synthetic unit margin; shortfall assumes demand continues at the synthetic avg daily rate until inbound ETA; service impact = shortfall as % of 30-day synthetic demand. Illustrative only.

### REC-003 — Shift a share of open packaging orders from Prime Port (SUP-002) to alternate Blue Hill (SUP-026)
- **Why:** Late-risk score 61.4/100 (HIGH); avg delay 8.1d; late share 89%; strongest port signal severity 0.82; 58 open POs / 124,814 units exposed.
- **Confidence:** 0.62 · **Data quality:** 6/6 DQ gates PASS
- **Est. margin at risk:** $537,344.66 (synthetic) · **Est. service impact:** 18.4%
- **Evidence POs:** PO-000077, PO-000116, PO-000531, PO-000613, PO-000645, PO-000690, PO-000724, PO-000957, PO-001170, PO-001349
- **Evidence shipments:** SHP-000105, SHP-000570, SHP-000642, SHP-000675, SHP-000894, SHP-001093, SHP-001259
- **Evidence signals:** SIG-003565, SIG-003462, SIG-001917, SIG-000900, SIG-003159
- **Assumptions:** Synthetic assumptions: margin at risk = expected shortfall units x synthetic unit margin; shortfall assumes demand continues at the synthetic avg daily rate until inbound ETA; service impact = shortfall as % of 30-day synthetic demand. Illustrative only.

### REC-004 — Shift a share of open semiconductors orders from North Star (SUP-033) to alternate Golden Peak (SUP-009)
- **Why:** Late-risk score 59.4/100 (HIGH); avg delay 8.34d; late share 75%; strongest port signal severity 0.81; 44 open POs / 113,590 units exposed.
- **Confidence:** 0.62 · **Data quality:** 6/6 DQ gates PASS
- **Est. margin at risk:** $468,168.91 (synthetic) · **Est. service impact:** 17.8%
- **Evidence POs:** PO-000111, PO-000173, PO-000277, PO-000326, PO-000608, PO-000619, PO-000641, PO-000664, PO-000830, PO-000986
- **Evidence shipments:** SHP-000100, SHP-000157, SHP-000253, SHP-000299, SHP-000565, SHP-000576, SHP-000598, SHP-000617, SHP-000775, SHP-000921
- **Evidence signals:** SIG-000591, SIG-000549, SIG-004229, SIG-002480, SIG-003801
- **Assumptions:** Synthetic assumptions: margin at risk = expected shortfall units x synthetic unit margin; shortfall assumes demand continues at the synthetic avg daily rate until inbound ETA; service impact = shortfall as % of 30-day synthetic demand. Illustrative only.

### REC-005 — Shift a share of open semiconductors orders from Cedar Peak (SUP-017) to alternate Golden Peak (SUP-009)
- **Why:** Late-risk score 59.3/100 (HIGH); avg delay 8.8d; late share 64%; strongest port signal severity 0.81; 80 open POs / 195,590 units exposed.
- **Confidence:** 0.62 · **Data quality:** 6/6 DQ gates PASS
- **Est. margin at risk:** $804,780.35 (synthetic) · **Est. service impact:** 17.8%
- **Evidence POs:** PO-000022, PO-000031, PO-000239, PO-000295, PO-000374, PO-000397, PO-000494, PO-000526, PO-000600, PO-000633
- **Evidence shipments:** SHP-000020, SHP-000028, SHP-000219, SHP-000270, SHP-000346, SHP-000366, SHP-000459, SHP-000557, SHP-000590
- **Evidence signals:** SIG-000591, SIG-000549, SIG-004229, SIG-002480, SIG-003801
- **Assumptions:** Synthetic assumptions: margin at risk = expected shortfall units x synthetic unit margin; shortfall assumes demand continues at the synthetic avg daily rate until inbound ETA; service impact = shortfall as % of 30-day synthetic demand. Illustrative only.

### REC-006 — Shift a share of open food_ingredients orders from Golden Stone (SUP-014) to alternate First Bay (SUP-046)
- **Why:** Late-risk score 59.1/100 (HIGH); avg delay 9.15d; late share 64%; strongest port signal severity 0.80; 27 open POs / 69,368 units exposed.
- **Confidence:** 0.62 · **Data quality:** 6/6 DQ gates PASS
- **Est. margin at risk:** $328,217.88 (synthetic) · **Est. service impact:** 17.7%
- **Evidence POs:** PO-000786, PO-001204, PO-001656, PO-001709, PO-002426, PO-002502, PO-002912, PO-003028, PO-003870, PO-004126
- **Evidence shipments:** SHP-000732, SHP-001125, SHP-001543, SHP-002276, SHP-002348, SHP-002733, SHP-002840, SHP-003641, SHP-003885
- **Evidence signals:** SIG-001399, SIG-003817, SIG-002342, SIG-003204, SIG-002521
- **Assumptions:** Synthetic assumptions: margin at risk = expected shortfall units x synthetic unit margin; shortfall assumes demand continues at the synthetic avg daily rate until inbound ETA; service impact = shortfall as % of 30-day synthetic demand. Illustrative only.

### REC-007 — Replenish SKU-0108 (chemicals): cover is 0.8 days vs 21-day safety stock
- **Why:** On hand 203 units at 240/day demand; inbound 68,283 units, earliest ETA 2026-12-17; status CRITICAL.
- **Confidence:** 0.68 · **Data quality:** 6/6 DQ gates PASS
- **Est. margin at risk:** $245,571.97 (synthetic) · **Est. service impact:** 67.3%
- **Evidence POs:** —
- **Evidence shipments:** —
- **Evidence signals:** —
- **Assumptions:** Synthetic assumptions: margin at risk = expected shortfall units x synthetic unit margin; shortfall assumes demand continues at the synthetic avg daily rate until inbound ETA; service impact = shortfall as % of 30-day synthetic demand. Illustrative only.

### REC-008 — Replenish SKU-0038 (food_ingredients): cover is 2.4 days vs 14-day safety stock
- **Why:** On hand 843 units at 354/day demand; inbound 55,620 units, earliest ETA 2026-12-15; status CRITICAL.
- **Confidence:** 0.68 · **Data quality:** 6/6 DQ gates PASS
- **Est. margin at risk:** $89,399.23 (synthetic) · **Est. service impact:** 38.7%
- **Evidence POs:** —
- **Evidence shipments:** —
- **Evidence signals:** —
- **Assumptions:** Synthetic assumptions: margin at risk = expected shortfall units x synthetic unit margin; shortfall assumes demand continues at the synthetic avg daily rate until inbound ETA; service impact = shortfall as % of 30-day synthetic demand. Illustrative only.

### REC-009 — Replenish SKU-0109 (auto_parts): cover is 6.1 days vs 21-day safety stock
- **Why:** On hand 1,157 units at 190/day demand; inbound 80,904 units, earliest ETA 2026-12-17; status CRITICAL.
- **Confidence:** 0.68 · **Data quality:** 6/6 DQ gates PASS
- **Est. margin at risk:** $147,516.60 (synthetic) · **Est. service impact:** 49.7%
- **Evidence POs:** —
- **Evidence shipments:** —
- **Evidence signals:** —
- **Assumptions:** Synthetic assumptions: margin at risk = expected shortfall units x synthetic unit margin; shortfall assumes demand continues at the synthetic avg daily rate until inbound ETA; service impact = shortfall as % of 30-day synthetic demand. Illustrative only.

### REC-010 — Replenish SKU-0021 (auto_parts): cover is 7.4 days vs 21-day safety stock
- **Why:** On hand 2,712 units at 365/day demand; inbound 67,911 units, earliest ETA 2026-12-15; status CRITICAL.
- **Confidence:** 0.68 · **Data quality:** 6/6 DQ gates PASS
- **Est. margin at risk:** $175,725.60 (synthetic) · **Est. service impact:** 45.3%
- **Evidence POs:** —
- **Evidence shipments:** —
- **Evidence signals:** —
- **Assumptions:** Synthetic assumptions: margin at risk = expected shortfall units x synthetic unit margin; shortfall assumes demand continues at the synthetic avg daily rate until inbound ETA; service impact = shortfall as % of 30-day synthetic demand. Illustrative only.

## Data-quality gates

| Check | Table | Status | Observed | Threshold | Detail |
|---|---|---|---|---|---|
| po_contract_acceptance_rate | silver_purchase_orders | PASS | 0.9993 | 0.95 | 8994/9000 POs passed the contract |
| po_quantity_validity | silver_purchase_orders | PASS | 1.0 | 1.0 | no non-positive quantities in silver |
| po_uniqueness | silver_purchase_orders | PASS | 1.0 | 1.0 | 0 duplicate po_ids |
| shipment_referential_integrity | silver_shipments | PASS | 1.0 | 0.99 | 0 orphan shipments |
| supplier_entity_resolution_coverage | silver_purchase_orders | PASS | 1.0 | 0.98 | 0 POs with unresolved supplier |
| inventory_non_negative | silver_inventory | PASS | 1.0 | 1.0 | 0 negative inventory snapshots |

## Lineage footer

Run `RUN-42-37b1cec3`. Every figure above traces to these stages:

- **bronze**: generator → bronze_* (29,159 in / 29,159 out) — raw payloads preserved verbatim
- **silver**: bronze_purchase_orders → silver_purchase_orders (9,000 in / 8,994 out) — 6 quarantined; 1255 schema-drift events absorbed; entity resolution 8994 resolved / 0 unresolved
- **silver**: bronze_shipments → silver_shipments (8,459 in / 8,453 out) — shipments for quarantined POs excluded
- **dq_gates**: silver_* → dq_results (6 in / 6 out) — data-quality gates evaluated
- **gold**: silver_* → gold_* (8,994 in / 190 out) — supplier risk, product cover, KPI and recommendation marts built

_Synthetic assumptions: margin at risk = expected shortfall units x synthetic unit margin; shortfall assumes demand continues at the synthetic avg daily rate until inbound ETA; service impact = shortfall as % of 30-day synthetic demand. Illustrative only._

_SYNTHETIC DATA ONLY: every supplier, order, shipment, signal, KPI and dollar estimate in this project is generated locally from a fixed seed. Nothing here is real company data, production scale, or proof of impact._
