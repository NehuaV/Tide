#!/usr/bin/env python3
"""
Generate slide-ready, Tufte-styled vector PDF figures for Member 3 from
docs/project3/profiling_results.json.

Outputs:
  plots/m3_h2_scaling_comparison.pdf
  plots/m3_modern_stage_breakdown.pdf
  plots/m3_clustering_speedup.pdf
  plots/m3_edge_collisions.pdf
"""

import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib_cache")

import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
RESULTS_PATH = REPO_ROOT / "docs" / "project3" / "profiling_results.json"
OPT_BENCH_PATH = REPO_ROOT / "docs" / "project3" / "optimization_benchmark_8k.json"
PLOTS_DIR = REPO_ROOT / "plots"

# Colorblind-safe Okabe-Ito / Tol muted palette
C_BLUE = "#0072B2"
C_ORANGE = "#D55E00"
C_TEAL = "#009E73"
C_PURPLE = "#CC79A7"
C_GREY = "#555555"
C_LIGHT_GREY = "#999999"

# Paper Table 23 (Tide.pdf p. 34): M2 MacBook Air with 8 GB RAM (mean ± std over 3 runs)
PAPER_TABLE_23 = {
    "labels": ["1k", "2k", "3.5k", "5k", "8k", "12k"],
    "g": np.array([0.377e6, 0.957e6, 2.00e6, 3.30e6, 6.03e6, 10.23e6]),
    "g_std": np.array([0.004e6, 0.005e6, 0.01e6, 0.03e6, 0.02e6, 0.04e6]),
    "time_s": np.array([2.3, 5.2, 11.0, 18.0, 43.0, 120.0]),
    "time_std": np.array([0.3, 0.3, 0.9, 1.0, 3.0, 10.0]),
    "mem_mb": np.array([490.0, 1090.0, 2200.0, 2700.0, 3600.0, 3700.0]),
    "mem_std": np.array([30.0, 30.0, 50.0, 200.0, 40.0, 100.0]),
    "alpha_time": 1.164,
    "r2_time": 0.976,
    "alpha_mem": 0.627,
}


def setup_slide_style():
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 12,
        "axes.titlesize": 13.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 12,
        "xtick.labelsize": 10.5,
        "ytick.labelsize": 10.5,
        "legend.fontsize": 10,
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


def _elem_fmt(x, _pos):
    if x >= 1e6:
        v = x / 1e6
        return f"{v:.0f}M" if v >= 10 or abs(v - round(v)) < 0.05 else f"{v:.1f}M"
    if x >= 1e3:
        return f"{x / 1e3:.0f}k"
    return f"{x:.0f}"


