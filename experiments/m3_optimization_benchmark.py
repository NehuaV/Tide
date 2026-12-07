"""
Non-destructive benchmark & equivalence verifier for Tide Optimizations #1-#4.

Upstream `tide/` and `main.py` are NEVER modified. All optimizations are applied
via isolated in-memory monkey-patches inside worker subprocesses so each mode
measures clean wall time, stage timings, and peak OS RSS independently.

Modes compared (all run with PYTHONHASHSEED=0 and identical config/seed):
  1. `upstream`  : Exact unmodified `main.py` pipeline (Steps 1-4 + homophily +
                   double-pass csv.DictWriter + unconditional dead graph copy).
  2. `opt_exact` : Bit-for-bit identical subset (#1 dead-copy guard + #3 fast
                   bit-exact lognormal sampling + #4 single-pass csv.writer).
                   Verifies 100% SHA-256 identity across ALL CSVs & patterns JSON.
  3. `opt_full`  : Full #1-#4 (adds #2 O(k) random.sample replacing the O(|V|^2)
                   per-fraudster shuffle(legit_accounts) in FraudsterBackground).
                   Verifies 100% SHA-256 identity of nodes & patterns JSON plus
                   full statistical equivalence across all transactions.

Usage:
  python experiments/m3_optimization_benchmark.py --individuals 1000 --seed 42
  python experiments/m3_optimization_benchmark.py --individuals 8000 --seed 42
"""

from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import psutil
from scipy import stats

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


# ---------------------------------------------------------------------------
# Helpers: Hashing & RSS Polling
# ---------------------------------------------------------------------------
def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_patterns_hash(path: Path) -> str:
    with open(path, "r") as f:
        data = json.load(f)
    payload = data.get("patterns", [])
    raw = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class RSSMonitor:
    """Poll process RSS in a background thread every `interval_s` seconds."""

    def __init__(self, pid: int, interval_s: float = 0.05):
        self.proc = psutil.Process(pid)
        self.interval_s = interval_s
        self.peak_rss_bytes = 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._sample()
        self._thread.start()

    def _sample(self) -> None:
        try:
            rss = self.proc.memory_info().rss
            if rss > self.peak_rss_bytes:
                self.peak_rss_bytes = rss
        except psutil.Error:
            pass

    def _run(self) -> None:
        while not self._stop.is_set():
            self._sample()
            time.sleep(self.interval_s)

    def stop(self) -> float:
        self._stop.set()
        self._thread.join(timeout=1.0)
        self._sample()
        return self.peak_rss_bytes / (1024 * 1024)  # MiB


# ---------------------------------------------------------------------------
# In-Memory Optimization Patches (Applied ONLY inside benchmark worker)
# ---------------------------------------------------------------------------
def apply_opt3_fast_lognormal() -> None:
    """
    Optimization #3: Zero-allocation bit-exact scalar lognormal sampler.

    Upstream `sample_lognormal_scalar` calls `sample_lognormal(..., size=1)[0]`,
    allocating 3 NumPy arrays + copying DEFAULT_DISTRIBUTIONS dict per transaction
    (~3.48M calls at 8k). Using `rng.lognormal(mu, sig)` scalar + Python
    min/max/round produces 100.00% bit-for-bit identical floats (~5x faster).
    """
    import tide.utils.amount_distributions as ad
    from tide.utils.random_instance import get_numpy_rng

    defaults = ad.DEFAULT_DISTRIBUTIONS
    default_pay = defaults["payment"]
    _min = min
    _max = max
    _round = round

    def fast_sample_lognormal_scalar(tx_type: str, config: dict | None = None) -> float:
        base = defaults.get(tx_type, default_pay)
        if config:
            mu = config["mu"] if "mu" in config else base["mu"]
            sigma = config["sigma"] if "sigma" in config else base["sigma"]
            lo = config["min"] if "min" in config else base["min"]
            hi = config["max"] if "max" in config else base["max"]
        else:
            mu = base["mu"]
            sigma = base["sigma"]
            lo = base["min"]
            hi = base["max"]
        val = get_numpy_rng().lognormal(mu, sigma)
        if val < lo:
            val = lo
        elif val > hi:
            val = hi
        return _round(val, 2)

    ad.sample_lognormal_scalar = fast_sample_lognormal_scalar

    # Update every already-imported background/utility module that did
    # `from ...utils.amount_distributions import sample_lognormal_scalar`
    import tide.patterns.background.fraudster_background as m_fb
    import tide.patterns.background.legitimate_burst as m_lb
    import tide.patterns.background.legitimate_cash_operations as m_lc
    import tide.patterns.background.legitimate_chains as m_lch
    import tide.patterns.background.legitimate_high_payments as m_lhp
    import tide.patterns.background.legitimate_high_risk_activity as m_lhr
    import tide.patterns.background.legitimate_periodic as m_lp
    import tide.patterns.background.legitimate_rapid_flow as m_lrf
    import tide.patterns.background.salary_payments as m_sp
    import tide.utils.amount_interleaving as m_ai

    for mod in (m_fb, m_lb, m_lc, m_lch, m_lhp, m_lhr, m_lp, m_lrf, m_sp, m_ai):
        if hasattr(mod, "sample_lognormal_scalar"):
            mod.sample_lognormal_scalar = fast_sample_lognormal_scalar


