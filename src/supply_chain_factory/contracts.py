"""Data contracts, schema-drift handling, and entity resolution.

Bronze keeps raw payloads. Before anything reaches silver, each record is
checked against a versioned contract: legacy field names are mapped
(schema drift absorbed, not silently dropped), unknown extra fields are
tolerated and recorded, and hard violations are quarantined with a reason
instead of poisoning downstream marts.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Legacy -> current field names, per contract version.
LEGACY_FIELD_MAP = {"qty": "quantity", "eta": "promised_date"}
PO_REQUIRED = ["po_id", "supplier_name_raw", "product_id", "quantity",
               "unit_cost", "order_date", "promised_date"]
_SUFFIX_RE = re.compile(
    r"\b(ltd|limited|inc|llc|gmbh|co|company|corp|corporation)\b\.?$", re.I)


def normalize_supplier_name(raw: str) -> str:
    """Canonical key for entity resolution: case/punctuation/suffix folding."""
    name = raw.strip().lower().replace("-", " ").replace(",", " ")
    name = re.sub(r"\s+", " ", name)
    name = _SUFFIX_RE.sub("", name).strip().rstrip(".").strip()
    return name


class SupplierResolver:
    """Resolve messy supplier name variants to one canonical supplier_id."""

    def __init__(self, suppliers: list):
        self.by_key = {normalize_supplier_name(s["canonical_name"]): s["supplier_id"]
                       for s in suppliers}
        self.canonical = {s["supplier_id"]: s for s in suppliers}
        self.resolved = 0
        self.unresolved: list = []

    def resolve(self, raw_name: str):
        sid = self.by_key.get(normalize_supplier_name(raw_name))
        if sid:
            self.resolved += 1
        else:
            self.unresolved.append(raw_name)
        return sid


@dataclass
class ContractResult:
    accepted: list = field(default_factory=list)
    quarantined: list = field(default_factory=list)  # (record, reason)
    drift_events: list = field(default_factory=list)  # human-readable notes


def apply_po_contract(records: list) -> ContractResult:
    """Validate/normalize raw PO records against the PO data contract."""
    result = ContractResult()
    seen_ids = set()
    for raw in records:
        rec = dict(raw)
        version = rec.pop("_schema_version", "v2")
        # Absorb schema drift: rename legacy fields, note it in lineage.
        for legacy, current in LEGACY_FIELD_MAP.items():
            if legacy in rec and current not in rec:
                rec[current] = rec.pop(legacy)
                result.drift_events.append(
                    f"{rec.get('po_id')}: {version} field '{legacy}' mapped to '{current}'")
        extra = [k for k in rec if k not in PO_REQUIRED
                 and k not in ("supplier_id_hint", "expedited")]
        if extra:
            result.drift_events.append(
                f"{rec.get('po_id')}: {version} unknown field(s) {extra} tolerated, dropped")
            for k in extra:
                rec.pop(k)
        missing = [f for f in PO_REQUIRED if rec.get(f) in (None, "")]
        if missing:
            result.quarantined.append((rec, f"missing required field(s): {missing}"))
            continue
        if rec["po_id"] in seen_ids:
            result.quarantined.append((rec, "duplicate po_id"))
            continue
        if not isinstance(rec["quantity"], (int, float)) or rec["quantity"] <= 0:
            result.quarantined.append((rec, f"quantity must be > 0, got {rec['quantity']}"))
            continue
        if rec["unit_cost"] < 0:
            result.quarantined.append((rec, "unit_cost must be >= 0"))
            continue
        seen_ids.add(rec["po_id"])
        rec["schema_version"] = version
        result.accepted.append(rec)
    return result
