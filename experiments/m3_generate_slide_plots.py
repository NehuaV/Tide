#!/usr/bin/env python3
"""
Generate dedicated, projection-readable vector PDF figures for Member 3's
overhauled DAFD Project 3 presentation (DEC-008).

Design principles:
  - Large typography (12-16 pt) readable from the back of a lecture hall.
  - Plain-English labels for a mixed Finance / Economics / Data Science audience.
  - Consistent SI GB / MB units matching Paper Table 23 and macOS Activity Monitor.
  - Zero overlapping legends or cramped multi-panel grids.

Outputs:
  plots/slide1_clustering.pdf
  plots/slide2_scaling_paper_vs_ours.pdf
  plots/slide3_bottlenecks_headroom.pdf
  plots/slide4_dataset_overview.pdf
  plots/slide_backup_collisions.pdf
"""

import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_cache")

import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
RESULTS_PATH = REPO_ROOT / "docs" / "project3" / "profiling_results.json"
OPT_BENCH_PATH = REPO_ROOT / "docs" / "project3" / "optimization_benchmark_8k.json"
BASELINE_DIR = REPO_ROOT / "outputs" / "baseline_li"
PLOTS_DIR = REPO_ROOT / "plots"

# Colorblind-safe Okabe-Ito palette
C_BLUE = "#0072B2"
C_ORANGE = "#D55E00"
C_TEAL = "#009E73"
C_PURPLE = "#CC79A7"
C_SLATE = "#23373B"
C_GREY = "#555555"
C_LIGHT_GREY = "#999999"

MIB_TO_SI_GB = 1048576.0 / 1e9  # exact MiB -> SI GB (10^9 bytes)

# Paper Table 23 (Tide.pdf p. 34): M2 MacBook Air 8 GB RAM
PAPER_T23 = {
    "g": np.array([0.377e6, 0.957e6, 2.00e6, 3.30e6, 6.03e6, 10.23e6]),
    "time_s": np.array([2.3, 5.2, 11.0, 18.0, 43.0, 120.0]),
    "time_std": np.array([0.3, 0.3, 0.9, 1.0, 3.0, 10.0]),
    "mem_gb": np.array([0.49, 1.09, 2.20, 2.70, 3.60, 3.70]),
    "mem_std": np.array([0.03, 0.03, 0.05, 0.20, 0.04, 0.10]),
    "alpha_time": 1.16,
    "alpha_mem": 0.63,
}


def setup_style():
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 13,
        "axes.titlesize": 15,
        "axes.titleweight": "bold",
        "axes.labelsize": 13.5,
        "xtick.labelsize": 12,
        "ytick.labelsize": 12,
        "legend.fontsize": 11.5,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 1.0,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.12,
    })


def _elem_fmt(x, _pos):
    if x >= 1e6:
        v = x / 1e6
        return f"{v:.0f}M" if v >= 10 or abs(v - round(v)) < 0.05 else f"{v:.1f}M"
    if x >= 1e3:
        return f"{x / 1e3:.0f}k"
    return f"{x:.0f}"