def apply_opt2_and_3_fraudster_background(replace_shuffle: bool) -> None:
    """
    Optimization #2 (when `replace_shuffle=True`) + batched #3 inside
    `FraudsterBackgroundTemporal._generate_transactions_stream`.

    - Batched #3: pre-draws `sample_lognormal("payment", size=n_for_acct)` once
      per fraudster account (232x faster & 100% bit-exact since nothing else in
      the loop touches `get_numpy_rng()`).
    - #2 (`replace_shuffle=True`): replaces O(|A_L|) full list `.copy()` +
      `random_instance.shuffle()` inside the per-fraudster loop with O(k)
      `random_instance.sample(legit_accounts, k)`, eliminating the O(|V|^2)
      asymptotic blowup while preserving the exact uniform-without-replacement
      counterpart distribution.
    """
    import tide.patterns.background.fraudster_background as m_fb
    from tide.datastructures.enums import TransactionType
    from tide.patterns.base import PatternInjector
    from tide.utils.amount_distributions import sample_lognormal
    from tide.utils.random_instance import random_instance

    def optimized_stream(self, entity_selection):
        fraudster_accounts = entity_selection.central_entities
        legit_accounts = entity_selection.peripheral_entities
        if not fraudster_accounts or not legit_accounts:
            return

        background_cfg = self.params.get("backgroundPatterns", {})
        random_payments_cfg = background_cfg.get("randomPayments", {})
        tx_rate = self.params.get("transaction_rates", {}).get(
            "per_account_per_day", 0.2
        )
        use_lognormal = random_payments_cfg.get("use_lognormal", False)
        dist_config = background_cfg.get("amount_distributions", {})
        payment_cfg = dist_config.get("payment", {})

        start_date: datetime.datetime = self.time_span["start_date"]
        end_date: datetime.datetime = self.time_span["end_date"]
        total_days = (end_date - start_date).days
        if total_days <= 0:
            total_days = 1

        pattern_injector = PatternInjector(self.graph_generator, self.params)
        budget = getattr(self, "tx_budget", None)
        tx_count = 0
        n_legit = len(legit_accounts)

        for fraudster_account_id, fraudster_entity_id in fraudster_accounts:
            expected_total_txs = int(tx_rate * total_days)
            if expected_total_txs == 0:
                expected_total_txs = random_instance.randint(1, 3)

            tx_dates = []
            for _ in range(expected_total_txs):
                random_day = random_instance.randint(0, total_days - 1)
                random_hour = random_instance.randint(8, 18)
                random_minute = random_instance.randint(0, 59)
                tx_dates.append(
                    start_date
                    + datetime.timedelta(
                        days=random_day, hours=random_hour, minutes=random_minute
                    )
                )
            tx_dates.sort()

            if replace_shuffle:
                if budget is not None:
                    rem = budget - tx_count
                    if rem <= 0:
                        return
                    n_for_acct = min(len(tx_dates), rem)
                else:
                    n_for_acct = len(tx_dates)

                if n_for_acct <= n_legit:
                    counterparts = random_instance.sample(legit_accounts, n_for_acct)
                else:
                    counterparts = []
                    while len(counterparts) < n_for_acct:
                        take = min(n_legit, n_for_acct - len(counterparts))
                        counterparts.extend(random_instance.sample(legit_accounts, take))

                if use_lognormal:
                    amounts = sample_lognormal("payment", size=n_for_acct, config=payment_cfg).tolist()
                else:
                    amounts = None

                for i in range(n_for_acct):
                    counterpart_account_id = counterparts[i][0]
                    amount = amounts[i] if use_lognormal else round(random_instance.uniform(10.0, 2000.0), 2)
                    if random_instance.random() < 0.5:
                        src_id, dest_id = fraudster_account_id, counterpart_account_id
                    else:
                        src_id, dest_id = counterpart_account_id, fraudster_account_id

                    tx_attrs = pattern_injector._create_transaction_edge(
                        src_id=src_id,
                        dest_id=dest_id,
                        timestamp=tx_dates[i],
                        amount=float(amount),
                        transaction_type=TransactionType.PAYMENT,
                        is_fraudulent=False,
                    )
                    tx_count += 1
                    yield (src_id, dest_id, tx_attrs)

                if budget is not None and tx_count >= budget:
                    return
            else:
                # Bit-exact mode: keep upstream shuffle, apply batched lognormal (#3)
                available_counterparts = legit_accounts.copy()
                random_instance.shuffle(available_counterparts)

                if budget is not None:
                    n_for_acct = min(len(tx_dates), max(0, budget - tx_count))
                else:
                    n_for_acct = len(tx_dates)

                if use_lognormal and n_for_acct > 0:
                    amounts = sample_lognormal("payment", size=n_for_acct, config=payment_cfg).tolist()
                else:
                    amounts = None

                for i, tx_date in enumerate(tx_dates):
                    if budget is not None and tx_count >= budget:
                        return
                    if not available_counterparts:
                        available_counterparts = legit_accounts.copy()
                        random_instance.shuffle(available_counterparts)
                    counterpart_account_id, _ = available_counterparts.pop()
                    amount = amounts[i] if use_lognormal else round(random_instance.uniform(10.0, 2000.0), 2)
                    if random_instance.random() < 0.5:
                        src_id, dest_id = fraudster_account_id, counterpart_account_id
                    else:
                        src_id, dest_id = counterpart_account_id, fraudster_account_id

                    tx_attrs = pattern_injector._create_transaction_edge(
                        src_id=src_id,
                        dest_id=dest_id,
                        timestamp=tx_date,
                        amount=float(amount),
                        transaction_type=TransactionType.PAYMENT,
                        is_fraudulent=False,
                    )
                    tx_count += 1
                    yield (src_id, dest_id, tx_attrs)

    m_fb.FraudsterBackgroundTemporal._generate_transactions_stream = optimized_stream


