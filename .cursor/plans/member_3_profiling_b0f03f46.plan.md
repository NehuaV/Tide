---
name: Member 3 profiling
overview: Member 3 owns Tide’s compute path (four generation steps + clustering), a baseline + size/reproducibility profiling run, a shared analysis notebook for the team, four presentation slides plus the closing limitations slide, and the final zip upload.
todos:
  - id: setup-default-run
    content: Install Tide, run default configs/graph.yaml once, confirm CSVs + generated_patterns.json
    status: completed
  - id: read-paper-code
    content: Read paper §4.3/§4.6/§4.7 + App §6.6 (Tables 23–24) and walk generate_graph + clustering/seed utils
    status: completed
  - id: baseline-and-sweep
    content: Produce baseline dataset; run 1k/2k/4k/8k (+ H2 replication) time+memory sweep; run same-seed reproducibility check
    status: completed
  - id: shared-notebook
    content: Build notebooks/analysis.ipynb (counts, degree/amount dists, imbalance) for Members 1–2 by Sat 5
    status: completed
  - id: slides-and-close
    content: Draft 4 Member-3 slides + closing limitations; assemble zip (slides PDF + data) for Wed 9 upload
    status: pending
isProject: false
---

# Member 3: Computation, Profiling, and Shared Data Notebooks

## Phase 1 — Environment Setup & Baseline Verification (Completed)
1. **Dedicated Python 3.12 `.venv`**: Installed `requirements.txt` plus `numpy`, `pandas`, `scipy`, `psutil`, `matplotlib`, `seaborn`, `jupyter`, `ipykernel`, `setuptools`, and `tide-aml` in editable mode (`-e .`).
2. **1k Smoke Test (`RUN-001`)**: Verified end-to-end CLI generation + `experiments/dataset_statistics.py`.
3. **Default 8k LI Baseline (`RUN-002`)**: Ran `python main.py --config configs/graph.yaml --output-dir outputs/baseline_li` with `psutil` RSS monitoring (`193.371s`, `8,458.59 MiB` peak RSS, `36,629` exported nodes, `6,385,895` tx edges, `0.1015%` fraud ratio). Logged all results, hashes, and `.zip` size estimates (`113.17 MiB` compressed) in `docs/project3/`.

## Phase 2 — Profiling, Clustering Benchmark, Dual Scalability Sweep & Reproducibility
Build a non-invasive profiling suite (`experiments/m3_profile_suite.py`) outputting CSV/JSON summaries to `outputs/profiling/` and plots to `plots/*.pdf`:
1. **Stage-by-Stage Time, Memory & Collision Breakdown (`1k, 2k, 4k, 8k`)**:
   - Instrument `initialize_entities()`, `build_entity_clusters()` + `precompute_cluster_accounts()`, `inject_aml_patterns()`, `simulate_background_activity()` (measuring yielded vs. surviving edges), `compute_homophily()` / `compute_edge_label_homophily()`, and `export_to_csv()`.
   - Record wall time, `psutil` RSS delta, `tracemalloc` Python heap peak, and top `cProfile` hotspots.
2. **Clustering Speedup Micro-Benchmark**:
   - Benchmark $O(1)$ cluster lookup (`entity_clusters` / `account_clusters`) vs. naive $O(|V|)$ graph scan (`filter_entities_by_criteria`) across `1k, 2k, 4k, 8k`.
3. **Dual Scalability Sweep**:
   - **Sweep A (Paper Replication)**: Exact `experiments/h2_scalability.py` configs (`1k, 2k, 3.5k, 5k, 8k, 12k` × 3 seeds `42, 43, 44`) on Apple M2 Pro (32 GB RAM) vs. Paper Table 23–24 (M2 MacBook Air 8 GB RAM, $\alpha_{\text{time}}=1.164$, $\alpha_{\text{mem}}=0.627$).
   - **Sweep B (Controlled Modern `graph.yaml` Sweep)**: `1k, 2k, 4k, 8k` × 3 seeds holding `per_account_per_day` constant and scaling `num_illicit_patterns` proportionally (`22, 45, 90, 180`) with all 11 background patterns and layering enabled.
4. **Determinism & Seed-Sensitivity Check (`H4+`)**:
   - Hash CSVs + canonicalized `generated_patterns.json["patterns"]` across 3 runs of seed `42` vs. seed `123`, plus verify `reset_faker_seed()` behavior.

## Phase 3 — Shared Team Analysis Notebook (`notebooks/analysis.ipynb`, Due Sat Dec 5)
1. Reusable `load_dataset(dir)` and `summarize_runs(runs)` API built on `experiments/dataset_statistics.py` and Tufte-inspired styling (`plots/*.pdf`).
2. Member 3 sections: node/edge counts, degree distributions (hubs vs. accounts), log-normal amount distributions (overall, by type, legit vs. fraud + \$10k CTR threshold), class imbalance & homophily, and profiling/scaling figures.
3. Member 1 & Member 2 hooks: empirical-vs-Table-4 calibration table for Member 1; pattern-count/layering/homophily comparison + 5-pattern subgraph/timeline plotter (including `SynchronisedTransactions`) for Member 2.

## Phase 4 — Slides (Mon Dec 7) & Final `.zip` Submission (Wed Dec 9 before Thu Dec 10, 13:00)
1. **4 Member-3 Core Slides (~4.5 min)**: (1) 4-step architecture & clustering speedup, (2) time & throughput scaling vs. Paper Table 23/24 + stage breakdown, (3) memory scaling, reproducibility & `nx.DiGraph` edge collision discovery, (4) generated dataset summary statistics.
2. **Closing Limitations Slide**: Paper limitations (§5.2.3), detector circularity risk (`DAFD_Project_3 (1).pdf` §1 [3]), and code/implementation limitations.
3. **Final `.zip` Assembly**: Confirm iCorsi file-size cap and package `slides.pdf` + chosen generated dataset.
