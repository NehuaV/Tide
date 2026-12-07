# AGENTS.md — DAFD Project 3 (Tide) Agent Guide & Documentation Protocol

This repository is the workspace for **USI Data Analytics for Fraud Detection (Fall 2026) — Project 3: Synthetic data generation for fraud and anomaly detection** (brief: `DAFD_Project_3 (1).pdf`). The system under study is **Tide** (*van den Beukel, Rožanec, & Varbanescu, 2026*, `arXiv:2603.01863`; local PDF: `Tide.pdf`).

All AI agents working in this repository must follow the operational rules and **mandatory documentation protocol** below so that every decision, profiling measurement, experimental result, code-vs-paper finding, and figure is cleanly captured for the presentation slides, 10-minute Q&A defense, report notes, and final `.zip` submission.

---

## 1. Project Overview, Team Roles & Hard Deadlines

### Deliverables & Schedule
- **Thu Dec 3, 2026**: Environment setup & default baseline run verified by all team members.
- **Sat Dec 5, 2026**: Shared analysis notebook (`notebooks/analysis.ipynb`) delivered by Member 3 for Members 1 & 2 to reuse.
- **Mon Dec 7, 2026**: Individual slides drafted.
- **Tue Dec 8, 2026**: Merged slide deck (15-minute presentation + 10-minute Q&A) and first rehearsal.
- **Wed Dec 9, 2026** (ahead of **Thu Dec 10, 2026 at 13:00** hard deadline): Member 3 assembles and uploads a single `.zip` (`slides.pdf` + generated dataset) to **iCorsi**, regardless of presentation date (Dec 10 or Dec 17).
- **Note**: There is no separate written report required for iCorsi (`DAFD_Project_3 (1).pdf` §2), **but** all technical findings, math, measurements, and Q&A justifications must be maintained in `docs/project3/` as our canonical report/slide knowledge base.

### Team Role Split
- **Member 1 — Legitimate Behaviour & Calibration**
  - **Paper**: §4.2, §4.5, Tables 4, 5, 14, 17.
  - **Code**: `tide/entities/`, `tide/patterns/background/`, `configs/graph.yaml`.
  - **Experiments**: Vary transaction rate and background pattern weights; compare empirical amounts against Paper Table 4.
  - **Slides**: Opening intro slide (1 slide) + legitimate behavior/calibration (~4.5 min, 4 slides).
- **Member 2 — Fraud Patterns & Injection**
  - **Paper**: §3.2, §4.4, §5.1, Eq. 2, Tables 12–13.
  - **Code**: `tide/patterns/`, `configs/patterns.yaml`, `generated_patterns.json`.
  - **Experiments**: Vary number of injected patterns, toggle layering on/off, test low vs. high homophily configs; plot 1 instance of each of the 5 fraud patterns.
  - **Slides**: Entity risk/cluster selection, 5 laundering typologies, layering & illicit ratio (~4.5 min, 4 slides).
- **Member 3 — Primary Workspace Owner (Computation, Profiling & Generated Data)**
  - **Paper**: §4.3, §4.6, §4.7, §5.2.3 (Limitations), Appendix §6.6 (Tables 23–24, Fig. 11).
  - **Code**: `tide/graph_generator.py`, `tide/utils/`, `tide/outputs/`, `experiments/`.
  - **Experiments**: Baseline dataset, size sweep (e.g., 1k, 2k, 5k, 8k individuals) measuring time and memory, and same-seed reproducibility check.
  - **Build**: Shared `notebooks/analysis.ipynb` (node/tx counts, degree & amount distributions, class imbalance, plus hooks for Members 1 & 2).
  - **Slides & Assembly**: 4 core slides (~4.5 min) + closing Limitations slide (1 slide) + final `.zip` assembly and upload on Wed Dec 9.

---

## 2. Repository Map, Rules & Known Codebase Quirks

### Key Entry Points & Files
- `main.py` — CLI entry point (`python main.py --config configs/graph.yaml --output-dir <dir>`).
- `configs/`
  - `graph.yaml` — Default LI config (8,000 individuals, 365 days, `target_fraud_ratio: 0.0005`, `random_seed: 42`).
  - `graph_HI.yaml` — High-illicit config (`target_fraud_ratio: 0.0009`, `num_illicit_patterns: 320`).
  - `graph_low_homophily.yaml`, `graph_high_homophily.yaml` — Homophily ablation configs.
  - `patterns.yaml` — Fraud pattern parameters.
  - `output.yaml` — Export flags (`CSVfiles`, `GraphML`, `Gpickle`, `TransactionsOnly`, `RemoveIsolatedNodes`).
