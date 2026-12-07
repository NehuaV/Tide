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

