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

---

## DEC-201: Create the Member 2 environment
- **Date:** 2026-12-07
- **Owner / Area:** Member 2 / Environment
- **Status:** Accepted
- **Context:** DEC-001 specifies a Python 3.12 analysis stack; `tide/utils/random_instance.py:12` requires NumPy.
- **Decision:** Created `.venv` with Homebrew Python 3.12.13 and installed the DEC-001 named packages plus pytest and editable Tide. The principal package versions match DEC-001: NumPy 2.5.5, pandas 3.1.2, SciPy 1.18.1, psutil 7.2.2, matplotlib 3.11.2, seaborn 0.13.2, Jupyter 1.1.1, ipykernel 7.4.0, setuptools 84.2.1. No forex-python; currency conversion is disabled.
- **Alternatives Considered & Why Rejected:** The old Member 2 virtual environment uses Python 3.14 and lacks the full profiling stack.
- **Downstream Impact:** Run scripts use `.venv/bin/python`; network access was needed to install packages.

## DEC-202: Apply comparison patches in memory
- **Date:** 2026-12-07
- **Owner / Area:** Member 2 / Wrapper
- **Status:** Accepted
- **Context:** `main.py` runs its CLI under `__main__`, and existing Tide files must remain unchanged.
- **Decision:** `experiments/m2_run.py` transforms selected source lines in memory via an import loader, checks the old text at every transformed location, and executes the similarly transformed `main.py` under `__main__`. The patch fragments were extracted from Member 2's `bd0021c..4063add`, excluding the sorted-list changes. `PYTHONHASHSEED=0` fixes set iteration for cross-process comparisons; RNG seed remains 42. `--fix all` selects all five behavior changes.
- **Alternatives Considered & Why Rejected:** Editing Tide or writing a patched copy risks changing the baseline. Unverified monkey patches can silently diverge from upstream.
- **Downstream Impact:** Headline runs use annotation only; fixes are explicitly selected for comparison. If source lines change, the wrapper fails instead of silently applying a stale patch.

## DEC-203: Annotate layering without changing draws
- **Date:** 2026-12-07
- **Owner / Area:** Member 2 / Wrapper
- **Status:** Accepted
- **Context:** `tide/patterns/base.py:634` creates layering transactions; the exporter derives transaction columns from the dataclass.
- **Decision:** Transform the dataclass definition before import, default `is_layering` to false, set it on layering hops, and add it to pattern JSON. `--no-annotate` suppresses all metadata changes. Gate results are in RUN-201.
- **Alternatives Considered & Why Rejected:** Adding a dataclass attribute after import does not add an exporter field.
- **Downstream Impact:** Annotated CSVs gain one column and pattern JSON gains one key per transaction.

## DEC-204: Restrict comparison fraud-node labels
- **Date:** 2026-12-07
- **Owner / Area:** Member 2 / Fraud labels
- **Status:** Accepted
- **Context:** `tide/graph_generator.py:255` labels every pattern-edge endpoint, including cash and layering intermediaries.
- **Decision:** Only with `--fix label_rule`, label core endpoints and layering origins after excluding layering destinations and the cash account; require annotation. Original labels remain the default.
- **Alternatives Considered & Why Rejected:** Changing the upstream generator would contaminate headline comparisons.
- **Downstream Impact:** Fraud-node ratios from this flag are explicitly labelled fixed and cannot be compared as original-code measurements.

## DEC-205: Configure focused Member 2 experiments
- **Date:** 2026-12-07
- **Owner / Area:** Member 2 / Experimental design
- **Status:** Accepted
- **Context:** `tide/patterns/base.py:327-329,563` reads risk sampling and clustered-intermediary settings independently.
- **Decision:** Copy the 18 existing Member 2 configs unchanged; create six 2,000-individual E4b configs varying high-risk ratio 0.15, 0.40, 0.80 and clustered intermediaries false/true, and a 300-individual gate with 60 patterns, target disabled and rate 0.2. Run large sets only under user control.
- **Alternatives Considered & Why Rejected:** Reusing the old fixed outputs as headline results would conflate implementation changes with configuration effects.
- **Downstream Impact:** Large E1–E4b and fix A/B outputs are pending; see the run script and RUN-201 for gate limitations.

