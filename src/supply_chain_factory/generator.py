"""Deterministic synthetic data generator (stdlib only).

Generates, at runtime, tens of thousands of events: suppliers (with messy
name variants), products, purchase orders, shipments, inventory snapshots
and weather/port disruption signals. Nothing is real; a fixed seed makes
every run reproducible and testable. Only small samples are committed.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, timedelta

CATEGORIES = ["semiconductors", "packaging", "textiles", "chemicals",
              "auto_parts", "food_ingredients", "electronics", "plastics"]
REGIONS = ["East Asia", "South Asia", "Southeast Asia", "Europe",
           "North America", "South America"]
PORTS = ["Port Aurora", "Port Beacon", "Port Cobalt", "Port Delta",
         "Port Ember", "Port Falcon", "Port Granite", "Port Harbor"]
SIGNAL_TYPES = ["storm", "port_congestion", "strike", "flood",
                "customs_delay", "factory_outage", "heatwave"]
_NAME_A = ["North", "Blue", "Prime", "Atlas", "Vertex", "Summit", "Harbor",
           "Cedar", "Iron", "Silver", "Golden", "Rapid", "Nova", "Apex",
           "Pioneer", "Quantum", "Ever", "True", "Grand", "First"]
_NAME_B = ["Bridge", "Peak", "Wave", "Stone", "Leaf", "Forge", "Link",
           "Path", "Core", "Works", "Line", "Point", "Field", "Gate",
           "Star", "Rock", "Bay", "Hill", "Port", "Mark"]
_SUFFIXES = ["Ltd.", "Limited", "Inc.", "LLC", "GmbH", "Co.", "Company", ""]


@dataclass
class SyntheticDataset:
    suppliers: list = field(default_factory=list)
    products: list = field(default_factory=list)
    purchase_orders: list = field(default_factory=list)
    shipments: list = field(default_factory=list)
    inventory: list = field(default_factory=list)
    signals: list = field(default_factory=list)

    def counts(self) -> dict:
        return {
            "suppliers": len(self.suppliers),
            "products": len(self.products),
            "purchase_orders": len(self.purchase_orders),
            "shipments": len(self.shipments),
            "inventory_snapshots": len(self.inventory),
            "disruption_signals": len(self.signals),
            "total_events": (len(self.purchase_orders) + len(self.shipments)
                             + len(self.inventory) + len(self.signals)),
        }


def _variant(rng: random.Random, canonical: str) -> str:
    """Messy supplier-name variant, to exercise entity resolution."""
    style = rng.randrange(6)
    if style == 0:
        return canonical.upper()
    if style == 1:
        return canonical.replace(" ", "  ") + " " + rng.choice(_SUFFIXES)
    if style == 2:
        return canonical + ", " + rng.choice(["Ltd", "Inc", "LLC"])
    if style == 3:
        return canonical.replace(" ", "-") + " " + rng.choice(_SUFFIXES)
    if style == 4:
        return "  " + canonical.lower() + "  "
    return canonical + " " + rng.choice(_SUFFIXES)


def generate(seed: int = 42, scale: str = "full",
             anchor: date = date(2026, 12, 14)) -> SyntheticDataset:
    """Build the dataset. scale='full' -> tens of thousands of events;
    scale='small' -> a few thousand, for CI smoke runs."""
    rng = random.Random(seed)
    mult = 1.0 if scale == "full" else 0.12
    n_suppliers, n_products = 60, 120
    n_pos = int(9000 * mult)
    n_signals = int(4500 * mult)
    inv_days = 60 if scale == "full" else 14

    suppliers = []
    used = set()
    for i in range(n_suppliers):
        while True:
            name = f"{rng.choice(_NAME_A)} {rng.choice(_NAME_B)}"
            if name not in used:
                used.add(name)
                break
        suppliers.append({
            "supplier_id": f"SUP-{i+1:03d}", "canonical_name": name,
            "category": CATEGORIES[i % len(CATEGORIES)],
            "region": rng.choice(REGIONS), "home_port": rng.choice(PORTS),
            "reliability": round(rng.uniform(0.55, 0.99), 3),
            "lead_time_days": rng.randint(7, 45),
            "lead_time_std": round(rng.uniform(1, 12), 2),
            "unit_cost_index": round(rng.uniform(0.85, 1.30), 3),
            "capacity_units_week": rng.randint(2000, 20000),
        })

    products = []
    for i in range(n_products):
        cat = CATEGORIES[i % len(CATEGORIES)]
        products.append({
            "product_id": f"SKU-{i+1:04d}", "category": cat,
            "unit_margin": round(rng.uniform(2, 60), 2),
            "avg_daily_demand": round(rng.uniform(20, 400), 1),
            "safety_stock_days": rng.choice([7, 10, 14, 21]),
        })
    by_cat = {c: [s for s in suppliers if s["category"] == c] for c in CATEGORIES}

    signals = []
    for i in range(n_signals):
        start = anchor - timedelta(days=rng.randint(0, 89))
        signals.append({
            "signal_id": f"SIG-{i+1:06d}", "signal_type": rng.choice(SIGNAL_TYPES),
            "port": rng.choice(PORTS), "region": rng.choice(REGIONS),
            "severity": round(rng.betavariate(2, 5), 3),  # mostly mild, tail severe
            "start_date": start.isoformat(),
            "end_date": (start + timedelta(days=rng.randint(1, 14))).isoformat(),
            "source": rng.choice(["weather_feed", "port_authority", "news_wire"]),
        })

    pos, shipments = [], []
    for i in range(n_pos):
        product = rng.choice(products)
        supplier = rng.choice(by_cat[product["category"]])
        order_date = anchor - timedelta(days=rng.randint(0, 89))
        promised = order_date + timedelta(days=supplier["lead_time_days"])
        qty = rng.randint(100, 5000)
        po = {
            "po_id": f"PO-{i+1:06d}",
            "supplier_name_raw": _variant(rng, supplier["canonical_name"]),
            "supplier_id_hint": supplier["supplier_id"],
            "product_id": product["product_id"], "quantity": qty,
            "unit_cost": round(product["unit_margin"] * supplier["unit_cost_index"]
                               * rng.uniform(1.5, 4), 2),
            "order_date": order_date.isoformat(),
            "promised_date": promised.isoformat(),
            "expedited": rng.random() < 0.08,
        }
        # Schema drift: ~6% legacy field names, ~2% extra unknown field,
        # a handful of contract violations for quarantine testing.
        r = rng.random()
        if r < 0.06:
            po["qty"] = po.pop("quantity")
            po["eta"] = po.pop("promised_date")
            po["_schema_version"] = "v1-legacy"
        elif r < 0.08:
            po["legacy_buyer_code"] = f"B{rng.randint(100,999)}"
            po["_schema_version"] = "v3-extra-field"
        else:
            po["_schema_version"] = "v2"
        if i % 1500 == 1499:  # deterministic invalid rows
            po["quantity"] = -5
            po.pop("qty", None)
        pos.append(po)

        if rng.random() < 0.94:  # most POs ship
            delay = max(0, int(rng.gauss(
                (1 - supplier["reliability"]) * 20, supplier["lead_time_std"])))
            eta = promised + timedelta(days=delay)
            shipments.append({
                "shipment_id": f"SHP-{len(shipments)+1:06d}", "po_id": po["po_id"],
                "port": supplier["home_port"],
                "ship_date": (order_date + timedelta(days=3)).isoformat(),
                "eta": eta.isoformat(),
                "status": ("delivered" if eta <= anchor else
                           rng.choice(["in_transit", "at_port", "delayed"])),
                "delay_days": delay,
            })

    inventory = []
    for product in products:
        stock = product["avg_daily_demand"] * rng.uniform(5, 40)
        for d in range(inv_days):
            day = anchor - timedelta(days=inv_days - 1 - d)
            stock = max(0.0, stock + rng.gauss(0, product["avg_daily_demand"] * 2)
                        - product["avg_daily_demand"] * rng.uniform(0.7, 1.3)
                        + (product["avg_daily_demand"] * 14 if d % 14 == 0 else 0))
            inventory.append({
                "product_id": product["product_id"], "snapshot_date": day.isoformat(),
                "on_hand_units": int(stock),
                "avg_daily_demand": product["avg_daily_demand"],
            })

    return SyntheticDataset(suppliers, products, pos, shipments, inventory, signals)
