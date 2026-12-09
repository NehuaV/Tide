# Experimental, Profiling & Reproducibility Results Log (`RESULTS_LOG.md`)

Canonical experiment ledger per `AGENTS.md` §3.2. Every entry records exact commit, hardware/OS environment, command, config, file sizes/hashes, metrics, and paper comparisons.

---

## RUN-001: 1k Smoke Test (Modern `configs/graph.yaml` Schema Verification)
- **Date / Time:** 2026-12-03 10:49
- **Git Commit:** `522cceb`
- **Environment:** macOS (Apple M2 Pro, 32 GB RAM / `34,359,738,368` bytes), Python `3.12.16` (`.venv`: `networkx==3.7`, `numpy==2.5.5`, `pandas==3.1.2`, `scipy==1.18.1`, `psutil==7.2.2`).
- **Command / Script:**
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/.gemini/antigravity/brain/ef29f96b-7978-41a8-b401-c626b7576394/scratch/run_monitored.py --log /tmp/tide_smoke_1k.log -- /Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/main.py --config /tmp/tide_smoke_1k.yaml --output-dir /tmp/tide_smoke_1k_out`
  - Stats: `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/dataset_statistics.py -d /tmp/tide_smoke_1k_out`
- **Config & Overrides:** Copy of `configs/graph.yaml` with `graph_scale.individuals: 1000` (down from `8000`) and `pattern_frequency.num_illicit_patterns: 22` (scaled proportionally from `180`), `random_seed: 42`, `target_fraud_ratio: 0.0005`, `n=1`.
- **Output Artifacts (`/tmp/tide_smoke_1k_out`):**
  - `generated_nodes.csv`: `458,255` bytes (`0.44 MiB`), SHA-256 `e49b997510475507...`
  - `generated_edges.csv`: `91,883,767` bytes (`87.63 MiB`), SHA-256 `9b64fa8f2a81d1f9...`
  - `generated_transactions.csv`: `91,667,976` bytes (`87.42 MiB`), SHA-256 `b53cf81e03966288...`
  - `generated_patterns.json`: `327,792` bytes (`0.31 MiB`), SHA-256 `2798e956e13e4a1e...`; canonical `patterns` array SHA-256 `17db262c405afcc9...` (`22` instances).
- **Metrics Collected:**
  - *Graph Scale & Collisions*: Configured `1,000` individuals -> `4,521` total nodes generated (`1,000` individuals, `139` businesses, `3,358` accounts incl. global cash `account_4520`, `24` institutions). After `RemoveIsolatedNodes: True` (`configs/output.yaml:12`), `4,497` nodes exported (`24` isolated institutions dropped) and `3,365` active nodes participate in transactions. `786,479` total edges surviving in `nx.DiGraph` (`3,489` `ownership` + `782,990` `transaction` edges). Fraud patterns injected `1,118` edges, `target_fraud_ratio: 0.0005` capped background budget at `2,234,882` txs (`RandomPayments` logged `528,519` txs for `3,357` accounts), yet only `786,479` total edges survived (~`64.8%` reduction from budgeted+fraud, and fraud edges dropped from `1,118` yielded to `809` surviving — `27.6%` fraud-edge loss to overwrites).
  - *Compute & Memory*: Wall time `20.725 s`, Peak RSS `1,091.86 MiB` (`1,144.90 MB` SI) over `318` samples.
  - *Data & Fraud Statistics*: `806` fraud nodes (`17.9231%`), `809` fraud tx edges (`0.1033%`), class imbalance `966.85:1` (`legit:fraud`). Node-label homophily `0.453149` (fraud-class `0.200707`); edge-label homophily `0.998140` (`class_0: 0.999069`, `class_1: 0.002803`). Degree (tx): mean `1024.16`, std `839.22`, median `944.0`, min `1`, max `3746`. Amounts: mean `$503.87`, std `$4,352.37`, median `$63.49`, min `$0.99`, max `$1,000,000.00`, total `$394,521,748.77` (`fraud mean: $3,343.88`, `legit mean: $500.93`). Types: `PAYMENT` `550,490` (`0.00%` fraud), `TRANSFER` `90,072` (`0.87%` fraud), `DEPOSIT` `81,212` (`0.02%` fraud), `WITHDRAWAL` `61,216` (`0.01%` fraud).
- **Comparison to Paper & Takeaways:** Confirms end-to-end pipeline health and already reproduces the ~`0.10%` surviving fraud rate from `target_fraud_ratio: 0.0005` due to `nx.DiGraph` overwriting parallel `(src, dest)` edges.

---

## RUN-002: Default 8k LI Baseline (`configs/graph.yaml`, Seed 42)
- **Date / Time:** 2026-12-03 10:50
- **Git Commit:** `522cceb`
- **Environment:** macOS (Apple M2 Pro, 32 GB RAM), Python `3.12.16`.
- **Command / Script:**
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/.gemini/antigravity/brain/ef29f96b-7978-41a8-b401-c626b7576394/scratch/run_monitored.py --log /tmp/baseline_li_run.log -- /Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/main.py --config /Users/dobri/git/Tide/configs/graph.yaml --output-dir /Users/dobri/git/Tide/outputs/baseline_li`
  - Stats: `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/dataset_statistics.py -d /Users/dobri/git/Tide/outputs/baseline_li`
- **Config & Overrides:** Unmodified `configs/graph.yaml` + `configs/patterns.yaml` + `configs/output.yaml` (`individuals: 8000`, 365 days `2025-01-01` to `2025-12-31`, `target_fraud_ratio: 0.0005`, `per_account_per_day: 2`, `num_illicit_patterns: 180`, `layering_config.enabled: true`, `min_extra_hops: 2`, `max_extra_hops: 5`, `random_seed: 42`, `n=1`).
- **Output Artifacts (`outputs/baseline_li/`):**
  - `generated_nodes.csv`: `3,766,451` bytes (`3.59 MiB` / `3.77 MB`), SHA-256 `ac149c7410cadc1b5eda9406318c4c47d9fa6c10cbef1ec6cc9cc511ecad30c3`
  - `generated_edges.csv`: `763,523,178` bytes (`728.15 MiB` / `763.52 MB`), SHA-256 `f7fc1e9b1f189b63239facb64b7115dfea9e6bdd35f2adb137e178d7f036ed68`
  - `generated_transactions.csv`: `761,704,080` bytes (`726.42 MiB` / `761.70 MB`), SHA-256 `d986e4ebb00e67f4367ebfeba3f7bbc187975636fad704389594b5164d90bfae`
  - `generated_patterns.json`: `2,295,657` bytes (`2.19 MiB` / `2.30 MB`), SHA-256 `022e004a6173f4cbecd764881c0dedc982b89d50e4fd6c621786e6fde17f77df`; canonical `patterns` array SHA-256 `51c27e889e449fd6c623d45d4c6b156cda733a49d717d48de7cfe7a243f403e9` (`180` patterns).
  - **ZIP estimate (`ZIP_DEFLATED` level 6 of `generated_nodes.csv` + `generated_transactions.csv` + `generated_patterns.json`)**: `113.17 MiB` (`118.67 MB`).
- **Metrics Collected:**
  - *Graph Scale & Collisions*:
    - Pre-filter graph: `36,653` nodes, `6,414,493` edges (`g = 6,451,146` total elements before export filter).
    - Exported (`generated_nodes.csv`): **`36,629` nodes** (`27,487` `NodeType.ACCOUNT` incl. `account_36652`, `8,000` `NodeType.INDIVIDUAL`, `1,142` `NodeType.BUSINESS`; `24` isolated `INSTITUTION` nodes removed during CSV export). Active nodes in transactions: `27,517`.
    - Exported edges (`generated_edges.csv`): `6,414,493` total (`6,385,895` `transaction` + `28,598` `ownership`).
    - Edge collisions: `180` fraud patterns injected **`7,682` fraudulent edges** -> `target_fraud_ratio: 0.0005` capped background budget at **`15,356,318` transactions** (`15,364,000` total tx attempted, excl. ownership; `RandomPayments` alone logged `3,631,561` txs over `27,486` accounts). Only **`6,385,895` transaction edges** survived in `nx.DiGraph` (~`58.4%` tx edge collapse), and surviving fraud edges dropped from `7,682` to **`6,484`** (`15.6%` fraud edge overwrite loss).
  - *Compute & Memory*:
    - Total CLI wall time (gen + homophily + CSV/JSON export + `GraphML`/`Gpickle` cleanup check): **`193.371 s`** (`3m 13s`), overall throughput `33.36 kElements/s` (based on surviving `6,451,146` elements).
    - Log timestamp phase markers (approximate CLI breakdown): Entity init + clustering `~1 s` (`10:50:37–10:50:38`), AML pattern injection `~3 s` (`10:50:38–10:50:41`), Background activity `~91 s` (`10:50:41–10:52:12`), Homophily metrics `~11 s` (`10:52:12–10:52:23`), CSV + JSON export `~54 s` (`10:52:23–10:53:17`), final isolated-node copy/check `~24 s` (`10:53:17–10:53:41`).
    - Peak RSS: **`8,458.59 MiB`** (`8,869.48 MB` SI) across `2,982` samples. (Note: exceeds an 8 GB RAM machine!)
  - *Data & Fraud Statistics*:
    - Fraud nodes: `5,591` (`15.2639%` of exported `36,629` nodes; `15.2539%` of `36,653` pre-export nodes).
    - Fraud transaction edges: `6,484` / `6,385,895` (`0.1015%`), class imbalance **`983.87:1`** (`legit:fraud`).
    - Node-label homophily: `0.497250` overall, `0.173928` fraud-class. Edge-label homophily: `0.997782` overall, `0.998890` class 0 (legit), `0.002617` class 1 (fraud).
    - Injected pattern distribution (`180` total): `UTurnTransactions`: `50`, `RapidFundMovement`: `35`, `FrontBusinessActivity`: `34`, `SynchronisedTransactions`: `31`, `RepeatedOverseasTransfers`: `30`.
    - Degree (transaction graph, active nodes `27,517`): mean `1,280.12`, std `2,216.81`, median `967.0`, min `1`, max `41,630`.
    - Overall amounts: mean `$539.13`, std `$4,432.59`, median `$66.09`, min `$0.00`, max `$1,000,000.00`, total volume `$3,442,825,380.18` (`fraud mean: $3,749.75`, `legit mean: $535.87`).
    - Per-`TransactionType` breakdown:
      - `PAYMENT`: `4,340,580` (`67.97%` share, `0.00%` fraud) — median `$45.65`, mean `$226.22`, std `$3,274.28`, IQR `[$20.19, $104.63]`, min `$0.95`, max `$1,000,000.00`.
      - `TRANSFER`: `792,396` (`12.41%` share, `0.80%` fraud) — median `$212.32`, mean `$1,849.97`, std `$9,493.81`, IQR `[$53.38, $949.01]`, min `$0.00`, max `$1,000,000.00`.
      - `DEPOSIT`: `714,510` (`11.19%` share, `0.02%` fraud) — median `$220.00`, mean `$977.93`, std `$2,362.32`, IQR `[$80.00, $660.00]`, min `$0.00`, max `$100,000.00`.
      - `WITHDRAWAL`: `538,409` (`8.43%` share, `0.01%` fraud) — median `$130.00`, mean `$550.23`, std `$1,725.02`, IQR `[$70.00, $250.00]`, min `$20.00`, max `$9,900.00`.
    - Temporal span: `2025-01-01 00:00:00` to `2026-01-04 22:45:53.337885` (`368` days — slight spillover past `2025-12-31` from layering/delayed outflows).
- **Comparison to Paper & Takeaways:**
  - **Table 6 (`LI`)**: Exact node match (**`36,629` vs. `36,629`**), near-identical illicit ratio (**`0.1015%` vs. `0.10%`**) and imbalance (**`983.87:1` vs. `959:1`**). Edge count is `6.39M` vs. Paper Table 6's `7.64M` because `configs/graph.yaml:182` sets `num_illicit_patterns: 180` whereas Paper §4.7 p. 19 specifies `90` patterns for `LI` (fewer patterns -> different random draws/background cap, or a slightly earlier `graph.yaml` commit on Zenodo).
  - **Table 4 & Table 5**: Empirical medians (`$45.65`, `$212.32`, `$130.00`, `$220.00`) and shares (`67.97%`, `12.41%`, `8.43%`, `11.19%`) closely match Paper Table 4 (`$46`, `$221`, `$130`, `$220`) and Table 5 (`68%`, `12%`, `8%`, `11%`).
  - **Table 20 (`LI` homophily)**: Edge-label fraud homophily `class_1 = 0.0026` closely matches Paper Table 20 (`0.0023`).
  - **Code/Memory takeaway**: `8,458.59 MiB` peak RSS on `configs/graph.yaml` (`8,000` individuals) shows why 8 GB RAM machines cannot run the modern 365-day `graph.yaml` without heavy swap—whereas the legacy `h2_scalability.py` config uses only 4 patterns and 134 days (`3.6 GB` at 8k in Table 23).

---