## DEC-206: Report transaction shares and preserve layering provenance
- **Date:** 2026-12-07
- **Owner / Area:** Member 2 / Analysis and figures
- **Status:** Accepted
- **Context:** Generator fraud statistics count all graph edges (`tide/graph_generator.py:598-604`), whereas the team definition uses transaction edges; annotation is required to distinguish layering hops (DEC-203).
- **Decision:** `experiments/m2_metrics.py` streams transaction CSVs, counts true fraud labels and total transactions, reads node counts and log homophily, and hashes outputs. It labels `transactions - fraud` as surviving background; the budget is based on yielded fraud. User executes large-file passes. `experiments/m2_pattern_figure.py` selects the smallest recorded LI instance of each type, uses inferred roles and recorded `is_layering`, and saves a vector PDF; role inference is not ground truth.
- **Alternatives Considered & Why Rejected:** Graph-edge shares include ownership; treating yielded minus surviving edges as a total collision count would overstate what is known. Inferred layering from topology is ambiguous.
- **Downstream Impact:** Transaction summary in `outputs/m2/summary/combined_summary.csv`; RUN-203 records values and plot provenance. Paper comparisons retain their stated denominators.

## DEC-207: Compare E2 budgets to surviving background
- **Date:** 2026-12-07
- **Owner / Area:** Member 2 / E2 plots
- **Status:** Accepted
- **Context:** The target budget is computed before the background generators run (`tide/graph_generator.py:564-590`), while the simple directed graph can overwrite edges.
- **Decision:** Plot configured target budget alongside surviving transaction count minus surviving fraud, and label the latter explicitly as surviving background. Show the observed transaction-only share separately. For the RFM timing check compare withdrawal timestamps with the last recorded non-layering inflow to the same account; do not infer balances or overdrafts.
- **Alternatives Considered & Why Rejected:** Calling surviving edges the actual number generated or claiming their gap proves a single cause would conflate generator underfill with collisions.
- **Downstream Impact:** `plots/m2_share_vs_patterns.pdf`, `experiments/m2_pattern_check.py`, RUN-203 and RUN-204.

## DEC-208: Restrict E3 path measurements to unambiguous chains
- **Date:** 2026-12-07
- **Owner / Area:** Member 2 / Layering analysis
- **Status:** Accepted
- **Context:** Pattern JSON marks individual layering hops but does not identify chains, and intermediary accounts may be reused.
- **Decision:** `experiments/m2_chain_lengths.py` counts only roots with exactly one marked arrival and one possible subsequent transfer at each intermediary, consistent timestamps and no cycle; report retained and candidate counts with mean hop count. `experiments/m2_layering_figure.py` compares per-instance yielded transaction means by pattern type.
- **Alternatives Considered & Why Rejected:** Assigning all transfers to chains would fabricate path identities when endpoints are reused.
- **Downstream Impact:** RUN-205, `plots/m2_layering.pdf`, and any presentation of path lengths; selection bias remains possible.

## DEC-209: Audit only identifiable pattern counts
- **Date:** 2026-12-07
- **Owner / Area:** Member 2 / Pattern compliance
- **Status:** Accepted
- **Context:** Exported pattern JSON does not record the camouflage draw or identify individual layering chains, so some generator constraints cannot be reconstructed reliably.
- **Decision:** Start with a labelled partial count audit of Front Business deposits, Rapid withdrawals, Overseas deposits, and Synchronised deposits against `configs/patterns.yaml`; leave other constraints explicitly unassessed. Retain the separate same-account timing check in RUN-203.
- **Alternatives Considered & Why Rejected:** Treating an amount in a legitimate range as proof of a camouflage draw, or guessing chain membership, would invent hidden provenance.
- **Downstream Impact:** `experiments/m2_pattern_compliance.py`, RUN-207; E6 is not complete until the remaining applicable constraints are assessed or their unobservability justified.