- `tide/graph_generator.py` — `GraphGenerator` orchestrating the 4 generation steps:
  1. `initialize_entities()` (Step 1a)
  2. `build_entity_clusters()` + `precompute_cluster_accounts()` (Step 1b)
  3. `inject_aml_patterns()` (Steps 2–3)
  4. `simulate_background_activity()` (Step 4)
- `tide/utils/` — `clustering.py`, `random_instance.py`, `faker_instance.py`, `threading.py`, `amount_distributions.py`, `entity_initialization.py`.
- `tide/outputs/format.py` — `export_to_csv()`.
- `experiments/` — `dataset_statistics.py`, `h1_pattern_validation.py`, `h2_scalability.py`, `h2_scaling_analysis.py`, `h2_scaling_analysis_aggregated.py`, `h3_config_compliance.py`, `h4_reproducibility.py`, `h5_transaction_distribution_visualization.py`.
- `tools/csv_to_pytorch.py` — Converts exported CSVs into a PyTorch Geometric `.pt` graph.

### Non-Destructive Rule (Preserve Upstream Behavior)
We are **evaluating, profiling, and explaining Tide as published**.
- **Do not silently patch or modify Tide's core generation logic in `tide/`** during profiling or dataset generation.
- Place all profiling wrappers, sweeps, micro-benchmarks, plotting scripts, and shared notebooks in `experiments/`, `scripts/`, or `notebooks/`.
- If an ablation or bug-fix experiment is ever explicitly requested by the user, keep upstream behavior intact by default (e.g., behind a config flag or in a separate script) and document the exact difference in `docs/project3/DECISIONS.md`.

### Known Codebase Quirks & `.gitignore` Traps (Must Account For)
1. **`.gitignore` hides raw data & PNGs**: `.gitignore` ignores `*.csv`, `*.png`, `*.pt`, `*.graphml`, `*.gpickle`, and `generated_*.json`. Never treat untracked CSVs/PNGs/JSONs as the sole record of an experiment. Always log exact numbers and summaries into git-tracked Markdown under `docs/project3/`, and commit slide/report figures as **vector `.pdf`** under `plots/` (alongside local `.png` previews if helpful).
2. **Missing `numpy` in `requirements.txt`**: `requirements.txt` lists only `networkx>=3.4`, `PyYAML`, `faker`, whereas `tide/utils/random_instance.py:12` imports `numpy` unconditionally. A working profiling/analysis environment requires `numpy`, `pandas`, `scipy`, `psutil`, `matplotlib`, `seaborn`, and `jupyter` in addition to `requirements.txt`.
3. **`nx.DiGraph` overwrites parallel edges** (`tide/graph_generator.py:46`): `self.graph = nx.DiGraph()` is a simple directed graph, not a `MultiDiGraph`. Repeated transactions between the same `(src, dest)` pair (e.g., recurring salaries, periodic payments, or `RandomPayments` where 80% of traffic hits business hubs) overwrite earlier edges—and later background edges can overwrite earlier fraud edges. This causes substantial edge collisions (~50% on 8k default) and explains why `target_fraud_ratio: 0.0005` (`graph.yaml:12`) and `0.0009` (`graph_HI.yaml:12`) produce ~`0.10%` and ~`0.19%` surviving fraud ratios in Paper Table 6. Profiling runs should measure **both yielded edges and surviving `graph.number_of_edges()`** (collision count/rate).
4. **Sequential pattern execution** (`tide/utils/threading.py:49-81`): Despite its name, `run_patterns_in_parallel()` executes tasks sequentially sorted by `task_index` to guarantee determinism with the shared `random_instance`.
5. **`Faker` seed hardcoding** (`tide/utils/faker_instance.py:30-40`): `reset_faker_seed()` always reads `random_seed` from `configs/graph.yaml` rather than `params["random_seed"]`. When running custom configs with a different seed, note that `Faker`-derived attributes stay seeded to `configs/graph.yaml`'s seed unless overridden.
6. **Wall-clock timestamp in `generated_patterns.json`** (`main.py:393`): `metadata.generation_timestamp` uses `datetime.datetime.now().isoformat()`, so byte-level hashing of `generated_patterns.json` will always differ across runs. Reproducibility checks must hash the CSV files (`generated_nodes.csv`, `generated_edges.csv`, `generated_transactions.csv`) and compare canonicalized `patterns` JSON excluding `metadata.generation_timestamp`.
7. **Config drift in `experiments/h2_scalability.py`** (`experiments/h2_scalability.py:52-231`): The repo's H2 script uses an inline legacy config (4 uniform background patterns, ~134 days, no layering, no `target_fraud_ratio`, and varies `per_account_per_day` from `0.8` to `1.8` across scales) rather than `configs/graph.yaml` (11 log-normal background patterns + 2–5 hop layering over 365 days). Always distinguish **Paper-Replication H2 Sweeps** (matching Table 23/24) from **Controlled Modern `graph.yaml` Sweeps**.