def make_slide1_clustering(tasks: dict) -> Path:
    """Single bold, clean chart for Slide 1: Naive scan vs. Pre-computed clusters."""
    rows = tasks["bench_clustering"]["rows"]
    ents = np.array([r["entity_nodes"] for r in rows])
    naive_s = np.array([r["naive_scan_ms_mean"] for r in rows]) / 1000.0
    clust_s = np.array([r["clustered_lookup_ms_mean"] for r in rows]) / 1000.0
    build_s = np.array([r["cluster_build_time_ms"] for r in rows]) / 1000.0
    speedup_max = rows[-1]["speedup_lookup_only"]

    fig, ax = plt.subplots(figsize=(6.8, 4.7))

    ax.plot(ents, naive_s, "s-", color=C_ORANGE, lw=2.8, markersize=8,
            label="Naive full-graph scan")
    ax.plot(ents, build_s, "^--", color=C_GREY, lw=1.8, markersize=6.5,
            label="One-time cluster build")
    ax.plot(ents, clust_s, "o-", color=C_BLUE, lw=2.8, markersize=8,
            label="Pre-computed cluster lookup")

    ax.set_yscale("log")
    ax.set_ylim(5e-4, 30)
    ax.set_xlim(700, 9900)
    ax.set_xticks([1000, 3000, 5000, 7000, 9000])
    ax.set_xticklabels(["1k", "3k", "5k", "7k", "9k"])

    # Clean endpoint labels
    ax.text(ents[0], naive_s[0] * 1.95, f"{naive_s[0]:.2f} s",
            color=C_ORANGE, fontsize=11.5, fontweight="bold", ha="left")
    ax.text(ents[-1] - 250, naive_s[-1] * 1.45, f"{naive_s[-1]:.1f} s",
            color=C_ORANGE, fontsize=12, fontweight="bold", ha="right")
    ax.text(ents[0] + 120, clust_s[0] * 0.45, f"{clust_s[0]*1000:.1f} ms",
            color=C_BLUE, fontsize=11.5, fontweight="bold")
    ax.text(ents[-1] - 250, clust_s[-1] * 0.42, f"{clust_s[-1]*1000:.1f} ms",
            color=C_BLUE, fontsize=12, fontweight="bold", ha="right")

    # Bold vertical speedup bracket at 8k (9,142 entities)
    x_arr = ents[-1]
    ax.annotate(
        "", xy=(x_arr, clust_s[-1] * 1.35), xytext=(x_arr, naive_s[-1] * 0.72),
        arrowprops=dict(arrowstyle="<->", color=C_TEAL, lw=2.4),
    )
    ax.text(
        x_arr - 320, np.sqrt(naive_s[-1] * clust_s[-1]) * 0.95,
        f"{speedup_max:.0f}× faster\nlookup",
        ha="right", va="center", fontsize=13.5, fontweight="bold", color=C_TEAL,
        bbox=dict(boxstyle="round,pad=0.3", fc="#EBF7F3", ec=C_TEAL, lw=1.0),
    )

    ax.set_xlabel("Customers & Businesses in Graph")
    ax.set_ylabel("Time for 180 Fraud Queries (seconds, log)")
    ax.set_title("Why Pre-Computed Clusters Matter")
    ax.legend(loc="center left", bbox_to_anchor=(0.01, 0.56), frameon=False, fontsize=11.5)
    ax.grid(True, which="major", alpha=0.22)

    out = PLOTS_DIR / "slide1_clustering.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def make_slide2_scaling(tasks: dict) -> Path:
    """Clean 2-panel scaling plot for Slide 2 (Paper H2 benchmark config, 1k-12k)."""
    agg = tasks["sweep_h2"]["aggregated"]
    fits = tasks["sweep_h2"]["fits"]

    g_ours = np.array([r["g_mean"] for r in agg])
    t_ours = np.array([r["gen_time_mean"] for r in agg])
    t_std = np.array([r["gen_time_std"] for r in agg])
    # Delta RAM in SI GB (cleanly shows graph memory growth without fixed Python startup)
    m_ours_gb = np.array([r["delta_rss_mib_mean"] * MIB_TO_SI_GB for r in agg])
    m_ours_std = np.array([r["delta_rss_mib_std"] * MIB_TO_SI_GB for r in agg])

    g_pap = PAPER_T23["g"]
    t_pap = PAPER_T23["time_s"]
    t_pap_std = PAPER_T23["time_std"]
    m_pap_gb = PAPER_T23["mem_gb"]
    m_pap_std = PAPER_T23["mem_std"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 4.9))

    # --- Panel (a): Generation Time (Log-Log) ---
    g_max = max(float(g_ours.max()), float(g_pap.max())) * 1.05
    g_ref = np.logspace(np.log10(0.2e6), np.log10(g_max), 80)
    c_lin = t_ours[0] / g_ours[0]
    ax1.loglog(g_ref, c_lin * g_ref, ":", color=C_LIGHT_GREY, lw=1.8, label="Perfect linear scaling (slope = 1.0)")
    ax1.errorbar(
        g_ours, t_ours, yerr=t_std, fmt="o-", color=C_BLUE, lw=2.6, markersize=7.5, capsize=3.5,
        label=f"Ours (32 GB RAM): slope = {fits['time_vs_g']['alpha']:.2f}",
    )
    ax1.errorbar(
        g_pap, t_pap, yerr=t_pap_std, fmt="s--", color=C_ORANGE, lw=2.3, markersize=7, capsize=3.5,
        label=f"Paper (8 GB RAM): slope = {PAPER_T23['alpha_time']:.2f}",
    )
    ax1.annotate(
        "Paper slows sharply\nat 12k (8 GB swap)",
        xy=(g_pap[-1], t_pap[-1]), xytext=(1.9e6, 82),
        arrowprops=dict(arrowstyle="->", color=C_ORANGE, lw=1.5),
        fontsize=11.5, fontweight="bold", color=C_ORANGE,
    )
    ax1.xaxis.set_major_formatter(ticker.FuncFormatter(_elem_fmt))
    ax1.set_xlabel("Graph Size (Nodes + Transactions)")
    ax1.set_ylabel("Generation Time (seconds, log)")
    ax1.set_title("(a) Generation Time Scales Near-Linearly")
    ax1.legend(loc="upper left", frameon=False, fontsize=11)
    ax1.grid(True, which="major", alpha=0.22)

    # --- Panel (b): Memory Growth (Linear Scale — immediately intuitive!) ---
    ax2.errorbar(
        g_ours / 1e6, m_ours_gb, yerr=m_ours_std, fmt="o-", color=C_BLUE, lw=2.6, markersize=7.5, capsize=3.5,
        label=f"Ours — true RAM growth (linear, slope = {fits['delta_rss_vs_g']['alpha']:.2f})",
    )
    ax2.errorbar(
        g_pap / 1e6, m_pap_gb, yerr=m_pap_std, fmt="s--", color=C_ORANGE, lw=2.3, markersize=7, capsize=3.5,
        label=f"Paper — physical RAM (flattens, slope = {PAPER_T23['alpha_mem']:.2f})",
    )
    ax2.annotate(
        "8 GB laptop swap ceiling\n(OS moves overflow to disk)",
        xy=(10.23, 3.70), xytext=(5.6, 2.05),
        arrowprops=dict(arrowstyle="->", color=C_ORANGE, lw=1.5),
        fontsize=11.5, fontweight="bold", color=C_ORANGE,
        bbox=dict(boxstyle="round,pad=0.3", fc="#FDF1EA", ec=C_ORANGE, lw=0.9),
    )
    ax2.set_xlim(0, max(11.0, float(g_ours.max() / 1e6) * 1.08))
    ax2.set_ylim(0, max(6.5, float(m_ours_gb.max()) * 1.28))
    ax2.set_xlabel("Graph Size (Millions of Elements)")
    ax2.set_ylabel("Memory Used (GB)")
    ax2.set_title("(b) True Memory Is Linear (~0.85 KB / Element)")
    ax2.legend(loc="upper left", frameon=False, fontsize=11)
    ax2.grid(True, alpha=0.22)

    fig.tight_layout(w_pad=3.0)
    out = PLOTS_DIR / "slide2_scaling_paper_vs_ours.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def make_slide3_bottlenecks_exact() -> Path:
    """Clean 2-panel figure for Slide 3 (strictly scoped to Tide analysis + exact fixes #1, #3, #4):
    (a) Measured stage-by-stage breakdown of default 8k run (171 s)
    (b) Non-breaking exact fixes (#1 dead copy, #3 fast math, #4 buffered CSV) -> 92 s (1.85x)
    """
    with open(OPT_BENCH_PATH, "r") as f:
        bench = json.load(f)

    up = bench["runs"]["upstream"]
    ex = bench["runs"]["opt_exact"]
    t = up["timings_s"]

    t_up = t["total_cli_s"]                                   # 170.6 s
    t_ex = ex["timings_s"]["total_cli_s"]                     # 92.3 s
    t_bg = t["4_background_tx"]                               # 84.5 s
    t_csv = t["5b_export_csv_json"]                           # 48.2 s
    t_dead = t["5c_dead_copy"]                                # 25.1 s
    t_hom = t["5a_homophily"]                                 # 9.4 s
    t_early = t["1a_init_entities"] + t["1b_build_clusters"] + t["2_3_inject_fraud"]  # 3.4 s

    d_dead = t_dead
    d_logn = t_bg - ex["timings_s"]["4_background_tx"]        # 18.6 s
    d_csv = t_csv - ex["timings_s"]["5b_export_csv_json"]     # 34.6 s

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 4.7))

    # --- (a) Where Default 8k Time Actually Goes ---
    stages = [
        "Background traffic\n(11 patterns)",
        "CSV & JSON export\n(12.8M rows)",
        "Unused graph copy\n(+3.7 GB RAM)",
        "Homophily metrics",
        "Entities + Clusters +\n180 Fraud patterns",
    ]
    vals = [t_bg, t_csv, t_dead, t_hom, t_early]
    pcts = [v / t_up * 100.0 for v in vals]
    cols = [C_ORANGE, C_BLUE, C_PURPLE, C_GREY, C_TEAL]
    y_pos = np.arange(len(stages))

    ax1.barh(y_pos, vals, height=0.58, color=cols, edgecolor="white", lw=0.8)
    ax1.invert_yaxis()
    for i, (v, p) in enumerate(zip(vals, pcts)):
        ax1.text(v + 1.8, i, f"{v:.1f} s  ({p:.1f}%)", va="center", ha="left",
                 fontsize=11, fontweight=("bold" if i < 3 else "normal"),
                 color=(cols[i] if i < 3 else C_GREY))

    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(stages, fontsize=11)
    ax1.set_xlim(0, 118)
    ax1.set_xlabel("Wall Time on Default 8k Run (seconds)")
    ax1.set_title("(a) Where Default 8k Time Goes (171 s Total)")
    ax1.grid(True, axis="x", alpha=0.2)

    # --- (b) Non-Breaking Exact Fixes (#1, #3, #4) Waterfall ---
    labels = ["Default\n8k Run", "Skip Unused\nCopy", "Faster\nMath", "Faster\nCSV", "Identical\nOutput"]
    x = np.arange(len(labels))
    b1 = t_up - d_dead
    b2 = b1 - d_logn
    b3 = b2 - d_csv
    bottoms = [0.0, b1, b2, b3, 0.0]
    heights = [t_up, d_dead, d_logn, d_csv, t_ex]
    wcols = [C_GREY, C_TEAL, C_TEAL, C_TEAL, C_BLUE]

    ax2.bar(x, heights, bottom=bottoms, width=0.58, color=wcols, edgecolor="white", lw=0.8)
    for i0, i1, yc in [(0, 1, t_up), (1, 2, b1), (2, 3, b2), (3, 4, t_ex)]:
        ax2.plot([x[i0] + 0.29, x[i1] - 0.29], [yc, yc], ":", color=C_LIGHT_GREY, lw=1.1)

    ax2.text(0, t_up + 4, f"{t_up:.0f} s", ha="center", va="bottom", fontsize=11.5, fontweight="bold", color=C_GREY)
    ax2.text(1, b1 + d_dead / 2, f"-{d_dead:.0f}s", ha="center", va="center", fontsize=10.5, fontweight="bold", color="white")
    ax2.text(1, t_up + 4, "-3.3 GB", ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=C_TEAL)
    ax2.text(2, b2 + d_logn / 2, f"-{d_logn:.0f}s", ha="center", va="center", fontsize=10.5, fontweight="bold", color="white")
    ax2.text(3, b3 + d_csv / 2, f"-{d_csv:.0f}s", ha="center", va="center", fontsize=10.5, fontweight="bold", color="white")
    ax2.text(4, t_ex + 4, f"{t_ex:.0f} s\n(1.85×)", ha="center", va="bottom", fontsize=11.5, fontweight="bold", color=C_BLUE)

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=10.8)
    ax2.set_ylim(0, 212)
    ax2.set_ylabel("Wall Time (seconds)")
    ax2.set_title("(b) Non-Breaking Fixes (Exact Same Output)")
    ax2.grid(True, axis="y", alpha=0.2)

    fig.tight_layout(w_pad=3.0)
    out = PLOTS_DIR / "slide3_bottlenecks_headroom.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def make_backup_struct_parallel() -> Path:
    """Clean 2-panel figure for Backup Slide B (Q&A Only):
    (a) Python Objects vs. 40 B Compact Record Memory
    (b) Multi-Core Speedup Projection via Amdahl's Law (from 92 s)
    """
    with open(OPT_BENCH_PATH, "r") as f:
        bench = json.load(f)

    up = bench["runs"]["upstream"]
    ex = bench["runs"]["opt_exact"]
    t_ex = ex["timings_s"]["total_cli_s"]
    edges = up["edges_in_graph"]

    gb_up_peak = up["peak_rss_mib"] * MIB_TO_SI_GB           # 8.46 GB
    gb_graph = up["rss_before_5c_mib"] * MIB_TO_SI_GB        # 4.77 GB
    gb_struct_idx = (edges * 60.0) / 1e9                     # 0.385 GB
    gb_struct_flat = (edges * 40.0) / 1e9                    # 0.257 GB

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.4, 4.4))

    # --- (a) Memory Footprint ---
    mem_labels = [
        "Default Peak\n(w/ unused copy)",
        "Python Graph\n(no dead copy)",
        "40 B Record +\nIndex (~60 B/tx)",
        "40 B Flat Record\n(raw storage)",
    ]
    mem_vals = [gb_up_peak, gb_graph, gb_struct_idx, gb_struct_flat]
    mem_notes = [
        f"{gb_up_peak:.1f} GB",
        f"{gb_graph:.1f} GB (~740 B/tx)",
        f"{gb_struct_idx:.2f} GB (~12× less)",
        f"{gb_struct_flat:.2f} GB (18.6× less)",
    ]
    mem_colors = [C_LIGHT_GREY, C_ORANGE, C_BLUE, C_TEAL]
    y_pos = np.arange(len(mem_labels))

    ax1.barh(y_pos, mem_vals, height=0.55, color=mem_colors, edgecolor="white", lw=0.8)
    ax1.invert_yaxis()
    for i, (val, note) in enumerate(zip(mem_vals, mem_notes)):
        c_txt = C_BLUE if i == 2 else (C_TEAL if i == 3 else C_GREY)
        ax1.text(val + 0.18, i, note, va="center", ha="left", fontsize=11,
                 color=c_txt, fontweight=("bold" if i >= 2 else "normal"))

    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(mem_labels, fontsize=11)
    ax1.set_xlim(0, 11.4)
    ax1.set_xlabel("RAM for 6.4M Transactions (GB)")
    ax1.set_title("(a) Python Objects vs. 40 B Compact Record")
    ax1.grid(True, axis="x", alpha=0.2)

    # --- (b) Parallel Speedup Projection ---
    cores = np.array([1, 2, 4, 6, 8, 12, 16], dtype=float)
    s_a, s_b = 0.246, 0.060
    t_a = t_ex * (s_a + (1.0 - s_a) / cores)
    t_b = t_ex * (s_b + (1.0 - s_b) / cores)
    t_ideal = t_ex / cores

    ax2.plot(cores, t_ideal, ":", color=C_LIGHT_GREY, lw=1.6, label="Ideal scaling")
    ax2.plot(cores, t_a, "s-", color=C_ORANGE, lw=2.4, markersize=6.5, label="Single-graph merge (25% serial)")
    ax2.plot(cores, t_b, "o-", color=C_BLUE, lw=2.5, markersize=6.5, label="Split by account (6% serial)")

    ax2.axhline(t_ex * s_a, color=C_ORANGE, ls="--", lw=1.1, alpha=0.65)
    ax2.text(16.2, t_ex * s_a - 1.5, "4× ceiling (23 s)", ha="right", va="top", fontsize=10, color=C_ORANGE)

    ax2.axvline(8, color=C_GREY, ls=":", lw=1.2, alpha=0.7)
    t_a8 = t_ex * (s_a + (1.0 - s_a) / 8.0)
    t_b8 = t_ex * (s_b + (1.0 - s_b) / 8.0)
    ax2.annotate(
        f"8 cores: ~{t_a8:.0f} s (2.9×)",
        xy=(8, t_a8), xytext=(8.8, t_a8 + 16),
        arrowprops=dict(arrowstyle="->", color=C_ORANGE, lw=1.3),
        fontsize=11, fontweight="bold", color=C_ORANGE,
    )
    ax2.annotate(
        f"8 cores: ~{t_b8:.0f} s (5.6×)",
        xy=(8, t_b8), xytext=(8.8, 3.0),
        arrowprops=dict(arrowstyle="->", color=C_BLUE, lw=1.3),
        fontsize=11, fontweight="bold", color=C_BLUE,
    )

    ax2.set_xticks([1, 2, 4, 8, 12, 16])
    ax2.set_xlim(0.6, 16.6)
    ax2.set_ylim(0, 108)
    ax2.set_xlabel("CPU Cores (parallel random streams)")
    ax2.set_ylabel("Projected Runtime (seconds)")
    ax2.set_title("(b) Multi-Core Speedup Ceiling (from 92 s)")
    ax2.legend(loc="upper right", frameon=False, fontsize=10.2)
    ax2.grid(True, alpha=0.2)

    fig.tight_layout(w_pad=3.0)
    out = PLOTS_DIR / "slide_backup_struct_parallel.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def make_slide4_dataset_overview() -> Path:
    """Clean 2-panel dataset summary plot for Slide 4 (replaces 7 microscopic charts!)."""
    tx = pd.read_csv(
        BASELINE_DIR / "generated_transactions.csv",
        usecols=["src", "dest", "amount", "is_fraudulent"],
    )
    nodes = pd.read_csv(
        BASELINE_DIR / "generated_nodes.csv",
        usecols=["node_id", "is_fraudulent"],
    )

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 4.5))

    # --- Panel (a): Legitimate vs. Fraudulent Amount Density (clean legend, zero bar collision!) ---
    pos = tx[tx["amount"] > 0]
    legit_amt = pos.loc[~pos["is_fraudulent"], "amount"].to_numpy()
    fraud_amt = pos.loc[pos["is_fraudulent"], "amount"].to_numpy()

    bins = np.logspace(0, 6, 55)
    ax1.hist(legit_amt, bins=bins, density=True, alpha=0.58, color=C_BLUE,
             label=f"Legitimate (med ${np.median(legit_amt):,.0f})")
    ax1.hist(fraud_amt, bins=bins, density=True, alpha=0.68, color=C_ORANGE,
             label=f"Fraudulent (med ${np.median(fraud_amt):,.0f})")

    # Highlight $7k-$10k structuring band
    ax1.axvspan(7000, 10000, color="#F0E442", alpha=0.35, zorder=0,
                label=r"Structuring band (\$7k–\$10k)")
    ax1.axvline(10000, color=C_SLATE, ls="--", lw=1.4)
    ax1.annotate(
        "$10k reporting\nthreshold",
        xy=(10000, 2.5e-5), xytext=(28000, 3.0e-4),
        arrowprops=dict(arrowstyle="->", color=C_SLATE, lw=1.3),
        fontsize=10.5, color=C_SLATE, fontweight="bold",
    )

    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_xlim(1, 1.2e6)
    ax1.set_ylim(1e-10, 4e-1)
    ax1.set_xticks([1, 10, 100, 1e3, 1e4, 1e5, 1e6])
    ax1.set_xticklabels(["$1", "$10", "$100", "$1k", "$10k", "$100k", "$1M"])
    ax1.set_xlabel("Transaction Amount (USD, log scale)")
    ax1.set_ylabel("Probability Density (log)")
    ax1.set_title("(a) Amounts: Fraud Shifts Right, Yet Overlaps")
    # Put legend cleanly in upper right above the tail (zero bar collision!)
    ax1.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.92,
               edgecolor="#DDDDDD", fontsize=10.5)
    ax1.grid(True, which="major", alpha=0.2)

    # --- Panel (b): Active Account Degree Overlap (excluding global cash system node) ---
    out_deg = tx["src"].value_counts()
    in_deg = tx["dest"].value_counts()
    active_ids = out_deg.index.union(in_deg.index)
    tot_deg = out_deg.reindex(active_ids, fill_value=0) + in_deg.reindex(active_ids, fill_value=0)

    # Exclude global cash system account (account_36652, degree 41,630, artifactually labelled fraud)
    cash_node = "account_36652"
    plot_ids = active_ids.drop(cash_node) if cash_node in active_ids else active_ids
    tot_deg_plot = tot_deg.reindex(plot_ids)

    fraud_map = nodes.set_index("node_id")["is_fraudulent"]
    is_fraud_node = fraud_map.reindex(plot_ids).fillna(False).astype(bool)

    deg_legit = tot_deg_plot[~is_fraud_node].to_numpy()
    deg_fraud = tot_deg_plot[is_fraud_node].to_numpy()

    dbins = np.logspace(0, np.log10(tot_deg_plot.max() * 1.15), 42)
    ax2.hist(deg_legit, bins=dbins, density=True, alpha=0.58, color=C_BLUE,
             label=f"Legitimate accounts (med {np.median(deg_legit):.0f})")
    ax2.hist(deg_fraud, bins=dbins, density=True, alpha=0.68, color=C_ORANGE,
             label=f"Fraud-labelled* (med {np.median(deg_fraud):.0f})")

    ax2.axvline(np.median(deg_legit), color=C_BLUE, ls="--", lw=1.6)
    ax2.axvline(np.median(deg_fraud), color=C_ORANGE, ls="--", lw=1.6)

    # Hub concentration + labelling caveat callout
    n_top5 = max(1, int(0.05 * len(active_ids)))
    top5_share = in_deg.nlargest(n_top5).sum() / len(tx) * 100.0
    ax2.text(
        0.04, 0.14,
        f"Top 5% hubs get {top5_share:.1f}% of inflows\n"
        f"*Excl. global cash node (41.6k);\n"
        f" includes layering hops (Member 2)",
        transform=ax2.transAxes, fontsize=9.8, fontweight="bold", color=C_SLATE,
        bbox=dict(boxstyle="round,pad=0.35", fc="#F5F7FA", ec=C_SLATE, lw=0.9),
    )

    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_xlim(1, 2e4)
    ax2.set_ylim(1e-8, 3e-1)
    ax2.set_xticks([1, 10, 100, 1e3, 1e4])
    ax2.set_xticklabels(["1", "10", "100", "1k", "10k"])
    ax2.set_xlabel("Transactions per Active Account (Degree, log)")
    ax2.set_ylabel("Probability Density (log)")
    ax2.set_title("(b) Fraud-Labelled Accounts Are Busier")
    ax2.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.92,
               edgecolor="#DDDDDD", fontsize=10.5)
    ax2.grid(True, which="major", alpha=0.2)

    fig.tight_layout(w_pad=3.0)
    out = PLOTS_DIR / "slide4_dataset_overview.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def make_backup_collisions(tasks: dict) -> Path:
    """Clean, large-font 2-panel collision plot for Backup Slide A."""
    agg = tasks["sweep_modern"]["aggregated"]
    labels = [f"{r['individuals_configured'] // 1000}k" for r in agg]
    x = np.arange(len(labels))
    tx_att = np.array([r["tx_attempted_mean"] for r in agg]) / 1e6
    tx_surv = np.array([r["tx_surviving_mean"] for r in agg]) / 1e6
    coll_pct = np.array([r["tx_collision_rate_mean"] for r in agg])
    fraud_ratio_pct = np.array([r["fraud_ratio_surviving_mean"] * 100.0 for r in agg])
    fraud_loss_pct = np.array([r["fraud_loss_pct_mean"] for r in agg])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.4))

    w = 0.36
    ax1.bar(x - w / 2, tx_att, width=w, color=C_LIGHT_GREY, label="Generated transactions")
    ax1.bar(x + w / 2, tx_surv, width=w, color=C_BLUE, label="Kept in simple graph")
    for i in range(len(x)):
        ax1.text(x[i] + w / 2, tx_surv[i] + 0.18, f"-{coll_pct[i]:.0f}%",
                 ha="center", va="bottom", fontsize=11, color=C_BLUE, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylim(0, 10.4)
    ax1.set_xlabel("Configured Individuals")
    ax1.set_ylabel("Transactions (Millions)")
    ax1.set_title("(a) 21–32% of Transactions Are Overwritten")
    ax1.legend(loc="upper left", frameon=False, fontsize=11)
    ax1.grid(True, axis="y", alpha=0.2)

    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    l1 = ax2.plot(x, fraud_ratio_pct, "o-", color=C_BLUE, lw=2.5, markersize=7.5, label="Realized fraud rate (%)")
    l2 = ax2.axhline(0.05, color=C_GREY, ls="--", lw=1.6, label="Configured target (0.05%)")
    l3 = ax2_r.plot(x, fraud_loss_pct, "s--", color=C_ORANGE, lw=2.3, markersize=7, label="Fraud edges overwritten (%)")
    for i in range(len(x)):
        ax2.text(x[i], fraud_ratio_pct[i] + 0.008, f"{fraud_ratio_pct[i]:.2f}%",
                 ha="center", va="bottom", fontsize=10.5, color=C_BLUE, fontweight="bold")
        ax2_r.text(x[i], fraud_loss_pct[i] - 3.6, f"{fraud_loss_pct[i]:.0f}%",
                   ha="center", va="top", fontsize=10.5, color=C_ORANGE, fontweight="bold")

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels)
    ax2.set_ylim(0, 0.145)
    ax2_r.set_ylim(0, 42)
    ax2.set_xlabel("Configured Individuals")
    ax2.set_ylabel("Realized Fraud Rate (%)", color=C_BLUE)
    ax2_r.set_ylabel("Fraud Edges Overwritten (%)", color=C_ORANGE)
    ax2.set_title("(b) Realized Fraud Rate ≈ 2× Target (Unfilled Budget)")
    lines = l1 + [l2] + l3
    ax2.legend(lines, [l.get_label() for l in lines], loc="lower left", frameon=False, fontsize=10.2)
    ax2.grid(True, axis="y", alpha=0.2)

    fig.tight_layout(w_pad=2.8)
    out = PLOTS_DIR / "slide_backup_collisions.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def main():
    setup_style()
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_PATH, "r") as f:
        tasks = json.load(f)["tasks"]

    outs = [
        make_slide1_clustering(tasks),
        make_slide2_scaling(tasks),
        make_slide3_bottlenecks_exact(),
        make_slide4_dataset_overview(),
        make_backup_collisions(tasks),
        make_backup_struct_parallel(),
    ]
    for p in outs:
        print(f"Saved: {p} ({p.stat().st_size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()
