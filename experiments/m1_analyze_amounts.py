#!/usr/bin/env python3
"""
Member 1 analysis CLI: summarize per-transaction-type counts, shares, medians,
means, unconverted currency mix, per-type fraud rates, and sub-$10k structuring
overlap against Paper Tables 4, 5, and 17.

Usage (from repo root):
  .venv/bin/python experiments/m1_analyze_amounts.py \
      --tx-csv outputs/baseline_li/generated_transactions.csv
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "notebooks") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "notebooks"))

import analysis_utils as au  # noqa: E402


def analyze_transactions(tx_path: Path) -> dict:
    """Compute per-type calibration, currency mix, and structuring-zone metrics."""
    tx = pd.read_csv(
        tx_path,
        usecols=["amount", "currency", "is_fraudulent", "transaction_type"],
        dtype={"transaction_type": "category", "currency": "category", "is_fraudulent": "bool"},
        low_memory=False,
    )
    tx["tx_clean"] = tx["transaction_type"].astype(str).str.replace("TransactionType.", "", regex=False).str.title()

    n_total = len(tx)
    n_fraud = int(tx["is_fraudulent"].sum())
    illicit_ratio = n_fraud / max(n_total, 1)
    imbalance = (n_total - n_fraud) / max(n_fraud, 1)

    rows = []
    for t_name in ["Payment", "Transfer", "Deposit", "Withdrawal"]:
        t4 = au.PAPER_TABLE_4[t_name.upper()]
        t5 = au.PAPER_TABLE_5[t_name.upper()]
        sub = tx.loc[tx["tx_clean"] == t_name]
        cnt = len(sub)
        rows.append({
            "transaction_type": t_name,
            "count": cnt,
            "share_pct": round(cnt / max(n_total, 1) * 100.0, 2),
            "median": round(float(sub["amount"].median()), 2) if cnt else np.nan,
            "mean": round(float(sub["amount"].mean()), 2) if cnt else np.nan,
            "paper_share_pct": t5["paper_share_pct"],
            "paper_median": t4["paper_median"],
            "paper_mean": t4["paper_mean"],
            "theory_median": round(float(np.exp(t4["mu"])), 1),
            "theory_mean": round(float(np.exp(t4["mu"] + t4["sigma"] ** 2 / 2)), 1),
            "fraud_rate_pct": round(float(sub["is_fraudulent"].mean() * 100.0), 4) if cnt else 0.0,
        })

    table = pd.DataFrame(rows).sort_values("count", ascending=False).reset_index(drop=True)
    currencies = (tx["currency"].value_counts(normalize=True) * 100.0).round(2).head(8).to_dict()

    legit_dep = tx.loc[(~tx["is_fraudulent"]) & (tx["tx_clean"] == "Deposit"), "amount"]
    legit_near = float(legit_dep.between(7000.0, 9999.0).mean() * 100.0) if len(legit_dep) else 0.0
    band = tx.loc[(tx["tx_clean"] == "Deposit") & tx["amount"].between(7000.0, 9999.0)]
    band_fraud = float(band["is_fraudulent"].mean() * 100.0) if len(band) else 0.0

    return {
        "file": str(tx_path),
        "transactions": n_total,
        "fraudulent": n_fraud,
        "illicit_ratio_pct": round(illicit_ratio * 100.0, 4),
        "imbalance_ratio": round(imbalance, 2),
        "table": table,
        "top_currencies_pct": currencies,
        "legit_deposit_structuring_pct": round(legit_near, 2),
        "structuring_band_deposits": int(len(band)),
        "structuring_band_fraud_pct": round(band_fraud, 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze Tide transaction amounts vs. Paper Tables 4 & 5.")
    parser.add_argument(
        "--tx-csv",
        type=Path,
        default=REPO_ROOT / "outputs" / "baseline_li" / "generated_transactions.csv",
        help="Path to generated_transactions.csv",
    )
    parser.add_argument("--json-out", type=Path, default=None, help="Optional path to save JSON summary.")
    args = parser.parse_args()

    res = analyze_transactions(args.tx_csv)
    print(f"File: {res['file']}")
    print(f"Transactions: {res['transactions']:,}")
    print(
        f"Fraudulent:   {res['fraudulent']:,}  "
        f"(illicit ratio {res['illicit_ratio_pct']:.4f}%, imbalance {res['imbalance_ratio']:.0f}:1)\n"
    )
    pd.set_option("display.width", 200)
    print(res["table"].to_string(index=False))

    print("\nTop currencies (amounts are NOT converted; forex-python disabled):")
    for cur, pct in res["top_currencies_pct"].items():
        print(f"  {cur}: {pct:.2f}%")

    print(
        f"\nLegitimate deposits in $7,000-$9,999 structuring range: "
        f"{res['legit_deposit_structuring_pct']:.2f}%"
    )
    print(
        f"Deposits in that range: {res['structuring_band_deposits']:,}, "
        f"of which fraudulent: {res['structuring_band_fraud_pct']:.2f}%"
    )

    if args.json_out:
        serializable = {k: v for k, v in res.items() if k != "table"}
        serializable["by_type"] = res["table"].set_index("transaction_type").to_dict("index")
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(serializable, indent=2) + "\n")
        print(f"\nSaved JSON summary to {args.json_out}")


if __name__ == "__main__":
    main()
