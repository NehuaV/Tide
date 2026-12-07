"""
Reusable analysis and plotting helpers for DAFD Project 3 (Tide).

Designed by Member 3 for shared use across the team:
- Member 3: baseline dataset summary, degree/amount/imbalance visuals, profiling tables.
- Member 1: empirical vs. Paper Table 4/5/17 calibration comparisons across rate/weight sweeps.
- Member 2: pattern-count/layering/homophily run comparisons + 5-typology subgraph/timeline plots.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_cache")

import matplotlib as mpl
import matplotlib.dates as mdates
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import networkx as nx
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "experiments") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "experiments"))

import dataset_statistics as ds  # noqa: E402

# Colorblind-safe Okabe-Ito palette matching experiments/m3_generate_plots.py
C_BLUE = "#0072B2"
C_ORANGE = "#D55E00"
C_TEAL = "#009E73"
C_PURPLE = "#CC79A7"
C_YELLOW = "#E69F00"
C_GREY = "#555555"
C_LIGHT_GREY = "#999999"

# Reference numbers from Tide.pdf Tables 4, 5, 6, 17, 20
PAPER_TABLE_4 = {
    "PAYMENT": {"mu": 3.8, "sigma": 1.2, "source_avg": 60.0, "paper_median": 46.0, "paper_mean": 218.0},
    "TRANSFER": {"mu": 5.5, "sigma": 2.0, "source_avg": 1634.0, "paper_median": 221.0, "paper_mean": 1863.0},
    "WITHDRAWAL": {"mu": 4.8, "sigma": 0.9, "source_avg": 198.0, "paper_median": 130.0, "paper_mean": 546.0},
    "DEPOSIT": {"mu": 5.3, "sigma": 1.5, "source_avg": np.nan, "paper_median": 220.0, "paper_mean": 977.0},
}

PAPER_TABLE_5 = {
    "PAYMENT": {"frps_share_pct": 91.0, "paper_share_pct": 68.0},
    "TRANSFER": {"frps_share_pct": 7.0, "paper_share_pct": 12.0},
    "WITHDRAWAL": {"frps_share_pct": 2.0, "paper_share_pct": 8.0},
    "DEPOSIT": {"frps_share_pct": np.nan, "paper_share_pct": 11.0},
}

PAPER_TABLE_6 = pd.DataFrame(
    [
        {"Run": "Paper Table 6 (LI)", "Nodes": 36629, "Tx Edges": 7642030, "Illicit Ratio (%)": 0.10, "Imbalance (legit:fraud)": 959.0, "Edge Homophily (class 1)": 0.0023},
        {"Run": "Paper Table 6 (HI)", "Nodes": 36653, "Tx Edges": 7618299, "Illicit Ratio (%)": 0.19, "Imbalance (legit:fraud)": 531.0, "Edge Homophily (class 1)": 0.0035},
    ]
)


def setup_slide_style() -> None:
    """Apply clean, Tufte-inspired, slide-legible Matplotlib styling."""
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 11.5,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.labelsize": 11.5,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "legend.fontsize": 9.8,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.8,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.12,
    })


def _dollar_fmt(x: float, _pos: Any = None) -> str:
    if x >= 1_000_000:
        return f"${x / 1e6:.0f}M"
    if x >= 1_000:
        return f"${x / 1e3:.0f}k"
    if x >= 1:
        return f"${x:.0f}"
    return f"${x:.2f}"


def _clean_tx_type(val: str) -> str:
    return str(val).replace("TransactionType.", "").upper()


def load_tide_run(run_dir: str | Path, load_edge_type_counts: bool = False) -> dict[str, Any]:
    """
    Load Tide outputs from `run_dir` using fast typed CSV reading.

    Returns dict with keys: `run_dir`, `nodes`, `tx`, `patterns`, `edge_type_counts`.
    """
    run_path = Path(run_dir)
    nodes_path = run_path / "generated_nodes.csv"
    tx_path = run_path / "generated_transactions.csv"
    edges_path = run_path / "generated_edges.csv"
    patterns_path = run_path / "generated_patterns.json"

    nodes_df = pd.read_csv(nodes_path, low_memory=False)
    if "is_fraudulent" in nodes_df.columns:
        nodes_df["is_fraudulent"] = nodes_df["is_fraudulent"].astype(bool)

    tx_usecols = [
        "src",
        "dest",
        "amount",
        "currency",
        "is_fraudulent",
        "timestamp",
        "transaction_type",
    ]
    tx_df = pd.read_csv(
        tx_path,
        usecols=tx_usecols,
        dtype={
            "transaction_type": "category",
            "currency": "category",
            "is_fraudulent": "bool",
        },
        low_memory=False,
    )

    patterns_json = None
    if patterns_path.exists():
        with open(patterns_path, "r") as f:
            patterns_json = json.load(f)

    edge_type_counts = None
    if load_edge_type_counts and edges_path.exists():
        ed = pd.read_csv(edges_path, usecols=["edge_type"], low_memory=False)
        edge_type_counts = ed["edge_type"].value_counts().to_dict()

    return {
        "run_dir": run_path,
        "nodes": nodes_df,
        "tx": tx_df,
        "patterns": patterns_json,
        "edge_type_counts": edge_type_counts,
    }


def compute_run_summary(run: dict[str, Any]) -> dict[str, Any]:
    """Compute comprehensive vectorized graph, fraud, degree, amount, and homophily stats."""
    nodes_df = run["nodes"]
    tx_df = run["tx"]

    basic = ds.compute_basic_stats(nodes_df, tx_df)
    node_types = ds.compute_node_type_stats(nodes_df)
    fraud = ds.compute_fraud_stats(nodes_df, tx_df)
    nh = ds.compute_node_label_homophily(nodes_df, tx_df)
    eh = ds.compute_edge_label_homophily(tx_df)
    amt = ds.compute_amount_stats(tx_df)
    tt = ds.compute_transaction_type_stats(tx_df)

    # True unweighted node-degree stats over unique active nodes.
    # NOTE: Upstream experiments/dataset_statistics.py:160 uses
    # `pd.Index(tx_df['src']).union(pd.Index(tx_df['dest']))`, which is a
    # multiset union in pandas (preserving edge-multiplicity duplicates and
    # inflating mean degree 2.76x on baseline 8k). Using `.value_counts().index`
    # guarantees unique active nodes.
    out_deg_nz = tx_df["src"].value_counts()
    in_deg_nz = tx_df["dest"].value_counts()
    all_active = out_deg_nz.index.union(in_deg_nz.index)
    out_deg = out_deg_nz.reindex(all_active, fill_value=0)
    in_deg = in_deg_nz.reindex(all_active, fill_value=0)
    total_deg = out_deg + in_deg

    deg = {
        "degree_mean": float(total_deg.mean()),
        "degree_std": float(total_deg.std()),
        "degree_min": int(total_deg.min()),
        "degree_max": int(total_deg.max()),
        "degree_median": float(total_deg.median()),
        "out_degree_mean": float(out_deg.mean()),
        "in_degree_mean": float(in_deg.mean()),
    }

    top5_n = max(1, int(len(all_active) * 0.05))
    top5_in_share = float(in_deg.nlargest(top5_n).sum() / len(tx_df) * 100.0)

    # Extra legit vs fraud amount IQRs & sub-$10k structuring zone ($7,000-$9,999)
    amounts = tx_df["amount"]
    f_mask = tx_df["is_fraudulent"].values
    struct_mask = (amounts >= 7000.0) & (amounts <= 9999.0)
    legit_struct_pct = float(struct_mask[~f_mask].mean() * 100.0) if (~f_mask).any() else 0.0
    fraud_struct_pct = float(struct_mask[f_mask].mean() * 100.0) if f_mask.any() else 0.0

    extra = {
        "in_deg_median": float(in_deg.median()),
        "in_deg_p90": float(in_deg.quantile(0.90)),
        "in_deg_p99": float(in_deg.quantile(0.99)),
        "in_deg_max": int(in_deg.max()),
        "out_deg_median": float(out_deg.median()),
        "out_deg_p90": float(out_deg.quantile(0.90)),
        "out_deg_p99": float(out_deg.quantile(0.99)),
        "out_deg_max": int(out_deg.max()),
        "total_deg_p90": float(total_deg.quantile(0.90)),
        "total_deg_p99": float(total_deg.quantile(0.99)),
        "top5pct_nodes_in_edge_share_pct": top5_in_share,
        "legit_amount_q25": float(amounts[~f_mask].quantile(0.25)) if (~f_mask).any() else np.nan,
        "legit_amount_q75": float(amounts[~f_mask].quantile(0.75)) if (~f_mask).any() else np.nan,
        "fraud_amount_q25": float(amounts[f_mask].quantile(0.25)) if f_mask.any() else np.nan,
        "fraud_amount_q75": float(amounts[f_mask].quantile(0.75)) if f_mask.any() else np.nan,
        "legit_structuring_zone_pct": legit_struct_pct,
        "fraud_structuring_zone_pct": fraud_struct_pct,
        "num_patterns_tracked": len(run["patterns"]["patterns"]) if run.get("patterns") else 0,
    }

    return {
        "basic": basic,
        "node_types": node_types,
        "fraud": fraud,
        "node_homophily": nh,
        "edge_homophily": eh,
        "degree": deg,
        "amount": amt,
        "transaction_types": tt,
        "extra": extra,
        "edge_type_counts": run.get("edge_type_counts"),
    }


def compare_runs(runs: dict[str, dict[str, Any]]) -> pd.DataFrame:
    """Produce a tidy comparison DataFrame across multiple Tide output runs."""
    rows = []
    for label, run in runs.items():
        s = compute_run_summary(run)
        rows.append({
            "Run": label,
            "Exported Nodes": s["basic"]["num_nodes_total"],
            "Active Nodes": s["basic"]["num_nodes_active"],
            "Tx Edges": s["basic"]["num_edges"],
            "Fraud Nodes (%)": round(s["fraud"]["fraud_node_ratio"] * 100.0, 2),
            "Fraud Edges": s["fraud"]["fraud_edge_count"],
            "Illicit Ratio (%)": round(s["fraud"]["fraud_edge_ratio"] * 100.0, 4),
            "Imbalance (legit:fraud)": round(s["fraud"]["class_imbalance_ratio"], 2),
            "Node Homophily (fraud)": round(s["node_homophily"]["fraud_node_homophily"], 4),
            "Edge Homophily (class 1)": round(s["edge_homophily"].get("homophily_class_1", 0.0), 4),
            "Mean Degree": round(s["degree"]["degree_mean"], 1),
            "Median Amt ($)": round(s["amount"]["amount_median"], 2),
            "Mean Amt ($)": round(s["amount"]["amount_mean"], 2),
            "Patterns": s["extra"]["num_patterns_tracked"],
        })
    return pd.DataFrame(rows)


def compare_amounts_to_paper_table4(tx_df: pd.DataFrame) -> pd.DataFrame:
    """
    Member 1 calibration helper: compare empirical per-type distributions and shares
    against Paper Table 4 (log-normal parameters & medians/means) and Tables 5 & 17.
    """
    total = len(tx_df)
    rows = []
    tx_clean = tx_df["transaction_type"].astype(str).map(_clean_tx_type)
    for t in ["PAYMENT", "TRANSFER", "DEPOSIT", "WITHDRAWAL"]:
        sub = tx_df.loc[tx_clean == t]
        if sub.empty:
            continue
        amts = sub["amount"]
        pos = amts[amts > 0]
        log_pos = np.log(pos)
        t4 = PAPER_TABLE_4.get(t, {})
        t5 = PAPER_TABLE_5.get(t, {})
        rows.append({
            "Type": t,
            "Count": len(sub),
            "Empirical Share (%)": round(len(sub) / total * 100.0, 2),
            "Paper Share T5 (%)": t5.get("paper_share_pct", np.nan),
            "FRPS Share T17 (%)": t5.get("frps_share_pct", np.nan),
            "Fraud Rate (%)": round(sub["is_fraudulent"].mean() * 100.0, 4),
            "Config mu / sigma": f"{t4.get('mu', np.nan)} / {t4.get('sigma', np.nan)}",
            "Empirical log-mu / sigma": f"{log_pos.mean():.2f} / {log_pos.std():.2f}",
            "Empirical Median ($)": round(float(amts.median()), 2),
            "Paper Median T4 ($)": t4.get("paper_median", np.nan),
            "Empirical Mean ($)": round(float(amts.mean()), 2),
            "Paper Mean T4 ($)": t4.get("paper_mean", np.nan),
            "FRPS Avg ($)": t4.get("source_avg", np.nan),
            "IQR ($)": f"{amts.quantile(0.25):.2f} - {amts.quantile(0.75):.2f}",
        })
    return pd.DataFrame(rows)


def summarize_patterns(patterns_json: dict[str, Any]) -> pd.DataFrame:
    """Member 2 helper: summarize injected fraud patterns from generated_patterns.json."""
    pats = patterns_json.get("patterns", [])
    if not pats:
        return pd.DataFrame()
    df = pd.DataFrame([
        {
            "pattern_type": p.get("pattern_type"),
            "num_transactions": p.get("num_transactions", len(p.get("transactions", []))),
            "num_entities": len(p.get("entities", [])),
            "num_countries": len(p.get("countries", [])),
            "total_amount": float(p.get("total_amount", 0.0)),
            "avg_amount": float(p.get("avg_amount", 0.0)),
            "time_span_hours": float(p["time_span_hours"]) if p.get("time_span_hours") is not None else np.nan,
        }
        for p in pats
    ])
    agg = df.groupby("pattern_type").agg(
        instances=("num_transactions", "count"),
        tx_mean=("num_transactions", "mean"),
        tx_median=("num_transactions", "median"),
        tx_min=("num_transactions", "min"),
        tx_max=("num_transactions", "max"),
        entities_mean=("num_entities", "mean"),
        countries_mean=("num_countries", "mean"),
        total_amt_mean=("total_amount", "mean"),
        span_hours_median=("time_span_hours", "median"),
    ).reset_index()
    return agg.sort_values("instances", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Member 3 Slide-Ready Dataset Plots
# ---------------------------------------------------------------------------
def plot_degree_distributions(
    nodes_df: pd.DataFrame,
    tx_df: pd.DataFrame,
    save_path: str | Path | None = None,
) -> plt.Figure:
    """Plot log-log degree CCDF (in/out/total) and legit vs. fraud total-degree distribution."""
    setup_slide_style()
    out_deg_nz = tx_df["src"].value_counts()
    in_deg_nz = tx_df["dest"].value_counts()
    all_active = out_deg_nz.index.union(in_deg_nz.index)
    out_deg = out_deg_nz.reindex(all_active, fill_value=0)
    in_deg = in_deg_nz.reindex(all_active, fill_value=0)
    tot_deg = out_deg + in_deg

    fraud_nodes = set(nodes_df.loc[nodes_df["is_fraudulent"], "node_id"])
    is_fraud_node = all_active.isin(fraud_nodes)
    tot_legit = tot_deg[~is_fraud_node].values
    tot_fraud = tot_deg[is_fraud_node].values

    n_active = len(all_active)

    def _ccdf(arr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        vals = np.sort(arr[arr > 0])
        uniq, idx = np.unique(vals, return_index=True)
        ccdf = (len(vals) - idx) / n_active
        return uniq, ccdf

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.9))
    fig.suptitle(
        "Baseline 8k LI Transaction Graph: Hub-and-Spoke Degree Structure",
        fontsize=14.5,
        fontweight="bold",
        y=1.01,
    )

    # (a) Log-log CCDF
    for arr, lbl, col, ls in [
        (tot_deg.values, f"Total degree (med={np.median(tot_deg):.0f}, max={tot_deg.max():,})", C_BLUE, "-"),
        (in_deg.values, f"In-degree (med={in_deg.median():.0f}, max={in_deg.max():,})", C_ORANGE, "--"),
        (out_deg.values, f"Out-degree (med={out_deg.median():.0f}, max={out_deg.max():,})", C_TEAL, "-."),
    ]:
        ux, cy = _ccdf(arr)
        ax1.loglog(ux, cy, linestyle=ls, color=col, linewidth=2.1, label=lbl)

    top5_n = max(1, int(n_active * 0.05))
    top5_share = in_deg.nlargest(top5_n).sum() / len(tx_df) * 100.0
    p95_in = float(in_deg.quantile(0.95))
    ax1.axvline(p95_in, color=C_LIGHT_GREY, linestyle=":", linewidth=1.2)
    ax1.annotate(
        f"Top 5% accounts ({top5_n:,}) receive\n{top5_share:.1f}% of all inflows\n(business & hub tail)",
        xy=(p95_in, 0.05),
        xytext=(3.5, 0.005),
        arrowprops=dict(arrowstyle="->", color=C_ORANGE, lw=1.2),
        fontsize=9.1,
        color=C_ORANGE,
    )
    ax1.set_xlabel("Node Degree (k, log scale)")
    ax1.set_ylabel("P(Degree >= k)  [CCDF]")
    ax1.set_title("(a) In-, Out-, and Total-Degree CCDF (27,517 Active Nodes)")
    ax1.legend(loc="lower left", frameon=False, fontsize=8.8)
    ax1.grid(True, which="major", alpha=0.2)

    # (b) Legitimate vs Fraudulent node degree histograms (log-binned density)
    max_d = max(tot_legit.max(), tot_fraud.max())
    bins = np.logspace(0, np.log10(max_d * 1.05), 45)
    ax2.hist(
        tot_legit, bins=bins, density=True, alpha=0.55, color=C_BLUE,
        edgecolor="white", linewidth=0.3,
        label=f"Legitimate accounts (n={len(tot_legit):,}, med={np.median(tot_legit):.0f})",
    )
    ax2.hist(
        tot_fraud, bins=bins, density=True, alpha=0.55, color=C_ORANGE,
        edgecolor="white", linewidth=0.3,
        label=f"Fraudulent accounts (n={len(tot_fraud):,}, med={np.median(tot_fraud):.0f})",
    )
    ax2.axvline(np.median(tot_legit), color=C_BLUE, linestyle="--", linewidth=1.5)
    ax2.axvline(np.median(tot_fraud), color=C_ORANGE, linestyle="--", linewidth=1.5)
    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_xlabel("Total Transaction Degree (log scale)")
    ax2.set_ylabel("Probability Density (log scale)")
    ax2.set_title("(b) Degree Overlap: Legitimate vs. Fraudulent Accounts")
    ax2.legend(loc="lower left", frameon=False, fontsize=8.8)
    ax2.grid(True, which="major", alpha=0.2)

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path)
    return fig


def plot_amount_distributions(
    tx_df: pd.DataFrame,
    save_path: str | Path | None = None,
) -> plt.Figure:
    """Plot Legit vs. Fraud log-log amount distributions + 2x2 small multiples by TransactionType."""
    setup_slide_style()
    amounts = tx_df["amount"].values
    f_mask = tx_df["is_fraudulent"].values
    pos_legit = amounts[(~f_mask) & (amounts > 0)]
    pos_fraud = amounts[f_mask & (amounts > 0)]

    fig = plt.figure(figsize=(14.0, 5.4))
    gs = gridspec.GridSpec(2, 4, figure=fig, left=0.06, right=0.98, top=0.84, bottom=0.12, wspace=0.38, hspace=0.50)
    fig.suptitle(
        "Baseline 8k LI Transaction Amounts: Log-Normal Calibration & CTR Structuring Overlap",
        fontsize=14.2,
        fontweight="bold",
        y=0.96,
    )

    # Left half: Legit vs Fraud density overlay
    ax_main = fig.add_subplot(gs[:, :2])
    bins = np.logspace(0, 6, 60)
    ax_main.hist(
        pos_legit, bins=bins, density=True, alpha=0.55, color=C_BLUE,
        edgecolor="white", linewidth=0.25,
        label=f"Legitimate (n={len(pos_legit):,}, med=${np.median(pos_legit):,.0f})",
    )
    ax_main.hist(
        pos_fraud, bins=bins, density=True, alpha=0.60, color=C_ORANGE,
        edgecolor="white", linewidth=0.25,
        label=f"Fraudulent (n={len(pos_fraud):,}, med=${np.median(pos_fraud):,.0f})",
    )
    ax_main.axvspan(7000, 9999, color=C_YELLOW, alpha=0.20, label="Structuring zone ($7k-$9.99k)")
    ax_main.axvline(10000, color=C_GREY, linestyle="--", linewidth=1.3)
    ax_main.text(10800, 1.5e-2, "$10k CTR\nthreshold", fontsize=8.8, color=C_GREY, va="top", parse_math=False)
    ax_main.set_xscale("log")
    ax_main.set_yscale("log")
    ax_main.set_xlabel("Transaction Amount (USD, log scale)")
    ax_main.set_ylabel("Probability Density (log scale)")
    ax_main.set_title("(a) Legitimate vs. Fraudulent Amount Density")
    ax_main.xaxis.set_major_formatter(ticker.FuncFormatter(_dollar_fmt))
    leg = ax_main.legend(loc="lower left", frameon=False, fontsize=8.8)
    for txt in leg.get_texts():
        txt.set_parse_math(False)
    ax_main.grid(True, which="major", alpha=0.2)

    # Right half: 2x2 small multiples by TransactionType
    tx_clean = tx_df["transaction_type"].astype(str).map(_clean_tx_type)
    types_order = ["PAYMENT", "TRANSFER", "DEPOSIT", "WITHDRAWAL"]
    positions = [(0, 2), (0, 3), (1, 2), (1, 3)]

    for t, (r, c) in zip(types_order, positions):
        ax = fig.add_subplot(gs[r, c])
        sub = tx_df.loc[tx_clean == t, "amount"].values
        sub = sub[sub > 0]
        ax.hist(sub, bins=bins, color=C_BLUE, alpha=0.80, edgecolor="white", linewidth=0.2)
        med = float(np.median(sub))
        p_med = PAPER_TABLE_4[t]["paper_median"]
        ax.axvline(med, color=C_ORANGE, linestyle="--", linewidth=1.4)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.xaxis.set_major_formatter(ticker.FuncFormatter(_dollar_fmt))
        ax.xaxis.set_major_locator(ticker.LogLocator(base=10, numticks=4))
        ax.set_title(f"{t.title()} (med ${med:.0f} vs T4 ${p_med:.0f})", fontsize=10.2, fontweight="bold", parse_math=False)
        if r == 1:
            ax.set_xlabel("Amount (log)", fontsize=9.8)
        if c == 2:
            ax.set_ylabel("Count", fontsize=9.8)
        ax.grid(True, which="major", alpha=0.18)

    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path)
    return fig


def plot_imbalance_and_temporal(
    tx_df: pd.DataFrame,
    save_path: str | Path | None = None,
) -> plt.Figure:
    """Plot transaction type shares vs. Paper Table 5/FRPS + weekly legit/fraud volume timeline."""
    setup_slide_style()
    tx_clean = tx_df["transaction_type"].astype(str).map(_clean_tx_type)
    types_order = ["PAYMENT", "TRANSFER", "DEPOSIT", "WITHDRAWAL"]
    total = len(tx_df)

    emp_shares = []
    pap_shares = []
    frps_shares = []
    fraud_rates = []
    for t in types_order:
        mask = tx_clean == t
        emp_shares.append(mask.sum() / total * 100.0)
        pap_shares.append(PAPER_TABLE_5[t]["paper_share_pct"])
        frps_shares.append(PAPER_TABLE_5[t]["frps_share_pct"] if not np.isnan(PAPER_TABLE_5[t]["frps_share_pct"]) else 0.0)
        fraud_rates.append(tx_df.loc[mask, "is_fraudulent"].mean() * 100.0)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 4.9))
    fig.suptitle(
        "Baseline 8k LI: Class Imbalance by Payment Type & 12-Month Temporal Activity",
        fontsize=14.2,
        fontweight="bold",
        y=1.01,
    )

    # (a) Share comparison + fraud rate annotations
    x = np.arange(len(types_order))
    w = 0.27
    ax1.bar(x - w, emp_shares, width=w, color=C_BLUE, label="Ours (RUN-002)")
    ax1.bar(x, pap_shares, width=w, color=C_TEAL, label="Paper Table 5 (LI)")
    ax1.bar(x + w, frps_shares, width=w, color=C_LIGHT_GREY, label="US FRPS Table 17*")
    for i in range(len(types_order)):
        ax1.text(
            x[i] - w, emp_shares[i] + 1.4,
            f"{emp_shares[i]:.1f}%\n({fraud_rates[i]:.2f}% fraud)",
            ha="center", va="bottom", fontsize=7.6, color=C_BLUE, fontweight="bold",
        )
    ax1.set_xticks(x)
    ax1.set_xticklabels([t.title() for t in types_order])
    ax1.set_ylim(0, 105)
    ax1.set_ylabel("Share of All Transactions (%)")
    ax1.set_title("(a) Type Shares vs. FRPS (*Deposit not in FRPS)")
    ax1.legend(loc="upper right", frameon=False, fontsize=9.0)
    ax1.grid(True, axis="y", alpha=0.2)

    # (b) Weekly temporal distribution (fast ISO date prefix parsing for 6M+ rows)
    ts_dates = pd.to_datetime(tx_df["timestamp"].str.slice(0, 10), format="%Y-%m-%d")
    week_start = ts_dates - pd.to_timedelta(ts_dates.dt.weekday, unit="D")
    wk_df = pd.DataFrame({"week": week_start, "date": ts_dates, "is_fraud": tx_df["is_fraudulent"].values})
    wk_days = wk_df.groupby("week")["date"].nunique()
    # Keep complete interior 7-day weeks inside the primary simulation year (omit partial start/end spillover)
    min_d, max_d = ts_dates.min(), ts_dates.max()
    full_weeks = wk_days[
        (wk_days == 7)
        & (wk_days.index >= min_d)
        & (wk_days.index + pd.Timedelta(days=6) <= max_d - pd.Timedelta(days=5))
    ].index
    if len(full_weeks) == 0:
        full_weeks = wk_days.index
    wk_all = wk_df.groupby("week").size().reindex(full_weeks)
    wk_fraud = wk_df.loc[wk_df["is_fraud"]].groupby("week").size().reindex(full_weeks, fill_value=0)
    ax2_twin = ax2.twinx()
    ax2_twin.spines["top"].set_visible(False)

    l1 = ax2.plot(wk_all.index, wk_all.values / 1000.0, "-", color=C_BLUE, linewidth=2.1, label="All transactions (k / week)")
    l2 = ax2_twin.bar(wk_fraud.index, wk_fraud.values, width=4.5, color=C_ORANGE, alpha=0.45, label="Fraudulent tx / week")
    ax2.set_ylim(0, (wk_all.max() / 1000.0) * 1.30)
    ax2_twin.set_ylim(0, wk_fraud.max() * 1.28)
    ax2.set_ylabel("Total Transactions (Thousands / week)", color=C_BLUE)
    ax2_twin.set_ylabel("Fraudulent Transactions / week", color=C_ORANGE)
    ax2.set_title(f"(b) Weekly Volume ({len(full_weeks)} Full Weeks; Partial Edges Omitted)")
    ax2.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    ax2.grid(True, axis="y", alpha=0.2)

    handles = l1 + [l2]
    labels = [h.get_label() for h in handles]
    ax2.legend(handles, labels, loc="upper left", frameon=False, fontsize=9.0)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path)
    return fig


# ---------------------------------------------------------------------------
# Member 2 Helper: Visualize any of the 5 AML Fraud Typologies
# ---------------------------------------------------------------------------
def plot_pattern_instance(
    patterns_json: dict[str, Any],
    nodes_df: pd.DataFrame,
    pattern_type: str,
    index: int = 0,
    save_path: str | Path | None = None,
) -> plt.Figure:
    """
    Plot directed transaction subgraph + chronological timeline for any of the 5 Tide AML patterns:
    RepeatedOverseasTransfers, RapidFundMovement, FrontBusinessActivity,
    UTurnTransactions, SynchronisedTransactions.
    """
    setup_slide_style()
    matching = [p for p in patterns_json.get("patterns", []) if p.get("pattern_type") == pattern_type]
    if not matching:
        raise ValueError(f"No patterns of type '{pattern_type}' found.")
    pat = matching[min(index, len(matching) - 1)]
    txs = sorted(pat["transactions"], key=lambda x: x["timestamp"])

    node_meta = nodes_df.set_index("node_id")[["node_type", "country_code"]].to_dict("index")

    G = nx.DiGraph()
    edge_agg: dict[tuple[str, str], dict[str, Any]] = {}
    for tx in txs:
        u, v = tx["src"], tx["dest"]
        G.add_node(u)
        G.add_node(v)
        if (u, v) not in edge_agg:
            edge_agg[(u, v)] = {"count": 0, "amount": 0.0}
        edge_agg[(u, v)]["count"] += 1
        edge_agg[(u, v)]["amount"] += float(tx["amount"])
    for (u, v), info in edge_agg.items():
        G.add_edge(u, v, **info)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.8))
    fig.suptitle(
        f"{pat['pattern_id']}  |  {pat['num_transactions']} txs, ${pat['total_amount']:,.0f} total, "
        f"{len(pat['entities'])} nodes, {len(pat['countries'])} countries",
        fontsize=12.8,
        fontweight="bold",
        y=1.01,
    )

    # (a) Subgraph topology
    pos = nx.spring_layout(G, seed=42, k=1.4 / np.sqrt(max(1, G.number_of_nodes())))
    node_colors = []
    node_labels = {}
    for n in G.nodes():
        meta = node_meta.get(n, {})
        cc = meta.get("country_code", "?")
        nt = str(meta.get("node_type", "")).replace("NodeType.", "")
        if cc == "CASH" or "cash" in n.lower():
            node_colors.append(C_YELLOW)
            short = "CASH"
        elif nt == "INDIVIDUAL":
            node_colors.append(C_ORANGE)
            short = f"Ind\n({cc})"
        elif nt == "BUSINESS":
            node_colors.append(C_PURPLE)
            short = f"Bus\n({cc})"
        else:
            # Highlight start / central / return accounts when present
            if n in (pat.get("source_account"), pat.get("central_account"), pat.get("return_account")):
                node_colors.append(C_ORANGE)
            else:
                node_colors.append(C_BLUE)
            short = f"{n.split('_')[-1]}\n({cc})"
        node_labels[n] = short

    nx.draw_networkx_nodes(G, pos, ax=ax1, node_color=node_colors, node_size=480, alpha=0.9, edgecolors="white", linewidths=1.0)
    nx.draw_networkx_labels(G, pos, labels=node_labels, ax=ax1, font_size=7.5, font_color="white", font_weight="bold")
    nx.draw_networkx_edges(G, pos, ax=ax1, edge_color=C_GREY, arrows=True, arrowsize=12, width=1.2, connectionstyle="arc3,rad=0.08")
    ax1.set_title("(a) Transaction Subgraph (incl. Layering Hops)")
    ax1.axis("off")

    # (b) Timeline
    times = pd.to_datetime([t["timestamp"] for t in txs], format="mixed")
    amts = [float(t["amount"]) for t in txs]
    types = [_clean_tx_type(t["transaction_type"]) for t in txs]
    type_color = {"DEPOSIT": C_TEAL, "TRANSFER": C_BLUE, "WITHDRAWAL": C_ORANGE, "PAYMENT": C_PURPLE}

    for tt_name in sorted(set(types)):
        idx_t = [i for i, x in enumerate(types) if x == tt_name]
        ax2.scatter(
            [times[i] for i in idx_t],
            [amts[i] for i in idx_t],
            color=type_color.get(tt_name, C_GREY),
            s=42,
            alpha=0.85,
            label=f"{tt_name.title()} (n={len(idx_t)})",
        )
    ax2.plot(times, amts, color=C_LIGHT_GREY, linewidth=0.7, alpha=0.5, zorder=1)
    ax2.set_ylabel("Transaction Amount (USD)")
    ax2.set_xlabel("Timestamp")
    ax2.set_title(f"(b) Chronological Timeline ({pat.get('time_span_hours', 0) or 0:.1f} h span)")
    ax2.yaxis.set_major_formatter(ticker.FuncFormatter(_dollar_fmt))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d\n%H:%M"))
    ax2.legend(loc="best", frameon=False, fontsize=8.8)
    ax2.grid(True, alpha=0.2)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path)
    return fig


# ---------------------------------------------------------------------------
# Member 1 & Member 2 Unified Loaders and Slide/Notebook Figures
# ---------------------------------------------------------------------------
def load_m1_results(
    path: str | Path = REPO_ROOT / "docs" / "project3" / "m1_results.json",
) -> dict[str, Any]:
    """Load structured Member 1 experiment summaries from git-tracked JSON."""
    with open(path, "r") as f:
        return json.load(f)


def m1_experiments_dataframe(m1_data: dict[str, Any]) -> pd.DataFrame:
    """Convert Member 1 experiment JSON into a tidy comparison table."""
    rows = []
    for exp in m1_data.get("experiments", []):
        bt = exp["by_type"]
        rows.append({
            "Experiment": exp["label"],
            "Override": exp["override"],
            "Transactions": exp["transactions"],
            "Fraud Tx": exp["fraudulent"],
            "Illicit (%)": round(exp["illicit_ratio_pct"], 4),
            "Imbalance (:1)": exp["imbalance_ratio"],
            "Payment (%)": bt["Payment"]["share_pct"],
            "Transfer (%)": bt["Transfer"]["share_pct"],
            "Transfer Fraud (%)": bt["Transfer"]["fraud_rate_pct"],
            "Legit Dep $7k-$10k (%)": exp["legit_deposit_structuring_pct"],
            "Band Fraud (%)": exp["structuring_band_fraud_pct"],
        })
    return pd.DataFrame(rows)


def plot_m1_amount_distributions(
    tx_df: pd.DataFrame,
    save_path: str | Path | None = None,
    run_label: str = "Generated (baseline)",
) -> plt.Figure:
    """
    Plot 2x2 log10 transaction amount distributions by type overlaid with Paper Table 4
    configured log-normal PDFs and the $7,000-$9,999 CTR structuring band.
    """
    setup_slide_style()
    tx_clean = tx_df["transaction_type"].astype(str).map(_clean_tx_type)
    types_order = ["PAYMENT", "TRANSFER", "DEPOSIT", "WITHDRAWAL"]
    bins = np.linspace(0, 6, 91)
    xs = np.linspace(0, 6, 400)

    fig, axes = plt.subplots(2, 2, figsize=(11.5, 5.8), sharex=True)
    for ax, t_key in zip(axes.flat, types_order):
        t4 = PAPER_TABLE_4[t_key]
        mu, sigma = t4["mu"], t4["sigma"]
        sub = tx_df.loc[(tx_clean == t_key) & (tx_df["amount"] > 0), "amount"]
        ax.hist(
            np.log10(sub),
            bins=bins,
            density=True,
            color=C_BLUE,
            alpha=0.58,
            linewidth=0,
            label=run_label,
        )
        m_log10 = mu / np.log(10)
        s_log10 = sigma / np.log(10)
        pdf = np.exp(-((xs - m_log10) ** 2) / (2 * s_log10 ** 2)) / (s_log10 * np.sqrt(2 * np.pi))
        ax.plot(xs, pdf, color=C_ORANGE, lw=2.1, label="Configured log-normal (Table 4)")
        ax.axvspan(np.log10(7000), np.log10(9999), color=C_GREY, alpha=0.10, lw=0)

        med = float(sub.median())
        mean = float(sub.mean())
        th_mean = float(np.exp(mu + sigma ** 2 / 2))
        ax.set_title(
            f"{t_key.title()}   med ${med:,.0f} | mean ${mean:,.0f} (theory ${th_mean:,.0f})",
            fontsize=10.5,
            loc="left",
            color="#191919",
            parse_math=False,
        )
        ax.set_yticks([])
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.set_xticks(range(0, 7))
        ax.set_xticklabels(["$1", "$10", "$100", "$1k", "$10k", "$100k", "$1M"])

    for ax in axes[1]:
        ax.set_xlabel("Transaction amount (log scale, mixed unconverted currencies)", fontsize=10.5)

    axes[0, 0].legend(frameon=False, fontsize=9.2, loc="upper right")
    ann = axes[1, 0].annotate(
        "Grey band: $7,000-$9,999\n(under $10k CTR threshold)",
        xy=(3.92, 0.25),
        xytext=(4.22, 0.37),
        fontsize=8.8,
        color=C_GREY,
        arrowprops=dict(arrowstyle="-", color=C_GREY, lw=0.9),
    )
    ann.set_parse_math(False)
    fig.suptitle(
        "Generated Amounts Follow Configured Log-Normals Plus Tail/Threshold Mass",
        x=0.015,
        ha="left",
        fontsize=13.5,
        fontweight="bold",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path)
    return fig


def plot_m1_experiments(
    m1_data: dict[str, Any],
    save_path: str | Path | None = None,
) -> plt.Figure:
    """
    Plot Member 1's 7 parameter-sensitivity experiments (Exp A-G, 1k individuals, seed 42),
    grouped by mechanism (capped rate sweep, type mix, counter-leakage ablation, uncapped rate).
    """
    setup_slide_style()
    exps = m1_data["experiments"]
    labels = [e["label"] for e in exps]
    tx_counts = [e["transactions"] for e in exps]
    ratios = [e["illicit_ratio_pct"] for e in exps]
    notes = [
        f"{n:,} tx  |  illicit {r:.2f}%"
        + ("  (Transfer fraud 0.87% -> 0.41%)" if "more_transfers" in e["run_id"] else "")
        for e, n, r in zip(exps, tx_counts, ratios)
    ]

    color_map = []
    for e in exps:
        rid = e["run_id"]
        if "more_transfers" in rid:
            color_map.append(C_TEAL)
        elif "no_counter_leakage" in rid:
            color_map.append(C_ORANGE)
        elif "nocap" in rid:
            color_map.append(C_PURPLE)
        else:
            color_map.append(C_BLUE)

    fig, ax = plt.subplots(figsize=(11.4, 4.5))
    ys = np.arange(len(exps))[::-1]
    ax.barh(ys, tx_counts, height=0.60, color=color_map, alpha=0.90)
    for y, n, note in zip(ys, tx_counts, notes):
        ax.text(n + 22_000, y, note, va="center", fontsize=9.8, color="#191919")

    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontsize=10.2, color="#191919")
    ax.set_xlim(0, 2_120_000)
    ax.set_xticks([])
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.tick_params(left=False)
    ax.set_title(
        "Transaction Rate Only Scales Volume Once the Fraud-Ratio Cap Is Turned Off",
        loc="left",
        fontsize=13.2,
        fontweight="bold",
        x=-0.34,
    )
    fig.tight_layout()
    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path)
    return fig


def load_m2_results(
    path: str | Path = REPO_ROOT / "docs" / "project3" / "m2_results.json",
    live_summary_csv: str | Path = REPO_ROOT / "outputs" / "m2" / "summary" / "combined_summary.csv",
) -> dict[str, Any]:
    """Load verified Member 2 experiment tables (with optional live combined_summary.csv path note)."""
    with open(path, "r") as f:
        data = json.load(f)
    csv_path = Path(live_summary_csv)
    data["live_summary_csv_exists"] = csv_path.exists()
    return data


def plot_m2_sweep_overview(
    m2_data: dict[str, Any],
    save_path: str | Path | None = None,
) -> plt.Figure:
    """Plot a crisp 2x2 summary of Member 2's E2, E3, E4b, and Fix A/B experiments."""
    setup_slide_style()
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(13.2, 8.2))
    fig.suptitle(
        "Member 2 Experimental Suite: Illicit Share, Layering Scope, Homophily & Wrapper Audit",
        fontsize=14.0,
        fontweight="bold",
        y=0.98,
    )

    # (a) E2: Requested patterns vs realized share (target vs no-target)
    e2 = pd.DataFrame(m2_data["e2"])
    nt = e2[e2["mode"] == "no_target"]
    tg = e2[e2["mode"] == "target_0.0005"]
    ax1.plot(nt["requested_patterns"], nt["illicit_share_pct"], "o-", color=C_BLUE, lw=2.0, label="No target")
    ax1.plot(tg["requested_patterns"], tg["illicit_share_pct"], "s-", color=C_ORANGE, lw=2.0, label="Target 0.05%")
    ax1.axhline(0.05, color=C_GREY, ls="--", lw=1.2, label="Configured 0.05% target")
    ax1.set_title("(a) E2 (2k): Target Missed (~2x) Due to Unfilled Budget")
    ax1.set_xlabel("Requested AML Patterns")
    ax1.set_ylabel("Illicit Transaction Share (%)")
    ax1.legend(frameon=False, fontsize=9)
    ax1.grid(True, alpha=0.2)

    # (b) E3: Layering mean yielded tx per instance across typologies
    e3_map = {r["run"]: r for r in m2_data["e3"]}
    typs = [
        ("RepeatedOverseasTransfers", "Overseas"),
        ("RapidFundMovement", "Rapid"),
        ("FrontBusinessActivity", "Front Biz"),
        ("UTurnTransactions", "U-Turn"),
        ("SynchronisedTransactions", "Synchronised"),
    ]
    x = np.arange(len(typs))
    w = 0.26
    for i, (rkey, lbl, col) in enumerate([
        ("m2_e3_off", "Layering Off", C_BLUE),
        ("m2_e3_default", "Default (2-5 hops)", C_ORANGE),
        ("m2_e3_deep", "Deep (4-8 hops)", C_TEAL),
    ]):
        vals = [e3_map[rkey]["mean_tx"][t] for t, _ in typs]
        ax2.bar(x + (i - 1) * w, vals, width=w, color=col, label=lbl)
    ax2.set_xticks(x)
    ax2.set_xticklabels([s for _, s in typs], fontsize=9.2)
    ax2.set_ylabel("Mean Yielded Tx / Instance")
    ax2.set_title("(b) E3 (2k): Extra Layering Affects 3 of 5 Typologies")
    ax2.legend(frameon=False, fontsize=9)
    ax2.grid(True, axis="y", alpha=0.2)

    # (c) E4b: Controlled 2x3 homophily factorial
    e4b = pd.DataFrame(m2_data["e4b"])
    ratios_lbl = ["15%", "40%", "80%"]
    xr = np.arange(3)
    wr = 0.32
    ci0 = e4b[~e4b["clustered_intermediaries"]]["node_homophily_fraud"].values
    ci1 = e4b[e4b["clustered_intermediaries"]]["node_homophily_fraud"].values
    ax3.bar(xr - wr / 2, ci0, width=wr, color=C_BLUE, label="Random intermediaries")
    ax3.bar(xr + wr / 2, ci1, width=wr, color=C_TEAL, label="Clustered intermediaries")
    ax3.set_xticks(xr)
    ax3.set_xticklabels([f"High-risk pool {r}" for r in ratios_lbl], fontsize=9.5)
    ax3.set_ylabel("Node-Label Fraud Homophily")
    ax3.set_title("(c) E4b (2k): Clustered Intermediaries Lower Node Homophily")
    ax3.legend(frameon=False, fontsize=9)
    ax3.grid(True, axis="y", alpha=0.2)

    # (d) Fix A/B: Fraud-node % vs Tx fraud share
    fix = pd.DataFrame(m2_data["fix_ab"])
    fx_names = ["Original", "Multigraph", "Label Rule", "Risk Base", "FBA Cycles", "Age Clust.", "All Fixes"]
    xf = np.arange(len(fix))
    cols_f = [C_BLUE] + [C_ORANGE] * (len(fix) - 1)
    ax4.bar(xf, fix["graph_fraud_node_pct"], color=cols_f, alpha=0.88)
    for xi, val in zip(xf, fix["graph_fraud_node_pct"]):
        ax4.text(xi, val + 0.35, f"{val:.1f}%", ha="center", va="bottom", fontsize=8.5)
    ax4.set_xticks(xf)
    ax4.set_xticklabels(fx_names, rotation=20, ha="right", fontsize=8.8)
    ax4.set_ylim(0, 20.5)
    ax4.set_ylabel("Fraud-Labelled Graph Nodes (%)")
    ax4.set_title("(d) Wrapper Fixes (8k LI): Label Rule Drops Fraud Nodes 15.3% -> 4.4%")
    ax4.grid(True, axis="y", alpha=0.2)

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    if save_path:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path)
    return fig