## DEC-210: Count degree per unique active node
- **Date:** 2026-12-07
- **Owner / Area:** Member 2 / Distribution figure
- **Status:** Accepted
- **Context:** RUN-008 identified multiset-union inflation in an older degree helper. Transaction edges, not ownership edges, are the agreed denominator.
- **Decision:** Stream transaction CSV once; count both endpoints per transaction in a node-keyed counter, including only nodes incident to a transaction, and histogram amounts separately by transaction label. Use nominal amount units because currencies are mixed and currency conversion was disabled.
- **Alternatives Considered & Why Rejected:** Using the old `dataset_statistics.py` degree calculation overcounts repeated nodes (RUN-008); interpreting nominal values as a single converted currency would be misleading.
- **Downstream Impact:** `experiments/m2_distribution_plots.py`, `plots/m2_m2_e1_li_distributions.pdf`, RUN-203 supplement.

## DEC-211: Guard wrapper insertion anchors
- **Date:** 2026-12-07
- **Owner / Area:** Member 2 / Wrapper robustness
- **Status:** Accepted
- **Context:** A zero-line insertion has no old text to compare, so checking only replaced lines would not catch upstream changes near the annotation insertion points.
- **Decision:** Check both original neighboring lines for each in-memory insertion before applying it; fail closed if either changes. This adds no generation or random draws. The existing selected-patch and behavioral tests passed after the guard was added.
- **Alternatives Considered & Why Rejected:** Blindly inserting by old line number can silently patch an unrelated location after source drift.
- **Downstream Impact:** `experiments/m2_run.py`; outputs in RUN-201 and RUN-203–209 were produced before this fail-closed guard was added, but the guard does not alter transformed source when anchors match.

## DEC-212: Keep cleanup explicit and accept E4b run names
- **Date:** 2026-12-07
- **Owner / Area:** Member 2 / Run management
- **Status:** Accepted
- **Context:** `experiments/m2_run_all.sh` reserves deletion for its interactive opt-in cleanup subcommand; its original run-name expression omitted E4b names.
- **Decision:** Permit the `m2_e4b_...` names in that subcommand while keeping the LI baseline protected and `rm -i` interactive. No cleanup was performed.
- **Alternatives Considered & Why Rejected:** Automatically deleting raw output after analysis would remove user data without an explicit choice.
- **Downstream Impact:** Optional cleanup syntax `bash experiments/m2_run_all.sh cleanup m2_e4b_r15_ci0`; no experiment results changed.

## DEC-213: Separate homophily comparisons by graph scale
- **Date:** 2026-12-07
- **Owner / Area:** Member 2 / Figures and interpretation
- **Status:** Accepted
- **Context:** E4 uses 8,000 individuals and changes several settings (RUN-206); E4b uses 2,000 and crosses two settings (RUN-208). Their raw homophily levels are not directly attributable to a single setting.
- **Decision:** Render E4 and E4b in separate, explicitly labelled columns, each with separate axes for node and edge measures, and include a caption directing comparisons within each scale. The two columns have independent axis scales.
- **Alternatives Considered & Why Rejected:** Placing both families on the same axis invites an unsupported interpretation of the large cross-scale difference as an effect of risk selection or clustering.
- **Downstream Impact:** `experiments/m2_homophily_figure.py`, `plots/m2_homophily.pdf`, and the Member 2 figure registry.

---

## DEC-101: Member 1 Parameter Sensitivity Grid (`configs/m1_exp_A..G.yaml`)
- **Date:** 2026-12-07
- **Owner / Area:** Member 1 / Legitimate Behavior & Calibration
- **Status:** Accepted
- **Context:** To isolate how Tide's normal-activity parameters affect transaction volume, type shares, structuring overlap, and illicit ratios without confounding scale effects (`configs/graph.yaml:19-178`).
- **Decision:** Run 7 single-factor configs at `1,000` individuals (`22` illicit patterns, `seed=42`, `365` days) varying: (`A`) baseline `rate=2, cap=0.0005`; (`B`) `rate=1`; (`C`) `rate=4`; (`D`) `randomPayments` transfer probability `0.20 -> 0.45` (`payment 0.45 -> 0.20`); (`E`) all 7 counter-leakage pattern weights `-> 0.0`; (`F`) `target_fraud_ratio: null, rate=1`; (`G`) `target_fraud_ratio: null, rate=2`.
- **Alternatives Considered & Why Rejected:** Running all 7 ablations at `8,000` individuals (~3 min + ~1.6 GB each) adds redundant compute/disk cost while delivering identical directional findings as `1,000`-individual controlled runs.
- **Downstream Impact:** Logged as `RUN-101` (`docs/project3/m1_results.json`), plotted in `plots/m1_experiments.pdf`, and integrated into `notebooks/analysis.ipynb` and Slides 3–5 / Backup A.