def fast_export_to_csv(
    graph,
    nodes_filepath: str = "nodes.csv",
    edges_filepath: str = "edges.csv",
    transactions_filepath: str = "generated_transactions.csv",
    institution_filter_country: str | None = None,
    remove_isolated_nodes: bool = False,
) -> None:
    """
    Optimization #4: Single-pass buffered csv.writer export.

    Eliminates:
      - Second full traversal of `graph.edges(data=True)` (writes edges & tx in one pass)
      - 12.8M intermediate dict copies (`{'src': src, 'dest': dest, **attrs}`)
      - 12.8M `csv.DictWriter.writerow` calls (154M `<genexpr>` + 228M `dict.get`)
    Produces 100.00% byte-for-byte identical CSVs to `tide/outputs/format.py`.
    """
    from tide.datastructures.attributes import (
        AccountAttributes,
        BusinessAttributes,
        EdgeAttributes,
        IndividualAttributes,
        InstitutionAttributes,
        NodeAttributes,
        OwnershipAttributes,
        TransactionAttributes,
    )
    from tide.datastructures.enums import EdgeType
    from tide.outputs.format import get_filtered_accounts

    filtered_accounts = (
        get_filtered_accounts(graph, institution_filter_country)
        if institution_filter_country
        else None
    )
    track_nodes = bool(institution_filter_country or remove_isolated_nodes)
    nodes_with_edges: set[str] | None = set() if track_nodes else None

    # Exact column ordering from tide/outputs/format.py:82-90
    edge_fieldnames = (
        ["src", "dest"]
        + [f.name for f in EdgeAttributes.__dataclass_fields__.values()]
        + [f.name for f in TransactionAttributes.__dataclass_fields__.values()]
        + [f.name for f in OwnershipAttributes.__dataclass_fields__.values()]
    )
    edge_fieldnames = sorted(list(set(edge_fieldnames) - {"edge_type"}))
    edge_fieldnames = ["src", "dest", "edge_type"] + [
        fn for fn in edge_fieldnames if fn not in ["src", "dest", "edge_type"]
    ]
    extra_keys = tuple(edge_fieldnames[3:])
    # Verify exact known column order so we can serialize each row ONCE and
    # write identical pre-formatted CSV lines to both edges & transactions files.
    expected_extra = (
        "amount",
        "currency",
        "is_fraudulent",
        "ownership_percentage",
        "ownership_start_date",
        "time_since_previous_transaction",
        "timestamp",
        "transaction_type",
    )
    assert extra_keys == expected_extra, f"Unexpected edge columns: {edge_fieldnames}"

    tx_enum = EdgeType.TRANSACTION
    edge_type_cls = EdgeType
    et_str_cache = {e: e.value for e in EdgeType}
    from tide.datastructures.enums import TransactionType
    tt_str_cache = {t: str(t) for t in TransactionType}
    bool_str = {True: "True", False: "False", None: ""}
    chunk_size = 50000

    with (
        open(edges_filepath, "w", newline="", buffering=1 << 22) as f_edges,
        open(transactions_filepath, "w", newline="", buffering=1 << 22) as f_tx,
    ):
        header_line = ",".join(edge_fieldnames) + "\r\n"
        f_edges.write(header_line)
        f_tx.write(header_line)

        e_buf: list[str] = []
        t_buf: list[str] = []
        e_append = e_buf.append
        t_append = t_buf.append

        for src, dest, attrs in graph.edges(data=True):
            if filtered_accounts is not None:
                if src not in filtered_accounts and dest not in filtered_accounts:
                    continue
            if nodes_with_edges is not None:
                nodes_with_edges.add(src)
                nodes_with_edges.add(dest)

            g = attrs.get
            et = g("edge_type")
            if et == tx_enum:
                # Fast path for the 99.6% of edges that are transactions:
                # format ONCE, write to both edges.csv and transactions.csv!
                # Note: When a transaction overwrites an ownership edge in nx.DiGraph,
                # NetworkX preserves ownership_percentage/ownership_start_date in attrs.
                amt = g("amount")
                cur = g("currency")
                fr = bool_str[g("is_fraudulent")]
                op = g("ownership_percentage")
                osd = g("ownership_start_date")
                tsp = g("time_since_previous_transaction")
                if tsp is None:
                    tsp_s = ""
                else:
                    tsp_s = str(tsp)
                    if "," in tsp_s:
                        tsp_s = f'"{tsp_s}"'
                ts = g("timestamp")
                tt = g("transaction_type")
                tt_s = tt_str_cache.get(tt, "" if tt is None else str(tt))
                line = (
                    f"{src},{dest},transaction,"
                    f"{'' if amt is None else amt},"
                    f"{'' if cur is None else cur},"
                    f"{fr},"
                    f"{'' if op is None else op},"
                    f"{'' if osd is None else osd},"
                    f"{tsp_s},"
                    f"{'' if ts is None else ts},"
                    f"{tt_s}\r\n"
                )
                e_append(line)
                t_append(line)
            else:
                et_val = et_str_cache.get(et, "" if et is None else str(et))
                amt = g("amount")
                cur = g("currency")
                fr = bool_str[g("is_fraudulent")]
                op = g("ownership_percentage")
                osd = g("ownership_start_date")
                line = (
                    f"{src},{dest},{et_val},"
                    f"{'' if amt is None else amt},"
                    f"{'' if cur is None else cur},"
                    f"{fr},"
                    f"{'' if op is None else op},"
                    f"{'' if osd is None else osd},,,\r\n"
                )
                e_append(line)

            if len(e_buf) >= chunk_size:
                f_edges.write("".join(e_buf))
                e_buf.clear()
                if t_buf:
                    f_tx.write("".join(t_buf))
                    t_buf.clear()

        if e_buf:
            f_edges.write("".join(e_buf))
        if t_buf:
            f_tx.write("".join(t_buf))

    # Exact node column ordering from tide/outputs/format.py:137-143
    node_fieldnames = (
        ["node_id"]
        + [f.name for f in NodeAttributes.__dataclass_fields__.values()]
        + [f.name for f in AccountAttributes.__dataclass_fields__.values()]
        + [f.name for f in IndividualAttributes.__dataclass_fields__.values()]
        + [f.name for f in BusinessAttributes.__dataclass_fields__.values()]
        + [f.name for f in InstitutionAttributes.__dataclass_fields__.values()]
    )
    node_fieldnames = sorted(list(set(node_fieldnames)))
    node_id_pos = node_fieldnames.index("node_id")

    with open(nodes_filepath, "w", newline="", buffering=1 << 20) as f_nodes:
        w_nodes = csv.writer(f_nodes)
        w_nodes.writerow(node_fieldnames)
        n_buf: list[list] = []
        for node_id, attrs in graph.nodes(data=True):
            if nodes_with_edges is not None and node_id not in nodes_with_edges:
                continue
            g = attrs.get
            row = [g(k) for k in node_fieldnames]
            if row[node_id_pos] is None:
                row[node_id_pos] = node_id
            n_buf.append(row)
            if len(n_buf) >= chunk_size:
                w_nodes.writerows(n_buf)
                n_buf.clear()
        if n_buf:
            w_nodes.writerows(n_buf)


