"""Meaningful unit/integration tests (stdlib unittest only)."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from supply_chain_factory.cli import run as cli_run
from supply_chain_factory.contracts import (SupplierResolver,
                                           apply_po_contract,
                                           normalize_supplier_name)
from supply_chain_factory.generator import generate
from supply_chain_factory.report import render_html, render_markdown
from supply_chain_factory.scoring import (build_gold, confidence,
                                          days_of_cover, late_risk_score,
                                          risk_band)
from supply_chain_factory.transformations import build_warehouse


class TestGenerator(unittest.TestCase):
    def test_deterministic_same_seed(self):
        a, b = generate(seed=42, scale="small"), generate(seed=42, scale="small")
        self.assertEqual(a.counts(), b.counts())
        self.assertEqual(a.purchase_orders[0], b.purchase_orders[0])

    def test_full_scale_is_tens_of_thousands(self):
        counts = generate().counts()
        self.assertGreaterEqual(counts["total_events"], 20000)
        self.assertEqual(counts["suppliers"], 60)

    def test_different_seed_differs(self):
        self.assertNotEqual(generate(seed=1, scale="small").purchase_orders[5],
                            generate(seed=2, scale="small").purchase_orders[5])


class TestContractsAndEntityResolution(unittest.TestCase):
    def test_name_normalization_folds_variants(self):
        self.assertEqual(normalize_supplier_name("  NORTH-BRIDGE, Ltd. "),
                         "north bridge")
        self.assertEqual(normalize_supplier_name("North  Bridge LLC"),
                         "north bridge")

    def test_resolver_resolves_all_generated_variants(self):
        data = generate(scale="small")
        resolver = SupplierResolver(data.suppliers)
        for po in data.purchase_orders:
            self.assertIsNotNone(resolver.resolve(po["supplier_name_raw"]))
        self.assertEqual(resolver.unresolved, [])

    def test_schema_drift_legacy_fields_mapped(self):
        rec = {"po_id": "PO-X", "supplier_name_raw": "North Bridge",
               "product_id": "SKU-0001", "qty": 10, "unit_cost": 5.0,
               "order_date": "2026-12-01", "eta": "2026-12-20",
               "_schema_version": "v1-legacy"}
        result = apply_po_contract([rec])
        self.assertEqual(len(result.accepted), 1)
        self.assertEqual(result.accepted[0]["quantity"], 10)
        self.assertEqual(result.accepted[0]["promised_date"], "2026-12-20")
        self.assertTrue(result.drift_events)

    def test_invalid_and_duplicate_rows_quarantined(self):
        base = {"supplier_name_raw": "North Bridge", "product_id": "SKU-0001",
                "quantity": 10, "unit_cost": 5.0, "order_date": "2026-12-01",
                "promised_date": "2026-12-20"}
        rows = [dict(base, po_id="PO-1"), dict(base, po_id="PO-1"),
                dict(base, po_id="PO-2", quantity=-5),
                dict(base, po_id="PO-3", quantity=None)]
        result = apply_po_contract(rows)
        self.assertEqual(len(result.accepted), 1)
        self.assertEqual(len(result.quarantined), 3)


class TestScoring(unittest.TestCase):
    def test_risk_score_monotonic_in_reliability(self):
        reliable = late_risk_score(0.99, 1, 0.05, 0.1, 2)
        unreliable = late_risk_score(0.55, 12, 0.8, 0.9, 11)
        self.assertLess(reliable, unreliable)
        self.assertEqual(risk_band(unreliable), "HIGH")
        self.assertTrue(0 <= reliable <= 100)

    def test_days_of_cover(self):
        self.assertEqual(days_of_cover(1000, 100), 10.0)
        self.assertEqual(days_of_cover(100, 0), float("inf"))

    def test_confidence_bounded_and_grows_with_evidence(self):
        self.assertLess(confidence(1, 1.0), confidence(100, 1.0))
        self.assertLessEqual(confidence(10000, 1.0), 0.95)
        self.assertLess(confidence(100, 0.5), confidence(100, 1.0))


class TestEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = generate(seed=42, scale="small")
        cls.conn, cls.run_id = build_warehouse(":memory:", cls.data, scale="small")
        cls.kpis = build_gold(cls.conn, cls.run_id)

    def test_dq_gates_all_pass_and_lineage_recorded(self):
        statuses = [r[0] for r in self.conn.execute(
            "SELECT status FROM dq_results WHERE run_id=?", (self.run_id,))]
        self.assertEqual(len(statuses), 6)
        self.assertTrue(all(s == "PASS" for s in statuses))
        stages = {r[0] for r in self.conn.execute(
            "SELECT stage FROM lineage_events WHERE run_id=?", (self.run_id,))}
        self.assertTrue({"bronze", "silver", "dq_gates", "gold"} <= stages)

    def test_gold_marts_and_evidence_linked_recommendations(self):
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM gold_supplier_risk").fetchone()[0], 60)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM gold_product_cover").fetchone()[0], 120)
        recs = self.conn.execute(
            "SELECT * FROM gold_recommendations").fetchall()
        self.assertGreaterEqual(len(recs), 8)
        for r in recs:
            self.assertTrue(0 < r["confidence"] <= 0.95)
            self.assertIn("DQ gates PASS", r["dq_status"])
            json.loads(r["evidence_po_ids"])  # valid JSON evidence
        supplier_recs = [r for r in recs if r["alternate_supplier_id"]]
        self.assertTrue(supplier_recs)
        self.assertTrue(all(json.loads(r["evidence_po_ids"])
                            for r in supplier_recs))

    def test_reports_contain_expected_sections(self):
        md = render_markdown(self.conn, self.run_id)
        html_doc = render_html(self.conn, self.run_id)
        for section in ["KPI cards", "Top supplier risks",
                        "Inventory cover alerts",
                        "Recommendations (evidence-linked)",
                        "Data-quality gates", "Lineage footer",
                        "SYNTHETIC DATA ONLY", "REC-001", "Evidence POs"]:
            self.assertIn(section, md)
            self.assertIn(section, html_doc)

    def test_cli_writes_reports_and_warehouse(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = cli_run(tmp, seed=42, scale="small")
            self.assertGreater(result["counts"]["total_events"], 1000)
            for key in ("html_report", "md_report", "db_path"):
                self.assertTrue(os.path.getsize(result[key]) > 0)


if __name__ == "__main__":
    unittest.main()
