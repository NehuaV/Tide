#!/usr/bin/env python3
"""
Generate Member 1 vector PDF figures in plots/:
  - plots/m1_amount_distributions.pdf
  - plots/m1_experiments.pdf

Usage (from repo root):
  .venv/bin/python experiments/m1_generate_plots.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "notebooks") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "notebooks"))

import analysis_utils as au  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Member 1 vector PDF slide figures.")
    parser.add_argument(
        "--tx-csv",
        type=Path,
        default=None,
        help="Path to generated_transactions.csv (defaults to outputs/baseline_li/ or outputs/m1/m1_exp_A_baseline/)",
    )
    parser.add_argument(
        "--results-json",
        type=Path,
        default=REPO_ROOT / "docs" / "project3" / "m1_results.json",
        help="Path to Member 1 structured results JSON",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "plots",
        help="Output directory for vector PDFs",
    )
    args = parser.parse_args()

    candidates = [
        args.tx_csv,
        REPO_ROOT / "outputs" / "baseline_li" / "generated_transactions.csv",
        REPO_ROOT / "outputs" / "m1" / "m1_exp_A_baseline" / "generated_transactions.csv",
    ]
    tx_path = next((p for p in candidates if p is not None and p.exists()), None)
    if tx_path is None:
        raise FileNotFoundError("Could not locate generated_transactions.csv in outputs/baseline_li/ or outputs/m1/.")

    tx_df = pd.read_csv(
        tx_path,
        usecols=["amount", "transaction_type"],
        dtype={"transaction_type": "category"},
        low_memory=False,
    )
    run_label = "Generated (8k baseline)" if "baseline_li" in str(tx_path) else "Generated (1k baseline)"
    out_amt = args.out_dir / "m1_amount_distributions.pdf"
    au.plot_m1_amount_distributions(tx_df, save_path=out_amt, run_label=run_label)

    m1_data = au.load_m1_results(args.results_json)
    out_exp = args.out_dir / "m1_experiments.pdf"
    au.plot_m1_experiments(m1_data, save_path=out_exp)

    print(f"Saved {out_amt} and {out_exp}")


if __name__ == "__main__":
    main()