# ---------------------------------------------------------------------------
# Worker Subprocess Entrypoint
# ---------------------------------------------------------------------------
def run_worker(mode: str, individuals: int, seed: int, out_dir: Path) -> dict[str, Any]:
    import networkx as nx
    import yaml
    from main import (
        compute_edge_label_homophily,
        compute_homophily,
        filter_by_institution_country,
        filter_transactions_only,
        load_configurations,
    )
    from tide.graph_generator import GraphGenerator
    from tide.outputs import export_to_csv as upstream_export_to_csv

    out_dir.mkdir(parents=True, exist_ok=True)
    rss_mon = RSSMonitor(os.getpid(), interval_s=0.05)
    rss_mon.start()

    # Load configs identically to main.py
    params = load_configurations(str(REPO_ROOT / "configs" / "graph.yaml"))
    params["random_seed"] = seed
    params["graph_scale"]["individuals"] = individuals
    # Proportional fraud patterns matching RUN-004 (180 at 8k -> 22 at 1k, 90 at 4k)
    params["pattern_frequency"]["num_illicit_patterns"] = max(
        1, int(round(180 * individuals / 8000))
    )
    params["time_span"]["start_date"] = datetime.datetime.fromisoformat(
        params["time_span"]["start_date"]
    )
    params["time_span"]["end_date"] = datetime.datetime.fromisoformat(
        params["time_span"]["end_date"]
    )

    with open(REPO_ROOT / "configs" / "output.yaml", "r") as f:
        output_config = yaml.safe_load(f)

    # Apply requested optimization patches in memory ONLY
    if mode == "opt_exact":
        apply_opt3_fast_lognormal()
        apply_opt2_and_3_fraudster_background(replace_shuffle=False)
        export_fn = fast_export_to_csv
        guard_dead_copy = True
    elif mode == "opt_full":
        apply_opt3_fast_lognormal()
        apply_opt2_and_3_fraudster_background(replace_shuffle=True)
        export_fn = fast_export_to_csv
        guard_dead_copy = True
    elif mode == "upstream":
        export_fn = upstream_export_to_csv
        guard_dead_copy = False
    else:
        raise ValueError(f"Unknown mode: {mode}")

    t_start = time.perf_counter()

    # Stage 1-4: Graph generation
    gen = GraphGenerator(params=params)
    t0 = time.perf_counter()
    gen.initialize_entities()
    t_1a = time.perf_counter() - t0

    t0 = time.perf_counter()
    gen.build_entity_clusters()
    t_1b = time.perf_counter() - t0

    t0 = time.perf_counter()
    fraud_edge_count = gen.inject_aml_patterns() or 0
    t_23 = time.perf_counter() - t0

    t0 = time.perf_counter()
    target_fraud_ratio = params.get("target_fraud_ratio")
    if target_fraud_ratio and target_fraud_ratio > 0 and fraud_edge_count > 0:
        max_bg = max(0, int(fraud_edge_count / target_fraud_ratio) - fraud_edge_count)
        gen.simulate_background_activity(target_transaction_count=max_bg)
    else:
        gen.simulate_background_activity()
    t_4 = time.perf_counter() - t0

    graph = gen.graph

    # Stage 5a: Homophily (identical to main.py:355-356)
    t0 = time.perf_counter()
    homophily = compute_homophily(graph)
    edge_h = compute_edge_label_homophily(graph)
    t_5a = time.perf_counter() - t0

    # Stage 5b: CSV + JSON export (identical to main.py:378-405)
    nodes_fp = out_dir / "generated_nodes.csv"
    edges_fp = out_dir / "generated_edges.csv"
    tx_fp = out_dir / "generated_transactions.csv"
    pat_fp = out_dir / "generated_patterns.json"

    t0 = time.perf_counter()
    export_fn(
        graph=graph,
        nodes_filepath=str(nodes_fp),
        edges_filepath=str(edges_fp),
        transactions_filepath=str(tx_fp),
        institution_filter_country=params.get("institution_filter_country"),
        remove_isolated_nodes=output_config.get("RemoveIsolatedNodes", True),
    )
    patterns_data = {
        "metadata": {
            "generation_timestamp": datetime.datetime.now().isoformat(),
            "total_patterns": len(gen.injected_patterns),
            "graph_nodes": gen.num_of_nodes(),
            "graph_edges": gen.num_of_edges(),
            "config_file": "configs/graph.yaml",
            "output_directory": str(out_dir),
        },
        "patterns": gen.injected_patterns,
    }
    with open(pat_fp, "w") as f:
        json.dump(patterns_data, f, indent=2, default=str)
    t_5b = time.perf_counter() - t0

    rss_before_dead_copy = psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)

    # Stage 5c: main.py:410-423 dead graph copy (guarded in #1!)
    t0 = time.perf_counter()
    need_extra_exports = output_config.get("GraphML", False) or output_config.get("Gpickle", False)
    if (not guard_dead_copy) or need_extra_exports:
        transactions_only = output_config.get("TransactionsOnly", False)
        graph_for_exports = filter_transactions_only(graph) if transactions_only else graph
        inst_country = params.get("institution_filter_country")
        if inst_country:
            graph_for_exports = filter_by_institution_country(graph_for_exports, inst_country)
        elif output_config.get("RemoveIsolatedNodes", True):
            isolated = list(nx.isolates(graph_for_exports))
            if isolated:
                graph_for_exports = graph_for_exports.copy()
                graph_for_exports.remove_nodes_from(isolated)
    t_5c = time.perf_counter() - t0

    total_wall = time.perf_counter() - t_start
    peak_rss_mib = rss_mon.stop()

    result = {
        "mode": mode,
        "individuals": individuals,
        "seed": seed,
        "nodes_in_graph": graph.number_of_nodes(),
        "edges_in_graph": graph.number_of_edges(),
        "fraud_edges_yielded": fraud_edge_count,
        "timings_s": {
            "1a_init_entities": round(t_1a, 3),
            "1b_build_clusters": round(t_1b, 3),
            "2_3_inject_fraud": round(t_23, 3),
            "4_background_tx": round(t_4, 3),
            "5a_homophily": round(t_5a, 3),
            "5b_export_csv_json": round(t_5b, 3),
            "5c_dead_copy": round(t_5c, 3),
            "total_cli_s": round(total_wall, 3),
        },
        "rss_before_5c_mib": round(rss_before_dead_copy, 2),
        "peak_rss_mib": round(peak_rss_mib, 2),
        "homophily": {
            "edge_homophily": round(homophily["edge_homophily"], 6),
            "fraud_homophily": round(homophily["fraud_homophily"], 6),
            "fraud_node_ratio": round(homophily["fraud_node_ratio"], 6),
            "fraud_edge_ratio": round(homophily["fraud_edge_ratio"], 6),
            "edge_label_class_1": round(edge_h.get("homophily_class_1", 0.0), 6),
        },
        "hashes": {
            "generated_nodes.csv": sha256_file(nodes_fp),
            "generated_edges.csv": sha256_file(edges_fp),
            "generated_transactions.csv": sha256_file(tx_fp),
            "generated_patterns.json_canonical": canonical_patterns_hash(pat_fp),
        },
    }
    return result


