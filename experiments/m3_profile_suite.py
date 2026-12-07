#!/usr/bin/env python3
"""
Member 3 Non-Invasive Profiling & Evaluation Suite for Tide.

Runs every benchmark point in a fresh isolated Python subprocess so CPython
memory arenas never contaminate RSS measurements across scales or repetitions.
Does NOT modify any files under `tide/` or `configs/`.

Subcommands:
  --task check-repro        H4+ determinism & reset_faker_seed() audit
  --task bench-clustering   O(1) cluster lookup vs O(|V|) naive scan micro-benchmark
  --task profile-deep       tracemalloc per-stage heap peaks + cProfile top hotspots
  --task sweep-h2           Paper Table 23-24 replication sweep (Test-1k..Test-12k x 3)
  --task sweep-modern       Controlled configs/graph.yaml stage-timed sweep (1k..8k x 3)
"""

from __future__ import annotations

import argparse
import cProfile
import datetime
import hashlib
import io
import json
import logging
import os
import pstats
import subprocess
import sys
import tempfile
import threading
import time
import tracemalloc
from pathlib import Path
from typing import Any

import numpy as np
import psutil
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "experiments"))

RESULTS_PATH = REPO_ROOT / "docs" / "project3" / "profiling_results.json"


def to_native(obj: Any) -> Any:
    """Recursively convert NumPy/Path objects to JSON-serializable native Python types."""
    if isinstance(obj, dict):
        return {str(k): to_native(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_native(v) for v in obj]
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj)
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return [to_native(v) for v in obj.tolist()]
    if isinstance(obj, Path):
        return str(obj)
    return obj


def load_results_json() -> dict[str, Any]:
    if RESULTS_PATH.exists():
        with open(RESULTS_PATH, "r") as f:
            return json.load(f)
    return {"metadata": {}, "tasks": {}}


def save_results_json(data: dict[str, Any]) -> None:
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    data["metadata"] = {
        "updated_at": datetime.datetime.now().isoformat(),
        "repo_root": str(REPO_ROOT),
        "python_version": sys.version.split()[0],
        "cpu_count_logical": os.cpu_count(),
        "total_ram_gib": round(psutil.virtual_memory().total / (1024 ** 3), 2),
    }
    tmp_path = RESULTS_PATH.with_suffix(".json.tmp")
    with open(tmp_path, "w") as f:
        json.dump(to_native(data), f, indent=2)
    os.replace(tmp_path, RESULTS_PATH)


def fit_power_law_and_corr(x_vals: list[float], y_vals: list[float]) -> dict[str, Any]:
    """OLS log-log fit y = c * x^alpha, R^2, and Pearson r + p-value."""
    from scipy.stats import pearsonr

    x = np.asarray(x_vals, dtype=float)
    y = np.asarray(y_vals, dtype=float)
    mask = (x > 0) & (y > 0)
    x, y = x[mask], y[mask]
    if len(x) < 2:
        return {}
    log_x = np.log(x)
    log_y = np.log(y)
    alpha, log_c = np.polyfit(log_x, log_y, 1)
    c = float(np.exp(log_c))
    pred_log_y = log_c + alpha * log_x
    ss_res = float(np.sum((log_y - pred_log_y) ** 2))
    ss_tot = float(np.sum((log_y - np.mean(log_y)) ** 2))
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
    r, p_val = pearsonr(x, y)
    return {
        "alpha": float(alpha),
        "c": float(c),
        "log_log_r2": float(r2),
        "pearson_r": float(r),
        "pearson_p": float(p_val),
    }


