#!/usr/bin/env python3
"""
Generate a 16:9 widescreen 1x5 overview of Tide's 5 AML fraud typologies for slides
(`plots/slide_m2_patterns.pdf`) from outputs/baseline_li/ (seed 42, original code).

Does not modify experiments/m2_pattern_figure.py or plots/m2_patterns.pdf.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import networkx as nx
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "notebooks") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "notebooks"))

import analysis_utils as au  # noqa: E402


def infer_roles_and_edges(pat: dict) -> tuple[nx.DiGraph, dict[str, str], dict[tuple[str, str], bool]]:
    """Infer left-to-right column roles from transaction phases matching m2_pattern_figure.py."""
    typ = pat["pattern_type"]
    txs = sorted(pat["transactions"], key=lambda x: x["timestamp"])

    g = nx.DiGraph()
    edge_agg: dict[tuple[str, str], bool] = {}
    layering_dests: set[str] = set()
    layering_srcs: set[str] = set()
    deps = []
    wds = []
    transfers = []

    for idx, t in enumerate(txs):
        u, v = t["src"], t["dest"]
        tt = str(t["transaction_type"])
        # Note: baseline_li JSON does not include wrapper-only is_layering, so infer layering hops
        # from intermediate TRANSFER chains where helpful, or explicit is_layering if present.
        is_lay = bool(t.get("is_layering", False))
        g.add_edge(u, v)
        edge_agg[(u, v)] = edge_agg.get((u, v), False) or is_lay
        if is_lay:
            layering_srcs.add(u)
            layering_dests.add(v)
        if tt.endswith("DEPOSIT"):
            deps.append(t)
        elif tt.endswith("WITHDRAWAL"):
            wds.append(t)
        else:
            transfers.append(t)

    sources = {t["src"] for t in deps}
    core = {t["dest"] for t in deps} | {t["src"] for t in wds}
    if typ == "SynchronisedTransactions" and transfers:
        core.add(Counter(t["dest"] for t in transfers).most_common(1)[0][0])
    elif typ == "UTurnTransactions":
        sources = {txs[0]["src"]}
        core = {txs[-1]["dest"]}
    elif typ == "RapidFundMovement":
        sources = {t["dest"] for t in wds}
        core = {t["src"] for t in wds}

    # If wrapper is_layering flag wasn't written (raw baseline_li), detect intermediate relay accounts:
    if not layering_dests and typ in ("RepeatedOverseasTransfers", "RapidFundMovement", "FrontBusinessActivity", "UTurnTransactions"):
        for n in g.nodes():
            if n not in sources and n not in core and g.out_degree(n) > 0 and g.in_degree(n) > 0:
                layering_dests.add(n)

    role: dict[str, str] = {}
    for n in g.nodes():
        if n in sources:
            role[n] = "source"
        elif n in core:
            role[n] = "core"
        elif n in layering_dests:
            role[n] = "layer"
        else:
            role[n] = "dest"
    return g, role, edge_agg


def main() -> None:
    au.setup_slide_style()
    folder = REPO_ROOT / "outputs" / "baseline_li"
    if not (folder / "generated_patterns.json").exists():
        folder = REPO_ROOT / "outputs" / "m2" / "m2_e1_li"

    patterns = json.loads((folder / "generated_patterns.json").read_text())["patterns"]
    specs = [
        ("RepeatedOverseasTransfers", "Repeated Overseas"),
        ("RapidFundMovement", "Rapid Movement"),
        ("FrontBusinessActivity", "Front Business"),
        ("UTurnTransactions", "U-Turn"),
        ("SynchronisedTransactions", "Synchronised"),
    ]
    role_colors = {
        "source": au.C_PURPLE,
        "core": au.C_BLUE,
        "layer": au.C_YELLOW,
        "dest": au.C_TEAL,
    }
    role_x = {"source": 0.0, "core": 1.0, "layer": 2.0, "dest": 3.0}

    fig, axes = plt.subplots(1, 5, figsize=(14.6, 3.25))
    fig.subplots_adjust(left=0.015, right=0.985, top=0.82, bottom=0.14, wspace=0.12)

    for ax, (typ, short_name) in zip(axes, specs):
        pat = min((p for p in patterns if p["pattern_type"] == typ), key=lambda p: p["num_transactions"])
        g, role, edge_lay = infer_roles_and_edges(pat)

        pos: dict[str, tuple[float, float]] = {}
        active_cols = sorted({role_x[role[n]] for n in g.nodes()})
        col_remap = {old_x: idx / max(1, len(active_cols) - 1) * 3.0 for idx, old_x in enumerate(active_cols)}
        for rname, x_orig in role_x.items():
            members = sorted(n for n in g.nodes() if role[n] == rname)
            if not members:
                continue
            x = col_remap[x_orig]
            for i, n in enumerate(members):
                y = (i - (len(members) - 1) / 2.0) / max(1.0, len(members) - 1) * 1.6 if len(members) > 1 else 0.0
                pos[n] = (x, y)

        for rname, col in role_colors.items():
            ns = [n for n in g.nodes() if role[n] == rname]
            if ns:
                nx.draw_networkx_nodes(
                    g, pos, nodelist=ns, node_size=105, node_color=col,
                    edgecolors="white", linewidths=0.7, ax=ax,
                )

        lay_edges = [(u, v) for (u, v), flag in edge_lay.items() if flag or role.get(v) == "layer" or role.get(u) == "layer"]
        core_edges = [e for e in g.edges() if e not in lay_edges]
        if core_edges:
            nx.draw_networkx_edges(
                g, pos, edgelist=core_edges, edge_color="#666666",
                arrows=True, arrowsize=7.5, width=0.95, alpha=0.80,
                connectionstyle="arc3,rad=0.06", ax=ax,
            )
        if lay_edges:
            nx.draw_networkx_edges(
                g, pos, edgelist=lay_edges, edge_color=au.C_YELLOW,
                arrows=True, arrowsize=7.5, width=0.95, alpha=0.85,
                connectionstyle="arc3,rad=0.06", ax=ax,
            )

        span_h = pat.get("time_span_hours")
        span_str = f"{span_h / 24.0:.0f} d" if span_h and span_h >= 48 else f"{span_h:.1f} h" if span_h else ""
        ax.set_title(
            f"{short_name}\n({pat['num_transactions']} tx, {span_str})",
            fontsize=10.2,
            fontweight="bold",
            color="#191919",
            pad=5,
        )
        ax.set_xlim(-0.35, 3.35)
        ax.set_ylim(-1.05, 1.05)
        ax.axis("off")

    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=au.C_PURPLE, markersize=8, label="Source / Cash"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=au.C_BLUE, markersize=8, label="Core Account(s)"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=au.C_YELLOW, markersize=8, label="Layering Intermediaries"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=au.C_TEAL, markersize=8, label="Destinations / Return"),
    ]
    fig.legend(
        handles=handles, loc="lower center", ncol=4, frameon=False,
        fontsize=9.8, bbox_to_anchor=(0.5, 0.01),
    )

    out_path = REPO_ROOT / "plots" / "slide_m2_patterns.pdf"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path)
    print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
