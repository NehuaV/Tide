"""
Usage (from the repo root):  python experiments/analyze_amounts.py [path/to/generated_transactions.csv]
"""
import sys
import numpy as np
import pandas as pd

path = sys.argv[1] if len(sys.argv) > 1 else "generated_transactions.csv"
tx = pd.read_csv(path, usecols=["amount", "currency", "is_fraudulent", "transaction_type"])
tx["transaction_type"] = tx["transaction_type"].str.replace("TransactionType.", "", regex=False).str.title()

print(f"File: {path}")
print(f"Transactions: {len(tx):,}")
n_fraud = int(tx["is_fraudulent"].sum())
print(f"Fraudulent:   {n_fraud:,}  (illicit ratio {n_fraud / len(tx):.4%}, imbalance {(len(tx) - n_fraud) / max(n_fraud, 1):.0f}:1)\n")

# Table 4 of the paper: (mu, sigma, paper median, paper mean)
paper = {
    "Payment":    (3.8, 1.2, 46, 218),
    "Transfer":   (5.5, 2.0, 221, 1863),
    "Withdrawal": (4.8, 0.9, 130, 546),
    "Deposit":    (5.3, 1.5, 220, 977),
}
paper_share = {"Payment": 68, "Transfer": 12, "Withdrawal": 8, "Deposit": 11}  # Table 5

g = tx.groupby("transaction_type")["amount"]
out = pd.DataFrame({
    "count": g.size(),
    "share_%": (g.size() / len(tx) * 100).round(1),
    "median": g.median().round(0),
    "mean": g.mean().round(0),
})
out["paper_share_%"] = pd.Series(paper_share)
out["paper_median"] = pd.Series({k: v[2] for k, v in paper.items()})
out["paper_mean"] = pd.Series({k: v[3] for k, v in paper.items()})
out["theory_median"] = pd.Series({k: round(np.exp(v[0])) for k, v in paper.items()})
out["theory_mean"] = pd.Series({k: round(np.exp(v[0] + v[1] ** 2 / 2)) for k, v in paper.items()})
pd.set_option("display.width", 200)
print(out.sort_values("count", ascending=False).to_string())

print("\nShare of transactions per currency (amounts are NOT converted):")
print((tx["currency"].value_counts(normalize=True) * 100).round(1).head(8).to_string())

print("\nFraud rate inside each transaction type (a high value means the type alone gives fraud away):")
fr = tx.groupby("transaction_type")["is_fraudulent"].mean() * 100
print(fr.round(3).astype(str).add(" %").to_string())

legit = tx[~tx["is_fraudulent"]]
dep = legit[legit["transaction_type"] == "Deposit"]
near = dep["amount"].between(7000, 9999).mean()
print(f"\nLegitimate deposits in the 7,000-9,999 structuring range: {near:.2%}")

band = tx[(tx["transaction_type"] == "Deposit") & tx["amount"].between(7000, 9999)]
print(f"Deposits in that range: {len(band):,}, of which fraudulent: {band['is_fraudulent'].mean():.2%}")