---

## DEC-102: Standardizing Member 1 Upload Artifacts to Repository & `AGENTS.md` Conventions
- **Date:** 2026-12-07
- **Owner / Area:** Member 3 / Repository Organization & Cross-Team Integration
- **Status:** Accepted
- **Context:** Commit `d0347981e2b6f020da2455ddcd2f3f50bbed68d9` uploaded Member 1's configs (`configs/exp_*`), scripts (`experiments/analyze_amounts.py`, `plot_member1.py`, `run_experiments.sh`), summaries (`runs/exp_*/summary.txt`), and `.gitignore`-excluded PNGs (`plots/member1_*.png`) without `m1_` naming, `RESULTS_LOG.md`/`DECISIONS.md` entries, or vector PDF figures required by `AGENTS.md` §2–4.
- **Decision:**
  1. Renamed Member 1 configs to `configs/m1_exp_*.yaml` (`m1_` prefix matching `m2_` and `m3_`).
  2. Preserved all 7 run summaries in git-tracked `docs/project3/m1_results.json` and `RESULTS_LOG.md` (`RUN-101`), removing the non-standard `runs/` tree.
  3. Replaced ad-hoc scripts with `experiments/m1_analyze_amounts.py`, `experiments/m1_generate_plots.py`, and `experiments/m1_run_all.sh` (writing to `outputs/m1/<run>/`), sharing helpers in `notebooks/analysis_utils.py`.
  4. Converted Member 1's figures to Okabe-Ito vector PDFs (`plots/m1_amount_distributions.pdf`, `plots/m1_experiments.pdf`) and removed the deprecated `.png` files.
- **Alternatives Considered & Why Rejected:** Leaving mixed naming (`exp_*`, `runs/`, `.png` alongside `m2_*`, `outputs/`, `.pdf`) creates `.gitignore` confusion and code duplication in the unified notebook.
- **Downstream Impact:** All 3 members follow consistent `m{1,2,3}_*` conventions, git-tracked JSON ledgers, and vector PDFs.

---

## DEC-010: Unified Team Analysis Notebook & Merged Slide Deck Consolidation
- **Date:** 2026-12-07
- **Owner / Area:** Shared / Notebook & Merged Slide Deck
- **Status:** Accepted (extends `DEC-005`, `DEC-008`, `DEC-009`; slide deck cut refined in `DEC-011`)
- **Context:** With all three members' analyses and datasets complete ahead of the Tue Dec 8 rehearsal and Thu Dec 10 13:00 iCorsi deadline (`AGENTS.md` §1), we needed a single executable analysis notebook and a unified 15-minute (+ 10-minute Q&A) slide deck free of cross-member contradictions.
- **Decision:**
  1. Consolidated Member 1 (`m1_results.json`), Member 2 (`m2_results.json`, plus 5-pattern visualizers), and Member 3 (`outputs/baseline_li/`, `profiling_results.json`, `optimization_benchmark_8k.json`) into one end-to-end executable `notebooks/analysis.ipynb` powered by `notebooks/analysis_utils.py`.
  2. Added `experiments/m2_slide_pattern_figure.py` (`plots/slide_m2_patterns.pdf`) for a crisp 16:9 1×5 topology overview without touching `experiments/m2_pattern_figure.py` or `plots/m2_patterns.pdf`.
  3. Initialized the merged Beamer Metropolis + Okabe-Ito slide deck pipeline in `slides/` (`RUN-012`), subsequently refined into `slides/presentation.tex` → `slides/presentation.pdf` in `DEC-011`.