# ---------------------------------------------------------------------------
# Statistical & Structural Verification Between Output Directories
# ---------------------------------------------------------------------------
def verify_statistical_equivalence(dir_base: Path, dir_opt: Path) -> dict[str, Any]:
    tx_b = pd.read_csv(
        dir_base / "generated_transactions.csv",
        usecols=["src", "dest", "amount", "is_fraudulent", "transaction_type"],
        dtype={"transaction_type": "category", "is_fraudulent": "bool"},
        low_memory=False,
    )
    tx_o = pd.read_csv(
        dir_opt / "generated_transactions.csv",
        usecols=["src", "dest", "amount", "is_fraudulent", "transaction_type"],
        dtype={"transaction_type": "category", "is_fraudulent": "bool"},
        low_memory=False,
    )

    # Exact fraud-edge comparison
    fb = tx_b.loc[tx_b["is_fraudulent"]]
    fo = tx_o.loc[tx_o["is_fraudulent"]]

    # Per-type share & median comparison
    type_cmp = {}
    tb_clean = tx_b["transaction_type"].astype(str).str.replace("TransactionType.", "", regex=False)
    to_clean = tx_o["transaction_type"].astype(str).str.replace("TransactionType.", "", regex=False)
    for t in ["PAYMENT", "TRANSFER", "DEPOSIT", "WITHDRAWAL"]:
        mb = tb_clean == t
        mo = to_clean == t
        type_cmp[t] = {
            "base_share_pct": round(float(mb.mean() * 100), 3),
            "opt_share_pct": round(float(mo.mean() * 100), 3),
            "base_median": round(float(tx_b.loc[mb, "amount"].median()), 2),
            "opt_median": round(float(tx_o.loc[mo, "amount"].median()), 2),
            "base_mean": round(float(tx_b.loc[mb, "amount"].mean()), 2),
            "opt_mean": round(float(tx_o.loc[mo, "amount"].mean()), 2),
        }

    # Two-sample KS test on amounts (all tx + fraud tx) & active-node total degrees
    ks_all = stats.ks_2samp(tx_b["amount"].values, tx_o["amount"].values)
    ks_fraud = stats.ks_2samp(fb["amount"].values, fo["amount"].values)

    def _deg(df: pd.DataFrame) -> np.ndarray:
        o = df["src"].value_counts()
        i = df["dest"].value_counts()
        idx = o.index.union(i.index)
        return (o.reindex(idx, fill_value=0) + i.reindex(idx, fill_value=0)).values

    deg_b = _deg(tx_b)
    deg_o = _deg(tx_o)
    ks_deg = stats.ks_2samp(deg_b, deg_o)

    return {
        "tx_count_base": int(len(tx_b)),
        "tx_count_opt": int(len(tx_o)),
        "tx_count_rel_diff_pct": round((len(tx_o) - len(tx_b)) / len(tx_b) * 100.0, 4),
        "fraud_tx_base": int(len(fb)),
        "fraud_tx_opt": int(len(fo)),
        "fraud_tx_rel_diff_pct": round((len(fo) - len(fb)) / len(fb) * 100.0, 4),
        "il_ratio_base_pct": round(len(fb) / len(tx_b) * 100.0, 4),
        "il_ratio_opt_pct": round(len(fo) / len(tx_o) * 100.0, 4),
        "amount_median_base": round(float(tx_b["amount"].median()), 2),
        "amount_median_opt": round(float(tx_o["amount"].median()), 2),
        "amount_mean_base": round(float(tx_b["amount"].mean()), 2),
        "amount_mean_opt": round(float(tx_o["amount"].mean()), 2),
        "fraud_amount_median_base": round(float(fb["amount"].median()), 2),
        "fraud_amount_median_opt": round(float(fo["amount"].median()), 2),
        "degree_mean_base": round(float(deg_b.mean()), 2),
        "degree_mean_opt": round(float(deg_o.mean()), 2),
        "degree_median_base": round(float(np.median(deg_b)), 1),
        "degree_median_opt": round(float(np.median(deg_o)), 1),
        "ks_all_amounts": {"stat": round(float(ks_all.statistic), 6), "pvalue": float(ks_all.pvalue)},
        "ks_fraud_amounts": {"stat": round(float(ks_fraud.statistic), 6), "pvalue": float(ks_fraud.pvalue)},
        "ks_node_degrees": {"stat": round(float(ks_deg.statistic), 6), "pvalue": float(ks_deg.pvalue)},
        "per_type": type_cmp,
    }


# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark Tide optimizations #1-#4")
    parser.add_argument("--individuals", type=int, default=8000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--worker-mode", type=str, default=None, help="Internal subprocess flag")
    parser.add_argument("--out-dir", type=str, default=None)
    parser.add_argument("--save-json", type=str, default=None)
    args = parser.parse_args()

    if args.worker_mode is not None:
        res = run_worker(args.worker_mode, args.individuals, args.seed, Path(args.out_dir))
        print("RESULT_JSON:" + json.dumps(res))
        return

    base_tmp = Path(f"/tmp/tide_opt_bench_{args.individuals}_s{args.seed}")
    modes = ["upstream", "opt_exact", "opt_full"]
    results: dict[str, Any] = {}

    env = os.environ.copy()
    env["PYTHONHASHSEED"] = "0"

    for mode in modes:
        mode_dir = base_tmp / mode
        print(f"\n>>> Running mode='{mode}' (individuals={args.individuals}, seed={args.seed})...", flush=True)
        cmd = [
            sys.executable,
            str(Path(__file__).resolve()),
            "--worker-mode",
            mode,
            "--individuals",
            str(args.individuals),
            "--seed",
            str(args.seed),
            "--out-dir",
            str(mode_dir),
        ]
        proc = subprocess.run(cmd, env=env, capture_output=True, text=True, check=True)
        payload = None
        for line in proc.stdout.splitlines():
            if line.startswith("RESULT_JSON:"):
                payload = json.loads(line[len("RESULT_JSON:"):])
        if payload is None:
            raise RuntimeError(f"Worker '{mode}' produced no RESULT_JSON:\n{proc.stderr}")
        results[mode] = payload
        t = payload["timings_s"]
        print(
            f"    total={t['total_cli_s']:.2f}s "
            f"(bg={t['4_background_tx']:.2f}s, hom={t['5a_homophily']:.2f}s, "
            f"exp={t['5b_export_csv_json']:.2f}s, copy={t['5c_dead_copy']:.2f}s) | "
            f"peak_rss={payload['peak_rss_mib']:.1f} MiB",
            flush=True,
        )

    # Hash comparison
    h_up = results["upstream"]["hashes"]
    hash_checks = {}
    for m in ("opt_exact", "opt_full"):
        hm = results[m]["hashes"]
        hash_checks[m] = {k: (hm[k] == h_up[k]) for k in h_up}

    # Statistical equivalence for opt_full vs upstream
    print("\n>>> Running statistical equivalence check (opt_full vs upstream)...", flush=True)
    stat_cmp = verify_statistical_equivalence(base_tmp / "upstream", base_tmp / "opt_full")

    summary = {
        "individuals": args.individuals,
        "seed": args.seed,
        "runs": results,
        "hash_identity_vs_upstream": hash_checks,
        "opt_full_statistical_equivalence": stat_cmp,
    }

    t_up = results["upstream"]["timings_s"]["total_cli_s"]
    r_up = results["upstream"]["peak_rss_mib"]
    print("\n================ OPTIMIZATION BENCHMARK SUMMARY ================")
    for m in modes:
        t_m = results[m]["timings_s"]
        r_m = results[m]["peak_rss_mib"]
        sp = t_up / t_m["total_cli_s"]
        ram_red = (1.0 - r_m / r_up) * 100.0
        print(
            f"{m:10s} | Total: {t_m['total_cli_s']:6.2f}s ({sp:4.2f}x) | "
            f"BG: {t_m['4_background_tx']:6.2f}s | Export: {t_m['5b_export_csv_json']:5.2f}s | "
            f"Copy: {t_m['5c_dead_copy']:5.2f}s | Peak RSS: {r_m:7.1f} MiB ({ram_red:+5.1f}%)"
        )
    print("\nSHA-256 Bit-for-Bit Identity vs. Upstream:")
    for m, chk in hash_checks.items():
        print(f"  {m:10s}: {chk}")
    print("\nStatistical Equivalence (opt_full vs. upstream):")
    print(json.dumps(stat_cmp, indent=2))

    if args.save_json:
        Path(args.save_json).parent.mkdir(parents=True, exist_ok=True)
        with open(args.save_json, "w") as f:
            json.dump(summary, f, indent=2)
        print(f"\nSaved full JSON summary to {args.save_json}")


if __name__ == "__main__":
    main()