---

## 3. Mandatory Documentation Protocol ("If It Isn't Logged, It Isn't Done")

Whenever an agent chooses a methodology/parameter, runs a generation/profiling command, benchmarks code, generates figures, or uncovers a paper-vs-code finding, it **MUST update the relevant files in `docs/project3/` in the same turn** (creating `docs/project3/` if it does not yet exist):

1. **`docs/project3/DECISIONS.md`** — Decision Log (ADR format)
2. **`docs/project3/RESULTS_LOG.md`** — Experimental, Profiling & Reproducibility Ledger
3. **`docs/project3/REPORT_AND_SLIDES_KB.md`** — Report, Slides, Figure Provenance & Q&A Synthesis

Do not leave numbers, file paths, or conclusions only in chat replies or terminal logs.

### 3.1 `docs/project3/DECISIONS.md` (Architecture & Experimental Decisions)
Update whenever deciding:
- Which graph scales, seeds, repeat counts, or configs to run.
- How time/memory/stage profiling is instrumented (e.g., RSS polling interval, `tracemalloc`, `cProfile`, subprocess vs. in-process).
- Statistical fitting choices (e.g., OLS log-log regression vs. nonlinear curve fit, `g = |V| + |E|` definition).
- Shared `notebooks/analysis.ipynb` API, helper functions, and visual styling for Members 1–2.
- Workarounds for repo quirks (e.g., `requirements.txt`, `generated_patterns.json` timestamp exclusion).
- Which generated dataset and files to include in the final iCorsi `.zip` archive (considering upload size limits).

Use this template for every entry (`DEC-001`, `DEC-002`, ...):
```markdown
## DEC-XXX: <Short Imperative Title>
- **Date:** YYYY-MM-DD
- **Owner / Area:** Member 3 (or Shared / Member 1 / Member 2)
- **Status:** Accepted | Superseded by DEC-YYY
- **Context:** What question, constraint, or codebase observation prompted this decision (cite `file:line` or paper section).
- **Decision:** Exact choice made and parameters used.
- **Alternatives Considered & Why Rejected:** Other options evaluated and why they were not chosen (runtime, RAM, comparability to Table 23, `.zip` size, etc.).
- **Downstream Impact:** Files, experiments, notebook sections, slides, or teammates affected.
```

### 3.2 `docs/project3/RESULTS_LOG.md` (Experiments, Profiling & Reproducibility)
Update after **every** dataset generation run, scalability sweep, micro-benchmark, parameter test, or reproducibility check (including failed or anomalous runs if they reveal a constraint or bug).

