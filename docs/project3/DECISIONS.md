# Decision Log (`DECISIONS.md`) — DAFD Project 3 (Tide)

Canonical Architecture & Experimental Decision Records (ADR format) per `AGENTS.md` §3.1.

---

## DEC-001: Python 3.12 Virtual Environment & Full Profiling Dependency Stack
- **Date:** 2026-12-03
- **Owner / Area:** Member 3 / Environment Setup
- **Status:** Accepted
- **Context:** Default `/opt/homebrew/bin/python3` on the host machine is Python `3.15.2`, which is bleeding-edge and risks missing prebuilt binary wheels for scientific packages. Additionally, `requirements.txt` lists only `networkx>=3.4`, `PyYAML`, and `faker`, omitting `numpy` even though `tide/utils/random_instance.py:12` imports `numpy` unconditionally (`AGENTS.md` §2).
- **Decision:** Created a project-local virtual environment at `.venv/` using `/opt/homebrew/bin/python3.12` (`Python 3.12.16`) via `uv venv`, installed `requirements.txt` plus `numpy==2.5.5`, `pandas==3.1.2`, `scipy==1.18.1`, `psutil==7.2.2`, `matplotlib==3.11.2`, `seaborn==0.13.2`, `jupyter==1.1.1`, `ipykernel==7.4.0`, and `setuptools==84.2.1`, and installed `tide-aml==0.1.0` in editable mode (`--no-build-isolation --no-deps -e .`).
- **Alternatives Considered & Why Rejected:**
  - Using default Python `3.15.2` (rejected due to wheel availability risk for `scipy`/`matplotlib`/`pandas`).
  - Reusing `.venv_pdf/` (rejected to keep PDF inspection tools isolated from Tide's runtime and notebook environment).
- **Downstream Impact:** All Phase 1–4 profiling scripts, `experiments/*.py`, and `notebooks/analysis.ipynb` run against `/Users/dobri/git/Tide/.venv/bin/python`. `.venv/` is excluded from git by `.gitignore:16`.

---

## DEC-002: Baseline Output Layout, Non-Invasive `psutil` Profiling & Reproducibility Hashing Protocol
- **Date:** 2026-12-03
- **Owner / Area:** Member 3 / Baseline & Profiling Methodology
- **Status:** Accepted
- **Context:** `AGENTS.md` §2 forbids modifying core `tide/` files during profiling. Meanwhile, `main.py` does not record wall-clock runtime or peak RSS, writes a wall-clock `metadata.generation_timestamp` inside `generated_patterns.json` (`main.py:393`), and outputs large `.csv` files (`~762 MB` for 8k transactions) that must be evaluated against iCorsi `.zip` upload constraints.
- **Decision:**
  1. Store the official default `configs/graph.yaml` baseline dataset in `outputs/baseline_li/` (git-ignored via `.gitignore:2-6`).
  2. Measure unmodified CLI baseline runs (`RUN-001`, `RUN-002`) using an external subprocess wrapper (`run_monitored.py` in the conversation scratch directory) that polls `psutil.Process.memory_info().rss` every `50 ms` and captures full stdout/stderr logs without touching `tide/`.
  3. Compute reproducibility digests via SHA-256 over the exported CSV files (`generated_nodes.csv`, `generated_edges.csv`, `generated_transactions.csv`) plus canonicalized `json.dumps(data["patterns"], sort_keys=True)` excluding `metadata.generation_timestamp`.
  4. Measure exact `ZIP_DEFLATED` archive sizes (`113.17 MiB` / `118.67 MB` for 8k `generated_nodes.csv` + `generated_transactions.csv` + `generated_patterns.json`) upfront to inform final iCorsi submission packaging.
- **Alternatives Considered & Why Rejected:**
  - Patching `main.py` or `tide/graph_generator.py` to log RSS/timings directly (rejected to preserve upstream behavior in `tide/`).
  - Using macOS `/usr/bin/time -l` alone without log teeing (rejected because `50 ms` `psutil` polling matches `experiments/h2_scalability.py:267` and directly enables apples-to-apples RSS comparison).
- **Downstream Impact:** `RUN-001` and `RUN-002` provide clean, reproducible baselines; `outputs/baseline_li/` is ready for `notebooks/analysis.ipynb` and Phase 2 stage profiling.

---

## DEC-003: Subprocess-Isolated Profiling Suite, Dual Scalability Sweeps & Plot Export Conventions
- **Date:** 2026-12-03
- **Owner / Area:** Member 3 / Phase 2 Profiling & Benchmarking
- **Status:** Accepted
- **Context:** Running multiple graph scales sequentially in one Python process (as in `experiments/h2_scalability.py:607-619`) allows CPython memory arenas to retain freed heap across runs, distorting RSS deltas. Moreover, `tracemalloc` and `cProfile` introduce 3–10× overhead, and `experiments/h2_scalability.py:52-231` drifts significantly from `configs/graph.yaml` (`AGENTS.md` §2).
- **Decision:**
  1. Implemented `experiments/m3_profile_suite.py` to execute **every** benchmark data point in a fresh isolated Python subprocess sequentially, polling child `psutil` RSS at `25 ms` and computing both absolute peak RSS and `delta_rss = peak_rss - rss_after_imports`.
  2. Separated wall-time/RSS sweeps (`RUN-003`, `RUN-004`) from `tracemalloc` / `cProfile` passes (`RUN-005`) so profiler overhead never contaminates scaling exponents.
  3. Conducted **both** a Paper Table 23–24 replication sweep (`RUN-003`: `Test-1k..Test-12k` × 3 seeds `42, 43, 44`) and a controlled modern `configs/graph.yaml` stage-timed sweep (`RUN-004`: `1k, 2k, 5k, 8k` × 3 seeds holding `per_account_per_day: 2` and `target_fraud_ratio: 0.0005` fixed, scaling `num_illicit_patterns` proportionally `22, 45, 112, 180`).
  4. Persisted structured benchmark outputs in git-tracked `docs/project3/profiling_results.json` and generated slide-ready Tufte-styled vector PDFs in `plots/m3_*.pdf` via `experiments/m3_generate_plots.py`.
- **Alternatives Considered & Why Rejected:**
  - Single-process `gc.collect()` loops (rejected due to CPython RSS retention across scales).
  - Running only `h2_scalability.py` without a controlled `configs/graph.yaml` sweep (rejected because `h2_scalability.py` varies `per_account_per_day` from `0.8` to `1.8` across scales and omits layering and 7 counter-leakage patterns).
- **Downstream Impact:** Powers Member 3 Slides 1–4 and Limitations slide, provides `profiling_results.json` directly for `notebooks/analysis.ipynb` (Phase 3), and leaves `tide/` and `configs/` completely unmodified.

---

## DEC-004: Clean $2\times$ Geometric Doubling Grid (`1k, 2k, 4k, 8k`) for Controlled Benchmarks
- **Date:** 2026-12-03
- **Owner / Area:** Member 3 / Phase 2 Scale Selection
- **Status:** Accepted (refines `DEC-003` scale list)
- **Context:** Initial Phase 2 runs used `1k, 2k, 5k, 8k` (and `1k, 2k, 3.5k, 5k, 8k` for clustering), which breaks constant doubling factors between intermediate steps ($2.5\times$ from `2k->5k`, $1.6\times$ from `5k->8k`).
- **Decision:** Standardized all Member 3 controlled modern benchmarks (`sweep_modern`, `bench_clustering`, `tracemalloc`, and `cProfile`) to the strict $2\times$ doubling grid **`1k, 2k, 4k, 8k` (`1,000, 2,000, 4,000, 8,000` individuals)** with proportional pattern counts `22, 45, 90, 180` (note `4k` hits `90` patterns, matching Paper §4.7's `90`-pattern LI count), pruning `3.5k` and `5k` entries from `docs/project3/profiling_results.json` while keeping `sweep_h2` at Paper Table 23's exact `1k, 2k, 3.5k, 5k, 8k, 12k` points for direct comparison.
- **Alternatives Considered & Why Rejected:** Keeping `5k` alongside `4k` (rejected so presentation tables and plots cleanly show $2\times$ step doubling ratios `1k->2k->4k->8k`).
- **Downstream Impact:** Updated `RUN-004`, `RUN-005`, `RUN-006`, `REPORT_AND_SLIDES_KB.md`, and `plots/m3_*.pdf` to `[1k, 2k, 4k, 8k]`.

---

## DEC-005: Shared Team Analysis Notebook & Reusable Helper Library (`notebooks/analysis.ipynb` + `notebooks/analysis_utils.py`)
- **Date:** 2026-12-03
- **Owner / Area:** Shared (Built by Member 3 for Members 1, 2 & 3)
- **Status:** Accepted
- **Context:** The team plan requires a single shared analysis notebook by Sat Dec 5 covering Member 3's dataset statistics (node/tx counts, degree & amount distributions, class imbalance) with reusable hooks for Member 1 (calibration vs. Paper Tables 4/5/17 across rate/weight sweeps) and Member 2 (pattern-count/layering/homophily run comparisons and 5-typology subgraph/timeline visualization). Furthermore, `generated_transactions.csv` at `8k` is `726.42 MiB` (`6.39M` rows), and auditing `experiments/dataset_statistics.py:160` revealed that upstream `compute_degree_stats()` uses `pd.Index(tx_df['src']).union(pd.Index(tx_df['dest']))`, which in pandas preserves duplicate edge multiplicities (`9.03M` entries instead of `27,517` unique active nodes), inflating mean degree `2.76×` (`1,280.1` vs. true `464.1`).
- **Decision:**
  1. Factor all loading, metric aggregation, and Tufte-style Okabe-Ito slide plotting into `notebooks/analysis_utils.py` (`load_tide_run`, `compute_run_summary`, `compare_runs`, `compare_amounts_to_paper_table4`, `summarize_patterns`, `plot_degree_distributions`, `plot_amount_distributions`, `plot_imbalance_and_temporal`, `plot_pattern_instance`) and keep `notebooks/analysis.ipynb` clean, concise, and documented (18 cells).
  2. Use fast typed CSV loading (`usecols`, `category` dtypes for `transaction_type`/`currency`, `bool` for `is_fraudulent`) and ISO date-prefix slicing (`str.slice(0, 10)`) so the full 18-cell notebook executes end-to-end on the 6.39M-row `8k` baseline in ~35 seconds.
  3. Compute true unweighted node-degree statistics directly in `analysis_utils.py` over unique active nodes (`out_deg_nz.index.union(in_deg_nz.index)`) without modifying upstream `experiments/dataset_statistics.py` (preserving the Non-Destructive Rule).
  4. Export 3 slide-ready vector PDFs (`plots/m3_dataset_degree_dist.pdf`, `plots/m3_dataset_amount_dist.pdf`, `plots/m3_dataset_imbalance_temporal.pdf`) directly from notebook execution and verify each visually.
- **Alternatives Considered & Why Rejected:**
  - *Inlining all plotting code inside notebook cells*: Rejected because Members 1 & 2 need clean one-line calls (`compare_runs`, `compare_amounts_to_paper_table4`, `plot_pattern_instance`) to analyze their own experiment folders without copy-pasting hundreds of lines of Matplotlib code.
  - *Patching `experiments/dataset_statistics.py` directly*: Rejected under the Non-Destructive Rule (`AGENTS.md` §2); instead we fix the calculation in `analysis_utils.py` and document the upstream bug in `RESULTS_LOG.md` & `REPORT_AND_SLIDES_KB.md`.
- **Downstream Impact:** Enables Members 1 & 2 to drop their experiment directories into `notebooks/analysis.ipynb` immediately; supplies all dataset summary figures and exact tables for Member 3's Slide 4 and Q&A defense.

---

## DEC-006: Non-Destructive In-Memory Benchmark & Two-Tier Equivalence Protocol for Optimizations #1–#4
- **Date:** 2026-12-03
- **Owner / Area:** Member 3
- **Status:** Accepted
- **Context:** To experimentally verify the speedups and memory savings of our top 4 low-risk optimizations (#1 dead-copy guard in `main.py:410-423`, #2 replacing $O(|V|^2)$ per-fraudster `shuffle(legit_accounts)` with $O(k)$ `random.sample` in `fraudster_background.py:131-142`, #3 fast bit-exact scalar & batched `sample_lognormal` in `amount_distributions.py:151-160`, #4 single-pass single-format buffered CSV writer in `tide/outputs/format.py:94-160`) while strictly preserving the Non-Destructive Rule (`AGENTS.md` §2: never edit `tide/` or `main.py`).
- **Decision:** Implement a standalone harness `experiments/m3_optimization_benchmark.py` that runs 3 isolated subprocesses under `PYTHONHASHSEED=0` on `configs/graph.yaml` (`8,000` individuals, `seed=42`):
  1. `upstream`: unmodified `main.py` pipeline.
  2. `opt_exact` (`#1 + #3 + #4`): verifies **100% SHA-256 bit-for-bit identity** across all 4 output files (`nodes`, `edges`, `transactions`, canonical `patterns`).
  3. `opt_full` (`#1 + #2 + #3 + #4`): verifies **100% SHA-256 identity** of `nodes` and canonical `patterns` plus two-sample KS & per-type statistical equivalence on all `6.39M` transactions (since replacing $O(|A_L|)$ Fisher-Yates `shuffle` with $O(k)$ `random.sample` preserves the exact uniform-without-replacement distribution while consuming fewer RNG calls per account).
- **Alternatives Considered & Why Rejected:** Patching `tide/` directly on a branch (rejected so upstream behavior in the workspace stays untouched for teammates and final submission).
- **Downstream Impact:** Logged as `RUN-009` in `RESULTS_LOG.md` and `docs/project3/optimization_benchmark_8k.json`; provides concrete empirical proof of our optimization claims for Member 3 slides and Q&A defense.

---

## DEC-007: Member 3 Final Presentation Structure (5 Main Slides + 2 Q&A Backups)
- **Date:** 2026-12-03
- **Owner / Area:** Member 3 / Slides & Presentation
- **Status:** Accepted
- **Context:** Total team presentation is 15 minutes (+ 10 min Q&A), giving Member 3 ~4.5–5 minutes for computational architecture/profiling, generated dataset summary statistics, and the closing limitations slide (`DAFD_Project_3 (1).pdf` §2; team split in `AGENTS.md` §1). An initial 7-slide optimization-heavy draft spent 4 slides on hypothetical optimizations/Rust and omitted required summary statistics and limitations.
- **Decision:** Lock Member 3's deck to **5 main slides (`~4m 45s`) + 2 Q&A backup slides**:
  1. **Slide 1 (50 s):** Architecture, Stack & Algorithmic Complexity (4-step pipeline, `nx.DiGraph` overwrites, `821×` clustering speedup, hidden $O(|V|^2)$ `FraudsterBackground` `shuffle`).
  2. **Slide 2 (65 s):** Profiling & Scaling vs. Paper (H2 replication $\alpha=1.063$ vs. Paper $1.164$, 8 GB swap artifact explaining Paper's $\alpha_{\text{mem}}=0.627$, modern `8k` stage breakdown + `+3.85 GiB` dead copy).
  3. **Slide 3 (70 s):** Bit-Exact Optimization, Struct Memory & Parallel Ceiling (**bit-exact `opt_exact` only** — `170.6 s → 92.3 s` / `1.85×`, `-38.4%` RAM, 100% SHA-256 identical; language-agnostic `40 B` aligned struct vs. `543 B` Python heap / `744 B` RSS; Amdahl's Law on $P=8$ cores comparing serial `nx.DiGraph` merge `~32 s` vs. `src`-sharded struct maps `~16 s`). Non-bit-safe optimizations and Rust details moved out of main flow (Backup only if asked).
  4. **Slide 4 (55 s):** Generated Dataset Summary Statistics (`8k` LI baseline vs. Paper Tables 4/5/6, true degree vs. `dataset_statistics.py:160` `2.76×` bug, SHA-256 reproducibility).
  5. **Slide 5 (45 s):** Limitations & Critical Assessment (Paper §5.2.3 + assumption circularity `[3]` + code-audit traps).
  - **Backup A & B (Q&A):** Non-bit-safe optimizations & calibration impact (`opt_full`, columnar multi-edges halving `0.10%` fraud rate) + detailed `cProfile`/determinism & struct/cache-line breakdown.
- **Alternatives Considered & Why Rejected:**
  - *7-slide optimization + Rust rewrite deck*: Exceeds 4.5–5 min budget, omits graded brief items (summary stats, limitations), and over-indexes on speculative language rewrites instead of language-agnostic systems principles.
  - *Including non-bit-safe optimizations on Slide 3*: Crowds Slide 3 and opens distracting RNG/calibration caveats during the main 5-minute window.
- **Downstream Impact:** Guides slide authoring (due Mon Dec 7), merged deck assembly (Tue Dec 8), and optional generation of `plots/m3_optimization_memory_amdahl.pdf` for Slide 3.

---

## DEC-008: Projection-First Slide Overhaul & Plain-English De-Jargoning for Mixed Audience
- **Date:** 2026-12-03
- **Owner / Area:** Member 3 / Presentation Polish
- **Status:** Accepted (refines `DEC-007`)
- **Context:** Critical review of the initial Beamer draft revealed four presentation-grade flaws for a mixed Finance/Economics/Data-Science classroom: (1) cramped 6.8 pt text inside cards; (2) 7-panel microscopic chart grids on Slides 2 and 4; (3) unexplained CS jargon, internal `RUN-XXX` IDs, and `.py:line` clutter on main slides; and (4) an implicit config mismatch on Slide 2 (`h2_scalability.py` `28 s / 3 GB` next to `graph.yaml` `162 s / 8.2 GB`) plus an inconsistent `7.88 GiB` vs. `8.15 GiB` RAM figure across slides.
- **Decision:**
  1. Built dedicated, projection-readable vector PDFs (`experiments/m3_generate_slide_plots.py`, 12–15 pt fonts, zero legend collisions, consistent SI GB units): `plots/slide1_clustering.pdf` (1 bold chart), `plots/slide2_scaling_paper_vs_ours.pdf` (2 panels: H2 time & linear memory), `plots/slide3_bottlenecks_headroom.pdf` (3 plain-English panels for default 8k run), `plots/slide4_dataset_overview.pdf` (2 panels: amounts + degree overlap), and `plots/slide_backup_collisions.pdf`.
  2. Rebuilt `slides/member3_slides.tex` at standard Beamer 10pt (`~18–20 pt` projected equivalent), stripped all `RUN-XXX` IDs and `.py:line` references from the 5 main slides (moving code references to a tidy Q&A box on Backup B), unified all `8k` baseline figures to `RUN-009` SI units (`171 s`, `8.5 GB` peak, `4.8 GB` graph), explicitly bridged Slide 1's $N^2$ shuffle to Slide 2's near-linear `1k–8k` curve, and explicitly separated Slide 2's legacy H2 benchmark config from Slide 3's full 1-year default config.
  3. Replaced opaque Backup A labels (`opt_full (+#2)`) with plain-English descriptions.
- **Alternatives Considered & Why Rejected:** Reusing the dense 4-panel / 5-panel technical report plots (`plots/m3_*.pdf`) directly in slides (rejected because axis labels and legends are unreadable past Row 3 in a lecture hall; those full plots remain available in `plots/` for reference and the shared notebook).
- **Downstream Impact:** Finalized `slides/member3_slides.tex` and `slides/member3_slides.pdf` (visually verified across all 8 pages) ready for Mon Dec 7 team merge.

---

## DEC-009: Member 2 Cross-Audit Corrections to Fraud-Rate Attribution, Degree Plot & Shuffle Count
- **Date:** 2026-12-07
- **Owner / Area:** Member 3 / Cross-Team Verification & Slide Polish
- **Status:** Accepted (supersedes the "halves `0.10%` fraud rate" note in `DEC-007` and refines `DEC-008`)
- **Context:** Member 2 (fraud injection lead) reviewed our slides and KB and flagged 5 points (`RUN-011` independently verified all 5 against `configs/graph.yaml` `8k` `seed=42` and `outputs/baseline_li/`):
  1. Pre-overwrite fraud rate is already `0.0941%` (`7,682 / 8,165,649`, 3-seed mean `0.0958%`) vs. post-overwrite `0.1015%` (`+0.0075 pp`), so keeping parallel edges does *not* halve the rate to `~0.05%`.
  2. The `0.05% → 0.10%` gap is caused primarily by the `15.36M` background budget only filling to `8.16M` (`53.1%`), not by `nx.DiGraph` overwrites.
  3. On Slide 5b, `account_36652` (global cash node, degree `41,630`) is artifactually labelled `is_fraudulent=True`, and `layering=False` drops fraud-labelled nodes from `5,591 → 1,616` (`~71%` are layering intermediaries).
  4. `FraudsterBackground` iterates over `7,107` `(account, fraudster)` pairs vs. `2,085` with `layering=False` (`3.41×` inflation from over-broad labelling + `_get_owned_accounts()` returning outgoing fraud edges on `ACCOUNT` nodes), executing `3,564` budget-capped full shuffles of `30,859` legit accounts (`RUN-011`).
  5. Slide 2's Step 4a label said `10` background patterns instead of all `11` registered in `tide/patterns/background/manager.py:25-35`.
- **Decision:**
  1. Excluded `account_36652` from `plots/slide4_dataset_overview.pdf` Panel (b), retitled it `"(b) Fraud-Labelled Accounts Are Busier"`, and added a callout citing Member 2's layering-hop audit.
  2. Retitled `plots/slide_backup_collisions.pdf` Panel (b) to `"(b) Realized Fraud Rate ≈ 2× Target (Unfilled Budget)"`.
  3. Updated `slides/member3_slides.tex` (Slide 2 table/box, Slide 6 bullet, Backup A card), `slides/member3_script.md`, and `docs/project3/REPORT_AND_SLIDES_KB.md` to match all 5 verified findings.
- **Alternatives Considered & Why Rejected:** Keeping `account_36652` in Slide 5b or leaving the inaccurate "overwrites double/halve fraud rate" explanation in Backup A / Slide 6 (rejected because independent verification proved both claims false).
- **Downstream Impact:** Ensures zero contradiction between Member 2's and Member 3's slides ahead of the Tue Dec 8 rehearsal.