## RUN-003: Sweep A — Paper Table 23–24 Replication (`h2_scalability.py` Config, `1k–12k` × 3 Seeds)
- **Date / Time:** 2026-12-03 11:36–11:48
- **Git Commit:** `522cceb`
- **Environment:** macOS (Apple M2 Pro, 32 GB RAM), Python `3.12.16` (`.venv`), fresh isolated subprocess per run.
- **Command / Script:**
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/m3_profile_suite.py --task sweep-h2`
- **Config & Overrides:** `experiments/h2_scalability.py:create_h2_config()` across `extra_small` (`1k`), `small` (`2k`), `small_medium` (`3.5k`), `medium` (`5k`), `medium_large` (`8k`), `large` (`12k`), `random_seed` ∈ `{42, 43, 44}` ($n=3$ per scale; 18 runs total).
- **Output Artifacts:** `docs/project3/profiling_results.json` (`tasks.sweep_h2`); figure `plots/m3_h2_scaling_comparison.pdf`.
- **Metrics Collected (mean ± std across 3 seeds):**

| Scale (Individuals) | Surviving $g = \|V\|+\|E_{\text{tx}}\|$ | Gen Wall Time (s) | CSV Export (s) | Throughput (kElem/s) | Peak RSS (MiB / SI MB) | $\Delta$RSS (MiB) | $\Delta$Bytes/Elem |
|---|---:|---:|---:|---:|---:|---:|---:|
| `extra_small` (`1k`) | `206,727 ± 3,236` | `1.35 ± 0.05` | `1.67` | `153.8 ± 3.7` | `297.8 ± 1.8` (`312.3`) | `180.6 ± 2.0` | `916.0` |
| `small` (`2k`) | `543,265 ± 4,708` | `3.96 ± 0.07` | `4.39` | `137.1 ± 3.6` | `570.2 ± 6.3` (`597.9`) | `453.0 ± 6.4` | `874.3` |
| `small_medium` (`3.5k`) | `1,164,593 ± 12,149` | `8.73 ± 0.65` | `8.95` | `134.1 ± 8.9` | `1,066.5 ± 8.0` (`1,118.3`) | `949.3 ± 7.9` | `854.7` |
| `medium` (`5k`) | `1,944,662 ± 27,883` | `14.46 ± 0.25` | `14.97` | `134.5 ± 3.8` | `1,686.9 ± 28.2` (`1,768.9`) | `1,569.7 ± 28.5` | `846.4` |
| `medium_large` (`8k`) | `3,558,523 ± 7,304` | `28.00 ± 0.24` | `28.12` | `127.1 ± 1.2` | `2,904.4 ± 16.2` (`3,045.5`) | `2,787.5 ± 16.4` | `821.4` |
| `large` (`12k`) | `6,072,399 ± 19,308` | `50.26 ± 1.35` | `46.67` | `120.9 ± 2.9` | `4,822.8 ± 15.6` (`5,057.1`) | `4,705.8 ± 15.4` | `812.6` |

- **Power-Law & Correlation Fits ($y = c \cdot g^\alpha$):**
  - *Generation Time vs. $g$*: $\alpha_{\text{time}} = 1.0626$, $c = 3.087 \times 10^{-6}$, log-log $R^2 = 0.9997$, Pearson $r = 0.9994$ ($p = 5.03 \times 10^{-7}$).
  - *Peak RSS vs. $g$*: $\alpha_{\text{mem,peak}} = 0.8293$, $R^2 = 0.9957$, $r = 0.99994$ ($p = 4.93 \times 10^{-9}$).
  - *$\Delta$RSS above Python imports vs. $g$*: $\alpha_{\text{mem,delta}} = 0.9651$, $R^2 = 0.99998$, $r = 0.99994$ ($p = 4.92 \times 10^{-9}$).
- **Comparison to Paper & Takeaways:**
  - Directly validates Paper §6.6's swap-bottleneck hypothesis: eliminating the 8 GB RAM constraint on our 32 GB M2 Pro reduces the time scaling exponent from Paper Table 24's $\alpha = 1.164$ ($R^2 = 0.976, r = 0.970, p = 0.00137$) down to near-ideal linear **$\alpha = 1.063$ ($R^2 = 0.9997$)**, and throughput declines smoothly (`153.8 -> 120.9 kElem/s`) instead of crashing at `12k` (`~85 kElem/s` in Paper Fig. 11b).
  - Peak memory grows nearly linearly once OS swap/compression disappears ($\alpha_{\text{mem,delta}} = 0.965$, `~813–916 B/element`), whereas Paper Table 23's 8 GB M2 Air flattened at `3,600 -> 3,700 MB` (`8k -> 12k`, $\alpha_{\text{mem}} = 0.627$).
  - Current `RandomPayments` + `nx.DiGraph` collisions also reduce surviving $g$ vs. Paper Table 23 (`6.07M` vs. `10.23M` at `12k`).

---

## RUN-004: Sweep B — Controlled Modern `configs/graph.yaml` Stage-Timed Sweep (`1k, 2k, 4k, 8k` × 3 Seeds)
- **Date / Time:** 2026-12-03 11:48–12:22 *(revised to `1k, 2k, 4k, 8k` per `DEC-004`)*
- **Git Commit:** `522cceb`
- **Environment:** macOS (Apple M2 Pro, 32 GB RAM), Python `3.12.16`, fresh isolated subprocess per run.
- **Command / Script:**
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/m3_profile_suite.py --task sweep-modern --scales 1000,2000,5000` *(later pruned `5000`)*
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/m3_profile_suite.py --task sweep-modern --scales 8000`
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/m3_profile_suite.py --task sweep-modern --scales 4000`
- **Config & Overrides:** `configs/graph.yaml` + `configs/patterns.yaml` (`per_account_per_day: 2`, `target_fraud_ratio: 0.0005`, 365 days, all 11 log-normal background patterns + 2–5 hop layering); `individuals` ∈ `{1000, 2000, 4000, 8000}`, proportional `num_illicit_patterns` ∈ `{22, 45, 90, 180}`, `random_seed` ∈ `{42, 43, 44}` ($n=3$ per scale; 12 runs total). On `seed=42`, also instrumented `main.py:410-423` unused `filter_transactions_only` / `.copy()`.
- **Output Artifacts:** `docs/project3/profiling_results.json` (`tasks.sweep_modern`); figures `plots/m3_modern_stage_breakdown.pdf`, `plots/m3_edge_collisions.pdf`.
- **Metrics Collected (mean ± std across 3 seeds):**