def plot_h2_scaling_comparison(tasks: dict):
    agg = tasks["sweep_h2"]["aggregated"]
    fits = tasks["sweep_h2"]["fits"]

    g_ours = np.array([r["g_mean"] for r in agg])
    t_ours = np.array([r["gen_time_mean"] for r in agg])
    t_std = np.array([r["gen_time_std"] for r in agg])
    thr_ours = np.array([r["throughput_mean"] for r in agg])
    thr_std = np.array([r["throughput_std"] for r in agg])
    # Use SI MB (bytes / 1e6) so units match Paper Table 23 MB
    m_peak_ours = np.array([r["peak_rss_mb_si_mean"] for r in agg])
    m_delta_ours = np.array([r["delta_rss_mib_mean"] * 1.048576 for r in agg])
    bpe_ours = np.array([r["bytes_per_elem_delta"] for r in agg])

    g_pap = PAPER_TABLE_23["g"]
    t_pap = PAPER_TABLE_23["time_s"]
    t_pap_std = PAPER_TABLE_23["time_std"]
    thr_pap = (g_pap / t_pap) / 1000.0
    # Propagate relative std for paper throughput
    thr_pap_std = thr_pap * np.sqrt((PAPER_TABLE_23["g_std"] / g_pap) ** 2 + (t_pap_std / t_pap) ** 2)
    m_pap = PAPER_TABLE_23["mem_mb"]
    m_pap_std = PAPER_TABLE_23["mem_std"]
    bpe_pap = (m_pap * 1e6) / g_pap

    fig, axes = plt.subplots(2, 2, figsize=(13.2, 9.2))
    fig.suptitle(
        "H2 Scalability: Apple M2 Pro (32 GB) vs. Paper Table 23 M2 Air (8 GB)",
        fontsize=15.5,
        fontweight="bold",
        y=0.99,
    )

    # (a) Log-log Time vs g
    ax = axes[0, 0]
    ax.errorbar(
        g_ours, t_ours, yerr=t_std, fmt="o-", color=C_BLUE, linewidth=2.0,
        markersize=6.5, capsize=3, label=f"Ours (M2 Pro 32GB): α={fits['time_vs_g']['alpha']:.3f}, R²={fits['time_vs_g']['log_log_r2']:.4f}"
    )
    ax.errorbar(
        g_pap, t_pap, yerr=t_pap_std, fmt="s--", color=C_ORANGE, linewidth=1.8,
        markersize=6.0, capsize=3, label=f"Paper (M2 Air 8GB): α={PAPER_TABLE_23['alpha_time']:.3f}, R²={PAPER_TABLE_23['r2_time']:.3f}"
    )
    g_ref = np.logspace(np.log10(min(g_ours.min(), g_pap.min())), np.log10(max(g_ours.max(), g_pap.max())), 100)
    c_lin = t_ours[0] / g_ours[0]
    ax.loglog(g_ref, c_lin * g_ref, ":", color=C_LIGHT_GREY, linewidth=1.5, label="Ideal O(g) slope = 1.0")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Total Graph Elements (g = |V| + |E_tx|)")
    ax.set_ylabel("Generation Wall Time (s)")
    ax.set_title("(a) Generation Time Scaling (Log-Log)")
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(_elem_fmt))
    ax.legend(loc="upper left", frameon=False, fontsize=9.2)
    ax.grid(True, which="major", alpha=0.2, linestyle="-")

    # (b) Throughput vs g
    ax = axes[0, 1]
    ax.errorbar(
        g_ours, thr_ours, yerr=thr_std, fmt="o-", color=C_BLUE, linewidth=2.0,
        markersize=6.5, capsize=3, label="Ours (M2 Pro 32GB)"
    )
    ax.errorbar(
        g_pap, thr_pap, yerr=thr_pap_std, fmt="s--", color=C_ORANGE, linewidth=1.8,
        markersize=6.0, capsize=3, label="Paper (M2 Air 8GB)"
    )
    ax.set_xscale("log")
    ax.set_ylim(0, 225)
    ax.set_xlabel("Total Graph Elements (g)")
    ax.set_ylabel("Throughput (kElements / s)")
    ax.set_title("(b) Generation Throughput vs. Graph Size")
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(_elem_fmt))
    ax.annotate(
        "8 GB swap bottleneck\n(Paper 12k drops to ~85 kElem/s)",
        xy=(10.23e6, 85.25), xytext=(2.1e6, 40),
        arrowprops=dict(arrowstyle="->", color=C_ORANGE, lw=1.2),
        fontsize=9.5, color=C_ORANGE,
    )
    ax.legend(loc="upper right", frameon=False, fontsize=9.5)
    ax.grid(True, which="major", alpha=0.2, linestyle="-")

    # (c) Memory vs g
    ax = axes[1, 0]
    ax.loglog(
        g_ours, m_peak_ours, "o-", color=C_BLUE, linewidth=2.0, markersize=6.5,
        label=f"Ours Peak RSS (α={fits['peak_rss_vs_g']['alpha']:.3f}, R²={fits['peak_rss_vs_g']['log_log_r2']:.4f})"
    )
    ax.loglog(
        g_ours, m_delta_ours, "^-.", color=C_TEAL, linewidth=1.8, markersize=6.0,
        label=f"Ours ΔRSS above imports (α={fits['delta_rss_vs_g']['alpha']:.3f})"
    )
    ax.errorbar(
        g_pap, m_pap, yerr=m_pap_std, fmt="s--", color=C_ORANGE, linewidth=1.8,
        markersize=6.0, capsize=3, label=f"Paper Peak RSS (α={PAPER_TABLE_23['alpha_mem']:.3f})"
    )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Total Graph Elements (g)")
    ax.set_ylabel("Memory Usage (MB)")
    ax.set_title("(c) Memory Scaling (Log-Log)")
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(_elem_fmt))
    ax.legend(loc="upper left", frameon=False, fontsize=9.2)
    ax.grid(True, which="major", alpha=0.2, linestyle="-")

    # (d) Memory per element
    ax = axes[1, 1]
    ax.plot(
        g_ours, bpe_ours, "^-", color=C_TEAL, linewidth=2.0, markersize=6.5,
        label="Ours ΔRSS / element (813–916 B/elem)"
    )
    ax.plot(
        g_pap, bpe_pap, "s--", color=C_ORANGE, linewidth=1.8, markersize=6.0,
        label="Paper Peak RSS / element (B/elem)"
    )
    ax.set_xscale("log")
    ax.set_ylim(0, 1550)
    ax.set_xlabel("Total Graph Elements (g)")
    ax.set_ylabel("Memory per Element (Bytes / element)")
    ax.set_title("(d) Memory Cost per Graph Element")
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(_elem_fmt))
    ax.legend(loc="upper right", frameon=False, fontsize=9.5)
    ax.grid(True, which="major", alpha=0.2, linestyle="-")

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    out = PLOTS_DIR / "m3_h2_scaling_comparison.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_modern_stage_breakdown(tasks: dict):
    agg = tasks["sweep_modern"]["aggregated"]
    fits = tasks["sweep_modern"]["fits"]

    inds = [r["individuals_configured"] for r in agg]
    labels = [f"{i//1000}k" for i in inds]
    g_vals = np.array([r["g_mean"] for r in agg])
    t_gen = np.array([r["gen_time_mean"] for r in agg])
    t_gen_std = np.array([r["gen_time_std"] for r in agg])
    t_cli = np.array([r["cli_core_time_mean"] for r in agg])
    t_cli_std = np.array([r["cli_core_time_std"] for r in agg])
    t_with_dead = np.array([
        r["cli_core_time_mean"] + r["unused_copy_seed42"]["time_s"] for r in agg
    ])

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(15.5, 4.9))
    fig.suptitle(
        "Controlled Modern configs/graph.yaml Scaling, Stage Breakdown & Dead-Copy Overhead",
        fontsize=14.5,
        fontweight="bold",
        y=1.02,
    )

    # (a) Log-log scaling
    ax1.errorbar(
        g_vals, t_gen, yerr=t_gen_std, fmt="o-", color=C_BLUE, linewidth=2.0,
        markersize=6.5, capsize=3,
        label=f"generate_graph(): α={fits['gen_time_vs_g']['alpha']:.3f}, R²={fits['gen_time_vs_g']['log_log_r2']:.4f}"
    )
    ax1.errorbar(
        g_vals, t_cli, yerr=t_cli_std, fmt="s-", color=C_TEAL, linewidth=2.0,
        markersize=6.0, capsize=3,
        label=f"+ homophily + CSV export: α={fits['cli_core_time_vs_g']['alpha']:.3f}"
    )
    ax1.plot(
        g_vals, t_with_dead, "^--", color=C_ORANGE, linewidth=1.7, markersize=6.0,
        label="+ main.py unused graph.copy()"
    )
    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_xlabel("Total Surviving Elements (g)")
    ax1.set_ylabel("Wall Time (s)")
    ax1.set_title("(a) Time Scaling (Modern Config)")
    ax1.xaxis.set_major_formatter(ticker.FuncFormatter(_elem_fmt))
    ax1.legend(loc="upper left", frameon=False, fontsize=8.8)
    ax1.grid(True, which="major", alpha=0.2)

    # (b) Stage breakdown stacked bar (% of main.py CLI time)
    x = np.arange(len(labels))
    init_s = np.array([r["stage_times_mean_s"]["1a_init_entities"] + r["stage_times_mean_s"]["1b_build_clusters"] for r in agg])
    fraud_s = np.array([r["stage_times_mean_s"]["2_3_inject_fraud"] for r in agg])
    bg_s = np.array([r["stage_times_mean_s"]["4_background_tx"] + r["stage_times_mean_s"]["4_post_summary"] for r in agg])
    homo_s = np.array([r["homophily_time_mean"] for r in agg])
    exp_s = np.array([r["export_time_mean"] for r in agg])
    dead_s = np.array([r["unused_copy_seed42"]["time_s"] for r in agg])

    totals = init_s + fraud_s + bg_s + homo_s + exp_s + dead_s
    p_bg = bg_s / totals * 100.0
    p_exp = exp_s / totals * 100.0
    p_homo = homo_s / totals * 100.0
    p_dead = dead_s / totals * 100.0
    p_other = (init_s + fraud_s) / totals * 100.0

    b1 = ax2.bar(x, p_bg, color=C_BLUE, label="Step 4: Background tx")
    b2 = ax2.bar(x, p_exp, bottom=p_bg, color=C_TEAL, label="CSV + JSON export")
    b3 = ax2.bar(x, p_dead, bottom=p_bg + p_exp, color=C_ORANGE, label="Unused main.py copy")
    b4 = ax2.bar(x, p_homo, bottom=p_bg + p_exp + p_dead, color=C_PURPLE, label="Homophily metrics")
    ax2.bar(x, p_other, bottom=p_bg + p_exp + p_dead + p_homo, color=C_LIGHT_GREY, label="Steps 1–3 (init+clusters+fraud)")
    for i in range(len(x)):
        ax2.text(x[i], p_bg[i] / 2, f"{p_bg[i]:.0f}%", ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
        ax2.text(x[i], p_bg[i] + p_exp[i] / 2, f"{p_exp[i]:.0f}%", ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
        ax2.text(x[i], p_bg[i] + p_exp[i] + p_dead[i] / 2, f"{p_dead[i]:.0f}%", ha="center", va="center", color="white", fontsize=8.8, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels)
    ax2.set_ylim(0, 105)
    ax2.set_xlabel("Configured Individuals")
    ax2.set_ylabel("Share of Total CLI Time (%)")
    ax2.set_title("(b) Stage Time Share Breakdown")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False, fontsize=8.6)

    # (c) Peak RSS with vs without main.py dead copy
    rss_gen = np.array([r["unused_copy_seed42"]["rss_before_mib"] / 1024.0 for r in agg])
    rss_dead = np.array([r["unused_copy_seed42"]["peak_rss_mib"] / 1024.0 for r in agg])
    w = 0.36
    ax3.bar(x - w / 2, rss_gen, width=w, color=C_BLUE, label="Core generate + export")
    ax3.bar(x + w / 2, rss_dead, width=w, color=C_ORANGE, label="+ main.py:410-423 dead copy")
    for i in range(len(x)):
        ax3.text(x[i] - w / 2, rss_gen[i] + 0.15, f"{rss_gen[i]:.1f}", ha="center", va="bottom", fontsize=9)
        ax3.text(x[i] + w / 2, rss_dead[i] + 0.15, f"{rss_dead[i]:.1f}", ha="center", va="bottom", fontsize=9, color=C_ORANGE)
    ax3.axhline(8.0, color=C_GREY, linestyle="--", linewidth=1.2)
    ax3.text(1.45, 8.22, "8 GB Laptop RAM Limit", ha="center", fontsize=9.2, color=C_GREY)
    ax3.set_xticks(x)
    ax3.set_xticklabels(labels)
    ax3.set_ylim(0, 11.5)
    ax3.set_xlabel("Configured Individuals")
    ax3.set_ylabel("Peak RSS Memory (GiB, Seed 42)")
    ax3.set_title("(c) Peak Memory: Dead Copy Doubles RAM")
    ax3.legend(loc="upper left", frameon=False, fontsize=9)
    ax3.grid(True, axis="y", alpha=0.2)

    fig.tight_layout(rect=[0, 0.06, 1, 0.95])
    out = PLOTS_DIR / "m3_modern_stage_breakdown.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_clustering_speedup(tasks: dict):
    rows = tasks["bench_clustering"]["rows"]
    entities = np.array([r["entity_nodes"] for r in rows])
    inds_lbl = [f"{r['individuals']//1000 if r['individuals']%1000==0 else r['individuals']/1000:.1f}k".replace(".0k", "k") for r in rows]
    build_ms = np.array([r["cluster_build_time_ms"] for r in rows])
    clust_ms = np.array([r["clustered_lookup_ms_mean"] for r in rows])
    naive_ms = np.array([r["naive_scan_ms_mean"] for r in rows])
    spd_lookup = np.array([r["speedup_lookup_only"] for r in rows])
    spd_amort = np.array([r["speedup_amortized_incl_build"] for r in rows])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8))
    fig.suptitle(
        "Why Pre-Computed Clustering Matters (180 AML Pattern Entity Queries)",
        fontsize=14.5,
        fontweight="bold",
        y=1.01,
    )

    # (a) Log-scale time comparison
    ax1.semilogy(entities, naive_ms, "o-", color=C_ORANGE, linewidth=2.2, markersize=6.5, label="Naive O(|V|) full-graph scan")
    ax1.semilogy(entities, build_ms, "^--", color=C_GREY, linewidth=1.6, markersize=5.5, label="One-time build_entity_clusters() O(|V|)")
    ax1.semilogy(entities, clust_ms, "s-", color=C_BLUE, linewidth=2.2, markersize=6.5, label="Pre-computed O(1) cluster lookup")
    ax1.set_xlabel("Entity Nodes (Individuals + Businesses)")
    ax1.set_ylabel("Time for 180 Pattern Queries (ms, log)")
    ax1.set_title("(a) Candidate Retrieval Latency")
    for x_v, y_n, y_c, lbl in zip(entities, naive_ms, clust_ms, inds_lbl):
        if lbl in ("1k", "4k", "8k"):
            ax1.annotate(f"{y_n:,.0f} ms", (x_v, y_n), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=9, color=C_ORANGE)
            ax1.annotate(f"{y_c:.1f} ms", (x_v, y_c), xytext=(0, -14), textcoords="offset points", ha="center", fontsize=9, color=C_BLUE)
    ax1.set_ylim(0.45, 25000)
    ax1.legend(loc="center right", bbox_to_anchor=(0.99, 0.60), frameon=False, fontsize=9.2)
    ax1.grid(True, which="major", alpha=0.2)

    # (b) Speedup
    ax2.plot(
        entities, spd_lookup, "s-", color=C_BLUE, linewidth=2.2, markersize=6.5,
        label=f"Lookup-only speedup ({spd_lookup[0]:.0f}× to {spd_lookup[-1]:.0f}×)"
    )
    ax2.plot(
        entities, spd_amort, "^-", color=C_TEAL, linewidth=2.0, markersize=6.5,
        label=f"Amortized incl. build ({spd_amort[0]:.0f}× to {spd_amort[-1]:.0f}×)"
    )
    for x_v, y_l, y_a, lbl in zip(entities, spd_lookup, spd_amort, inds_lbl):
        if lbl in ("1k", "2k", "4k", "8k"):
            ax2.annotate(f"{y_l:.0f}×", (x_v, y_l), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=9.5, color=C_BLUE, fontweight="bold")
            ax2.annotate(f"{y_a:.0f}×", (x_v, y_a), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=9.5, color=C_TEAL, fontweight="bold")
    ax2.set_xlabel("Entity Nodes (Individuals + Businesses)")
    ax2.set_ylabel("Speedup Factor (Naive / Clustered)")
    ax2.set_title("(b) Empirical Speedup vs. Scale")
    ax2.set_ylim(0, 980)
    ax2.legend(loc="center right", frameon=False, fontsize=9.5)
    ax2.grid(True, alpha=0.2)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    out = PLOTS_DIR / "m3_clustering_speedup.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_edge_collisions(tasks: dict):
    agg = tasks["sweep_modern"]["aggregated"]
    inds = [r["individuals_configured"] for r in agg]
    labels = [f"{i//1000}k" for i in inds]
    x = np.arange(len(labels))

    tx_att = np.array([r["tx_attempted_mean"] / 1e6 for r in agg])
    tx_surv = np.array([r["tx_surviving_mean"] / 1e6 for r in agg])
    coll_pct = np.array([r["tx_collision_rate_mean"] for r in agg])
    fraud_ratio_pct = np.array([r["fraud_ratio_surviving_mean"] * 100.0 for r in agg])
    fraud_loss_pct = np.array([r["fraud_loss_pct_mean"] for r in agg])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8))
    fig.suptitle(
        "Impact of nx.DiGraph Simple-Graph Semantics (Parallel Edge Overwrites)",
        fontsize=14.5,
        fontweight="bold",
        y=1.01,
    )

    # (a) Attempted vs Surviving tx edges
    w = 0.36
    ax1.bar(x - w / 2, tx_att, width=w, color=C_LIGHT_GREY, label="Yielded tx edges (before merge)")
    ax1.bar(x + w / 2, tx_surv, width=w, color=C_BLUE, label="Surviving nx.DiGraph tx edges")
    for i in range(len(x)):
        ax1.text(x[i] - w / 2 - 0.02, tx_att[i] + 0.16, f"{tx_att[i]:.2f}M", ha="center", va="bottom", fontsize=8.8, color=C_GREY)
        ax1.text(x[i] + w / 2 + 0.03, tx_surv[i] + 0.16, f"{tx_surv[i]:.2f}M\n(-{coll_pct[i]:.1f}%)", ha="center", va="bottom", fontsize=8.4, color=C_BLUE, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylim(0, 10.6)
    ax1.set_xlabel("Configured Individuals")
    ax1.set_ylabel("Transaction Edges (Millions)")
    ax1.set_title("(a) Parallel Transaction Edge Collisions")
    ax1.legend(loc="upper left", frameon=False, fontsize=9.2)
    ax1.grid(True, axis="y", alpha=0.2)

    # (b) Fraud ratio amplification + fraud edge overwrite loss
    ax2_twin = ax2.twinx()
    ax2_twin.spines["top"].set_visible(False)

    l1 = ax2.plot(x, fraud_ratio_pct, "o-", color=C_BLUE, linewidth=2.2, markersize=7, label="Realized fraud ratio (%)")
    l2 = ax2.axhline(0.05, color=C_GREY, linestyle="--", linewidth=1.4, label="Configured target (0.050%)")
    l3 = ax2_twin.plot(x, fraud_loss_pct, "s--", color=C_ORANGE, linewidth=2.0, markersize=6.5, label="Injected fraud edges overwritten (%)")

    for i in range(len(x)):
        ax2.annotate(f"{fraud_ratio_pct[i]:.3f}%", (x[i], fraud_ratio_pct[i]), xytext=(0, 10), textcoords="offset points", ha="center", fontsize=9, color=C_BLUE, fontweight="bold")
        ax2_twin.annotate(f"{fraud_loss_pct[i]:.1f}%", (x[i], fraud_loss_pct[i]), xytext=(0, -16), textcoords="offset points", ha="center", fontsize=9, color=C_ORANGE, fontweight="bold")

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels)
    ax2.set_ylim(0, 0.145)
    ax2_twin.set_ylim(0, 42)
    ax2.set_xlabel("Configured Individuals")
    ax2.set_ylabel("Surviving Fraud Edge Ratio (%)", color=C_BLUE)
    ax2_twin.set_ylabel("Fraud Edges Lost to Overwrites (%)", color=C_ORANGE)
    ax2.set_title("(b) Target vs. Realized Illicit Ratio & Fraud Loss")

    lines = l1 + [l2] + l3
    lbls = [l.get_label() for l in lines]
    ax2.legend(lines, lbls, loc="lower left", frameon=False, fontsize=8.8)
    ax2.grid(True, axis="y", alpha=0.2)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    out = PLOTS_DIR / "m3_edge_collisions.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_optimization_memory_amdahl() -> Path:
    """Slide 3 3-panel figure:
    (a) Measured bit-exact (SHA-256 identical) speedup waterfall (RUN-009, 8k)
    (b) Edge memory footprint: Python/nx.DiGraph vs. lossless 40 B struct (6.41M edges)
    (c) Parallel runtime ceiling via Amdahl's Law (P = 1..16 cores from opt_exact 92.3 s)
    """
    with open(OPT_BENCH_PATH, "r") as f:
        bench = json.load(f)

    up = bench["runs"]["upstream"]
    ex = bench["runs"]["opt_exact"]

    t_up = up["timings_s"]["total_cli_s"]
    t_ex = ex["timings_s"]["total_cli_s"]
    d_dead = up["timings_s"]["5c_dead_copy"] - ex["timings_s"]["5c_dead_copy"]
    d_logn = up["timings_s"]["4_background_tx"] - ex["timings_s"]["4_background_tx"]
    d_csv = up["timings_s"]["5b_export_csv_json"] - ex["timings_s"]["5b_export_csv_json"]
    edges = up["edges_in_graph"]

    fig, axes = plt.subplots(1, 3, figsize=(15.4, 4.7))

    # --- (a) Bit-Exact Speedup Waterfall ---
    ax = axes[0]
    labels = ["Upstream\n(8k)", "Guard\nDead Copy", "Fast\nLognormal", "Buffered\nCSV", "Bit-Exact\n(SHA-256=)"]
    x = np.arange(len(labels))
    # Heights & bottoms for waterfall
    b1 = t_up - d_dead
    b2 = b1 - d_logn
    b3 = b2 - d_csv
    bottoms = [0.0, b1, b2, b3, 0.0]
    heights = [t_up, d_dead, d_logn, d_csv, t_ex]
    colors = [C_GREY, C_TEAL, C_TEAL, C_TEAL, C_BLUE]

    bars = ax.bar(x, heights, bottom=bottoms, width=0.58, color=colors, edgecolor="white", linewidth=0.8)
    # Connector lines between waterfall steps
    connectors = [(0, 1, t_up), (1, 2, b1), (2, 3, b2), (3, 4, t_ex)]
    for i0, i1, y_c in connectors:
        ax.plot([x[i0] + 0.29, x[i1] - 0.29], [y_c, y_c], ":", color=C_LIGHT_GREY, lw=1.0)

    ax.text(0, t_up + 3.5, f"{t_up:.1f}s\n(1.00×)", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=C_GREY)
    ax.text(1, b1 + d_dead / 2, f"-{d_dead:.1f}s", ha="center", va="center", fontsize=8.8, fontweight="bold", color="white")
    ax.text(1, t_up + 3.5, "-3.0 GiB", ha="center", va="bottom", fontsize=8.4, color=C_TEAL, fontweight="bold")
    ax.text(2, b2 + d_logn / 2, f"-{d_logn:.1f}s", ha="center", va="center", fontsize=8.8, fontweight="bold", color="white")
    ax.text(3, b3 + d_csv / 2, f"-{d_csv:.1f}s", ha="center", va="center", fontsize=8.8, fontweight="bold", color="white")
    ax.text(4, t_ex + 3.5, f"{t_ex:.1f}s\n({t_up / t_ex:.2f}×)", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=C_BLUE)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.0)
    ax.set_ylim(0, 208)
    ax.set_ylabel("8k CLI Wall Time (s)", fontsize=11)
    ax.set_title("(a) Measured Bit-Exact Fixes (RUN-009)", fontsize=12, fontweight="bold", pad=8)
    ax.grid(True, axis="y", alpha=0.2)

    # --- (b) Memory Footprint: Python Heap vs. Contiguous Struct ---
    ax = axes[1]
    rss_up_gib = up["peak_rss_mib"] / 1024.0               # 7.88 GiB (8,066 MiB)
    rss_clean_gib = up["rss_before_5c_mib"] / 1024.0       # 4.45 GiB (4,553 MiB)
    heap_gib = 3320.0 / 1024.0                             # 3.24 GiB (RUN-005 tracemalloc steady)
    struct_hash_gib = (edges * 60.0) / (1024.0 ** 3)       # ~0.358 GiB (~60 B/edge w/ dedup map)
    struct_flat_gib = (edges * 40.0) / (1024.0 ** 3)       # ~0.239 GiB (40 B lossless struct)

    mem_labels = [
        "Upstream Peak\n(w/ dead copy)",
        "nx.DiGraph RSS\n(no dead copy)",
        "nx.DiGraph Heap\n(tracemalloc)",
        "40 B Struct +\nHash Dedup",
        "40 B Flat Struct\n(lossless μs)",
    ]
    mem_vals = [rss_up_gib, rss_clean_gib, heap_gib, struct_hash_gib, struct_flat_gib]
    mem_notes = [
        f"{rss_up_gib:.2f} GiB",
        f"{rss_clean_gib:.2f} GiB (744 B/e)",
        f"{heap_gib:.2f} GiB (543 B/e)",
        f"{struct_hash_gib * 1024:.0f} MiB (~12× less)",
        f"{struct_flat_gib * 1024:.0f} MiB (18.6× less)",
    ]
    mem_colors = [C_LIGHT_GREY, C_ORANGE, C_PURPLE, C_BLUE, C_TEAL]
    y_pos = np.arange(len(mem_labels))

    ax.barh(y_pos, mem_vals, height=0.58, color=mem_colors, edgecolor="white", linewidth=0.8)
    ax.invert_yaxis()
    for i, (val, note) in enumerate(zip(mem_vals, mem_notes)):
        c_txt = C_BLUE if i == 3 else (C_TEAL if i == 4 else C_GREY)
        fw = "bold" if i >= 3 else "normal"
        ax.text(val + 0.16, i, note, va="center", ha="left", fontsize=8.8, color=c_txt, fontweight=fw)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(mem_labels, fontsize=9.0)
    ax.set_xlim(0, 10.6)
    ax.set_xlabel("Memory for 6.41M Edges (GiB)", fontsize=11)
    ax.set_title("(b) Python Heap vs. 40 B Struct RAM", fontsize=12, fontweight="bold", pad=8)
    ax.grid(True, axis="x", alpha=0.2)

    # --- (c) Amdahl's Law Parallel Ceiling ---
    ax = axes[2]
    cores = np.array([1, 2, 4, 6, 8, 12, 16], dtype=float)
    f_serial_nx = 0.246   # 22.7 s / 92.29 s (init+cluster+AML 3.4s + DiGraph merge 13.2s + I/O 6.1s)
    f_sharded = 0.060     # 5.5 s / 92.29 s (init+cluster+AML 3.4s + file concat 2.1s)

    t_case_a = t_ex * (f_serial_nx + (1.0 - f_serial_nx) / cores)
    t_case_b = t_ex * (f_sharded + (1.0 - f_sharded) / cores)
    t_ideal = t_ex / cores

    ax.plot(cores, t_ideal, ":", color=C_LIGHT_GREY, lw=1.4, label="Ideal 1/P scaling")
    ax.plot(cores, t_case_a, "s-", color=C_ORANGE, lw=2.1, markersize=5.8, label="A: Serial nx.DiGraph merge (1−f=25%)")
    ax.plot(cores, t_case_b, "o-", color=C_BLUE, lw=2.2, markersize=6.0, label="B: src-sharded struct maps (1−f=6%)")

    # Asymptote for Case A
    t_a_inf = t_ex * f_serial_nx
    ax.axhline(t_a_inf, color=C_ORANGE, linestyle="--", lw=1.0, alpha=0.65)
    ax.text(16.2, t_a_inf - 1.4, f"A ceiling: {t_a_inf:.0f}s (4×)", ha="right", va="top", fontsize=8.3, color=C_ORANGE)

    # Vertical marker at P = 8 cores
    ax.axvline(8, color=C_GREY, linestyle=":", lw=1.1, alpha=0.7)
    t_a8 = t_ex * (f_serial_nx + (1.0 - f_serial_nx) / 8.0)
    t_b8 = t_ex * (f_sharded + (1.0 - f_sharded) / 8.0)
    ax.annotate(
        f"8c: {t_a8:.0f}s ({t_ex / t_a8:.1f}×)",
        xy=(8, t_a8), xytext=(9.2, t_a8 + 15),
        arrowprops=dict(arrowstyle="->", color=C_ORANGE, lw=1.1),
        fontsize=8.8, fontweight="bold", color=C_ORANGE,
    )
    ax.annotate(
        f"8c: {t_b8:.0f}s ({t_ex / t_b8:.1f}×)",
        xy=(8, t_b8), xytext=(9.2, 2.2),
        arrowprops=dict(arrowstyle="->", color=C_BLUE, lw=1.1),
        fontsize=8.8, fontweight="bold", color=C_BLUE,
    )

    ax.set_xticks([1, 2, 4, 8, 12, 16])
    ax.set_xlim(0.6, 16.6)
    ax.set_ylim(0, 106)
    ax.set_xlabel("CPU Cores (P) — No GIL, PRNG(seed, chunk)", fontsize=10.5)
    ax.set_ylabel("Projected 8k Runtime (s)", fontsize=11)
    ax.set_title("(c) Amdahl Parallel Ceiling (from 92.3s)", fontsize=12, fontweight="bold", pad=8)
    ax.legend(loc="upper right", frameon=False, fontsize=8.4)
    ax.grid(True, alpha=0.2)

    fig.tight_layout(w_pad=2.2)
    out = PLOTS_DIR / "m3_optimization_memory_amdahl.pdf"
    fig.savefig(out)
    plt.close(fig)
    return out


def main():
    setup_slide_style()
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_PATH, "r") as f:
        data = json.load(f)
    tasks = data["tasks"]

    outs = [
        plot_h2_scaling_comparison(tasks),
        plot_modern_stage_breakdown(tasks),
        plot_clustering_speedup(tasks),
        plot_edge_collisions(tasks),
    ]
    if OPT_BENCH_PATH.exists():
        outs.append(plot_optimization_memory_amdahl())
    for p in outs:
        print(f"Saved: {p} ({p.stat().st_size / 1024:.1f} KiB)")


if __name__ == "__main__":
    main()