def run_isolated_worker(spec: dict[str, Any]) -> dict[str, Any]:
    """Spawn a fresh Python subprocess for one benchmark run and poll RSS every 25 ms."""
    with tempfile.TemporaryDirectory() as tmpdir:
        spec_path = os.path.join(tmpdir, "spec.json")
        out_path = os.path.join(tmpdir, "out.json")
        with open(spec_path, "w") as f:
            json.dump(spec, f)

        cmd = [
            sys.executable,
            str(Path(__file__).resolve()),
            "--worker-json",
            spec_path,
            out_path,
        ]
        t0 = time.perf_counter()
        proc = subprocess.Popen(
            cmd,
            cwd=str(REPO_ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        p = psutil.Process(proc.pid)
        parent_peak_rss = 0
        samples = 0
        while proc.poll() is None:
            try:
                rss = p.memory_info().rss
                if rss > parent_peak_rss:
                    parent_peak_rss = rss
                samples += 1
            except psutil.Error:
                pass
            time.sleep(0.025)
        stdout, stderr = proc.communicate()
        wall_total = time.perf_counter() - t0
        if proc.returncode != 0:
            raise RuntimeError(
                f"Worker failed (rc={proc.returncode}) for spec={spec}:\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}"
            )
        with open(out_path, "r") as f:
            res = json.load(f)
        res["parent_wall_time_s"] = wall_total
        res["parent_peak_rss_mib"] = parent_peak_rss / (1024 * 1024)
        res["parent_peak_rss_mb_si"] = parent_peak_rss / 1_000_000
        res["parent_rss_samples"] = samples
        return res


# ---------------------------------------------------------------------------
# Worker implementations (execute inside fresh isolated subprocess)
# ---------------------------------------------------------------------------
class _RSSPoller:
    def __init__(self, interval_s: float = 0.025):
        self.interval_s = interval_s
        self.proc = psutil.Process()
        self.peak_bytes = self.proc.memory_info().rss
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.is_set():
            try:
                rss = self.proc.memory_info().rss
                if rss > self.peak_bytes:
                    self.peak_bytes = rss
            except psutil.Error:
                break
            time.sleep(self.interval_s)

    def start(self):
        self._thread.start()

    def stop(self) -> float:
        self._stop.set()
        self._thread.join()
        return self.peak_bytes / (1024 * 1024)


def _prepare_modern_params(individuals: int, seed: int) -> dict[str, Any]:
    from main import load_configurations

    params = load_configurations(str(REPO_ROOT / "configs" / "graph.yaml"))
    params["graph_scale"]["individuals"] = int(individuals)
    params["pattern_frequency"]["num_illicit_patterns"] = max(
        1, round(individuals * 180 / 8000)
    )
    params["random_seed"] = int(seed)
    params["time_span"]["start_date"] = datetime.datetime.fromisoformat(
        params["time_span"]["start_date"]
    )
    params["time_span"]["end_date"] = datetime.datetime.fromisoformat(
        params["time_span"]["end_date"]
    )
    return params


def _instrument_generator(gen) -> dict[str, Any]:
    """Attach non-invasive stage timers, RSS trackers, and edge-yield counters onto `gen`."""
    proc = psutil.Process()
    records: dict[str, Any] = {
        "stages": {},
        "bg_yielded_by_pattern": {},
        "bg_yielded_total": 0,
        "fraud_edges_yielded": 0,
    }

    def wrap_stage(attr_name: str, stage_key: str):
        orig_fn = getattr(gen, attr_name)

        def wrapped(*args, **kwargs):
            rss_before = proc.memory_info().rss / (1024 * 1024)
            t0 = time.perf_counter()
            ret = orig_fn(*args, **kwargs)
            dt = time.perf_counter() - t0
            rss_after = proc.memory_info().rss / (1024 * 1024)
            records["stages"][stage_key] = {
                "time_s": dt,
                "rss_before_mib": rss_before,
                "rss_after_mib": rss_after,
                "rss_delta_mib": rss_after - rss_before,
            }
            if stage_key == "2_3_inject_fraud" and ret is not None:
                records["fraud_edges_yielded"] = int(ret)
            return ret

        setattr(gen, attr_name, wrapped)

    wrap_stage("initialize_entities", "1a_init_entities")
    wrap_stage("build_entity_clusters", "1b_build_clusters")
    wrap_stage("inject_aml_patterns", "2_3_inject_fraud")
    wrap_stage("simulate_background_activity", "4_background_tx")

    # Wrap background pattern generators to count exact yielded edges
    for pname, pinst in gen.background_pattern_manager.patterns.items():
        orig_gen_fn = pinst.inject_pattern_generator

        def make_wrapped_bg(name: str, fn):
            def wrapped_bg(*args, **kwargs):
                count = 0
                for item in fn(*args, **kwargs):
                    count += 1
                    yield item
                records["bg_yielded_by_pattern"][name] = count
                records["bg_yielded_total"] += count

            return wrapped_bg

        pinst.inject_pattern_generator = make_wrapped_bg(pname, orig_gen_fn)

    return records


def _worker_run_h2(spec: dict[str, Any]) -> dict[str, Any]:
    from h2_scalability import create_h2_config
    from tide.datastructures.enums import EdgeType, NodeType
    from tide.graph_generator import GraphGenerator
    from tide.outputs import export_to_csv

    logging.disable(logging.INFO)
    scale_type = spec["scale_type"]
    seed = int(spec["seed"])
    cfg = create_h2_config(scale_type)
    cfg.pop("_metadata", None)
    cfg["random_seed"] = seed
    cfg["time_span"]["start_date"] = datetime.datetime.fromisoformat(
        cfg["time_span"]["start_date"]
    )
    cfg["time_span"]["end_date"] = datetime.datetime.fromisoformat(
        cfg["time_span"]["end_date"]
    )

    proc = psutil.Process()
    rss_baseline_mib = proc.memory_info().rss / (1024 * 1024)

    gen_poller = _RSSPoller(0.025)
    gen_poller.start()
    t_gen0 = time.perf_counter()
    gen = GraphGenerator(params=cfg)
    inst_records = _instrument_generator(gen)
    graph = gen.generate_graph()
    gen_wall_time_s = time.perf_counter() - t_gen0
    gen_peak_rss_mib = gen_poller.stop()

    nodes_count = graph.number_of_nodes()
    account_nodes_count = sum(
        1 for _, d in graph.nodes(data=True) if d.get("node_type") == NodeType.ACCOUNT
    )
    tx_edges_count = sum(
        1 for _, _, d in graph.edges(data=True) if d.get("edge_type") == EdgeType.TRANSACTION
    )
    ownership_edges_count = graph.number_of_edges() - tx_edges_count
    total_elements_g = nodes_count + tx_edges_count

    with tempfile.TemporaryDirectory() as tmpdir:
        t_exp0 = time.perf_counter()
        export_to_csv(
            graph=graph,
            nodes_filepath=os.path.join(tmpdir, "generated_nodes.csv"),
            edges_filepath=os.path.join(tmpdir, "generated_edges.csv"),
            transactions_filepath=os.path.join(tmpdir, "generated_transactions.csv"),
        )
        export_time_s = time.perf_counter() - t_exp0

    total_peak_rss_mib = proc.memory_info().rss / (1024 * 1024)
    return {
        "scale_type": scale_type,
        "individuals_configured": int(cfg["graph_scale"]["individuals"]),
        "seed": seed,
        "rss_baseline_mib": rss_baseline_mib,
        "gen_wall_time_s": gen_wall_time_s,
        "export_csv_time_s": export_time_s,
        "gen_peak_rss_mib": max(gen_peak_rss_mib, total_peak_rss_mib),
        "gen_delta_rss_mib": max(0.0, gen_peak_rss_mib - rss_baseline_mib),
        "nodes_count": nodes_count,
        "account_nodes_count": account_nodes_count,
        "tx_edges_count": tx_edges_count,
        "ownership_edges_count": ownership_edges_count,
        "total_elements_g": total_elements_g,
        "throughput_kelem_s": (total_elements_g / gen_wall_time_s) / 1000.0,
        "patterns_generated": len(gen.injected_patterns),
        "bg_yielded_total": inst_records["bg_yielded_total"],
        "fraud_edges_yielded": inst_records["fraud_edges_yielded"],
        "stages": inst_records["stages"],
    }


def _worker_run_modern(spec: dict[str, Any]) -> dict[str, Any]:
    from main import (
        compute_edge_label_homophily,
        compute_homophily,
        filter_transactions_only,
    )
    from tide.datastructures.enums import EdgeType, NodeType
    from tide.graph_generator import GraphGenerator
    from tide.outputs import export_to_csv
    import networkx as nx

    logging.disable(logging.INFO)
    individuals = int(spec["individuals"])
    seed = int(spec["seed"])
    measure_unused_copy = bool(spec.get("measure_unused_copy", False))
    params = _prepare_modern_params(individuals, seed)

    proc = psutil.Process()
    rss_baseline_mib = proc.memory_info().rss / (1024 * 1024)

    gen_poller = _RSSPoller(0.025)
    gen_poller.start()
    t_gen0 = time.perf_counter()
    gen = GraphGenerator(params=params)
    inst_records = _instrument_generator(gen)
    graph = gen.generate_graph()
    gen_wall_time_s = time.perf_counter() - t_gen0
    gen_peak_rss_mib = gen_poller.stop()

    # Stage 4 post-summary time already inside generate_graph() after simulate_background_activity
    sum_stages = sum(v["time_s"] for v in inst_records["stages"].values())
    inst_records["stages"]["4_post_summary"] = {
        "time_s": max(0.0, gen_wall_time_s - sum_stages)
    }

    nodes_count = graph.number_of_nodes()
    total_edges_count = graph.number_of_edges()
    tx_edges_count = 0
    fraud_tx_edges_surviving = 0
    for _, _, d in graph.edges(data=True):
        if d.get("edge_type") == EdgeType.TRANSACTION:
            tx_edges_count += 1
            if d.get("is_fraudulent", False):
                fraud_tx_edges_surviving += 1
    ownership_edges_count = total_edges_count - tx_edges_count

    # Stage 5a: Homophily computation (as in main.py:355-356)
    t_h0 = time.perf_counter()
    homophily = compute_homophily(graph)
    edge_label_h = compute_edge_label_homophily(graph)
    homophily_time_s = time.perf_counter() - t_h0

    # Stage 5b: Export CSVs + JSON (as in main.py:379-406)
    with tempfile.TemporaryDirectory() as tmpdir:
        nodes_fp = os.path.join(tmpdir, "generated_nodes.csv")
        edges_fp = os.path.join(tmpdir, "generated_edges.csv")
        tx_fp = os.path.join(tmpdir, "generated_transactions.csv")
        pat_fp = os.path.join(tmpdir, "generated_patterns.json")

        t_exp0 = time.perf_counter()
        export_to_csv(
            graph=graph,
            nodes_filepath=nodes_fp,
            edges_filepath=edges_fp,
            transactions_filepath=tx_fp,
            institution_filter_country=None,
            remove_isolated_nodes=True,
        )
        patterns_data = {
            "metadata": {
                "generation_timestamp": datetime.datetime.now().isoformat(),
                "total_patterns": len(gen.injected_patterns),
                "graph_nodes": gen.num_of_nodes(),
                "graph_edges": gen.num_of_edges(),
            },
            "patterns": gen.injected_patterns,
        }
        with open(pat_fp, "w") as f:
            json.dump(patterns_data, f, indent=2, default=str)
        export_time_s = time.perf_counter() - t_exp0
        exported_nodes_count = sum(1 for _ in open(nodes_fp)) - 1

    # Stage 5c: Quantify main.py:410-423 dead graph copy even when GraphML/Gpickle=False
    unused_copy_info = None
    if measure_unused_copy:
        rss_before_copy = proc.memory_info().rss / (1024 * 1024)
        copy_poller = _RSSPoller(0.025)
        copy_poller.start()
        t_c0 = time.perf_counter()
        graph_for_exports = filter_transactions_only(graph)
        isolated = list(nx.isolates(graph_for_exports))
        if isolated:
            graph_for_exports = graph_for_exports.copy()
            graph_for_exports.remove_nodes_from(isolated)
        copy_time_s = time.perf_counter() - t_c0
        copy_peak_rss_mib = copy_poller.stop()
        unused_copy_info = {
            "time_s": copy_time_s,
            "rss_before_mib": rss_before_copy,
            "peak_rss_mib": copy_peak_rss_mib,
            "rss_extra_mib": max(0.0, copy_peak_rss_mib - rss_before_copy),
            "isolated_removed": len(isolated),
        }

    total_cli_like_time_s = gen_wall_time_s + homophily_time_s + export_time_s + (
        unused_copy_info["time_s"] if unused_copy_info else 0.0
    )

    fraud_yielded = inst_records["fraud_edges_yielded"]
    bg_yielded = inst_records["bg_yielded_total"]
    tx_attempted = fraud_yielded + bg_yielded
    total_elements_g = nodes_count + tx_edges_count

    return {
        "individuals_configured": individuals,
        "num_illicit_patterns_configured": int(
            params["pattern_frequency"]["num_illicit_patterns"]
        ),
        "seed": seed,
        "rss_baseline_mib": rss_baseline_mib,
        "gen_wall_time_s": gen_wall_time_s,
        "homophily_time_s": homophily_time_s,
        "export_time_s": export_time_s,
        "cli_core_time_s": gen_wall_time_s + homophily_time_s + export_time_s,
        "cli_total_like_main_s": total_cli_like_time_s,
        "gen_peak_rss_mib": gen_peak_rss_mib,
        "gen_delta_rss_mib": max(0.0, gen_peak_rss_mib - rss_baseline_mib),
        "nodes_pre_export": nodes_count,
        "nodes_exported": exported_nodes_count,
        "total_edges_surviving": total_edges_count,
        "ownership_edges": ownership_edges_count,
        "tx_edges_surviving": tx_edges_count,
        "total_elements_g": total_elements_g,
        "throughput_gen_kelem_s": (total_elements_g / gen_wall_time_s) / 1000.0,
        "fraud_edges_yielded": fraud_yielded,
        "fraud_edges_surviving": fraud_tx_edges_surviving,
        "fraud_overwrite_loss_count": fraud_yielded - fraud_tx_edges_surviving,
        "fraud_overwrite_loss_pct": (
            (fraud_yielded - fraud_tx_edges_surviving) / fraud_yielded * 100.0
            if fraud_yielded > 0
            else 0.0
        ),
        "bg_yielded_total": bg_yielded,
        "bg_yielded_by_pattern": inst_records["bg_yielded_by_pattern"],
        "tx_attempted_total": tx_attempted,
        "tx_collision_lost_count": tx_attempted - tx_edges_count,
        "tx_collision_rate_pct": (
            (tx_attempted - tx_edges_count) / tx_attempted * 100.0
            if tx_attempted > 0
            else 0.0
        ),
        "homophily": homophily,
        "edge_label_homophily": edge_label_h,
        "stages": inst_records["stages"],
        "unused_copy_info": unused_copy_info,
    }


def _worker_run_deep_profile(spec: dict[str, Any]) -> dict[str, Any]:
    from main import compute_edge_label_homophily, compute_homophily
    from tide.graph_generator import GraphGenerator
    from tide.outputs import export_to_csv

    logging.disable(logging.INFO)
    mode = spec["mode"]  # "tracemalloc" or "cprofile"
    individuals = int(spec["individuals"])
    seed = int(spec["seed"])
    params = _prepare_modern_params(individuals, seed)

    if mode == "tracemalloc":
        tracemalloc.start()
        gen = GraphGenerator(params=params)
        stage_heap = {}

        def run_stage(name, fn):
            tracemalloc.reset_peak()
            t0 = time.perf_counter()
            ret = fn()
            dt = time.perf_counter() - t0
            curr_b, peak_b = tracemalloc.get_traced_memory()
            stage_heap[name] = {
                "time_s": dt,
                "current_mib": curr_b / (1024 * 1024),
                "stage_peak_mib": peak_b / (1024 * 1024),
            }
            return ret

        run_stage("1a_init_entities", gen.initialize_entities)
        run_stage("1b_build_clusters", gen.build_entity_clusters)
        fraud_count = run_stage("2_3_inject_fraud", gen.inject_aml_patterns) or 0
        target_ratio = params.get("target_fraud_ratio")
        max_bg = max(0, int(fraud_count / target_ratio) - fraud_count)
        run_stage(
            "4_background_tx",
            lambda: gen.simulate_background_activity(target_transaction_count=max_bg),
        )
        run_stage(
            "5a_homophily",
            lambda: (
                compute_homophily(gen.graph),
                compute_edge_label_homophily(gen.graph),
            ),
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            run_stage(
                "5b_export_csv",
                lambda: export_to_csv(
                    graph=gen.graph,
                    nodes_filepath=os.path.join(tmpdir, "generated_nodes.csv"),
                    edges_filepath=os.path.join(tmpdir, "generated_edges.csv"),
                    transactions_filepath=os.path.join(
                        tmpdir, "generated_transactions.csv"
                    ),
                    remove_isolated_nodes=True,
                ),
            )
        tracemalloc.stop()
        return {
            "mode": "tracemalloc",
            "individuals": individuals,
            "seed": seed,
            "nodes": gen.num_of_nodes(),
            "edges": gen.num_of_edges(),
            "stage_heap": stage_heap,
        }

    # mode == "cprofile"
    pr = cProfile.Profile()
    t0 = time.perf_counter()
    pr.enable()
    gen = GraphGenerator(params=params)
    graph = gen.generate_graph()
    _ = compute_homophily(graph)
    _ = compute_edge_label_homophily(graph)
    with tempfile.TemporaryDirectory() as tmpdir:
        export_to_csv(
            graph=graph,
            nodes_filepath=os.path.join(tmpdir, "generated_nodes.csv"),
            edges_filepath=os.path.join(tmpdir, "generated_edges.csv"),
            transactions_filepath=os.path.join(tmpdir, "generated_transactions.csv"),
            remove_isolated_nodes=True,
        )
    pr.disable()
    total_profiled_s = time.perf_counter() - t0

    def extract_top(sort_key: str, limit: int = 15) -> list[dict[str, Any]]:
        s = io.StringIO()
        ps = pstats.Stats(pr, stream=s).sort_stats(sort_key)
        rows = []
        for func, (cc, nc, tt, ct, callers) in list(
            sorted(
                ps.stats.items(),
                key=lambda kv: kv[1][2] if sort_key == "tottime" else kv[1][3],
                reverse=True,
            )
        )[:limit]:
            filename, lineno, func_name = func
            # Shorten path cleanly relative to repo or site-packages
            short_file = filename.replace(str(REPO_ROOT) + "/", "")
            if "site-packages/" in short_file:
                short_file = short_file.split("site-packages/")[-1]
            rows.append(
                {
                    "file": short_file,
                    "line": int(lineno),
                    "func": func_name,
                    "ncalls": int(nc),
                    "tottime_s": float(tt),
                    "cumtime_s": float(ct),
                    "pct_tottime": float(tt / total_profiled_s * 100.0)
                    if total_profiled_s > 0
                    else 0.0,
                    "pct_cumtime": float(ct / total_profiled_s * 100.0)
                    if total_profiled_s > 0
                    else 0.0,
                }
            )
        return rows

    return {
        "mode": "cprofile",
        "individuals": individuals,
        "seed": seed,
        "total_profiled_s": total_profiled_s,
        "nodes": gen.num_of_nodes(),
        "edges": gen.num_of_edges(),
        "top_tottime": extract_top("tottime", 15),
        "top_cumtime": extract_top("cumtime", 15),
    }


def _worker_run_clustering_bench(spec: dict[str, Any]) -> dict[str, Any]:
    from tide.datastructures.enums import NodeType
    from tide.graph_generator import GraphGenerator
    from tide.utils.clustering import evaluate_entity_clustering
    from tide.utils.random_instance import random_instance

    logging.disable(logging.INFO)
    individuals = int(spec["individuals"])
    seed = int(spec["seed"])
    num_patterns = int(spec.get("num_patterns", 180))
    repeats = int(spec.get("repeats", 3))
    params = _prepare_modern_params(individuals, seed)

    gen = GraphGenerator(params=params)
    t_init0 = time.perf_counter()
    gen.initialize_entities()
    init_time_s = time.perf_counter() - t_init0

    t_build0 = time.perf_counter()
    gen.build_entity_clusters()
    cluster_build_time_s = time.perf_counter() - t_build0

    min_risk_score = gen.fraud_selection_config.get(
        "min_risk_score_for_fraud_consideration", 0.30
    )
    target_clusters = ["offshore_candidates", "super_high_risk", "high_risk_countries"]
    all_individuals_set = set(gen.all_nodes.get(NodeType.INDIVIDUAL, []))

    def owned_accounts_direct(entity_id: str) -> list[str]:
        accts = []
        for nid in gen.graph.neighbors(entity_id):
            nd = gen.graph.nodes[nid]
            if nd.get("node_type") == NodeType.ACCOUNT:
                accts.append(nid)
            elif nd.get("node_type") == NodeType.BUSINESS:
                for bnid in gen.graph.neighbors(nid):
                    if gen.graph.nodes[bnid].get("node_type") == NodeType.ACCOUNT:
                        accts.append(bnid)
        return accts

    clustered_times_ms = []
    naive_times_ms = []
    sample_sizes = []

    for r in range(repeats):
        # 1. Clustered O(1) lookup + O(1) pre-computed account lookup across 180 pattern queries
        t_c0 = time.perf_counter()
        c_count = 0
        for _ in range(num_patterns):
            cand_entities = []
            cand_accounts = []
            for cname in target_clusters:
                cand_entities.extend(gen.entity_clusters.get(cname, []))
                cand_accounts.extend(gen.account_clusters.get(cname, []))
            if cand_entities:
                picked = random_instance.choice(cand_entities)
                _ = owned_accounts_direct(picked)
            c_count = len(cand_entities)
        clustered_times_ms.append((time.perf_counter() - t_c0) * 1000.0)

        # 2. Naive O(|V|) full-graph scan across all nodes for each of 180 patterns
        t_n0 = time.perf_counter()
        n_count = 0
        for _ in range(num_patterns):
            cand_entities = []
            cand_accounts = []
            for node_id, data in gen.graph.nodes(data=True):
                if data.get("node_type") in (NodeType.ACCOUNT, NodeType.INSTITUTION):
                    continue
                e_clusters, _ = evaluate_entity_clustering(data, min_risk_score)
                if any(c in e_clusters for c in target_clusters):
                    cand_entities.append(node_id)
                    if node_id in all_individuals_set:
                        cand_accounts.extend(owned_accounts_direct(node_id))
            if cand_entities:
                picked = random_instance.choice(cand_entities)
                _ = owned_accounts_direct(picked)
            n_count = len(cand_entities)
        naive_times_ms.append((time.perf_counter() - t_n0) * 1000.0)
        sample_sizes.append((c_count, n_count))

    c_mean = float(np.mean(clustered_times_ms))
    n_mean = float(np.mean(naive_times_ms))
    build_ms = cluster_build_time_s * 1000.0
    return {
        "individuals": individuals,
        "total_nodes": gen.num_of_nodes(),
        "entity_nodes": len(gen.all_nodes[NodeType.INDIVIDUAL])
        + len(gen.all_nodes[NodeType.BUSINESS]),
        "num_patterns": num_patterns,
        "init_time_s": init_time_s,
        "cluster_build_time_ms": build_ms,
        "clustered_lookup_ms_mean": c_mean,
        "clustered_lookup_ms_std": float(np.std(clustered_times_ms)),
        "naive_scan_ms_mean": n_mean,
        "naive_scan_ms_std": float(np.std(naive_times_ms)),
        "speedup_lookup_only": n_mean / c_mean if c_mean > 0 else 0.0,
        "speedup_amortized_incl_build": n_mean / (c_mean + build_ms)
        if (c_mean + build_ms) > 0
        else 0.0,
    }


def _worker_run_repro_one(spec: dict[str, Any]) -> dict[str, Any]:
    import pandas as pd
    from tide.graph_generator import GraphGenerator
    from tide.outputs import export_to_csv

    logging.disable(logging.INFO)
    individuals = int(spec["individuals"])
    seed = int(spec["seed"])
    params = _prepare_modern_params(individuals, seed)

    t0 = time.perf_counter()
    gen = GraphGenerator(params=params)
    graph = gen.generate_graph()

    with tempfile.TemporaryDirectory() as tmpdir:
        nodes_fp = os.path.join(tmpdir, "generated_nodes.csv")
        edges_fp = os.path.join(tmpdir, "generated_edges.csv")
        tx_fp = os.path.join(tmpdir, "generated_transactions.csv")
        pat_fp = os.path.join(tmpdir, "generated_patterns.json")

        export_to_csv(
            graph=graph,
            nodes_filepath=nodes_fp,
            edges_filepath=edges_fp,
            transactions_filepath=tx_fp,
            remove_isolated_nodes=True,
        )
        patterns_data = {
            "metadata": {
                "generation_timestamp": datetime.datetime.now().isoformat(),
                "total_patterns": len(gen.injected_patterns),
                "graph_nodes": gen.num_of_nodes(),
                "graph_edges": gen.num_of_edges(),
            },
            "patterns": gen.injected_patterns,
        }
        with open(pat_fp, "w") as f:
            json.dump(patterns_data, f, indent=2, default=str)

        def sha256_file(path: str) -> str:
            h = hashlib.sha256()
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(chunk)
            return h.hexdigest()

        pat_loaded = json.load(open(pat_fp))
        canon_pat = json.dumps(pat_loaded["patterns"], sort_keys=True).encode()

        def _normalize_pat(p):
            p = dict(p)
            for k in ("entities", "countries", "destination_countries", "intermediary_accounts"):
                if isinstance(p.get(k), list):
                    p[k] = sorted(p[k])
            return p

        canon_pat_norm = json.dumps(
            [_normalize_pat(p) for p in pat_loaded["patterns"]], sort_keys=True
        ).encode()

        nodes_df = pd.read_csv(
            nodes_fp,
            usecols=["node_id", "node_type", "name", "occupation", "country_code"],
            low_memory=False,
        )
        inds = nodes_df[nodes_df["node_type"] == "NodeType.INDIVIDUAL"].copy()
        inds["_num_id"] = inds["node_id"].str.split("_").str[1].astype(int)
        inds = inds.sort_values("_num_id")
        first5_names = inds["name"].head(5).tolist()
        first5_occs = inds["occupation"].head(5).tolist()
        first5_countries = inds["country_code"].head(5).tolist()

        return {
            "seed": seed,
            "individuals": individuals,
            "wall_time_s": time.perf_counter() - t0,
            "nodes_exported": len(nodes_df),
            "edges_surviving": graph.number_of_edges(),
            "patterns_count": len(pat_loaded["patterns"]),
            "sha256_nodes_csv": sha256_file(nodes_fp),
            "sha256_edges_csv": sha256_file(edges_fp),
            "sha256_transactions_csv": sha256_file(tx_fp),
            "sha256_patterns_raw_json": sha256_file(pat_fp),
            "sha256_patterns_canonical": hashlib.sha256(canon_pat).hexdigest(),
            "sha256_patterns_normalized": hashlib.sha256(canon_pat_norm).hexdigest(),
            "first5_individual_names": first5_names,
            "first5_individual_occupations": first5_occs,
            "first5_individual_countries": first5_countries,
        }


def run_worker_entry(spec_path: str, out_path: str) -> None:
    with open(spec_path, "r") as f:
        spec = json.load(f)
    kind = spec["kind"]
    if kind == "h2":
        res = _worker_run_h2(spec)
    elif kind == "modern":
        res = _worker_run_modern(spec)
    elif kind == "deep_profile":
        res = _worker_run_deep_profile(spec)
    elif kind == "clustering":
        res = _worker_run_clustering_bench(spec)
    elif kind == "repro":
        res = _worker_run_repro_one(spec)
    else:
        raise ValueError(f"Unknown worker kind: {kind}")

    with open(out_path, "w") as f:
        json.dump(to_native(res), f)


# ---------------------------------------------------------------------------
# Coordinator tasks
# ---------------------------------------------------------------------------
def task_check_repro(individuals: int = 1500) -> None:
    print(f"=== Running H4+ Reproducibility & Faker Seed Audit ({individuals} individuals) ===")
    runs_42 = []
    for i in range(3):
        print(f"  Seed 42 run {i+1}/3...")
        runs_42.append(
            run_isolated_worker({"kind": "repro", "individuals": individuals, "seed": 42})
        )
    runs_123 = []
    for i in range(2):
        print(f"  Seed 123 run {i+1}/2...")
        runs_123.append(
            run_isolated_worker({"kind": "repro", "individuals": individuals, "seed": 123})
        )

    def all_equal(runs, key):
        return len({r[key] for r in runs}) == 1

    seed42_match = {
        "nodes_csv": all_equal(runs_42, "sha256_nodes_csv"),
        "edges_csv": all_equal(runs_42, "sha256_edges_csv"),
        "transactions_csv": all_equal(runs_42, "sha256_transactions_csv"),
        "patterns_normalized": all_equal(runs_42, "sha256_patterns_normalized"),
        "patterns_unnormalized_differs_set_order": not all_equal(
            runs_42, "sha256_patterns_canonical"
        ),
        "patterns_raw_differs_due_to_timestamp": not all_equal(
            runs_42, "sha256_patterns_raw_json"
        ),
    }
    seed123_match = {
        "nodes_csv": all_equal(runs_123, "sha256_nodes_csv"),
        "edges_csv": all_equal(runs_123, "sha256_edges_csv"),
        "transactions_csv": all_equal(runs_123, "sha256_transactions_csv"),
        "patterns_normalized": all_equal(runs_123, "sha256_patterns_normalized"),
    }
    cross_seed_diff = {
        "nodes_csv_differs": runs_42[0]["sha256_nodes_csv"]
        != runs_123[0]["sha256_nodes_csv"],
        "edges_csv_differs": runs_42[0]["sha256_edges_csv"]
        != runs_123[0]["sha256_edges_csv"],
        "transactions_csv_differs": runs_42[0]["sha256_transactions_csv"]
        != runs_123[0]["sha256_transactions_csv"],
        "patterns_normalized_differs": runs_42[0]["sha256_patterns_normalized"]
        != runs_123[0]["sha256_patterns_normalized"],
        "first_individual_name_identical_faker_quirk": runs_42[0][
            "first5_individual_names"
        ][0]
        == runs_123[0]["first5_individual_names"][0],
        "random_countries_differ": runs_42[0]["first5_individual_countries"]
        != runs_123[0]["first5_individual_countries"],
    }

    data = load_results_json()
    data["tasks"]["check_repro"] = {
        "individuals": individuals,
        "runs_seed_42": runs_42,
        "runs_seed_123": runs_123,
        "seed42_match": seed42_match,
        "seed123_match": seed123_match,
        "cross_seed_diff": cross_seed_diff,
    }
    save_results_json(data)
    print("  Seed 42 identical:", seed42_match)
    print("  Seed 123 identical:", seed123_match)
    print("  Cross-seed diff & Faker quirk:", cross_seed_diff)


def task_bench_clustering() -> None:
    print("=== Running Clustering Speedup Micro-Benchmark (1k, 2k, 4k, 8k) ===")
    scales = [1000, 2000, 4000, 8000]
    rows = []
    for ind in scales:
        print(f"  Benchmarking {ind} individuals (3 repeats, 180 pattern queries)...")
        res = run_isolated_worker(
            {
                "kind": "clustering",
                "individuals": ind,
                "seed": 42,
                "num_patterns": 180,
                "repeats": 3,
            }
        )
        rows.append(res)
        print(
            f"    build={res['cluster_build_time_ms']:.2f}ms, "
            f"clustered={res['clustered_lookup_ms_mean']:.2f}ms, "
            f"naive={res['naive_scan_ms_mean']:.1f}ms, "
            f"speedup={res['speedup_lookup_only']:.1f}x "
            f"(amortized={res['speedup_amortized_incl_build']:.1f}x)"
        )

    data = load_results_json()
    data["tasks"]["bench_clustering"] = {"rows": rows}
    save_results_json(data)


def task_profile_deep(
    mode_filter: str = "all", scales_override: list[int] | None = None
) -> None:
    print(f"=== Running Deep Profiling (mode={mode_filter}, scales={scales_override or [1000, 2000, 4000, 8000]}) ===")
    allowed_scales = {1000, 2000, 4000, 8000}
    target_scales = scales_override or [1000, 2000, 4000, 8000]

    data = load_results_json()
    existing_deep = data["tasks"].get("profile_deep", {})
    tm_by_ind = {
        int(r["individuals"]): r
        for r in existing_deep.get("tracemalloc", [])
        if int(r["individuals"]) in allowed_scales
    }
    cp_by_ind = {
        int(r["individuals"]): r
        for r in existing_deep.get("cprofile", [])
        if int(r["individuals"]) in allowed_scales
    }

    def _save_deep():
        data["tasks"]["profile_deep"] = {
            "tracemalloc": sorted(tm_by_ind.values(), key=lambda x: x["individuals"]),
            "cprofile": sorted(cp_by_ind.values(), key=lambda x: x["individuals"]),
        }
        save_results_json(data)

    # Prune stale scales immediately even before running new ones
    _save_deep()

    if mode_filter in ("all", "tracemalloc"):
        for ind in target_scales:
            print(f"  tracemalloc run: {ind} individuals (seed 42)...")
            res = run_isolated_worker(
                {
                    "kind": "deep_profile",
                    "mode": "tracemalloc",
                    "individuals": ind,
                    "seed": 42,
                }
            )
            tm_by_ind[int(ind)] = res
            _save_deep()

    if mode_filter in ("all", "cprofile"):
        for ind in target_scales:
            print(f"  cProfile run: {ind} individuals (seed 42)...")
            res = run_isolated_worker(
                {
                    "kind": "deep_profile",
                    "mode": "cprofile",
                    "individuals": ind,
                    "seed": 42,
                }
            )
            cp_by_ind[int(ind)] = res
            _save_deep()


def task_sweep_h2(scales_override: list[str] | None = None) -> None:
    print("=== Running Sweep A: Paper Table 23-24 Replication (H2 Config) ===")
    scales = scales_override or [
        "extra_small",
        "small",
        "small_medium",
        "medium",
        "medium_large",
        "large",
    ]
    seeds = [42, 43, 44]

    data = load_results_json()
    existing = {
        r["scale_type"]: r
        for r in data["tasks"].get("sweep_h2", {}).get("aggregated", [])
    }

    for sc in scales:
        runs = []
        for s in seeds:
            print(f"  H2 {sc} (seed={s})...")
            r = run_isolated_worker({"kind": "h2", "scale_type": sc, "seed": s})
            runs.append(r)
            print(
                f"    g={r['total_elements_g']:,}, T_gen={r['gen_wall_time_s']:.2f}s, "
                f"thr={r['throughput_kelem_s']:.1f} kElem/s, "
                f"peak_rss={r['gen_peak_rss_mib']:.1f} MiB (delta={r['gen_delta_rss_mib']:.1f} MiB)"
            )

        agg = {
            "scale_type": sc,
            "individuals_configured": runs[0]["individuals_configured"],
            "runs": runs,
            "g_mean": float(np.mean([r["total_elements_g"] for r in runs])),
            "g_std": float(np.std([r["total_elements_g"] for r in runs])),
            "tx_mean": float(np.mean([r["tx_edges_count"] for r in runs])),
            "tx_std": float(np.std([r["tx_edges_count"] for r in runs])),
            "gen_time_mean": float(np.mean([r["gen_wall_time_s"] for r in runs])),
            "gen_time_std": float(np.std([r["gen_wall_time_s"] for r in runs])),
            "export_time_mean": float(np.mean([r["export_csv_time_s"] for r in runs])),
            "throughput_mean": float(np.mean([r["throughput_kelem_s"] for r in runs])),
            "throughput_std": float(np.std([r["throughput_kelem_s"] for r in runs])),
            "peak_rss_mib_mean": float(np.mean([r["gen_peak_rss_mib"] for r in runs])),
            "peak_rss_mib_std": float(np.std([r["gen_peak_rss_mib"] for r in runs])),
            "delta_rss_mib_mean": float(
                np.mean([r["gen_delta_rss_mib"] for r in runs])
            ),
            "delta_rss_mib_std": float(np.std([r["gen_delta_rss_mib"] for r in runs])),
            "peak_rss_mb_si_mean": float(
                np.mean([r["gen_peak_rss_mib"] * 1.048576 for r in runs])
            ),
        }
        agg["bytes_per_elem_peak"] = (
            agg["peak_rss_mib_mean"] * 1024 * 1024 / agg["g_mean"]
        )
        agg["bytes_per_elem_delta"] = (
            agg["delta_rss_mib_mean"] * 1024 * 1024 / agg["g_mean"]
        )
        existing[sc] = agg

        ordered = sorted(existing.values(), key=lambda x: x["individuals_configured"])
        g_vals = [x["g_mean"] for x in ordered]
        t_vals = [x["gen_time_mean"] for x in ordered]
        m_peak_vals = [x["peak_rss_mib_mean"] for x in ordered]
        m_delta_vals = [x["delta_rss_mib_mean"] for x in ordered]

        data["tasks"]["sweep_h2"] = {
            "aggregated": ordered,
            "fits": {
                "time_vs_g": fit_power_law_and_corr(g_vals, t_vals),
                "peak_rss_vs_g": fit_power_law_and_corr(g_vals, m_peak_vals),
                "delta_rss_vs_g": fit_power_law_and_corr(g_vals, m_delta_vals),
            },
        }
        save_results_json(data)


def task_sweep_modern(scales_override: list[int] | None = None) -> None:
    print("=== Running Sweep B: Controlled Modern configs/graph.yaml Sweep (1k, 2k, 4k, 8k) ===")
    allowed_scales = {1000, 2000, 4000, 8000}
    scales = scales_override or [1000, 2000, 4000, 8000]
    seeds = [42, 43, 44]

    data = load_results_json()
    existing = {
        int(r["individuals_configured"]): r
        for r in data["tasks"].get("sweep_modern", {}).get("aggregated", [])
        if int(r["individuals_configured"]) in allowed_scales
    }

    for ind in scales:
        runs = []
        for s in seeds:
            print(f"  Modern {ind} individuals (seed={s})...")
            r = run_isolated_worker(
                {
                    "kind": "modern",
                    "individuals": ind,
                    "seed": s,
                    "measure_unused_copy": (s == 42),
                }
            )
            runs.append(r)
            print(
                f"    g={r['total_elements_g']:,}, T_gen={r['gen_wall_time_s']:.2f}s, "
                f"T_exp={r['export_time_s']:.2f}s, peak_rss={r['gen_peak_rss_mib']:.1f} MiB, "
                f"collision={r['tx_collision_rate_pct']:.1f}%, "
                f"fraud_loss={r['fraud_overwrite_loss_pct']:.1f}%"
            )

        agg = {
            "individuals_configured": ind,
            "num_illicit_patterns_configured": runs[0][
                "num_illicit_patterns_configured"
            ],
            "runs": runs,
            "g_mean": float(np.mean([r["total_elements_g"] for r in runs])),
            "g_std": float(np.std([r["total_elements_g"] for r in runs])),
            "tx_surviving_mean": float(
                np.mean([r["tx_edges_surviving"] for r in runs])
            ),
            "tx_attempted_mean": float(
                np.mean([r["tx_attempted_total"] for r in runs])
            ),
            "tx_collision_rate_mean": float(
                np.mean([r["tx_collision_rate_pct"] for r in runs])
            ),
            "fraud_yielded_mean": float(
                np.mean([r["fraud_edges_yielded"] for r in runs])
            ),
            "fraud_surviving_mean": float(
                np.mean([r["fraud_edges_surviving"] for r in runs])
            ),
            "fraud_loss_pct_mean": float(
                np.mean([r["fraud_overwrite_loss_pct"] for r in runs])
            ),
            "fraud_ratio_surviving_mean": float(
                np.mean([r["homophily"]["fraud_edge_ratio"] for r in runs])
            ),
            "gen_time_mean": float(np.mean([r["gen_wall_time_s"] for r in runs])),
            "gen_time_std": float(np.std([r["gen_wall_time_s"] for r in runs])),
            "homophily_time_mean": float(
                np.mean([r["homophily_time_s"] for r in runs])
            ),
            "export_time_mean": float(np.mean([r["export_time_s"] for r in runs])),
            "cli_core_time_mean": float(np.mean([r["cli_core_time_s"] for r in runs])),
            "cli_core_time_std": float(np.std([r["cli_core_time_s"] for r in runs])),
            "throughput_gen_mean": float(
                np.mean([r["throughput_gen_kelem_s"] for r in runs])
            ),
            "peak_rss_gen_mib_mean": float(
                np.mean([r["gen_peak_rss_mib"] for r in runs])
            ),
            "peak_rss_gen_mib_std": float(
                np.std([r["gen_peak_rss_mib"] for r in runs])
            ),
            "delta_rss_gen_mib_mean": float(
                np.mean([r["gen_delta_rss_mib"] for r in runs])
            ),
            "parent_peak_rss_mib_mean": float(
                np.mean([r["parent_peak_rss_mib"] for r in runs])
            ),
            "unused_copy_seed42": runs[0]["unused_copy_info"],
        }
        # Stage time means across the 3 seeds
        stage_keys = list(runs[0]["stages"].keys())
        agg["stage_times_mean_s"] = {
            k: float(np.mean([r["stages"][k]["time_s"] for r in runs]))
            for k in stage_keys
        }
        existing[ind] = agg

        ordered = sorted(existing.values(), key=lambda x: x["individuals_configured"])
        g_vals = [x["g_mean"] for x in ordered]
        t_gen = [x["gen_time_mean"] for x in ordered]
        t_cli = [x["cli_core_time_mean"] for x in ordered]
        m_gen = [x["peak_rss_gen_mib_mean"] for x in ordered]
        m_delta = [x["delta_rss_gen_mib_mean"] for x in ordered]

        doubling_ratios = {}
        for i in range(1, len(ordered)):
            prev_r = ordered[i - 1]
            curr_r = ordered[i]
            lbl = f"{prev_r['individuals_configured']//1000}k_to_{curr_r['individuals_configured']//1000}k"
            doubling_ratios[lbl] = {
                "individuals_ratio": curr_r["individuals_configured"] / prev_r["individuals_configured"],
                "g_ratio": curr_r["g_mean"] / prev_r["g_mean"],
                "gen_time_ratio": curr_r["gen_time_mean"] / prev_r["gen_time_mean"],
                "cli_core_time_ratio": curr_r["cli_core_time_mean"] / prev_r["cli_core_time_mean"],
                "peak_rss_gen_ratio": curr_r["peak_rss_gen_mib_mean"] / prev_r["peak_rss_gen_mib_mean"],
            }

        data["tasks"]["sweep_modern"] = {
            "aggregated": ordered,
            "doubling_ratios": doubling_ratios,
            "fits": {
                "gen_time_vs_g": fit_power_law_and_corr(g_vals, t_gen),
                "cli_core_time_vs_g": fit_power_law_and_corr(g_vals, t_cli),
                "peak_rss_gen_vs_g": fit_power_law_and_corr(g_vals, m_gen),
                "delta_rss_gen_vs_g": fit_power_law_and_corr(g_vals, m_delta),
            },
        }
        save_results_json(data)


def main():
    parser = argparse.ArgumentParser(description="Member 3 Tide Profiling Suite")
    parser.add_argument(
        "--task",
        choices=[
            "check-repro",
            "bench-clustering",
            "profile-deep",
            "sweep-h2",
            "sweep-modern",
        ],
    )
    parser.add_argument(
        "--scales",
        default=None,
        help="Optional comma-separated scales for sweep-h2, sweep-modern, or profile-deep",
    )
    parser.add_argument(
        "--deep-mode",
        choices=["all", "tracemalloc", "cprofile"],
        default="all",
        help="Sub-mode for profile-deep task",
    )
    parser.add_argument(
        "--worker-json",
        nargs=2,
        metavar=("SPEC_JSON", "OUT_JSON"),
        help="Internal worker entrypoint",
    )
    args = parser.parse_args()

    if args.worker_json:
        run_worker_entry(args.worker_json[0], args.worker_json[1])
        return

    if not args.task:
        parser.error("--task is required unless --worker-json is passed")

    if args.task == "check-repro":
        task_check_repro()
    elif args.task == "bench-clustering":
        task_bench_clustering()
    elif args.task == "profile-deep":
        sc = (
            [int(s.strip()) for s in args.scales.split(",")]
            if args.scales
            else None
        )
        task_profile_deep(mode_filter=args.deep_mode, scales_override=sc)
    elif args.task == "sweep-h2":
        sc = [s.strip() for s in args.scales.split(",")] if args.scales else None
        task_sweep_h2(sc)
    elif args.task == "sweep-modern":
        sc = (
            [int(s.strip()) for s in args.scales.split(",")]
            if args.scales
            else None
        )
        task_sweep_modern(sc)


if __name__ == "__main__":
    main()