- **Alternatives Considered & Why Rejected:** Merging three separate PDFs with mismatched layouts, fonts, or contradictory claims (rejected in favor of a single visually verified Metropolis + Okabe-Ito deck).
- **Downstream Impact:** Unified codebase, plots, and notebook backing the final `slides/presentation.pdf` deliverable (`RUN-012`).

---

## DEC-011: Final Story-First 13-Slide Presentation (`slides/presentation.{tex,pdf}`), Plan & Script
- **Date:** 2026-12-07
- **Owner / Area:** Shared / Final 15-Minute Presentation
- **Status:** Accepted (canonical final presentation extending `DEC-010`)
- **Context:** To maximize pacing comfort and visual breathing room inside the **15:00 maximum** (`DAFD_Project_3 (1).pdf` §2), the team presentation should follow one continuous detective narrative (`SCQA`) without rushing or crowding slides.
- **Decision:**
  1. Created `slides/storytelling_plan.md` mapping the 3-Act story spine (*Act I: Normal World* → *Act II: Hidden Crime* → *Act III: Under the Hood*), causal breadcrumbs (*Clue #1* fixed budget slices → *Surprise #2* `2×` fraud rate; *Clue #2* `3.5×` node-label inflation → `$O(N^2)$` camouflage trap; plus *Surprise #1* rate masked by fraud cap and *Surprise #3* `21%` edge overwrites & 8 GB laptop swap ceiling), and equal speaker pacing totaling **14m 15s** (`4:40` M1 + `4:45` M2 + `4:50` M3).
  2. Tightened the main presentation to **13 main slides** (+ Title + **7 Q&A Backups A–G** = 21 pages): folded Calibration Verdict into Slides 2–3, moved confounded homophily (`Backup C`), dense E6 pass-rate table (`Backup D`), `1.85×` optimization waterfall (`Backup E`), collision/shuffle ablation (`Backup F`), and 40-byte struct/Amdahl analysis (`Backup G`) to the Appendix.
  3. Built `slides/presentation.tex` → `slides/presentation.pdf` (compiled cleanly with **0 errors, 0 Overfull warnings** across all 20 content/backup slides; all 21 pages visually verified) and synced `slides/presentation_script.md` with exact timestamps, visual cues, and a Q&A Backup cheat sheet.
- **Alternatives Considered & Why Rejected:** Packing 16+ main slides into a hurried 15-minute slot or repeating recap points on standalone summary slides.
- **Downstream Impact:** Canonical deck (`slides/presentation.pdf`) and speaking script (`slides/presentation_script.md`) for Tue Dec 8 team rehearsal and `slides.pdf` in the Dec 9 iCorsi `.zip` upload.

---

## DEC-214: Member 2 slides follow the team deck and run exactly 5:00
- **Date:** 2026-12-07
- **Owner / Area:** Member 2
- **Status:** Accepted
- **Context:** `origin/master` (`5d03b47`) adds the team's `slides/final_presentation.tex` and `slides/final_script.md`. In them, slides 6–10 are Member 2's (Act II), timed at 4:50. The user requires Member 2's part to last exactly 5:00. M2_TODO Phase 7 planned four slides of about 4:30 using Member 3's template; the team format replaces that plan.
- **Decision:** `slides/member2_slides.tex` copies the preamble of `final_presentation.tex` (no `\input`), keeps team slides 6–10 and Backups B–C, and compiles to `slides/member2_slides.pdf`. Text changes against the team version: slide 9 is labelled "patched multigraph" and says "main cause … overwrites add <0.01 pp (one seed)" instead of "Root Cause Proven … +0.008 pp" (RUN-210: 0.1015% − 0.0941% = 0.0074 pp, one seed; the comparison does not cleanly separate the two effects). Slide 10 gives E4b ranges of 0.53–0.57 → 0.46–0.47 (RUN-208) instead of 0.54 → 0.47, and ends with the Act III hand-off. Slide 6 says "two-thirds" (16/24 countries) instead of "66% of all entities". Backup B labels fix rows "Patched". `slides/member2_script.md` sets slots of 55/65/60/65/55 s: 679 spoken words at 145 wpm plus nine 2 s figure pauses.
- **Alternatives Considered & Why Rejected:** Editing `final_presentation.tex` directly was rejected because the team owns that file and Member 2 adds only new files. The 4-slide 4:30 plan was rejected because the team has already merged five Member 2 slides. Adapting to the 13-slide `slides/presentation.tex` (DEC-011, Member 2 = slides 5–8, 4:45) was considered after the pull; on 2026-12-07 the user chose to keep the 16-slide `final_presentation.tex` layout.
- **Downstream Impact:** If the team accepts the text changes, they need porting into `final_presentation.tex` slides 6, 9 and 10, and `final_script.md` Act II should take the new script (4:40–9:40, which moves Act III by 10 s). The deck needs `plots/slide_m2_patterns.pdf` from `origin/master`.

---

## DEC-215: Member 2 slides follow the 13-slide team deck and run 4:45 (supersedes DEC-214)
- **Date:** 2026-12-09
- **Owner / Area:** Member 2
- **Status:** Accepted (supersedes DEC-214)
- **Context:** `origin/master` `0afdc8f` (Dobri, 2026-12-07) deletes `slides/final_presentation.{tex,pdf}` and `slides/final_script.md` and makes the 13-slide `slides/presentation.tex` the only team deck (DEC-010/DEC-011 as revised there). Member 2 owns slides 5–8 there, slot 4:40–9:25 (4:45), with homophily moved to Backup C and the E6 audit to Backup D. DEC-214's 16-slide version no longer matches any team file. On 2026-12-09 the user chose to adapt.
- **Decision:** `slides/member2_slides.tex` now copies the preamble of `presentation.tex` (no `\input`) and team slides 5–8 plus Backups B–D, and compiles to `slides/member2_slides.pdf` (8 pages, no content Overfull warnings). The DEC-214 corrections carry over: slide 5 says "two-thirds" instead of "66% of all entities"; slide 8 labels the multigraph run "patched", says overwrites add "<0.01 pp (one seed)" instead of "+0.008 pp", shows the config target (0.05% / 0.09%) in the first pill instead of "Matches Table 6" (the Table 6 match is spoken), and ends with the Act III hand-off; Backup B labels fix rows "Patched"; Backup C gives E4b ranges 0.53–0.57 → 0.46–0.47 and edge ≈ 0.002 (RUN-208) instead of 0.54 → 0.47 and 0.0019. `slides/member2_script.md` uses the team slots 65/75/70/75 s: 634 spoken words at 145 wpm plus ten 2 s figure pauses ≈ 4:42. Homophily moves to the Q&A pointers. The 16-slide versions are kept outside the repo as scratch backups only.
- **Alternatives Considered & Why Rejected:** Keeping the 16-slide 5:00 version (DEC-214) was rejected because its team deck no longer exists. Editing `presentation.tex` directly was rejected because the team owns it and Member 2 adds only new files.
- **Downstream Impact:** If the team accepts the text changes, they need porting into `presentation.tex` slides 5 and 8 and Backups B–C, and into `presentation_script.md` Act II. Act II timing is unchanged (4:40–9:25), so Act III does not move.

---

## DEC-216: One merged Member 2 deck in `slides/member2/`, notes kept apart
- **Date:** 2026-12-09
- **Owner / Area:** Member 2
- **Status:** Accepted (updates file locations in DEC-215)
- **Context:** After DEC-215, `slides/` held a standalone Member 2 deck (`member2_slides.*`), its script (`member2_script.md`) and a merged team deck with its script, all loose next to the team's files. `origin/master` `0afdc8f` was pulled, which removes the obsolete `final_presentation.*` and `final_script.md`.
- **Decision:** All Member 2 slide files live in `slides/member2/`: `member2_merged_presentation.tex` → `.pdf` (team `presentation.tex` with Member 2's slides 5–8 and Backups B–D, 21 pages; figure paths `../../plots/`; compile from `slides/member2/`). Speaker notes live apart in `slides/member2/notes/member2_merged_script.md` (team script with Member 2's Act II, the Act II timing table and the Member 2 Q&A pointers). The standalone `member2_slides.{tex,pdf}` and `member2_script.md` were moved to the macOS Trash on the user's request; their content is in the merged files. Team files in `slides/` are unchanged.
- **Alternatives Considered & Why Rejected:** Keeping the standalone deck for solo rehearsal was rejected as a duplicate. Moving the team's scripts into a notes folder was rejected because the team owns them.
- **Downstream Impact:** If the team adopts Member 2's text, they copy slides 5–8 and Backups B–C from `slides/member2/member2_merged_presentation.tex` into `slides/presentation.tex`.

---

## DEC-217: Speaker names on the team deck's title slide
- **Date:** 2026-12-09
- **Owner / Area:** Member 2 (team file, at the user's request)
- **Status:** Accepted
- **Context:** The title slide of `slides/presentation.tex` read "Team Presentation (Members 1, 2 \& 3)".
- **Decision:** The `\author` line in `slides/presentation.tex` and in `slides/member2/member2_merged_presentation.tex` now reads "Tze Qing Ginnie Lee, Michelangelo Bettini and Dobri Trifonov"; both PDFs were recompiled (21 pages each). This is the only edit to the team-owned `presentation.tex`, an exception to M2_TODO rule 1 that the user approved on 2026-12-09.
- **Alternatives Considered & Why Rejected:** Changing only the merged deck was rejected by the user.
- **Downstream Impact:** The team should know `presentation.tex`/`.pdf` changed before the next commit to it.

---

## DEC-218: Speaker first names replace M1/M2/M3 labels; consolidated Member 2 report
- **Date:** 2026-12-09
- **Owner / Area:** Member 2 (team deck edit at the user's request)
- **Status:** Accepted (extends DEC-217)
- **Context:** The decks labelled acts and backups "M1/M2/M3" and "Member 1/3". The user asked for names in author order (Tze Qing Ginnie Lee, Michelangelo Bettini, Dobri Trifonov), using "Ginnie" for the first. Member 2's work was spread across KB §2, RUN-201–211, DEC-201–217 and older notes in `prj_3/`.
- **Decision:** In `slides/presentation.tex` and `slides/member2/member2_merged_presentation.tex`: roadmap boxes read "Act I --- Ginnie", "Act II --- Michelangelo", "Act III --- Dobri", with the act names moved into each box's first line so the titles fit; backup titles read "(Ginnie Q\&A)", "(Michelangelo Q\&A)", "(Dobri Q\&A)"; "Member 1/3" box labels and the Act III hand-off use first names; "M3 Audit Map" became "Audit Map". Both PDFs recompiled (21 pages, no new warnings). Speaker scripts still say "Member 1/2/3". Added `docs/project3/M2_REPORT.md`, a single Member 2 report summarising method, results E1–E6 and fix comparisons, with every number traced to RUN entries or `m2_results.json`.
- **Alternatives Considered & Why Rejected:** Full names in box titles wrapped onto two lines.
- **Downstream Impact:** The team should know `presentation.tex`/`.pdf` changed again before committing to them.

---

## DEC-219: "Part 1/2/3" replaces "Act I/II/III"
- **Date:** 2026-12-09
- **Owner / Area:** Member 2 (team files edited at the user's request)
- **Status:** Accepted (extends DEC-218)
- **Context:** The user found the theatrical "Act" framing unsuitable for a technical talk.
- **Decision:** Visible "Act I/II/III" became "Part 1/2/3", and "three acts" became "three parts", in `slides/presentation.tex`, `slides/member2/member2_merged_presentation.tex`, `slides/presentation_script.md` and `slides/member2/notes/member2_merged_script.md`. LaTeX comments, `storytelling_plan.md` and earlier DEC/KB entries keep the old wording. Both PDFs recompiled (21 pages, no new warnings).
- **Alternatives Considered & Why Rejected:** "Section" and "Chapter" read as document structure rather than speaker hand-offs.
- **Downstream Impact:** Team members should rehearse from the updated scripts.