Use this template for every entry (`RUN-001`, `RUN-002`, ...):
```markdown
## RUN-XXX: <Descriptive Title>
- **Date / Time:** YYYY-MM-DD HH:MM
- **Git Commit:** `<git rev-parse --short HEAD>`
- **Environment:** OS, CPU, RAM (e.g., Apple M2 Pro, 32 GB RAM), Python version.
- **Command / Script:** Exact reproducible command line.
- **Config & Overrides:** Config file(s), modified parameters, `random_seed`(s), repetitions ($n$).
- **Output Artifacts:** Output directory, file sizes on disk (MB uncompressed & compressed estimate), SHA-256 hashes (for determinism checks), and generated plot paths (`plots/*.pdf`).
- **Metrics Collected:**
  - *Graph Scale & Collisions*: configured individuals, total nodes, active nodes, node counts by type, `OWNERSHIP` edges, `TRANSACTION` edges, total graph elements $g = |V| + |E|$, yielded vs. surviving edges (collision count & %).
  - *Compute & Memory*: wall time (mean ± std, s), throughput ($g / T$ in kElements/s), per-stage time & % breakdown (`initialize_entities`, `build_entity_clusters`, `inject_aml_patterns`, `simulate_background_activity`, homophily metrics, `export_to_csv`), peak RSS & delta RSS (MB), `tracemalloc` peak Python heap (MB), top `cProfile` hotspots, scaling fits ($T(g) = c \cdot g^{\alpha}$, $R^2$, Pearson $r$, $p$-value; $M(g) = c_m \cdot g^{\alpha_{\text{mem}}}$).
  - *Data & Fraud Statistics*: fraud nodes (count & %), fraud edges (count & %), class imbalance (`legit:fraud`), node-label & edge-label homophily, degree stats (mean, std, median, min, max, in/out), amount stats (mean, std, median, IQR, min, max — overall, by `TransactionType`, legit vs. fraud), expected vs. injected fraud pattern counts.
- **Comparison to Paper & Takeaways:** Direct comparison against Paper Table 4 / Table 6 / Table 13 / Tables 23–24 / Fig. 11, explaining matches, deviations, and root causes.
```

### 3.3 `docs/project3/REPORT_AND_SLIDES_KB.md` (Canonical Knowledge Base for Slides & Q&A)
Keep this document structured around the 5 required topics in `DAFD_Project_3 (1).pdf` §2 plus Limitations and Submission Tracking so slides, speaker notes, and Q&A prep can be written directly from it:
1. **Legitimate Behavior Model & Distributions** (graph schema, 11 background + counter-leakage patterns, log-normal parameters).
2. **Fraud Pattern Definitions, Risk Selection, Layering & Proportions** (Eq. 2 risk score, entity clusters, 5 typologies, layering hops/decay, LI/HI ratios & homophily).
3. **Calibration & Validation Against Real Data** (US Federal Reserve FRPS, Nacha, Nilson, BLS/ADP sources vs. unvalidated assumptions).
4. **Computational Architecture, Complexity & Scalability** (4-step pipeline with `file:line` citations, asymptotic complexity, $O(1)$ cluster lookup vs. $O(|V|)$ scan benchmark, M2 Pro 32 GB vs. Paper M2 Air 8 GB scaling results, and paper-vs-code discrepancies).
5. **Generated Data Summary Statistics & Figure/Table Registry** (summary tables + a registry mapping every figure/table to its script/notebook source, `RUN-XXX` ID, saved path in `plots/`, and 1-sentence slide takeaway).
6. **Limitations, Critical Assessment & Q&A Prep** (Paper's 4 limitations in §5.2.3 p. 27, detector assumption-circularity risk per `DAFD_Project_3 (1).pdf` §1 [3], codebase/implementation limitations found in our audit, and concise answers to anticipated lecturer questions).
7. **Final `.zip` Submission Tracker** (status of `slides.pdf`, chosen dataset files, archive size verification for iCorsi, and pre-upload checklist).

---

## 4. Standards for Evidence, Citations & Figures

- **Exact Citations**: Cite `path/to/file.py:line` (or `#Lstart-Lend`) for every implementation claim and `Section / Equation / Table / Page` in `Tide.pdf` or `DAFD_Project_3 (1).pdf` for every paper/brief claim. Never cite numbers or symbol names from memory without verifying them in files or tool output.
- **Reproducibility**: Never report results from unseeded or undocumented ad-hoc runs. Every table or plot in the slides/notebook must trace back to a logged `RUN-XXX` entry with its exact seed, config, and command.
- **Figure Quality**: Save slide/report plots to `plots/*.pdf` (tracked by git) using clean, colorblind-safe palettes, explicit units, and slide-legible typography (following the Tufte-inspired style in `experiments/h5_transaction_distribution_visualization.py` and `experiments/h2_scaling_analysis.py`, bumped to presentation font sizes when intended for slides).