| Individuals (`patterns`) | Surviving $g$ | Yielded Tx | Surviving Tx (Collision %) | Fraud Yielded -> Surviving (Loss %, Illicit %) | `generate_graph()` (s) | Homophily (s) | CSV+JSON Export (s) | Core CLI Time (s) | Gen Peak RSS (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `1k` (`22`) | `773,953 ± 43,298` | `1,129,018` | `769,341` (`31.86%`) | `1,093 -> 794` (`27.45%`, `0.1030%`) | `8.72 ± 0.44` | `1.04` | `5.95` | `15.71 ± 0.96` | `616.6 ± 29.5` |
| `2k` (`45`) | `1,578,125 ± 96,312` | `2,130,925` | `1,568,845` (`26.40%`) | `2,019 -> 1,552` (`22.99%`, `0.0990%`) | `18.17 ± 1.65` | `2.12` | `12.29` | `32.59 ± 2.89` | `1,144.4 ± 64.6` |
| `4k` (`90`) | `3,378,507 ± 281,930` | `4,350,303` | `3,360,024` (`22.85%`) | `4,156 -> 3,421` (`17.66%`, `0.1018%`) | `40.66 ± 3.00` | `4.54` | `25.51` | `70.72 ± 5.74` | `2,355.7 ± 200.1` |
| `8k` (`180`) | `6,910,197 ± 378,457` | `8,679,948` | `6,873,536` (`20.84%`) | `8,316 -> 7,032` (`15.44%`, `0.1023%`) | `98.29 ± 5.25` | `10.57` | `53.51` | `162.38 ± 8.64` | `4,749.1 ± 226.2` |

- **$2\times$ Geometric Doubling Ratios (`1k->2k`, `2k->4k`, `4k->8k`):**
  - `g_ratio`: `2.04×`, `2.14×`, `2.05×`
  - `gen_time_ratio`: `2.08×`, `2.24×`, `2.42×`
  - `cli_core_time_ratio`: `2.07×`, `2.17×`, `2.30×`
  - `peak_rss_gen_ratio`: `1.86×`, `2.06×`, `2.02×`
- **Per-Stage Breakdown at `8k` (`mean_s` across 3 seeds, core CLI = `162.38s`):**
  - `1a_init_entities`: `1.035 s` | `1b_build_clusters`: `0.090 s` | `2_3_inject_fraud`: `2.541 s` | `4_background_tx`: `93.253 s` | `4_post_summary`: `1.376 s` | `5a_homophily`: `10.57 s` | `5b_export_csv_json`: `53.51 s`.
- **Dead-Copy Memory Discovery (`main.py:410-423`, Seed 42):**
  - Even when `GraphML: False` and `Gpickle: False` (`configs/output.yaml:2-3`), `main.py` builds two full-graph copies (`filter_transactions_only(graph)` + `remove_nodes_from` copy):
  - `1k`: `+2.39 s`, `+479.8 MiB` (`624.0 -> 1,103.8 MiB`) | `2k`: `+6.21 s`, `+1,053.4 MiB` (`1,244.2 -> 2,297.6 MiB`) | `4k`: `+10.93 s`, `+1,843.0 MiB` (`2,104.4 -> 3,947.4 MiB`) | `8k`: **`+23.93 s`, `+3,845.1 MiB` (`4,502.9 -> 8,348.0 MiB`)**.
- **Scaling Fits ($y = c \cdot g^\alpha$):**
  - `generate_graph()`: $\alpha_{\text{time}} = 1.1013$, $R^2 = 0.9982$, Pearson $r = 0.9975$ ($p = 0.00253$).
  - Core CLI (`gen + homophily + export`): $\alpha_{\text{time}} = 1.0616$, $R^2 = 0.9990$, $r = 0.9986$ ($p = 0.00135$).
  - `gen` Peak RSS: $\alpha_{\text{mem,peak}} = 0.9343$ ($\Delta$RSS: $\alpha_{\text{mem,delta}} = 0.9760$, $R^2 = 0.9998$).
- **Takeaways:** Holding `per_account_per_day` fixed yields clean near-linear scaling ($\alpha = 1.101$). Simple-graph `nx.DiGraph` overwrites drop `20.8%–31.9%` of actually yielded transactions and `15.4%–27.5%` of injected fraud edges, systematically inflating surviving illicit ratio to `~0.10%` (`2×` the `0.05%` target). Removing `main.py:410-423`'s dead copy when `GraphML`/`Gpickle` are disabled would cut `8k` peak RSS nearly in half (`8.15 GiB -> 4.40 GiB`).

---

## RUN-005: Deep Profiling (`tracemalloc` Heap Peaks & `cProfile` Hotspots, `1k, 2k, 4k, 8k`)
- **Date / Time:** 2026-12-03 11:15–12:53 *(updated to full `1k, 2k, 4k, 8k` per `DEC-004`)*
- **Git Commit:** `522cceb`
- **Environment:** macOS (Apple M2 Pro, 32 GB RAM), Python `3.12.16`.
- **Command / Script:**
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/m3_profile_suite.py --task profile-deep --deep-mode cprofile --scales 1000,4000,8000`
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/m3_profile_suite.py --task profile-deep --deep-mode tracemalloc --scales 4000`
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/m3_profile_suite.py --task profile-deep --deep-mode tracemalloc --scales 8000`
- **Config & Overrides:** Modern `configs/graph.yaml` (`seed=42`); `tracemalloc` and `cProfile` across all `{1000, 2000, 4000, 8000}` (separate runs from timing sweeps).
- **Output Artifacts:** `docs/project3/profiling_results.json` (`tasks.profile_deep`).
- **Metrics Collected:**
  - *`tracemalloc` Stage Python Heap (`1k, 2k, 4k, 8k`)*:
    - `1k` (`4,521` nodes, `786,479` edges): `1a` peak `5.3`, `1b` `5.2`, `2_3` `6.4`, **`4_background_tx` steady `404.0 MiB` (peak `480.2 MiB`)**, `5a` `459.2`, `5b` `404.3`.
    - `2k` (`9,326` nodes, `1,698,865` edges): `1a` peak `9.8`, `1b` `9.8`, `2_3` `12.1`, **`4_background_tx` steady `875.1 MiB` (peak `1,013.2 MiB`)**, `5a` `993.6`, `5b` `875.8`.
    - `4k` (`18,671` nodes, `2,982,774` edges): `1a` peak `18.5`, `1b` `18.4`, `2_3` `21.6`, **`4_background_tx` steady `1,538.8 MiB` (peak `1,761.1 MiB`)**, `5a` `1,747.6`, `5b` `1,539.6`.
    - `8k` (`36,653` nodes, `6,414,493` edges): `1a` peak `35.9`, `1b` `36.1`, `2_3` `43.1`, **`4_background_tx` steady `3,320.0 MiB` (peak `3,780.2 MiB`)**, `5a` `3,774.9`, `5b` `3,322.6`.
  - *`cProfile` Top Hotspots (`8k`, `296.19s` total profiled; `4k` `122.97s`)*:
    - By **cumulative time (`cumtime`, `8k`)**: `generate_graph` `60.7%` (`179.93s`), `simulate_background_activity` `56.9%` (`168.52s`), `inject_pattern_generator` `47.0%` (`139.22s`), **`export_to_csv` `34.0%` (`100.73s`)**, `fraudster_background._generate_transactions_stream` `33.6%` (`99.57s`), `csv.DictWriter.writerow` `25.5%` (`75.42s`, `12.84M` calls), `random.shuffle` `19.0%` (`56.36s`).
    - By **self time (`tottime`, `8k`)**: `_csv.writer.writerow` `13.8%` (`40.83s`), `random._randbelow_with_getrandbits` `9.8%` (`29.14s`, `123.6M` calls), `dict.get` `6.7%` (`19.70s`, `228.1M` calls), `random.shuffle` `6.0%` (`17.66s`), `csv.py:<genexpr>` `5.9%` (`17.61s`), `export_to_csv` `4.7%` (`13.97s`), `nx.DiGraph.add_edges_from` `4.5%` (`13.23s`), `_create_transaction_edge` `3.1%` (`9.20s`).
- **Takeaways:** Python heap memory is overwhelmingly dominated (~99%) by `nx.DiGraph`'s per-edge attribute dictionaries created in Step 4 (`~543 B/edge` steady Python heap at `8k`). CPU time is split between per-transaction Python RNG/dict construction (`FraudsterBackground` scalar streaming vs. `RandomPayments` vectorized NumPy) and `csv.DictWriter.writerow` serializing 3 CSVs row-by-row.

---

## RUN-006: Clustering Speedup Micro-Benchmark ($O(1)$ Lookup vs. $O(|V|)$ Graph Scan, `1k, 2k, 4k, 8k`)
- **Date / Time:** 2026-12-03 12:17–12:18 *(revised to `1k, 2k, 4k, 8k` per `DEC-004`)*
- **Git Commit:** `522cceb`
- **Environment:** macOS (Apple M2 Pro, 32 GB RAM), Python `3.12.16`.
- **Command / Script:**
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/m3_profile_suite.py --task bench-clustering`
- **Config & Overrides:** Modern `configs/graph.yaml` (`seed=42`), scales `{1000, 2000, 4000, 8000}`, `180` pattern candidate queries per repeat ($n=3$ repeats per scale).
- **Output Artifacts:** `docs/project3/profiling_results.json` (`tasks.bench_clustering`); figure `plots/m3_clustering_speedup.pdf`.
- **Metrics Collected:**

| Individuals (`Entity Nodes`) | `build_entity_clusters` + accounts (ms) | Clustered $O(1)$ Lookup (ms) | Naive $O(\|V\|)$ Scan (ms) | Lookup Speedup | Amortized Speedup (incl. build) |
|---|---:|---:|---:|---:|---:|
| `1k` (`1,139`) | `10.25` | `1.31 ± 0.02` | `984.6 ± 0.6` | **`750.5×`** | `85.1×` |
| `2k` (`2,327`) | `21.39` | `2.65 ± 0.01` | `2,019.3 ± 1.7` | **`761.6×`** | `84.0×` |
| `4k` (`4,642`) | `43.42` | `5.15 ± 0.01` | `4,033.9 ± 28.8` | **`782.7×`** | `83.0×` |
| `8k` (`9,142`) | `87.24` | `9.75 ± 0.20` | `7,997.6 ± 11.8` | **`820.7×`** | `82.5×` |

- **Takeaways:** Both build (`10.25 -> 87.24 ms`) and naive scan (`0.98 -> 8.00 s`) scale cleanly $2\times$ per doubling of individuals, while pre-computed `entity_clusters` / `account_clusters` keep 180 candidate queries under `10 ms` (**750.5×–820.7×** lookup speedup; **82.5×–85.1×** amortized).

---

## RUN-007: Determinism & `Faker` Seed Audit (`H4+`)
- **Date / Time:** 2026-12-03 11:11–11:13
- **Git Commit:** `522cceb`
- **Environment:** macOS (Apple M2 Pro, 32 GB RAM), Python `3.12.16`.
- **Command / Script:**
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/m3_profile_suite.py --task check-repro`
- **Config & Overrides:** Modern `configs/graph.yaml` (`1,500` individuals, `34` illicit patterns, all 11 background patterns + layering); `seed=42` ($n=3$ isolated subprocesses) vs. `seed=123` ($n=2$ isolated subprocesses), plus a `PYTHONHASHSEED=0` follow-up check on `200` individuals.
- **Output Artifacts:** `docs/project3/profiling_results.json` (`tasks.check_repro`).
- **Metrics Collected:**
  - *Seed `42` across 3 subprocesses*:
    - `generated_nodes.csv`: **100% identical** (`3025279a11bf...`)
    - `generated_edges.csv`: **100% identical** (`c26157c449a0...`)
    - `generated_transactions.csv`: **100% identical** (`79e5bfd25f66...`)
    - `generated_patterns.json`: Raw hash differs due to `generation_timestamp` (`main.py:393`); furthermore, even after sorting `entities`/`countries` lists, JSON still differs across subprocesses (`caa9d26420dd` vs `c44b7add1cd1` vs `3487cb6ecf44`) because `_analyze_pattern_edges()` (`tide/graph_generator.py:356-359`) picks `list(sources)[0]` from a Python `set` whose iteration order varies with randomized `PYTHONHASHSEED`. Setting `PYTHONHASHSEED=0` makes `g.injected_patterns` **100% identical**.
  - *Seed `123` across 2 subprocesses*: CSVs 100% identical (`bf3199583acc...`, `31dc7b1a2b57...`, `14ecc36166ba...`), distinct from seed `42`.
  - *`reset_faker_seed()` quirk (`tide/utils/faker_instance.py:30-40`)*: First created individual (`individual_24`) had identical `Faker` name **`Michelle Miles`** under both `seed=42` and `seed=123`, while `random_instance`-driven `country_code`s diverged (`['LU','BM','BB','JP','USA']` vs. `['DE','NL','JP','AG','AE']`). Subsequent `Faker` calls diverge indirectly only when `random_instance` (`individual.py:15,39`) skips or retries `faker.job()`.
- **Takeaways:** CSV outputs (`nodes`, `edges`, `transactions`) are strictly bit-for-bit reproducible for any fixed `random_seed`, while `generated_patterns.json` requires fixing `PYTHONHASHSEED=0` (and stripping `generation_timestamp`) for exact hash equality.

---

## RUN-008: Shared Analysis Notebook Verification, True Degree Audit & 5-Typology Baseline Summary (`Phase 3`)
- **Date / Time:** 2026-12-03 15:48–15:50
- **Git Commit:** `522cceb`
- **Environment:** macOS (Apple M2 Pro, 32 GB RAM), Python `3.12.16` (`.venv`), `jupyter==1.1.1`, `nbconvert==7.17.2`, `pandas==3.1.2`, `matplotlib==3.11.2`.
- **Command / Script:**
  - `/Users/dobri/git/Tide/.venv/bin/jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=300 /Users/dobri/git/Tide/notebooks/analysis.ipynb`
- **Config & Overrides:** Executed end-to-end against `outputs/baseline_li/` (`RUN-002`: `configs/graph.yaml`, `8,000` individuals, `180` illicit patterns, seed `42`) and `docs/project3/profiling_results.json` (`RUN-003`–`RUN-007`).
- **Output Artifacts:**
  - Executed notebook: `notebooks/analysis.ipynb` (`18` cells, zero errors/warnings, `1.27 MB` with embedded inline previews) backed by reusable `notebooks/analysis_utils.py`.
  - Slide-ready vector PDFs (visually verified):
    - `plots/m3_dataset_degree_dist.pdf`
    - `plots/m3_dataset_amount_dist.pdf`
    - `plots/m3_dataset_imbalance_temporal.pdf`
- **Metrics Collected (Baseline `8k` LI, `outputs/baseline_li/`):**
  - *True Unweighted Node-Degree Distribution (`27,517` unique active transaction nodes)*:
    - Total degree: `mean=464.14` ($= 2 \times 6,385,895 / 27,517$), `std=602.30`, `median=268.0`, `p90=993.0`, `p99=2,390.0`, `max=41,630`.
    - In-degree: `mean=232.07`, `median=83.0`, `p90=449.0`, `p95=2,020.0`, `p99=2,166.0`, `max=20,639`.
    - Out-degree: `mean=232.07`, `median=185.0`, `p90=501.4`, `p99=903.0`, `max=20,991`.
    - Hub concentration: **Top 5% accounts (`1,375` accounts) receive `46.69%` of all incoming transaction edges** (driven by `1,142` business accounts + hub-routing in `RandomPayments`).
    - Legitimate vs. fraudulent accounts: Legitimate (`n=21,926`, `median=264`) vs. fraudulent (`n=5,591`, `median=959`, i.e., `3.63×` higher median degree while heavily overlapping across `k ∈ [100, 3,000]`).
  - *Upstream Bug Discovered in `experiments/dataset_statistics.py:160`*:
    - Upstream `compute_degree_stats()` writes `all_nodes = pd.Index(tx_df['src']).union(pd.Index(tx_df['dest']))`, which in pandas computes a **multiset union** (`9,033,965` entries instead of `27,517` unique nodes), weighting each node by `max(out_deg, in_deg)` and inflating reported mean degree `2.76×` (`1,280.12` vs. true `464.14`) and median degree `3.61×` (`967.0` vs. true `268.0`). (Note: `RUN-002` above logged the raw upstream `dataset_statistics.py` output; true unweighted values are those logged here in `RUN-008`.)
  - *Legitimate vs. Fraudulent Amount & CTR Structuring Zone (`$7,000–$9,999`)*:
    - Legitimate (`n=6,379,411`): `mean=$535.87`, `median=$65.97`, `IQR=[$26.16, $180.00]`, **`2.19%`** in sub-\$10k structuring zone (counter-leakage `StructuredCash` + `PropertyPurchase` / `LargeCashTransaction`).
    - Fraudulent (`n=6,484`; `6,480` strictly positive): `mean=$3,749.75`, `median=$2,181.24`, `IQR=[$1,249.36, $6,137.74]`, **`12.85%`** in sub-\$10k structuring zone (`5.9×` enrichment over legit, while still leaving ~`140k` legitimate transactions in the same \$7k–\$9.99k band).
  - *Temporal Distribution (`2025-01-01` to `2026-01-04`, 51 complete Mon–Sun weeks)*:
    - Background volume holds steady near `~122k tx/week`, rising slightly toward late December (`~136k tx/week`) due in part to `nx.DiGraph` overwrite survivorship bias (later edges between the same `(src, dest)` pair replace earlier timestamps).
  - *5-Typology Injected Pattern Breakdown (`generated_patterns.json`, `180` instances)*:

| Pattern Type | Instances | Tx Mean / Med (Min–Max) | Mean Entities | Mean Countries | Mean Total Amt ($) | Median Span (h) |
|---|---:|---:|---:|---:|---:|---:|
| `UTurnTransactions` | `50` | `7.1` / `7.0` (`5–9`) | `8.1` | `6.5` | `$55,564` | `680.2` |
| `RapidFundMovement` | `35` | `78.0` / `74.0` (`50–104`) | `67.9` | `22.9` | `$108,317` | `172.8` |
| `FrontBusinessActivity` | `34` | `56.4` / `60.0` (`25–88`) | `45.8` | `20.3` | `$367,862` | `391.1` |
| `SynchronisedTransactions` | `31` | `17.2` / `18.0` (`10–24`) | `10.6` | `8.7` | `$116,087` | `7.4` |
| `RepeatedOverseasTransfers` | `30` | `71.4` / `61.0` (`15–152`) | `56.2` | `19.7` | `$278,378` | `4,526.9` |

- **Comparison to Paper & Takeaways:** Empirical per-type shares (`68.0% / 12.4% / 11.2% / 8.4%`) and medians (`$45.65 / $212.32 / $220.00 / $130.00`) match Paper Tables 4–5 closely (within `0–4%`), while fraud transactions concentrate heavily in `TRANSFER` (`0.80%` fraud rate vs. `0.00%` in `PAYMENT`). All 5 typologies—including `SynchronisedTransactions` (shortest median span `7.4 h`) vs. `RepeatedOverseasTransfers` (longest median span `4,526.9 h`, ~6.3 months)—render cleanly in the Member 2 visualizer hook.

---

## RUN-009: Non-Destructive Optimization Benchmark (#1–#4) & Equivalence Verification (`1k` & `8k`)
- **Date / Time:** 2026-12-03 17:06–17:13
- **Git Commit:** `522cceb`
- **Environment:** macOS (Apple M2 Pro, 32 GB RAM), Python `3.12.16` (`.venv`), `PYTHONHASHSEED=0`, isolated subprocess per mode (`psutil` 50 ms RSS polling).
- **Command / Script:**
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/m3_optimization_benchmark.py --individuals 1000 --seed 42`
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/m3_optimization_benchmark.py --individuals 8000 --seed 42 --save-json /Users/dobri/git/Tide/docs/project3/optimization_benchmark_8k.json`
- **Config & Overrides:** Default `configs/graph.yaml` + `configs/patterns.yaml` + `configs/output.yaml`, `seed=42`, `individuals=8000` (`180` patterns; also verified at `1000` / `22` patterns). Zero modifications to upstream `tide/`, `main.py`, or `configs/` (all optimizations monkey-patched in memory inside worker subprocesses).
- **Output Artifacts:** `docs/project3/optimization_benchmark_8k.json` (temporary CSVs written to `/tmp/tide_opt_bench_*`).
- **Metrics Collected (`8,000` individuals, `seed=42`, `PYTHONHASHSEED=0`):**

| Mode | Total CLI (s) | Speedup | Step 4 BG (s) | Homophily (s) | CSV+JSON Export (s) | Dead Copy `5c` (s) | Peak OS RSS (MiB) | Peak RAM Change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`upstream`** (unmodified) | **`170.63`** | `1.00×` | `84.50` | `9.43` | `48.19` | `25.10` | **`8,066.2`** | `0.0%` |
| **`opt_exact`** (`#1 + #3 + #4`) | **`92.29`** | **`1.85×`** | `65.89` (`-18.61 s`) | `9.38` | `13.59` (**`3.55×`**) | `0.00` (`-25.10 s`) | **`4,970.9`** | **`-38.4%`** (`-3.02 GiB`) |
| **`opt_full`** (`#1 + #2 + #3 + #4`) | **`74.16`** | **`2.30×`** | `47.59` (`-36.91 s`, **`1.78×`**) | `9.38` | `13.74` (**`3.51×`**) | `0.00` (`-25.10 s`) | **`4,977.4`** | **`-38.3%`** (`-3.02 GiB`) |

- **Equivalence Verification (`8k`, `seed=42`):**
  - *`opt_exact` (`#1 + #3 + #4`) — **100.00% Bit-for-Bit SHA-256 Identical Across ALL 4 Output Files***:
    - `generated_nodes.csv`: `ac149c7410cadc1b...` (**IDENTICAL**)
    - `generated_edges.csv`: `f7fc1e9b1f189b63...` (**IDENTICAL**, all `6,414,493` edges)
    - `generated_transactions.csv`: `d986e4ebb00e67f4...` (**IDENTICAL**, all `6,385,895` tx)
    - `generated_patterns.json` (canonical): `cffd4e5c08bb7dea...` (**IDENTICAL**, all `180` patterns)
    - *(Also discovered during byte-exact export verification: when a deposit/transaction edge overwrites an `OWNERSHIP` edge in `nx.DiGraph`, NetworkX preserves `ownership_percentage` and `ownership_start_date` inside the merged edge dict!)*
  - *`opt_full` (`#1 + #2 + #3 + #4`) — Bit-for-Bit Identical Nodes & Fraud Patterns + Statistically Indistinguishable Transactions*:
    - `generated_nodes.csv` & canonical `generated_patterns.json`: **100% SHA-256 IDENTICAL** (`ac149c7410cadc1b...`, `cffd4e5c08bb7dea...`).
    - Surviving tx: `6,385,895` vs. `6,386,268` (`+0.0058%`); fraud tx: `6,484` (`0.1015%`) vs. `6,476` (`0.1014%`); `edge_homophily`: `0.49725` vs. `0.49666`; `edge_label_class_1`: `0.002617` vs. `0.002546`.
    - Overall amount median / mean: `$66.09` vs. `$66.09` / `$539.13` vs. `$538.83`; fraud amount median: `$2,181.24` vs. `$2,181.59`; degree mean / median: `464.14` vs. `464.17` / `268.0` vs. `267.0`.
    - Per-type medians (`upstream` vs. `opt_full`): `PAYMENT $45.65 vs. $45.65`, `TRANSFER $212.32 vs. $212.34`, `DEPOSIT $220.00 vs. $220.00`, `WITHDRAWAL $130.00 vs. $130.00`.
    - Two-sample Kolmogorov-Smirnov tests: all amounts `KS = 0.000063 (p = 1.000)`, fraud amounts `KS = 0.002178 (p = 1.000)`, active-node degrees `KS = 0.005197 (p = 0.849)`.
- **Takeaways:** Low-risk optimizations #1–#4 alone cut full `8k` CLI runtime by **`2.30×`** (`170.63 s -> 74.16 s`) and peak RSS by **`-38.3%`** (`8.07 GiB -> 4.98 GiB`), with `#1 + #3 + #4` achieving **`1.85×`** speedup (`92.29 s`) at **100% bit-for-bit SHA-256 identity** and `#2` eliminating the $O(|V|^2)$ `shuffle` bottleneck (`-18.30 s` at `8k`, growing $4\times$ per doubling of $N$) while preserving identical distributions (`KS p = 1.000`).

---

## RUN-010: Extended H2 `extra_large` (`20k` Individuals × 3 Seeds — Matching Paper's `10M+` X-Axis)
- **Date / Time:** 2026-12-03 20:44–20:57
- **Git Commit:** `522cceb`
- **Environment:** macOS (Apple M2 Pro, 32 GB RAM), Python `3.12.16` (`.venv`), fresh isolated subprocess per seed.
- **Command / Script:**
  - `/Users/dobri/git/Tide/.venv/bin/python /Users/dobri/git/Tide/experiments/m3_profile_suite.py --task sweep-h2 --scales extra_large`
- **Config & Overrides:** `experiments/h2_scalability.py:create_h2_config("extra_large")` (`20,000` individuals, `per_account_per_day: 2.0`, `134` days, `24` patterns), `random_seed` ∈ `{42, 43, 44}` ($n=3$), merged into `docs/project3/profiling_results.json` (`tasks.sweep_h2`) alongside `RUN-003`'s `1k–12k` points.
- **Output Artifacts:** `docs/project3/profiling_results.json` (`tasks.sweep_h2`); updated `plots/slide2_scaling_paper_vs_ours.pdf`.
- **Metrics Collected (`extra_large` 20k, mean ± std across 3 seeds):**
  - Surviving graph elements $g = |V| + |E_{\text{tx}}|$: **`11,336,784 ± 9,293`** (`seed 42: 11,347,113`, `seed 43: 11,338,656`, `seed 44: 11,324,582`).
  - Generation wall time: **`109.46 ± 1.63 s`** (`111.08 s`, `110.07 s`, `107.22 s`), throughput **`103.6 ± 1.5 kElem/s`**.
  - Peak RSS: **`8,599.8 MiB`** (`9.02 GB` SI); $\Delta$RSS above Python imports: **`8,482.8 MiB`** (**`8.89 GB` SI**, **`784.6 B/element`**).
- **Updated 7-Scale Power-Law Fits (`1k–20k`, `0.21M–11.34M` elements):**
  - *Generation Time vs. $g$*: **$\alpha_{\text{time}} = 1.0821$**, $R^2 = 0.9992$, Pearson $r = 0.9967$ ($p = 1.19 \times 10^{-6}$).
  - *$\Delta$RSS vs. $g$*: **$\alpha_{\text{mem,delta}} = 0.9636$**, $R^2 = 0.99998$, Pearson $r = 0.9998$ ($p = 9.34 \times 10^{-10}$).
- **Comparison to Paper & Takeaways:** Extends our empirical H2 x-axis past Paper Table 23's `10.23M` maximum point (`11.34M` elements), directly demonstrating that on 32 GB RAM Tide generates **11% more elements faster** (`109.5 s` vs. Paper's `120 s` swap-thrashing spike) while RAM climbs linearly to **`8.89 GB`** (confirming Paper's `3.70 GB` ceiling was purely an 8 GB MacBook Air swap wall).

---

## RUN-011: Cross-Team Audit Verification (Points 1–5 & Risk-Score Clamping, `8k` Seed 42)
- **Date / Time:** 2026-12-07 10:42–10:44
- **Git Commit:** `3b8100e`
- **Environment:** macOS (Apple M2 Pro, 32 GB RAM), Python `3.12.16` (`.venv`).
- **Command / Script:**
  - Verified against `docs/project3/profiling_results.json` (`sweep_modern.aggregated[3]`), `outputs/baseline_li/` (`RUN-002`), and direct `GraphGenerator` Step 1–3 execution (`configs/graph.yaml` + `configs/patterns.yaml`, `seed=42`, with both `layering_config.enabled: true` and `false`).
- **Output Artifacts:** Updated `plots/slide4_dataset_overview.pdf`, `plots/slide_backup_collisions.pdf`, `slides/member3_slides.tex`, `slides/member3_slides.pdf`, `slides/member3_script.md`.
- **Metrics Collected:**
  - *Points 1 & 2 (Unfilled Budget vs. Edge Overwrites, `8k` `seed=42`)*:
    - `inject_aml_patterns()` yielded **`7,682`** fraud edges (`644` already collided inside Step 3 leaving `7,038`; Step 4 overwrote `554` more down to `6,484`).
    - Computed background budget: `15,356,318` (`7,682 / 0.0005 - 7,682`); actual yielded background transactions: **`8,157,967`** (**`53.12%`** filled).
    - Pre-overwrite fraud rate: **`0.0941%`** (`7,682 / 8,165,649`; 3-seed mean `0.0958%`) vs. post-overwrite **`0.1015%`** (`6,484 / 6,385,895`; 3-seed mean `0.1023%`). Overwrites shift the realized fraud rate by only **`+0.0075 pp`**; the `0.05% → ~0.10%` gap comes primarily from the unfilled background budget.
  - *Point 3 (Global Cash Node & Layering Intermediary Labelling, `outputs/baseline_li/`)*:
    - Top-degree active node: **`account_36652`** (global cash node), `is_fraudulent=True`, degree **`41,630`** (#1 overall; next highest node `account_23140` has degree `7,039`).
    - All `5,591` fraud-labelled active nodes appear in `generated_patterns.json`; turning `layering_config.enabled: false` drops `entity_clusters["fraudulent"]` from **`5,591 → 1,616`** (`~71%` are layering intermediaries), and `fraud_edges_yielded` from `7,682 → 3,086`. Excluding `account_36652` keeps median degree `959` vs. `264` (`legit`) while removing the `41,630` outlier bar.
  - *Point 4 (FraudsterBackground $O(N^2)$ Shuffle Pool Inflation)*:
    - `entity_clusters["fraudulent"]` contains `5,561` `ACCOUNT` nodes (incl. `account_36652`) + `30` `INDIVIDUAL` nodes. Calling `_get_owned_accounts()` (`tide/patterns/base.py:165-184`) on an `ACCOUNT` returns its outgoing graph neighbors (`384` counterparties from `account_36652` alone after Step 3).
    - `FraudsterBackgroundStructural.select_entities()` builds **`7,107`** `(account, fraudster)` pairs vs. **`2,085`** with `layering=False` (**`3.41×`** inflation). `FraudsterBackgroundTemporal` hits its `fb_budget = 2,593,972` at `728` tx/iter, executing **`3,564`** full shuffles of `30,859` legitimate accounts.
  - *Point 5 & Risk-Score Clamping*:
    - Confirmed `11` registered background patterns in `tide/patterns/background/manager.py:25-35`.
    - Confirmed `min(score, max_score)` clamping (`tide/entities/individual.py:25-26`, `business.py:48-49`) with `configs/graph.yaml:235` `max_score: 1.0`; live `8k` max observed scores are `0.5200` (individuals) and `0.6000` (businesses) — cap never binds.
- **Takeaways:** Corrected Slide 2, Slide 5b, Slide 6, Backup A, `member3_script.md`, and `REPORT_AND_SLIDES_KB.md` (`DEC-009`), eliminating all cross-team contradictions between Member 2 and Member 3 ahead of rehearsal.


---


## RUN-201: Member 2 wrapper gate and smoke comparisons
- **Date / Time:** 2026-12-07 10:53–10:54 Europe/Zurich
- **Git Commit:** `3b8100e` (plus uncommitted Member 2 files).
- **Environment:** macOS, Python 3.12.13, `.venv`; CPU/RAM query denied by sandbox. DEC-201 records dependencies; no forex-python.
- **Command / Script:** From Tide root, `.venv/bin/python main.py --config configs/m2_gate.yaml --output-dir outputs/m2/gate_original`, then with `PYTHONHASHSEED=0` run `main.py` to `outputs/m2/gate_base`, `experiments/m2_run.py --no-annotate` to `gate_noop`, `experiments/m2_run.py` to `gate_annotated`, `experiments/m2_run.py --fix all` to `gate_fixed`, and `../Tide_member_2/main.py` to `gate_old_fixed`, each with `--config configs/m2_gate.yaml --output-dir outputs/m2/<name>`. The last invocation runs from Tide root with the old script's own import directory and writes only to Tide. Logs: `/private/tmp/m2-gate-{original,base,noop,annotated,fixed,old-fixed}.log` (temporary, not archival).
- **Config & Overrides:** 300 individuals, 60 requested patterns, target null, background rate 0.2/day, seed 42; one run each. `gate_original` omitted PYTHONHASHSEED; comparison runs set it to 0. Fixed runs enable multigraph, label rule, risk base, FBA cycles and age clusters.
- **Output Artifacts:** `outputs/m2/gate_{original,base,noop,annotated}` each 11 MiB; `gate_fixed` and `gate_old_fixed` each 16 MiB on disk; compressed sizes not measured. Base/no-op SHA-256: nodes `b01e30ac165a9661782ecabfef626562bab1a4baa19a09879abd49f8acac01b5`, edges `72ae5849ae3eb563f5ba3a090c9babc1c44137c7c042b69dcdafbaf1d57aee5c`, transactions `d18ae4825d68532188ce015cac36b09b8d97bd31147f1451ae31bd07592eaeb8`. Fixed/old-fixed SHA-256 respectively: nodes `2effcd5d279f92deb949a6d13d6f8f102d6a19cb942e1c7d4a6d8873339f379c`, edges `9c0a60d350599f4bb676ac6cd2495feaff02b7e4ac8b8a76820000d88b846eb9`, transactions `7d78a48a32c6f24fd0fae9e6062dd01ff197a6824c0e4e8dc1f6bd13a2bed076`.
- **Metrics Collected:** Original: 1,416 nodes, 40,768 graph edges, 2,261 fraudulent graph edges; node fraud homophily 0.816421, edge class-1 homophily 0.099916. **Fixed:** 1,416 nodes, 62,201 graph edges, 3,024 fraudulent graph edges; corresponding homophilies 0.275291 and 0.048566. These denominators are all graph edges, not the transaction-share metric. Time, memory, collision counts and detailed distributions were not instrumented for this gate.
- **Comparison to Paper & Takeaways:** G1 CSV hashes match; G2 nodes match and edges/transactions match after removing `is_layering`; G3 all three fixed CSV hashes match the old fixed code at this seed/config. G1/G2 pattern JSON matches after removing annotation where applicable, timestamp **and output_directory**; the latter differs because comparisons used distinct output paths. Thus the todo's timestamp-only literal JSON gate is not met with distinct paths, although pattern content matches. Sorted-list changes are excluded from the wrapper and this single gate does not prove equivalence for all configurations. This small functional check is not a paper-scale comparison.

## RUN-202: E1 launch stopped by Bash compatibility error
- **Date / Time:** 2026-12-07 10:56 Europe/Zurich
- **Git Commit:** `3b8100e` plus uncommitted Member 2 files.
- **Environment:** macOS system Bash, Python 3.12.13 `.venv`; CPU/RAM not measured.
- **Command / Script:** `bash experiments/m2_run_all.sh e1` from Tide root.
- **Config & Overrides:** Intended `configs/m2_e1_li.yaml` with annotation only; the generator never started because Bash `set -u` rejected expansion of an empty argument array.
- **Output Artifacts:** Config snapshot and empty log preserved in `outputs/m2/failed_m2_e1_li_bash_20261207/`. No dataset, hashes, timing, or memory measurements were produced.
- **Metrics Collected:** None. E1 must be rerun after the Bash-compatible empty-array expansion fix. The fix was checked with system Bash for both empty and populated arrays and `bash -n`.
- **Comparison to Paper & Takeaways:** No comparison possible from this failed launch.

## RUN-203: E1 original-code LI and HI datasets (user executed)
- **Date / Time:** 2026-12-07 10:57–11:02 Europe/Zurich.
- **Git Commit:** `3b8100e` plus uncommitted Member 2 files.
- **Environment:** macOS arm64, Python 3.12.13, DEC-201 packages; forex-python absent. `/usr/bin/time -l` measured RSS; CPU and total RAM not established here.
- **Command / Script:** User ran `bash experiments/m2_run_all.sh e1` from Tide root. It executes `PYTHONHASHSEED=0 /usr/bin/time -l .venv/bin/python experiments/m2_run.py --config configs/m2_e1_li.yaml --output-dir outputs/m2/m2_e1_li` and then the analogous HI command; output and timing are in each run's `log.txt`.
- **Config & Overrides:** 8,000 individuals, seed 42, original generator plus metadata-only layering annotation; no behavioral fixes. LI requests 180 patterns and targets 0.0005; HI requests 320 and targets 0.0009; one run each.
- **Output Artifacts:** `outputs/m2/m2_e1_li/` (1,608,192,063 bytes) and `outputs/m2/m2_e1_hi/` (1,699,291,643 bytes), each with config, logs, nodes, edges, transactions and pattern JSON. Compressed sizes and hashes pending a user-executed large-file pass. No figures yet.
- **Metrics Collected:** Both contain 36,653 graph nodes, 36,629 exported nodes (27,487 accounts, 8,000 individuals, 1,142 businesses). LI: 6,414,493 graph edges, 6,484 surviving fraud edges, 5,591 exported fraud nodes; 7,682 fraud edges yielded, 180/180 patterns injected; 138.12 s, peak RSS 7,562,149,888 bytes; node-fraud homophily 0.173928, edge class-1 homophily 0.002617. HI: 6,773,364 graph edges, 12,463 surviving fraud edges, 9,670 exported fraud nodes; 14,638 fraud edges yielded, 320/320 patterns injected; 150.79 s, peak RSS 7,566,065,664 bytes; corresponding homophilies 0.289782 and 0.004115. Fraud yielded minus surviving is 1,198 LI and 2,175 HI; this is a net difference, not a complete collision measurement. Target background budgets (based on yielded fraud) are 15,356,318 LI and 16,249,806 HI; surviving background counts and exact transaction denominators await CSV analysis. Pattern counts LI: U-turn 50, rapid 35, front business 34, synchronised 31, overseas 30; HI: 77, 61, 66, 55, 61 respectively. Both cluster logs report high-risk countries 6,007, high-risk score 229, super-high-risk 297, intermediaries 5,394, offshore candidates 109, structuring candidates 659.
- **Comparison to Paper & Takeaways:** LI graph-edge count and fraud count match RUN-002 exactly; RUN-002 separately reports 6,385,895 transactions and 0.1015% illicit share. The present run's transaction-only count still requires its CSV pass. Paper Table 6 reports LI 0.10% and HI 0.19%; generator logs use all graph edges and should not be presented as transaction-only shares. Original LI/HI logged all-edge fraud shares 0.1011%/0.1840%, exceeding their configured 0.05%/0.09% targets. Earlier **patched** results in `../M2_EXPERIMENT_RESULTS.md` used all five fixes and must remain labelled; their transaction shares were 0.11037%/0.17435%.

### RUN-203 supplement: transaction pass and pattern figure
- **Command / Script:** User ran `.venv/bin/python experiments/m2_metrics.py m2_e1_li m2_e1_hi` from Tide; agent ran `MPLCONFIGDIR=/private/tmp/tide-mpl .venv/bin/python experiments/m2_pattern_figure.py`. The small-input pattern figure reads the existing RUN-203 JSON and nodes, not the transaction CSVs.
- **Transaction-only results:** LI 6,484 / 6,385,895 = 0.1015363%, 983.87 legitimate per fraud; HI 12,463 / 6,744,797 = 0.1847795%, 540.19 legitimate per fraud. LI exactly matches RUN-002. Surviving background = transactions minus fraud: 6,379,411 LI and 6,732,334 HI, compared with target budgets 15,356,318 and 16,249,806 computed from yielded fraud; the gap combines generator underfill and graph overwrites and does not by itself isolate either cause.
- **SHA-256:** LI nodes `ac149c7410cadc1b5eda9406318c4c47d9fa6c10cbef1ec6cc9cc511ecad30c3`, edges `be18975bfbf1439de42d80b84834ff01f6b9b56618f40a10986e68a10c7b4bb1`, transactions `1b782b60ac11f4008d273be8a1cad15c97ebc609279bca34625b386aa21ef1ec`, patterns `05eb420cea460f2717b46f6acc19f273bed3a1edc9e7c6ec19a30c8602560ea0`. HI nodes `51279123dd4805631a54d1aa062db14b08ea85b3ef5b5b134805430c22df0161`, edges `8da98711df036eeda74ccc03e4074d8d99b02305fc711ce4cede5fd9cd6a95da`, transactions `c5abf5bc4e905e732dc13a3fcb05193e5868647097d762d90a881fd14ccde786`, patterns `4a65ccc9897c2e0e44b523337ab1376ae6d0184a6b3a11c92e9ff4d740cc2256`. JSON hashes include timestamp and output path.
- **Figure:** `plots/m2_patterns.pdf`, source `experiments/m2_pattern_figure.py`: smallest LI example of each type; colored layering is recorded metadata and endpoint roles are inferred. This tall, dense overview is useful as a detailed reference; its small labels need enlargement/cropping before presentation. Summary CSV: `outputs/m2/summary/combined_summary.csv` (ignored by git, numbers preserved here).

## RUN-204: E2 original-code pattern-count sweep (user executed)
- **Date / Time:** 2026-12-07 11:05–11:12 Europe/Zurich.
- **Git Commit:** `3b8100e` plus uncommitted Member 2 files.
- **Environment:** macOS arm64, Python 3.12.13, DEC-201 packages; no forex-python. RSS from `/usr/bin/time -l`; CPU and total RAM not established here.
- **Command / Script:** User ran `bash experiments/m2_run_all.sh e2` from Tide root; each run invokes `.venv/bin/python experiments/m2_run.py --config configs/<run>.yaml --output-dir outputs/m2/<run>` with `PYTHONHASHSEED=0`, annotation only, and `/usr/bin/time -l`. Exact output logs and config snapshots accompany each run.
- **Config & Overrides:** Eight configs, 2,000 individuals, seed 42, 45/90/180/320 requested patterns; `fixed` means no fraud-share target, `target` means 0.0005. One run per config; original behavior, no behavioral fixes. All eight injected their requested counts.
- **Output Artifacts:** `outputs/m2/m2_e2_{fixed,target}_{45,90,180,320}/`; uncompressed bytes respectively fixed 45/90/180/320: 472,308,841 / 473,314,998 / 480,347,514 / 485,909,583; target: 418,717,072 / 754,644,925 / 1,308,497,500 / 1,801,691,646. Compressed sizes not measured. Hashes and transaction-only metrics await the user-run large-file pass.
- **Metrics Collected:** All runs have 9,326 graph nodes. Fraud transactions yielded at 45/90/180/320 patterns: 2,203 / 4,454 / 8,993 / 15,198 in both modes. Graph surviving fraud edges fixed: 1,630 / 3,513 / 7,335 / 12,710; target: 1,650 / 3,298 / 6,399 / 10,241. Total graph edges fixed: 1,920,338 / 1,921,302 / 1,943,247 / 1,956,671; target: 1,698,865 / 3,092,847 / 5,410,583 / 7,428,327. Elapsed seconds fixed: 34.97 / 35.61 / 36.82 / 37.48; target: 31.66 / 57.61 / 105.92 / 152.22. Peak RSS bytes fixed: 2,689,548,288 / 2,690,383,872 / 2,713,600,000 / 2,731,360,256; target: 2,403,549,184 / 4,324,753,408 / 6,960,283,648 / 8,477,966,336. Full cluster/homophily logs are in the per-run logs; surviving transaction shares, imbalance and background counts need the CSV pass.
- **Comparison to Paper & Takeaways:** These 2k ablations do not directly replicate Table 6; graph-edge fraud counts are not transaction-share denominators. Target and non-target runs have the same yielded fraud for each pattern count, but different numbers survive after background generation; do not attribute the differences to a single cause without additional evidence.

### RUN-204 supplement: transaction metrics, hashes and figure
- **Command:** User ran `.venv/bin/python experiments/m2_metrics.py m2_e2_fixed_45 m2_e2_fixed_90 m2_e2_fixed_180 m2_e2_fixed_320 m2_e2_target_45 m2_e2_target_90 m2_e2_target_180 m2_e2_target_320`; agent ran `MPLCONFIGDIR=/private/tmp/tide-mpl .venv/bin/python experiments/m2_share_figure.py`.
- **Results:**

| Run | Transactions | Fraud | Fraud share | Legit:fraud | Budget | Surviving background |
|---|---:|---:|---:|---:|---:|---:|
| m2_e2_fixed_180 | 1,935,981 | 7,335 | 0.37888% | 262.94:1 | — | 1,928,646 |
| m2_e2_fixed_320 | 1,949,439 | 12,710 | 0.65198% | 152.38:1 | — | 1,936,729 |
| m2_e2_fixed_45 | 1,913,047 | 1,630 | 0.08520% | 1172.65:1 | — | 1,911,417 |
| m2_e2_fixed_90 | 1,914,021 | 3,513 | 0.18354% | 543.84:1 | — | 1,910,508 |
| m2_e2_target_180 | 5,403,317 | 6,399 | 0.11843% | 843.40:1 | 17,977,007 | 5,396,918 |
| m2_e2_target_320 | 7,421,095 | 10,241 | 0.13800% | 723.65:1 | 30,380,802 | 7,410,854 |
| m2_e2_target_45 | 1,691,574 | 1,650 | 0.09754% | 1024.20:1 | 4,403,797 | 1,689,924 |
| m2_e2_target_90 | 3,085,566 | 3,298 | 0.10688% | 934.59:1 | 8,903,546 | 3,082,268 |

- **SHA-256 in nodes / edges / transactions / patterns order:**
- `m2_e2_fixed_180`: `8d1d9e92088509c63acd5c537e4528872991d7a34cead03b6fb9f38f9931d755`, `7f5db961066441921999096623b24cacb1dcb5f15ec452cd4b0580b880ad2f3e`, `6c063539a92811de69deb021006d626835ae6a9eb37e24a5bbcf43a887692e62`, `093c851006a86c5c265d0d9a100b48c0e9e9d2318da4061ff4470a990179e10c`.
- `m2_e2_fixed_320`: `496b523f87c97defdb110875fae333dac5d827aecab1feb05225d71401503889`, `3c564be786045fa3c8063aca9cd9a359be58e5cc46c0552e1508780924018775`, `d26fbe59f90d24fc23e5889a8596d41f49e89b183258c1e473948e70083ddbb7`, `1025f4d92abad4564777f71bb2ad74106e5ecd6ee99bc9f5cfc03bec80b8fec4`.
- `m2_e2_fixed_45`: `956b5766eb7a8a23d9165ca1bc22b2965d51e790a31f8fb2b9cdb7487b1519e7`, `c5067bd1c05b4e5b41b111ea19321b377f4613842c34617a1a19a6735a9b7e56`, `42476f131fd00587577c05c825da67e8a33efae8eca06394182354620eeaa82f`, `3c2ef221f7d12c6396af8e915dc555e2f07165501dc680514c12c7b5a1cb7063`.
- `m2_e2_fixed_90`: `05c35380d7468d914d08a7edd2973b44e41ca121b065353cc2a5b2c07b33ae5a`, `6c0e432f8000ea09932e47ac8da87aeb50bb405f85a9cf688ca11f11b13fff6d`, `2f9a57e78cc711c1e596e57a0af2460c95fe762960bad49bfbeb6a64ea56e971`, `c1823fb7beae8bd10f9def8f724eb1d2cb5719a7ded9989bbe56a533d7484292`.
- `m2_e2_target_180`: `8d1d9e92088509c63acd5c537e4528872991d7a34cead03b6fb9f38f9931d755`, `ba7c7c11314c3f6e210bfffc39bf128b382f9e433bfecac2fd050d932a2306eb`, `73ea0942738d19c2ab08613c8e7ec1f931600751dd4317c0d594007b362209d3`, `627ee55b0fe16f0cbf82b1b27fae24104635442a0006218f2bbe1c59e86f7933`.
- `m2_e2_target_320`: `496b523f87c97defdb110875fae333dac5d827aecab1feb05225d71401503889`, `ea90799f3a4c2dd0abf8d3fe4835bf44490a0588ee49eeecf9f7fa7903f26236`, `663c466469302514696d627f54ea24e88dd8bab2f8e43983383364bad43ebe7b`, `b59b83aab6e749bdc75509b1416e1cebd1f620a893fafb461907991301680842`.
- `m2_e2_target_45`: `956b5766eb7a8a23d9165ca1bc22b2965d51e790a31f8fb2b9cdb7487b1519e7`, `b49afac78bb58ec264442601297519293bad16d9f3aba4659a25747ff70418de`, `631c42fa28b35ee3458062acb7b3dd74e5a66af47618fe7a8685b834cd6f40a2`, `e7e717b90c29946d07f96af71f8e16f09040f6f42e0166a2c2adbf8ceb56279e`.
- `m2_e2_target_90`: `05c35380d7468d914d08a7edd2973b44e41ca121b065353cc2a5b2c07b33ae5a`, `f78548491d9b1db51b60eaf0133266b4233742733a301b72a00a49495d104480`, `c8b95ba1df4cfdd3be29605ac221b35f275ac7fcc6c7b03a4caa4790b9db4203`, `99c196bed41a07322178d7748c0bddf606991a50e5489338283bba088d772293`.
- **Figure:** `plots/m2_share_vs_patterns.pdf`, source `experiments/m2_share_figure.py`, original-code seed-42 RUN-204. Targeted runs exceed 0.05%; budget versus surviving count combines underfill and overwrites, so the plot does not isolate either cause. Summary is saved in `outputs/m2/summary/combined_summary.csv` and the table above preserves its values.

### RUN-203 supplement: original-code RFM timing check
- **Command:** `.venv/bin/python experiments/m2_pattern_check.py m2_e1_li m2_e1_hi`. It compares each withdrawal with the final recorded non-layering transfer into the same account. LI: 35/35 RFM patterns affected; 319/319 comparable withdrawals occurred before that last inflow. HI: 61/61; 540/540 comparable withdrawals. This ordering check does not establish an overdraft. Source/output: `experiments/m2_pattern_check.py`, `outputs/m2/summary/pattern_checks.csv`.

## RUN-205: E3 original-code layering sweep (user executed)
- **Date / Time:** 2026-12-07 11:15–11:19 Europe/Zurich.
- **Git Commit:** `3b8100e` plus uncommitted Member 2 files.
- **Environment:** macOS arm64, Python 3.12.13, DEC-201 packages, no forex-python; RSS from `/usr/bin/time -l`.
- **Command / Script:** User ran `bash experiments/m2_run_all.sh e3` from Tide root. Agent ran `.venv/bin/python experiments/m2_pattern_check.py m2_e3_off m2_e3_default m2_e3_deep m2_e3_target_off m2_e3_target_on`, `.venv/bin/python experiments/m2_chain_lengths.py`, and `MPLCONFIGDIR=/private/tmp/tide-mpl .venv/bin/python experiments/m2_layering_figure.py` on small JSON inputs.
- **Config & Overrides:** Five configs, 2,000 individuals, seed 42, 180 requested/injected patterns; no behavioral fixes, layering annotation on. Off/default/deep use null target and extra hops off/2–5/4–8; target_off/target_on use 0.0005 target with off/2–5. One run each.
- **Output Artifacts:** `outputs/m2/m2_e3_{off,default,deep,target_off,target_on}/`; bytes respectively 446,006,461 / 480,347,494 / 483,845,923 / 577,161,106 / 1,308,497,490; compressed size not measured. `plots/m2_layering.pdf`, source `experiments/m2_layering_figure.py` using `outputs/m2/summary/pattern_checks.csv`. Hashes and transaction shares pending the user-run large-file pass.
- **Metrics Collected:** Yielded fraud off/default/deep/target_off/target_on: 3,421 / 8,993 / 12,696 / 3,421 / 8,993; surviving fraud 1,268 / 7,335 / 11,018 / 1,192 / 6,399; graph edges 1,811,828 / 1,943,247 / 1,952,184 / 2,356,553 / 5,410,583; all graph nodes 9,326. Wall seconds 34.99 / 36.79 / 36.16 / 44.32 / 106.23; peak RSS bytes 2,570,502,144 / 2,714,025,984 / 2,726,117,376 / 3,331,276,800 / 6,698,795,008. Off/default/deep mean yielded transactions per instance: Front Business 21.07 / 56.41 / 73.90; Rapid 23.51 / 78.70 / 110.97; Overseas 22.23 / 84.51 / 135.23; U-turn 6.73 / 7.00 / 6.88; Synchronised 17.90 / 15.32 / 15.80. Small changes in the latter two reflect changed random draws, not helper calls. RFM withdrawal before final recorded same-account inflow: off 0/37 patterns, 0/330 comparable withdrawals; default 37/37, 322/324; deep 37/37, 291/291. This is a timing check, not proof of an overdraft. Mean hops in the unambiguous subset: default Overseas/Rapid/Front 4.500 / 4.513 / 4.466 (562/592, 559/573, 414/422 retained roots); deep 6.996 / 6.831 / 6.851 (565/632, 503/553, 377/386). Off has no marked roots; ambiguous paths excluded.
- **Comparison to Paper & Takeaways:** The helper is called only for three typologies, while U-turn has its own chain (Table 13 p. 31). Results are not a direct validation of paper Table 13; this single-seed sweep changes the random sequence. Pattern counts and path subsets are in `outputs/m2/summary/pattern_checks.csv` and `chain_lengths.csv` (ignored local files); main numbers are preserved above.

### RUN-205 supplement: user transaction and hash pass
- **Command:** `.venv/bin/python experiments/m2_metrics.py m2_e3_off m2_e3_default m2_e3_deep m2_e3_target_off m2_e3_target_on`.

| Run | Transactions | Fraud | Fraud share | Legit:fraud | Target budget | Surviving background |
|---|---:|---:|---:|---:|---:|---:|
| m2_e3_off | 1,804,562 | 1,268 | 0.07027% | 1422.16:1 | — | 1,803,294 |
| m2_e3_default | 1,935,981 | 7,335 | 0.37888% | 262.94:1 | — | 1,928,646 |
| m2_e3_deep | 1,944,918 | 11,018 | 0.56650% | 175.52:1 | — | 1,933,900 |
| m2_e3_target_off | 2,349,287 | 1,192 | 0.05074% | 1969.88:1 | 6,838,579 | 2,348,095 |
| m2_e3_target_on | 5,403,317 | 6,399 | 0.11843% | 843.40:1 | 17,977,007 | 5,396,918 |

- **SHA-256 in nodes / edges / transactions / patterns order:**
- `m2_e3_off`: `32ccdc5921bbc5ae2f4be6d03bc26414f485b5052eaf09130a73f95402fc8b68`, `19d2b6bdc37c81997d74a1d47cb7b31f6d3fd3a678ed0cd71f4dd3240b550645`, `e2121635d580286955ff89d7ccb0576d92f9a8d957894a000308f0650a316131`, `2533cefc1c2e772c58096b11bc6518279553cb1ef87beb5f3c8cb4cdcb131cd3`.
- `m2_e3_default`: `8d1d9e92088509c63acd5c537e4528872991d7a34cead03b6fb9f38f9931d755`, `7f5db961066441921999096623b24cacb1dcb5f15ec452cd4b0580b880ad2f3e`, `6c063539a92811de69deb021006d626835ae6a9eb37e24a5bbcf43a887692e62`, `96612d4deaf85f1dc9d26e1e063dd01666dcf8493682d1542d3784b1b51a7d64`.
- `m2_e3_deep`: `c2b1b01710d6f9921de08d64e7ce55a2ea94d3b39e1e8d6f710d327b76298ffe`, `557081a5c4775f4a2834ae9e6abba882495457ab90382ca58abd3ada96a13ae7`, `7d6147ef3b598060cec4dc4f98f4618758842d5b44b961df3a2e5df78893af63`, `17b7e94c19ffde22e270e5e100e45474b139485fa93d09c03d856a01bacf3ca1`.
- `m2_e3_target_off`: `32ccdc5921bbc5ae2f4be6d03bc26414f485b5052eaf09130a73f95402fc8b68`, `55bf9a294f486d7a14885daa0622f2210be856d17dbe325bdafc34d65a5017f5`, `42f74647a38843750884deebc9b614c21a254e7cdc415e54a59357ac8f2d3905`, `71574b37a4ea2b53e55335301400411100f63cc285032f598be196dc8db00e20`.
- `m2_e3_target_on`: `8d1d9e92088509c63acd5c537e4528872991d7a34cead03b6fb9f38f9931d755`, `ba7c7c11314c3f6e210bfffc39bf128b382f9e433bfecac2fd050d932a2306eb`, `73ea0942738d19c2ab08613c8e7ec1f931600751dd4317c0d594007b362209d3`, `ebddb054826c240926084adb7680d1a7e0d93df9a1b13eb8396fc4a3016033a2`.
- **Takeaway:** The default E3 values match E2 fixed-180, and target-on matches E2 target-180; these are repeated configurations, not independent replications.

## RUN-206: E4 original-code low/high homophily configurations (user executed)
- **Date / Time:** 2026-12-07 11:24–11:28 Europe/Zurich.
- **Git Commit:** `3b8100e` plus uncommitted Member 2 files.
- **Environment:** macOS arm64, Python 3.12.13, DEC-201 stack, no forex-python; RSS from `/usr/bin/time -l`.
- **Command / Script:** User ran `bash experiments/m2_run_all.sh e4` from Tide root; each invocation uses `.venv/bin/python experiments/m2_run.py --config configs/<run>.yaml --output-dir outputs/m2/<run>` with `PYTHONHASHSEED=0`, metadata annotation only, `/usr/bin/time -l`, and captured log.
- **Config & Overrides:** 8,000 individuals, seed 42; `configs/m2_e4_low.yaml` and `configs/m2_e4_high.yaml`, one run each, 70 injected patterns in each. These configs change multiple parameters, not just risk sampling.
- **Output Artifacts:** `outputs/m2/m2_e4_low/` 1,418,118,514 bytes and `outputs/m2/m2_e4_high/` 769,498,314 bytes; compressed sizes, hashes and transaction-only denominators pending user-run CSV pass.
- **Metrics Collected:** Low/high graph nodes 36,653/36,653; total graph edges 5,617,848/3,066,786; yielded fraud edges 4,066/2,830 and surviving fraud edges 3,596/2,500. Node-label fraud homophily 0.109037/0.049169; edge-label class-1 homophily 0.001677/0.007299; graph fraud-node ratio 0.092080/0.059831. Low/high high-risk-score cluster sizes 6,125/0 (zero shown in account-precompute log); super-high-risk 402/107; structuring candidates 6,240/659. Wall time 123.17/60.63 s; peak RSS 7,147,012,096/4,814,209,024 bytes. These are graph-level counts; exact transaction shares and exported fraud-node counts await CSV analysis.
- **Comparison to Paper & Takeaways:** Node-label and edge-label metrics move in opposite directions; neither metric alone establishes an overall increase or decrease in homophily. E4 is confounded by multiple config differences. E4b is intended to study individual parameters. No direct Table 6 comparison is implied.

## RUN-207: Partial original-code pattern constraint audit
- **Date / Time:** 2026-12-07, after E1 (Europe/Zurich).
- **Git Commit:** `3b8100e` plus uncommitted Member 2 files.
- **Environment:** macOS arm64, Python 3.12.13 `.venv`; no new generation or performance measurements.
- **Command / Script:** `.venv/bin/python experiments/m2_pattern_compliance.py` from Tide root, reading RUN-203 LI annotated pattern JSON and `configs/patterns.yaml`.
- **Config & Overrides:** Original-code E1 LI, seed 42, 180 injected patterns; checks observable counts against the current config. No behavioral fixes.
- **Output Artifacts:** `outputs/m2/summary/pattern_compliance_counts.csv` and `pattern_compliance_summary.csv` (gitignored; aggregate numbers preserved below).
- **Metrics Collected:** Front Business deposit-cycle count met configured 8–20 in 24/34 instances (70.59%); observed range 5–15. Rapid Movement withdrawal count met configured 5–12 in 35/35; Repeated Overseas deposit count met 5–12 in 30/30; Synchronised coordinator deposit count met 5–12 in 31/31. Each observation corresponds to one recorded instance, not an independent statistical sample.
- **Comparison to Paper & Takeaways:** The Front Business result is consistent with original code reading legacy `min_deposits`/`max_deposits` defaults rather than current cycle keys (`tide/patterns/front_business_activity.py:143-151`, `configs/patterns.yaml:20-23`). This is a **partial audit**, not overall compliance: camouflage/amount ranges, U-turn, hop identity, periodic intervals, ratios and timing windows remain unassessed. See RUN-203 for the separate RFM timing check. No direct comparison to paper §5.1 is claimed.

### RUN-206 supplement: transaction summary and hashes
- **Command:** User ran `.venv/bin/python experiments/m2_metrics.py m2_e4_low m2_e4_high`.
- `m2_e4_low`: 5,589,228 transactions, 3,596 fraud, 0.06434% illicit share, 1553.29:1 imbalance; 3,375 exported fraud nodes of 36,629. SHA-256 nodes / edges / transactions / patterns: `72232dba93e2d96944c7ef81786d85b524230ccc258aba32b15e6fb684f28784`, `3f9f36f75d87ae1f98681da621d4bffddd4d75b9b8c5353fbf85f119a47e66bc`, `d4bc6c0baef591d461053b8ddb25bf89151fcd3f39ca30b650ec6099c4a18e26`, `336ec8ff907a8f1f637081e6bfc82790ae14ee4b5910a5e9377a0d8fa30187cb`.
- `m2_e4_high`: 3,038,166 transactions, 2,500 fraud, 0.08229% illicit share, 1214.27:1 imbalance; 2,193 exported fraud nodes of 36,629. SHA-256 nodes / edges / transactions / patterns: `0738aec28fc8afc07a2e4b0184fdb7e499c2e0dc9b3f08d4b034c3ac8ae15b17`, `cc836ecfa74baad152c12eb70e7a4415915f9b9530f62e01e9a34c73cb76844a`, `62b53ceca6c958cad9cded4fb586a98e65d30b04f1d5018370e4e6e140b7aafa`, `296ee75db7f713b498c45f50233f35e2b06e04c13270c67c894a586bb0c21684`.

## RUN-208: E4b risk mix and clustered-intermediary factorial sweep (user executed)
- **Date / Time:** 2026-12-07 11:30–11:40 Europe/Zurich.
- **Git Commit:** `3b8100e` plus uncommitted Member 2 files.
- **Environment:** macOS arm64, Python 3.12.13, DEC-201 stack, no forex-python; RSS from `/usr/bin/time -l`.
- **Command / Script:** User ran `bash experiments/m2_run_all.sh e4b` from Tide root; each run uses `PYTHONHASHSEED=0 /usr/bin/time -l .venv/bin/python experiments/m2_run.py --config configs/<run>.yaml --output-dir outputs/m2/<run>`. Per-run config snapshots and logs are retained.
- **Config & Overrides:** 2,000 individuals, seed 42, original behavior plus layering metadata, 180 requested patterns. Risk-pool ratio 0.15/0.40/0.80 crossed with clustered intermediaries off/on, one run per cell. All other settings derive from `configs/graph.yaml`; compare one factor at a time while holding the other constant. Single-seed results are descriptive.
- **Output Artifacts / Metrics:** Directory `outputs/m2/<run>/`; compressed sizes and hashes pending user CSV pass. Cluster sizes are constant before injection: high-risk-country 1,560, high-risk score 58, super-high-risk 78, intermediaries 1,368, offshore 34, structuring 166. Graph nodes 9,326 each. Fraud and edge totals below use all graph edges, not transaction-only shares.

| Run | Patterns | Fraud yielded | Fraud surviving | Graph edges | Node fraud homophily | Edge class-1 homophily | Seconds | Peak RSS bytes | Output bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| m2_e4b_r15_ci0 | 180 | 8477 | 5,967 | 5,184,581 | 0.535565 | 0.001869 | 101.03 | 7,119,437,824 | 1,254,638,296 |
| m2_e4b_r15_ci1 | 180 | 8143 | 5,625 | 5,009,525 | 0.472818 | 0.001881 | 99.16 | 6,098,911,232 | 1,212,686,098 |
| m2_e4b_r40_ci0 | 180 | 8993 | 6,399 | 5,410,583 | 0.567848 | 0.001959 | 106.37 | 6,586,384,384 | 1,308,497,511 |
| m2_e4b_r40_ci1 | 180 | 8382 | 5,774 | 5,122,608 | 0.471120 | 0.001927 | 99.92 | 7,094,321,152 | 1,239,754,323 |
| m2_e4b_r80_ci0 | 180 | 8296 | 5,817 | 5,082,125 | 0.525829 | 0.001756 | 100.77 | 6,669,533,184 | 1,229,974,772 |
| m2_e4b_r80_ci1 | 180 | 8573 | 5,844 | 5,193,809 | 0.460934 | 0.002056 | 103.40 | 7,180,763,136 | 1,256,605,250 |

- **Comparison to Paper & Takeaways:** This is a focused implementation ablation, not a direct paper Table 6 comparison. With this seed, clustered intermediaries reduce node-label fraud homophily at all three pool ratios, while edge-label class-1 changes are small and non-monotonic. These are descriptive single-seed results and do not establish general effects. Transaction denominators, fraud-node counts and output hashes await the user-run large-file pass.

### RUN-207 supplement: observed timing window and U-turn constraints
- **Command:** `.venv/bin/python experiments/m2_pattern_windows.py` from Tide root; same RUN-203 E1 LI inputs/config as RUN-207, no new data generation.
- **Results:** Synchronised deposit span met the configured 3-hour window in 31/31 instances (observed 1.20–2.95 h). U-turn metadata lists 4–8 intermediaries in 50/50 instances, and the observed final return amount divided by the immediately preceding amount is within 0.70–0.90 in 50/50 (observed 0.703481–0.899634). Source: `tide/patterns/synchronised_transactions.py:189-191`, `tide/patterns/u_turn_transactions.py:359-361`, `configs/patterns.yaml`; detailed output `outputs/m2/summary/pattern_windows.csv` (gitignored).
- **Limitations:** This remains a partial constraint audit; amount provenance/camouflage and several timing and ratio checks have not been reconstructed. The U-turn ratio uses time-sorted JSON entries and generated rounded amounts; it is not a claim about total loss relative to the first transfer.
- **RUN-208 exported fraud nodes:** A small CSV read (`.venv/bin/python` with `csv.DictReader` on each `generated_nodes.csv`) found 9,302 exported nodes in each run. Fraud-labelled counts in r15_ci0 / r15_ci1 / r40_ci0 / r40_ci1 / r80_ci0 / r80_ci1 order: 4,321 / 3,860 / 4,493 / 3,894 / 4,254 / 3,808. These include original-code fraud endpoint labels, not distinct illicit persons.

### RUN-208 supplement: transaction summary, hashes and figure
- **Command:** User ran `.venv/bin/python experiments/m2_metrics.py m2_e4b_r15_ci0 m2_e4b_r15_ci1 m2_e4b_r40_ci0 m2_e4b_r40_ci1 m2_e4b_r80_ci0 m2_e4b_r80_ci1`; agent ran `MPLCONFIGDIR=/private/tmp/tide-mpl .venv/bin/python experiments/m2_homophily_figure.py`.

| Run | Transactions | Fraud | Fraud share | Legit:fraud | Surviving background |
|---|---:|---:|---:|---:|---:|
| m2_e4b_r15_ci0 | 5,177,315 | 5,967 | 0.11525% | 866.66:1 | 5,171,348 |
| m2_e4b_r15_ci1 | 5,002,259 | 5,625 | 0.11245% | 888.29:1 | 4,996,634 |
| m2_e4b_r40_ci0 | 5,403,317 | 6,399 | 0.11843% | 843.40:1 | 5,396,918 |
| m2_e4b_r40_ci1 | 5,115,342 | 5,774 | 0.11288% | 884.93:1 | 5,109,568 |
| m2_e4b_r80_ci0 | 5,074,859 | 5,817 | 0.11462% | 871.42:1 | 5,069,042 |
| m2_e4b_r80_ci1 | 5,186,543 | 5,844 | 0.11268% | 886.50:1 | 5,180,699 |

- **SHA-256 in nodes / edges / transactions / patterns order:**
- `m2_e4b_r15_ci0`: `af7abf27ee8fb856efb836f483ec550432e8ea5d092f8d00dd407807025797fc`, `06467c6eaf28ee584ad2d26d6b5cd375e30115a0204799874e605dfee32fd11a`, `fbb18280962d83ec3c7bbdd7908c6cd42953ae46844f96b232eb261291d0fbe3`, `74655d18fb4755a3ac6d4186a0aa61f25242a56dd083ff567e9d7ff44d4c6c92`.
- `m2_e4b_r15_ci1`: `61d4157763b7a96fc457d3e428d478c4dea86030df4601d6c7736749f2fb9586`, `3dd62fc3d6c9860187a9305c380292407fb75bc53e39395573a43446f3aa02e6`, `127e8bb028754b84434500ed50379a0a06e235c42f9f4e1f0707bcacb3ec824b`, `a6d0cddd5c84c1c80c8351dfbf01ee8b2e0f801e804a1aea8ab3adbe7d36365a`.
- `m2_e4b_r40_ci0`: `8d1d9e92088509c63acd5c537e4528872991d7a34cead03b6fb9f38f9931d755`, `ba7c7c11314c3f6e210bfffc39bf128b382f9e433bfecac2fd050d932a2306eb`, `73ea0942738d19c2ab08613c8e7ec1f931600751dd4317c0d594007b362209d3`, `9cbfc98bfbcf353b45ae6ec8b8eb5b3a26efef83376fd11865aca905a8d32a43`.
- `m2_e4b_r40_ci1`: `0e7a20c09007fac0980bf1175e3825c39bf94e5c02ad89e62d22e310d714648c`, `ed19f3ad131915f3b2267b83040b0668d21575cbc8cb22bae6e8d583b4211afa`, `d42eef14c4f8758be18233940c03c89544bca50596cf9d45179ca43cf1dff2db`, `43868e8f07ce24f8cbd2d8cd8fe5d83b1c76031d4490f201efd241ccb767fe0a`.
- `m2_e4b_r80_ci0`: `3cc03037500deda1df48a473df6c1777a53ba0ee0d983bc661b1832cf40e24e0`, `90fa758a909d3166c1556ecdbf636090c44ecfbc28926fe371cc7a5b03c67fc4`, `823bf7ea30617cf660f92077b51603c96831d6739a6345017a623131204efeba`, `4194190804eabf73812070a574bdb8a909eb680c0c3c3c5ee1c1a737a626e695`.
- `m2_e4b_r80_ci1`: `90aa675df242a23ca43673cfe7223754a6c7dfff7d2d91b950a14ad124ce9ba8`, `edd495d4b14e44aba52ade525cc04a854e2a988846bd681e0723e543d5563607`, `5ebb8dde8e45261ffab79a2f7c6a8a4039dc7f7c841b4669fccd3ae89fdbae3a`, `fe81c6cfe817ed36d273843e6a40dc4767b2aeb4c155125cecb10a664d765a81`.
- **Figure:** `plots/m2_homophily.pdf`, source `experiments/m2_homophily_figure.py`, RUN-206 / RUN-208. Original E4 and single-seed E4b node and edge measures use separate axes.

## RUN-209: 8k one-at-a-time fixed-code comparisons (user executed)
- **Date / Time:** 2026-12-07 11:47–12:02 Europe/Zurich.
- **Git Commit:** `3b8100e` plus uncommitted Member 2 files.
- **Environment:** macOS arm64, Python 3.12.13, DEC-201 stack, no forex-python; RSS from `/usr/bin/time -l`.
- **Command / Script:** User ran `bash experiments/m2_run_all.sh fixab` from Tide root. For each fix, the script invokes `PYTHONHASHSEED=0 /usr/bin/time -l .venv/bin/python experiments/m2_run.py --fix <fix> --config configs/m2_e1_li.yaml --output-dir outputs/m2/fixab_<fix>` with full captured logs. Agent ran `.venv/bin/python experiments/m2_pattern_check.py fixab_multigraph fixab_label_rule fixab_risk_base fixab_fba_cycles fixab_age_clusters fixab_all` and counted Front Business deposits in the small pattern JSON files.
- **Config & Overrides:** LI config, 8,000 individuals, seed 42, 180 injected patterns, one run each. All six are **fixed**, using respectively multigraph, revised node labels, risk bases, Front Business cycle keys, age clusters, or all fixes. Original comparison is RUN-203, with annotation only. Differences can change subsequent background RNG consumption, so graph results are not purely mechanical decompositions.
- **Output Artifacts / Metrics:** `outputs/m2/fixab_<fix>/`; uncompressed bytes below; compressed sizes and hashes pending user CSV pass. All graph node counts 36,653; graph-edge totals include ownership.

| Fixed run | Fraud yielded | Fraud surviving | Graph edges | Node fraud homophily | Edge class-1 homophily | Graph fraud-node ratio | Seconds | Peak RSS bytes | Output bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fixab_age_clusters | 7562 | 6,478 | 6,333,644 | 0.174015 | 0.002897 | 0.151966 | 134.12 | 8,479,916,032 | 1,588,201,294 |
| fixab_all | 9095 | 9,095 | 8,269,380 | 0.043481 | 0.001533 | 0.043980 | 194.93 | 9,591,881,728 | 2,079,771,019 |
| fixab_fba_cycles | 8753 | 7,403 | 7,247,078 | 0.192992 | 0.002687 | 0.170054 | 157.55 | 9,247,801,344 | 1,813,881,151 |
| fixab_label_rule | 7682 | 6,476 | 5,560,558 | 0.046385 | 0.002831 | 0.044089 | 115.39 | 7,713,587,200 | 1,394,536,890 |
| fixab_multigraph | 7682 | 7,682 | 8,194,277 | 0.173656 | 0.001457 | 0.152539 | 186.62 | 10,871,652,352 | 2,064,839,366 |
| fixab_risk_base | 7682 | 6,484 | 6,414,493 | 0.173928 | 0.002617 | 0.152539 | 138.86 | 8,123,777,024 | 1,608,201,023 |

- **Front Business deposits:** Original LI (RUN-203) 34 instances, range 5–15, mean 10.12. **Fixed** multigraph / label / risk-base also 5–15, mean 10.12; age clusters 5–14, mean 8.97; FBA cycles 8–20, mean 14.29; all fixes 8–20, mean 14.06. Code reads config keys only in the fixed wrapper.
- **Comparison to Paper & Takeaways:** The original graph fraud-node ratio was 0.152539 (RUN-203); the **fixed label-rule** run gives 0.044089. Fixed multigraph preserves all 7,682 yielded fraud edges, but its final transaction share awaits the CSV pass. All-fixes graph counts match the older **patched** E1 LI counts (`../M2_EXPERIMENT_RESULTS.md`), but this is not an independent proof of complete output identity.
- **RUN-203 E1 comparison table:** `.venv/bin/python experiments/m2_analyze.py` writes `outputs/m2/summary/e1_comparison.csv`. Original LI/HI transaction shares 0.101536%/0.184779%, configured targets 0.05%/0.09%, Paper Table 6 values 0.10%/0.19%; earlier **patched all-fixes** LI/HI shares 0.110366%/0.174346% from `../Tide_member_2/m2_results/transaction_summary.csv`. Output is local and gitignored; values are preserved here and in RUN-203.

### RUN-207 supplement: deposit amount range overlap
- **Command:** `.venv/bin/python experiments/m2_pattern_amounts.py`; same RUN-203 original LI pattern JSON and config snapshot, no new generation.
- **Method:** For recorded deposits only, compare each amount to the typology's configured range (`configs/patterns.yaml`) and the configured background deposit bounds 10–100,000 from the run's `backgroundPatterns.amount_distributions.deposit`. Amounts outside the pattern range but inside those bounds are range-overlap candidates, not identifiable camouflage draws. Synchronised does not call the camouflage helper, and structured amounts can also be outside nominal ranges.
- **Results:** Front Business 344 deposits: 254 within pattern range, 84 outside pattern but inside background bounds, 6 outside both; Repeated Overseas 244: 185 / 50 / 9; Synchronised 267: 243 / 24 / 0. Details: `outputs/m2/summary/pattern_amounts.csv` and `pattern_amounts_summary.csv` (gitignored). These observations do not establish individual generator-rule violations or branch provenance. Transfer amounts, ratios, periodic intervals and other per-pattern constraints remain incompletely assessed.

### RUN-209 supplement: transaction summaries, hashes and fix A/B figure
- **Command:** User ran `.venv/bin/python experiments/m2_metrics.py fixab_multigraph fixab_label_rule fixab_risk_base fixab_fba_cycles fixab_age_clusters fixab_all`; agent ran `MPLCONFIGDIR=/private/tmp/tide-mpl .venv/bin/python experiments/m2_fix_ab_figure.py`. All rows below are **fixed**.

| Fixed run | Transactions | Fraud | Fraud share | Legit:fraud | Exported fraud nodes |
|---|---:|---:|---:|---:|---:|
| fixab_age_clusters | 6,305,046 | 6,478 | 0.10274% | 972.30:1 | 5,570 |
| fixab_all | 8,240,752 | 9,095 | 0.11037% | 905.07:1 | 1,612 |
| fixab_fba_cycles | 7,218,480 | 7,403 | 0.10256% | 974.07:1 | 6,233 |
| fixab_label_rule | 5,531,960 | 6,476 | 0.11707% | 853.22:1 | 1,616 |
| fixab_multigraph | 8,165,649 | 7,682 | 0.09408% | 1061.96:1 | 5,591 |
| fixab_risk_base | 6,385,895 | 6,484 | 0.10154% | 983.87:1 | 5,591 |

- **SHA-256 in nodes / edges / transactions / patterns order:**
- `fixab_age_clusters`: `30e08f9dbc58a74aeac3c0fdb4f348303a2549a2ba5b7726be849ae5ab8c4b0a`, `423e5aabcb64ff6c992cfc478e786a69e17359be6622630877b4b01ccc485622`, `e654e2680b3e7d3a168fb33e1029fdab0c79d8eb2477eced6bcd4a8e2abaacd3`, `e28cd8d5d645020564991c723137fe813c8a16b15d324e8256962fc2ba11aec2`.
- `fixab_all`: `6d35fd8100e2e2b6052232b91392aba98fba6d866aa77dca094fefdcdfbb7ce2`, `c07b684fd7cd84ec401fe780ebdecde5a22528a538142117c2c3b494385abd7f`, `af20b5eddc9cbcf1fbd222d78180e34238b3378283b0b842e693a85dc6a0c94f`, `afda374465436eb50daa8218ae6c67c9f9a9e00a1dd4507960d7bcc82b035a85`.
- `fixab_fba_cycles`: `ed288ba81b6432702029a87d08d97f4db1f6880961c55650133f1a2608e614ed`, `c970c38089ce741d40f4fffe191a3cdd383f110d2960e036240d72153d63a18b`, `adebbb451359e6be1bfb28c995034cb45e65f8082380102c83a64d3f01d8676c`, `5a768f67a81dffee5b84e02a78962541e15db19ceae3b17dd4020015452607f0`.
- `fixab_label_rule`: `46f1fbcda9b2fa5806fab50a67798affcd43d0578230d29f4b6f54475def906d`, `9ea5993b4be83248448c481b795978a385b76cb800019d48e2fc5e1a46caf407`, `2f3ee97b499a93854f5b6695ccbf828d6774b1262fa02c2b6aaebd2b4bb27bfa`, `d4c37334ae0a012884816c5d90e1789d1fd608989d50c0a177350dd85258abcb`.
- `fixab_multigraph`: `ac149c7410cadc1b5eda9406318c4c47d9fa6c10cbef1ec6cc9cc511ecad30c3`, `8ec925d85e74b019d89c2fd76e0679f4286a2ca7f35251c727b5965cc78a4518`, `8e5c5a8592deca23d1f62d52ef95ed2c7053b291f144991252cb71ac358d3126`, `b92e732f3f018875f448848a68be32387a09e308cb9287dc7ecec99e69ce66dd`.
- `fixab_risk_base`: `36262a8dd53bcfbf7060021c814b63b965138f73069dca36996bf090996796b6`, `be18975bfbf1439de42d80b84834ff01f6b9b56618f40a10986e68a10c7b4bb1`, `1b782b60ac11f4008d273be8a1cad15c97ebc609279bca34625b386aa21ef1ec`, `2d34049b5b2d2aa40f5ce20e1354656a876fab2a13ed855f2c5ff61050ee9afd`.
- **Figure:** `plots/m2_fix_ab.pdf`, source `experiments/m2_fix_ab_figure.py`, original RUN-203 vs fixed RUN-209. Multigraph alone yields 0.09408% fraud transactions versus original 0.10154%; label rule alone yields graph fraud-node ratio 4.4089% versus original 15.2539%. This one-seed comparison does not imply all observed shifts are isolated causal effects, because changed labels and patterns can change subsequent generation.

### RUN-201 supplement: literal timestamp-only JSON gate
- **Date / Time:** 2026-12-07, after RUN-209 (Europe/Zurich); same commit/environment/config as RUN-201.
- **Command / Script:** From Tide root, successively run `PYTHONHASHSEED=0 .venv/bin/python main.py --config configs/m2_gate.yaml --output-dir /private/tmp/tide-m2-literal-gate/output`, copy its pattern JSON to `/private/tmp/tide-m2-literal-gate/base.json`; run `PYTHONHASHSEED=0 .venv/bin/python experiments/m2_run.py --no-annotate --config configs/m2_gate.yaml --output-dir /private/tmp/tide-m2-literal-gate/output`, copy pattern JSON to `noop.json`; then run `PYTHONHASHSEED=0 .venv/bin/python experiments/m2_run.py --config configs/m2_gate.yaml --output-dir /private/tmp/tide-m2-literal-gate/output`. This deliberately reuses a temporary output directory so its metadata is identical.
- **Outcome:** G1 JSON objects are identical after removing only `metadata.generation_timestamp`; G2 objects are identical after removing that timestamp and the `is_layering` keys. Together with RUN-201's matching CSV checks, literal G1 and G2 pass at this gate configuration. G3 CSV hashes matched in RUN-201. Logs and intermediate output are temporary; no timing/memory or new paper comparison is claimed.

### RUN-203 supplement: active-node degree and amount distribution figure
- **Command:** User ran `MPLCONFIGDIR=/private/tmp/tide-mpl .venv/bin/python experiments/m2_distribution_plots.py m2_e1_li` from Tide root, on the existing RUN-203 original LI transaction CSV; no data generation.
- **Results:** 27,517 unique active nodes, 12,771,790 endpoint incidences, mean total in+out transaction degree 464.141803. This independently agrees with RUN-008. The amount histogram includes 6,379,411 legitimate and 6,484 fraud transactions; nominal amounts are mixed currencies with conversion disabled.
- **Artifacts:** `plots/m2_m2_e1_li_distributions.pdf`; source `experiments/m2_distribution_plots.py`; intermediate frequency tables `outputs/m2/summary/m2_e1_li_degree_distribution.csv` and `m2_e1_li_amount_histogram.csv` are gitignored. Figure is derived from RUN-203 and is not a new replicate.

### RUN-207 supplement: synchronised transfer flow
- **Command:** `.venv/bin/python experiments/m2_pattern_flow.py` from Tide root; reads RUN-203 LI pattern JSON and `configs/patterns.yaml`.
- **Results:** Each of 31 instances has all transfer timestamps between 1 and 8.5 hours after its last deposit; 8.5 allows the code's extra 0–30 minute per-transfer jitter (`tide/patterns/synchronised_transactions.py:230-242`). All 267 transfers had a unique same-account deposit and all 267 transfer/deposit amount ratios lay within the implementation's 0.85–0.95 range (`tide/patterns/synchronised_transactions.py:244-247`), observed 0.850041–0.949458. Detailed instance results: `outputs/m2/summary/pattern_flow.csv` (gitignored).
- **Limitations:** This check does not reconstruct the hidden sampled base delay, so the 8.5-hour observed limit is a necessary consequence, not a proof that every hidden draw complied. Other typologies' aggregate flow ratios and periodic intervals remain unassessed.

### RUN-207 supplement: overseas transfer periodicity
- **Command:** `.venv/bin/python experiments/m2_periodicity.py` from Tide root, using RUN-203 original LI JSON and current `configs/patterns.yaml`.
- **Method and results:** Infer the source account from the unique destination of pattern deposits; exclude a pattern if that source also appears as a marked layering destination, or has fewer than two transfer starts. All 30 Overseas instances were checkable and their source-side transfer start timestamps had constant configured intervals: 30 days in 12 instances, 14 days in 10, and 7 days in 8 (30/30). Details: `outputs/m2/summary/pattern_periodicity.csv` (gitignored). This checks start times only, not final delivery intervals; layered hops can delay arrival (`tide/patterns/repeated_overseas_transfers.py:271-294,352`).

### RUN-207 supplement: rapid-flow ratio proxy, not a compliance test
- **Command:** `.venv/bin/python experiments/m2_rapid_ratios.py`, from Tide root; existing RUN-203 LI annotated patterns/config.
- **Observation:** Inferred marked roots and final transfers had equal counts in all 35 Rapid instances; withdrawals divided by summed root-edge amounts lay in 0.8753–0.9714, with 28/35 within the configured hidden outflow target 0.85–0.95. `outputs/m2/summary/pattern_rapid_ratios.csv` holds per-instance rows (gitignored).
- **Limitation:** This is **not** compliance evidence: each recorded first-hop amount already includes a decay (`tide/patterns/base.py:622-630`), whereas the generator selects the withdrawal target using the pre-layering inflow (`tide/patterns/rapid_fund_movement.py:331-340`), which is not exported. Equal root/final counts do not prove chain identity. Hidden target compliance cannot be established from this JSON without more instrumentation.
- **RUN-207 audit entry point:** `.venv/bin/python experiments/m2_pattern_compliance.py` now runs the count audit and the documented window, flow, periodicity, amount-range and rapid-ratio helper checks; this wrapper was rerun successfully. Outputs remain a partial observable-data audit, and the detailed limitations above continue to apply.
- **RUN-207 inferred Rapid inflow counts:** In the same `pattern_rapid_ratios.csv` proxy, inferred root counts ranged from 10 to 20 and all 35/35 instances fell inside the configured inflow count range. Root identity is inferred from marked endpoints and equal root/final counts, not stored chain identifiers; the count is therefore a conditional observation, not proof of exact chain reconstruction.
- **RUN-207 consolidated registry:** The same E6 entry point was rerun after adding `outputs/m2/summary/e6_constraint_summary.csv`. It combines recorded count/window/period/ratio percentages above and marks hidden quantities as `not identifiable from exported JSON`, rather than silently treating them as passing. Per-instance detail remains in the companion gitignored CSVs; aggregate values and limitations are preserved in RUN-207.
- **RUN-207 additional amount phases:** The E6 entry point was rerun after adding directly identifiable Rapid withdrawals and U-turn first transfers (`experiments/m2_pattern_amounts.py`). Original LI Rapid recorded withdrawals, after the generator's scaling, had 155/319 within the nominal 200–2,000 range, 147 outside it but within configured legitimate withdrawal bounds, and 17 outside both. U-turn first transfers: 45/50 within the configured 3,000–15,000 range and 5/50 outside it but within legitimate transfer bounds. These are observed range comparisons, not proof of hidden draw or of a rule violation; the withdrawal generator rescales amounts (`tide/patterns/rapid_fund_movement.py:359-371`). Per-phase observations are in `outputs/m2/summary/pattern_amounts_summary.csv` (gitignored).

### RUN-207 supplement: Front Business and Rapid start-time checks
- **Command:** `.venv/bin/python experiments/m2_pattern_compliance.py` now also runs `experiments/m2_front_timing.py` and `m2_rapid_timing.py` on existing RUN-203 LI metadata.
- **Front Business:** 34/34 instances had identifiable first-hop roots paired chronologically with the 344 deposits, and every paired delay was 0.5–6 h (observed 0.5067–5.9881 h). Root identification excludes instances with unequal inferred root/deposit counts or ambiguous ordering; equal counts do not prove full chain identity. The delay is hard-coded in original code (`tide/patterns/front_business_activity.py:209-213`).
- **Rapid:** All 35 instances had equal inferred root and final transfer counts; 33/35 first withdrawals fell 1–24 h after the last inferred root. All 35/35 fell in 1–48 h, the necessary bound after allowing the high-frequency timestamp generator's additional 0–24 h jitter (`tide/patterns/rapid_fund_movement.py:322-328`, `tide/patterns/base.py:423-436`); observed 6.0138–24.2067 h. A first withdrawal outside the nominal 1–24 h does not establish a hidden-delay violation. This source-side check differs from RUN-203's final-inflow ordering check. Details: `outputs/m2/summary/pattern_front_timing.csv` and `pattern_rapid_timing.csv` (gitignored).
- **RUN-207 U-turn hop delays:** The rerun of `experiments/m2_pattern_compliance.py` checks consecutive path timestamps only when each destination matches the next source. All 50/50 LI U-turn instances had observed minimum and maximum inter-transaction hop delays within the configured 1–7 days; global observed range 1.27186–6.999306 days. The initial delay before the first recorded transfer is not observable in JSON. `tide/patterns/u_turn_transactions.py:264-297,320-354`; details in `outputs/m2/summary/pattern_windows.csv`.
- **RUN-207 Front Business observed flow proxy:** The same 344 inferred deposit/root pairs yield first-hop amount divided by paired deposit ranging 0.767932–0.982836. This is not the hidden 0.8–1.0 pre-layering outflow ratio: the first hop has already undergone a sampled decay and rounding (`tide/patterns/front_business_activity.py:214-224`, `tide/patterns/base.py:622-630`). The proxy is stored per instance in `outputs/m2/summary/pattern_front_timing.csv`; it cannot prove compliance or violation of the hidden draw.
- **RUN-207 final-transfer amount ranges:** E6 was rerun with `experiments/m2_pattern_amounts.py` extended to the identifiable final non-layering transfers. Rapid final transfers: 420/525 within the configured 500–3,000 nominal inflow range, 105 outside it but within legitimate transfer bounds, none outside both. Repeated Overseas final transfers: 238/430 within the configured 2,000–8,000 nominal transfer range, 192 outside it but within legitimate transfer bounds, none outside both. Both are observed post-layering amounts, so decay can move them out of nominal input ranges; neither a camouflage draw nor an input-rule violation can be inferred. Full per-observation detail is in gitignored `outputs/m2/summary/pattern_amounts.csv`.
- **RUN-207 final audit registry:** `experiments/m2_pattern_compliance.py` was rerun with per-phase nominal observed-amount percentages in `outputs/m2/summary/e6_constraint_summary.csv`. Rows explicitly label these as observed range comparisons and report counts overlapping legitimate bounds; they do not infer hidden camouflage or pre-layering draw labels.

## RUN-210: E1 multigraph shortfall and risk-base-only comparison
- **Date / Time:** 2026-12-07, after RUN-209 (Europe/Zurich).
- **Git Commit:** `3b8100e` plus uncommitted Member 2 files.
- **Environment:** macOS arm64; Python 3.12.13 `.venv`; existing RUN-203 and RUN-209 outputs. No new graph generation or large CSV passes.
- **Command / Script:** `.venv/bin/python experiments/m2_verify_comparisons.py` and `MPLCONFIGDIR=/private/tmp/tide-mpl .venv/bin/python experiments/m2_homophily_figure.py` from Tide root. The first reads the small node CSVs and previously logged SHA-256s and metrics; the second regenerates `plots/m2_homophily.pdf` from `outputs/m2/summary/combined_summary.csv`.
- **Config & Overrides:** Same 8,000-individual LI configuration and seed 42 as RUN-203/209. The original uses annotation only; the two comparisons enable **multigraph only** or **risk-base only**, respectively. Each is one run.
- **Output Artifacts:** Updated `plots/m2_homophily.pdf`, source `experiments/m2_homophily_figure.py`, now separates E4 8k and E4b 2k on independently scaled panels. No new dataset; previous output sizes and four hashes per run are in RUN-203 and RUN-209.
- **Metrics Collected:** In **fixed multigraph-only** LI, the target-derived background budget is 15,356,318 transactions; 8,157,967 background transactions were retained and 7,198,351 budget slots were unfilled. Fraud is 7,682 of 8,165,649 transactions, or 0.094077%, against the 0.05% target. The multigraph preserves parallel edges, so this substantial shortfall occurs without simple-graph edge overwrites. In the **fixed risk-base-only** run, 1,142 business risk scores changed from original range 0.05–0.60 to 0.10–0.65. The exported node rows are identical in all fields except `risk_score`; all reported entity-cluster sizes match. Edge CSV SHA-256 is `be18975bfbf1439de42d80b84834ff01f6b9b56618f40a10986e68a10c7b4bb1` in both runs; transaction CSV SHA-256 is `1b782b60ac11f4008d273be8a1cad15c97ebc609279bca34625b386aa21ef1ec` in both. The node CSV hashes differ as expected (RUN-203/209).
- **Comparison to Paper & Takeaways:** Underfill is sufficient to miss the target in the fixed multigraph comparison even without edge overwrites; changing graph type can affect generation, so this comparison does not precisely quantify the two contributions in the original `DiGraph` run. The risk-base fix's lack of cluster or edge change is observed for this one configuration and seed; different weights, thresholds or seeds can change the outcome. Neither is a direct paper-table replication.

---

## RUN-101: Member 1 Legitimate Behavior & Parameter Sensitivity Suite (`Exp A–G` + 8k Baseline Check)
- **Date / Time:** 2026-12-07 11:24–13:41
- **Git Commit:** `d0347981` (reformatted & integrated at `6a8183f+`)
- **Environment:** macOS arm64 (Apple M2 Pro, 32 GB RAM), Python `3.12.16` (`.venv`), `forex-python` absent (mixed unconverted currencies).
- **Command / Script:**
  - Original runs (`d034798`): `configs/m1_exp_*.yaml` (`A`–`G`, `1,000` individuals, `22` patterns, `seed=42`, `365` days); summaries preserved in `docs/project3/m1_results.json`.
  - Baseline `8k` check: `.venv/bin/python experiments/m1_analyze_amounts.py --tx-csv outputs/baseline_li/generated_transactions.csv`
  - Vector PDF export: `.venv/bin/python experiments/m1_generate_plots.py`
- **Output Artifacts:** `docs/project3/m1_results.json`, `plots/m1_amount_distributions.pdf`, `plots/m1_experiments.pdf`, `docs/project3/M1_README.md`.
- **Metrics Collected (`1k` Parameter Sweep, `seed=42`):**

| Experiment | Total Tx | Fraud Tx | Illicit Ratio (%) | Imbalance (:1) | Transfer Share (%) | Transfer Fraud (%) | Legit Dep `$7k–$10k` (%) | Band Fraud (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **A. Baseline** (`rate=2, cap=0.05%`) | `782,990` | `809` | `0.1033%` | `967:1` | `11.5%` | `0.874%` | `5.08%` (`4,138` total) | `0.27%` |
| **B. Rate halved** (`rate=1, cap=0.05%`) | `784,569` | `794` | `0.1012%` | `987:1` | `11.5%` | `0.855%` | `5.04%` (`4,119` total) | `0.22%` |
| **C. Rate doubled** (`rate=4, cap=0.05%`) | `782,766` | `827` | `0.1057%` | `946:1` | `11.5%` | `0.876%` | `5.10%` (`4,158` total) | `0.24%` |
| **D. More transfers** (`0.20 -> 0.45`) | `782,994` | `809` | `0.1033%` | `967:1` | `24.3%` | `0.414%` | `5.08%` (`4,138` total) | `0.27%` |
| **E. No counter-leakage** (`7 wts=0`) | `1,262,863` | `676` | `0.0535%` | `1,867:1` | `10.0%` | `0.527%` | `4.83%` (`6,101` total) | `0.11%` |
| **F. Cap OFF, rate 1** (`null`) | `481,484` | `892` | `0.1853%` | `539:1` | `12.5%` | `1.432%` | `5.01%` (`2,536` total) | `0.39%` |
| **G. Cap OFF, rate 2** (`null`) | `838,490` | `786` | `0.0937%` | `1,066:1` | `11.5%` | `0.803%` | `4.98%` (`4,322` total) | `0.16%` |

- **Baseline `8k` (`outputs/baseline_li/`, `RUN-002`) Check via `m1_analyze_amounts.py`:**
  - `6,385,895` tx, `6,484` fraud (`0.1015%`, `984:1`); per-type medians `$45.65 / $212.32 / $220.00 / $130.00` vs. Paper Table 4 `$46 / $221 / $220 / $130`; shares `67.97% / 12.41% / 11.19% / 8.43%` vs. Paper Table 5 `68% / 12% / 11% / 8%`.
  - Fraud rates inside type (`8k`): `Transfer 0.7992%`, `Deposit 0.0164%`, `Withdrawal 0.0063%`, `Payment 0.0000%`. Top unconverted currencies: `EUR 30.07%`, `GBP 9.83%`, `USD 9.07%`, `CHF 8.59%`. Legitimate deposits in `$7,000–$9,999`: `4.99%` (`35,687` deposits in band, `0.16%` fraudulent).
- **Comparison to Paper & Takeaways:** Under `target_fraud_ratio = 0.0005`, `per_account_per_day` (`1, 2, 4`) leaves volume flat (`783k–785k`) because pattern budgets fill only ~53% on defaults (`DEC-009` / `RUN-011`); disabling the cap (`F–G`) lets daily rate scale total volume `481k -> 838k`. Removing the 7 counter-leakage patterns (`E`) frees weight slice to higher-capacity generators (`RandomPayments`, `FraudsterBackground`), expanding transactions to `1.26M` (`0.0535%` illicit). Note: `LegitimateStructuring` is one of the 7 counter-leakage patterns, yet `E` still puts `4.83%` of deposits in `$7k–$9.99k` due to the right tail of the log-normal `deposit` distribution ($\mu=5.3, \sigma=1.5$) plus random camouflage.

---

## RUN-012: Unified Team Analysis Notebook & Final Merged Presentation Build
- **Date / Time:** 2026-12-07 13:41–13:49
- **Git Commit:** `6a8183f+` (team integration)
- **Environment:** macOS arm64 (Apple M2 Pro, 32 GB RAM), Python `3.12.16` (`.venv`), TeX Live 2026 (`pdflatex`).
- **Command / Script:**
  - `.venv/bin/python experiments/m1_generate_plots.py`
  - `.venv/bin/python experiments/m2_slide_pattern_figure.py`
  - `MPLCONFIGDIR=/tmp/matplotlib_cache JUPYTER_RUNTIME_DIR=/tmp/jupyter_runtime .venv/bin/python -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=300 notebooks/analysis.ipynb`
  - `cd slides && pdflatex -interaction=nonstopmode presentation.tex` (×2 passes)
- **Output Artifacts:** `notebooks/analysis.ipynb` (17 cells, executed cleanly with `0` errors), `notebooks/analysis_utils.py`, `plots/m1_amount_distributions.pdf`, `plots/m1_experiments.pdf`, `plots/slide_m2_patterns.pdf`, `plots/m3_dataset_{degree_dist,amount_dist,imbalance_temporal}.pdf`, `slides/storytelling_plan.md`, `slides/presentation.tex`, `slides/presentation.pdf` (21 pages: Title + 13 main slides + 7 Q&A backups, 0 content Overfull warnings, visually verified across all 21 pages), `slides/presentation_script.md`.
- **Takeaways:** Unified the entire team's code, structured JSON ledgers (`m1_results.json`, `m2_results.json`, `profiling_results.json`, `optimization_benchmark_8k.json`), vector PDF plots, and Beamer presentation into a reproducible, visually verified, contradiction-free deliverable ready for the Dec 8 rehearsal and Dec 9 iCorsi upload.

---

## RUN-211: Member 2 output retention (large CSVs removed)
- **Date / Time:** 2026-12-07 (Europe/Zurich).
- **Git Commit:** `6a8183f`.
- **Environment:** macOS arm64; no generation or analysis run.
- **Command / Script:** After user confirmation, deleted `generated_edges.csv` and `generated_transactions.csv` (68 files, 29.3 GB) from every `outputs/m2/<run>/` except `outputs/m2/m2_e1_li/`. This covers E1 HI, E2, E3, E4, E4b, Fix A/B and the six gate folders.
- **Config & Overrides:** None changed.
- **Output Artifacts:** Every run folder keeps `generated_nodes.csv`, `generated_patterns.json`, `log.txt` and `config.yaml`; `outputs/m2/summary/` is unchanged; `outputs/m2/m2_e1_li/` is kept in full (baseline with `is_layering`). `outputs/m2/` is now 1.6 GB.
- **Metrics Collected:** Before deletion, `outputs/m2/summary/combined_summary.csv` was checked complete for all 29 experiment runs (transactions, fraud, share, imbalance, surviving background, fraud nodes, CSV SHA-256s), and every run's transaction count and transaction SHA-256 were confirmed present in RUN-203–RUN-209 above; gate hashes are in RUN-201.
- **Comparison to Paper & Takeaways:** No new results. To regenerate a deleted CSV, rerun the run's command from its RUN entry (seed 42, `PYTHONHASHSEED=0`, `experiments/m2_run.py` with the same `--fix` options) into a new directory and compare against the recorded SHA-256. `experiments/m2_metrics.py` and `m2_distribution_plots.py` need the transaction CSV, so they now run only on `m2_e1_li` unless a run is regenerated; all other `m2_*` scripts read nodes, pattern JSON, logs or the summary.
