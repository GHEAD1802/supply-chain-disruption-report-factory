"""CLI: generate synthetic data -> medallion warehouse -> gold marts ->
evidence-linked executive reports (HTML + Markdown).

Usage:
  PYTHONPATH=src python -m supply_chain_factory.cli --output-dir output
  PYTHONPATH=src python -m supply_chain_factory.cli --scale small --seed 7
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import SYNTHETIC_DISCLAIMER
from .generator import generate
from .report import render_html, render_markdown
from .scoring import build_gold
from .transformations import build_warehouse


def run(output_dir: str, seed: int = 42, scale: str = "full") -> dict:
    os.makedirs(output_dir, exist_ok=True)
    dataset = generate(seed=seed, scale=scale)
    counts = dataset.counts()
    db_path = os.path.join(output_dir, "warehouse.sqlite")
    if os.path.exists(db_path):
        os.remove(db_path)
    conn, run_id = build_warehouse(db_path, dataset, seed=seed, scale=scale)
    kpis = build_gold(conn, run_id)
    html_path = os.path.join(output_dir, "weekly_executive_report.html")
    md_path = os.path.join(output_dir, "weekly_executive_report.md")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(render_html(conn, run_id))
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(render_markdown(conn, run_id))
    conn.close()
    return {"run_id": run_id, "counts": counts, "kpis": kpis,
            "db_path": db_path, "html_report": html_path, "md_report": md_path}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Supply-chain disruption early-warning report factory "
                    "(synthetic data only)")
    parser.add_argument("--output-dir", default="output")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--scale", choices=["full", "small"], default="full")
    args = parser.parse_args(argv)
    print(SYNTHETIC_DISCLAIMER)
    result = run(args.output_dir, seed=args.seed, scale=args.scale)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
