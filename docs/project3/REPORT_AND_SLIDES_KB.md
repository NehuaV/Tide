# Report, Slides & Q&A Knowledge Base (`REPORT_AND_SLIDES_KB.md`)

Canonical synthesis for **USI Data Analytics for Fraud Detection (Fall 2026) — Project 3: Synthetic data generation for fraud and anomaly detection** (`DAFD_Project_3 (1).pdf`), structured around the 5 required assignment topics plus Limitations/Q&A and Final `.zip` Submission Tracking (`AGENTS.md` §3.3).

---

## 1. Legitimate Behavior Model & Distributions *(Member 1 Primary)*
- **Graph Schema (`Tide.pdf` §4.2, pp. 9–10)**: Directed heterogeneous graph $G = (V, E)$ (`tide/graph_generator.py:46`, implemented as `nx.DiGraph`).
  - **4 Node Types**: `INDIVIDUAL`, `BUSINESS`, `ACCOUNT` (incl. per-entity cash accounts + 1 global `cash` node `T_cash` for unattributed cash deposits), and `INSTITUTION` (`tide/datastructures/enums.py`, `tide/entities/`).
  - **2 Edge Types**: Static `OWNERSHIP` edges (`individual -> business`, `entity -> account`) and timestamped `TRANSACTION` edges `(u, v, type, amount, timestamp, time_since_prev, tx_category, is_fraudulent)` (`Table 3`, `tide/datastructures/attributes.py`).
- **11 Background Patterns (`Tide.pdf` §4.5, Table 14 p. 31; `configs/graph.yaml:69-178`)**:
  - **4 Baseline Patterns**: `RandomPayments` (weight `0.35`, 80% preferential attachment to business hubs, 20% random peers; `tide/patterns/background/background_activity.py:198-215`), `FraudsterBackground` (`0.25`, matches legit rates/distributions so fraudsters are not behaviorally isolated), `LegitimateHighPayments` (`0.08`, high earners + medium/large firms > 10 employees), `SalaryPayments` (`0.08`, 1–3 employees per business on days 1/15/30 or bi-weekly; `salary_payments.py:135-195`).
  - **7 Counter-Leakage Patterns**: `LegitimateCashOperations` (`0.15`), `LegitimatePeriodicPayments` (`0.12`), `LegitimateChains` (`0.12`, 2–5 hops), `LegitimateHighRiskActivity` (`0.15`), `LegitimateBurst` (`0.08`), `LegitimateStructuring` (`0.05`, uniform `\$7,500–\$9,999`), `LegitimateRapidFlow` (`0.05`).
- **Log-Normal Amount Distributions (`configs/graph.yaml:37-67`, `Tide.pdf` §4.5.1, Table 4 p. 16)**:
  - `payment` ($\mu=3.8, \sigma=1.2$, median ~\$45, clip `[1, 50k]`), `transfer` ($\mu=5.5, \sigma=2.0$, median ~\$245, clip `[5, 500k]`), `deposit` ($\mu=5.3, \sigma=1.5$, median ~\$200, clip `[10, 100k]`), `withdrawal` ($\mu=4.8, \sigma=0.9$, median ~\$122, clip `[20, 5k]`), `salary` ($\mu=7.4, \sigma=0.6$, median ~\$1,636; high earner $\mu=8.5, \sigma=0.5$), `high_value` ($\mu=9.6, \sigma=1.5$, median ~\$15k, clip `[5k, 1M]`).
- **Member 1 Sweep Findings (`RUN-101`, `configs/m1_exp_A..G.yaml`, `1k` individuals, `seed=42`)**:
  - `target_fraud_ratio = 0.0005` overrides `per_account_per_day` (`1, 2, 4` stay flat at `783k–785k` tx); turning the cap off (`null`) lets rate scale volume `481k -> 838k` (`0.185% -> 0.094%` illicit).
  - Shifting `randomPayments` transfers `0.20 -> 0.45` halves per-transfer fraud rate (`0.874% -> 0.414%`) at identical total volume (`783k`).
  - Zeroing all 7 counter-leakage weights reallocates budget slices to higher-capacity generators, expanding output to `1,262,863` tx (`0.0535%` illicit).
  - Legitimate deposits in `$7,000–$9,999` (`4.99%` / `35,687` deposits at `8k`; `5.08%` / `4,138` at `1k`) bury AML structuring at `0.16%` (`8k`) / `0.27%` (`1k`) fraud precision, whereas `TRANSFER` retains `0.80%` fraud vs. `0.00%` for `PAYMENT` (`8k`) and currencies remain unconverted (`EUR 30.1%`, `GBP 9.8%`, `USD 9.1%`, `CHF 8.6%`).

---

## 2. Fraud Pattern Definitions, Risk Selection, Layering & Proportions *(Member 2 Primary)*
- **Risk Scoring (`Tide.pdf` §4.2.1 Eq. 2 p. 9, Table 12 p. 30; `configs/graph.yaml:227-235`)**:
  $$\text{risk}(v) = \min\Big(\text{base\_risk} + \sum_k w_k \cdot I_k(v),\; 0.9\Big)$$
  The code clamps with `min(score, max_score)` (`tide/entities/individual.py:25-26`, `tide/entities/business.py:48-49`); the default is 0.9 but the supplied config sets 1.0 (`configs/graph.yaml:235`). Original-code generated scores reach at most 0.52 for individuals and 0.60 for businesses under the default config, so neither cap binds. The base score uses `base_risk` or 0.05 for both entity types, rather than the configured type-specific keys (`tide/entities/base.py:18-20`). Excluded from exported ML features (Table 15 p. 31).
- **Entity Clustering (`Tide.pdf` §4.2.1 Eq. 3 pp. 9–10; `tide/utils/clustering.py:11-85`)**:
  - 6 single-factor clusters (`high_risk_countries`, `high_risk_business_categories`, `high_risk_age_groups`, `high_risk_occupations`, `high_paid_occupations`, `high_risk_score`) + `super_high_risk` ($\ge 3$ risk factors) + 3 composite clusters (`intermediaries`, `offshore_candidates`, `structuring_candidates`) + dynamic `legit` / `fraudulent`.
- **5 AML Typologies (`Tide.pdf` §4.4, Table 13 p. 31; `tide/patterns/manager.py`, `configs/patterns.yaml`)**:
  1. `RepeatedOverseasTransfers`: `1 -> n` overseas (`2–5` in Table 13; `4–8` in `configs/patterns.yaml:31-32`), structured cash deposits + periodic (`7/14/30d`) or burst transfers + optional layering.
  2. `RapidFundMovement`: `n -> 1 -> cash-out` burst (`1–24h` delay, `85–95%` outflow ratio) + optional layering.
  3. `FrontBusinessActivity`: Cash deposits into multi-bank business accounts -> paired (`0.5–6h`) transfers to overseas businesses + optional layering.
  4. `UTurnTransactions`: `Source -> intermediary chain -> return` (`1–5d` / `1–7d` per hop, `70–90%` return); inherent chain structure.
  5. `SynchronisedTransactions`: `n -> 1` coordinated deposits within tight sync window (`2h` Table 13 / `3h` `patterns.yaml:96`) -> transfers; no extra layering (`Tide.pdf` §4.4.1 p. 12).
- **Layering & Illicit Ratios (`Tide.pdf` §4.4.1, §4.7 Table 6; `configs/graph.yaml:192-201`)**:
  - Default layering adds `2–5` extra intermediate hops per major step, `1–48h` hop delay, `0.95–0.99` amount decay per hop (`tide/patterns/base.py:512-655`).
  - **Published ratios**: `LI = 0.10%` (`959:1` imbalance) vs. `HI = 0.19%` (`531:1`). Our `RUN-002` baseline reproduced **`0.1015%` (`983.87:1`)**.



**E1 observed transaction shares (RUN-203):** original LI 6,484/6,385,895 = 0.10154% (target 0.05%); original HI 12,463/6,744,797 = 0.18478% (target 0.09%). Paper Table 6 reports 0.10% and 0.19%. Previously **patched** results with all five behavior changes were 0.11037% and 0.17435% (`../M2_EXPERIMENT_RESULTS.md`); these are different implementations. The **fixed multigraph-only** comparison isolates the budget shortfall from parallel-edge overwrites: it retains 8,157,967 background transactions against a 15,356,318 budget and still yields 0.09408% fraud transactions (RUN-209, RUN-210). Thus underfill alone is sufficient to miss the target in that comparison. The separate original `DiGraph` run can also lose edges, and the exact underfill/overwrite contributions in that run are not isolated. `plots/m2_patterns.pdf` shows five LI instances, with layering marked from metadata and roles inferred (`experiments/m2_pattern_figure.py`, RUN-203); crop/enlarge the overview for a slide.


**E2 pattern sweep (RUN-204):** At 45/90/180/320 requested patterns, original-code transaction fraud shares were 0.08520% / 0.18354% / 0.37888% / 0.65198% without a target and 0.09754% / 0.10688% / 0.11843% / 0.13800% with the 0.05% target. `plots/m2_share_vs_patterns.pdf` compares shares and target budgets with surviving background; those original-code E2 bars alone combine underfill and overwrites. The separate fixed multigraph-only E1 experiment demonstrates substantial underfill without overwrites (RUN-209, RUN-210). **Original-code timing check (RUN-203):** all 35 LI and all 61 HI RFM patterns contain at least one withdrawal before the last recorded non-layering inflow to that account; this does not establish an overdraft (`experiments/m2_pattern_check.py`).


**E3 layering sweep (RUN-205):** With no target, original-code off/default/deep settings gave transaction fraud shares 0.07027% / 0.37888% / 0.56650%. Three types invoke the extra helper; U-turn and Synchronised sample averages may still change as random draws change. The default/deep unambiguous chain subsets average about 4.5/6.8–7.0 hops, respectively; reused endpoints make these subsets incomplete. `plots/m2_layering.pdf` shows yielded transactions per instance.


**Findings register (original code unless labelled otherwise):**

- **F1 — Extra layering:** Only Overseas, Rapid and Front call the helper; U-turn's chain is inherent. E3 confirms different instance averages but random draws also change (RUN-205; `tide/patterns/repeated_overseas_transfers.py:352`, `tide/patterns/rapid_fund_movement.py:278`, `tide/patterns/front_business_activity.py:223`; paper Table 13 p. 31).
- **F2 — Front cycles:** Code reads legacy deposit keys (`tide/patterns/front_business_activity.py:143-151`), and RUN-207 finds 24/34 within the configured 8–20 range; the audit is partial.
- **F3 — Risk base/cap:** The original uses the shared fallback base and the configured cap, not type-specific bases (see risk scoring above; `tide/entities/base.py:18-20`).
- **F4 — Unused probability:** `base_fraud_probability_if_considered` is present in `configs/graph.yaml:243`; a repository search found no reader in `tide/` or `main.py`. Actual candidate mixing reads `high_risk_ratio` (`tide/patterns/base.py:327-329`). This is a code-search finding.
- **F5 — Broad country cluster:** Country constants list 24 countries, 16 high risk (`tide/utils/constants.py:1,88`); the RUN-203 original LI/HI logs show 6,007 high-risk-country entities out of 9,142 eligible entities. The ratio is not the fraction of selected fraud participants.
- **F6 — Node labelling:** Original injection labels every edge endpoint (`tide/graph_generator.py:252-263`), including cash and intermediaries; the alternative rule is a labelled wrapper fix (DEC-204).
- **F7 — RFM timing:** Original LI and HI evidence and precise definitions are in RUN-203; a withdrawal before the last inflow does not prove an overdraft (`tide/patterns/rapid_fund_movement.py:253,324-328`).
- **F8 — Overseas specifics:** ROT's original implementation makes individual-origin deposits and selects periodic transfer timing (`tide/patterns/repeated_overseas_transfers.py:240-251,271-294`); scaling and later clipping make the target approximate (`tide/patterns/repeated_overseas_transfers.py:325-350`). RFM country selection is a code-reading finding, not an empirical origin guarantee.
- **F9 — U-turn:** The return account is the originator's other account and hop fees are hard-coded 1–3% (`tide/patterns/u_turn_transactions.py:172-173,301-303,316-317`). The paper also describes return to the source entity (§5.1.4), so that alone is not a contradiction.
- **F10 — Parameter drift:** Paper Table 13 p. 31 and §4.4.5 p. 14 differ from current `configs/patterns.yaml` in overseas destination and synchronised coordinator counts and time windows; RFM source counts and inflow counts are different quantities and should not be compared one-to-one.
- **F11 — Non-random config:** The shipped non-random entries include 901 U-turns and omit Synchronised (`configs/graph.yaml:180-189`); random mode is enabled, so those entries do not determine the current runs (`tide/graph_generator.py:187-221`).
- **F12 — Requested versus injected:** Empty patterns are skipped (`tide/graph_generator.py:252-253`); all E1–E3 runs in RUN-203–205 injected their requested counts, which does not establish that this always happens.
- **F13 — High-score threshold:** E4 high logged zero accounts from the high-risk-score cluster and its threshold is 0.70 (`configs/m2_e4_high.yaml:275`; RUN-206). Its config differs from E4 low in several ways; the two runs do not isolate a causal effect. The alternative offshore score criterion is also 0.7 (`tide/utils/clustering.py:57-68`).


**E4b factorial sweep (RUN-208):** At risk-pool mixes 15% / 40% / 80%, original-code node fraud homophily with random intermediaries was 0.535565 / 0.567848 / 0.525829; with clustered intermediaries it was 0.472818 / 0.471120 / 0.460934. Edge class-1 values were respectively 0.001869 / 0.001959 / 0.001756 versus 0.001881 / 0.001927 / 0.002056. Each cell has one seed, and the ratios describe candidate sampling, not guaranteed final participant fractions.


**Fix A/B (RUN-209):** Original LI fraud share was 0.10154%; **fixed multigraph-only** was 0.09408%, and **all fixes** was 0.11037%. The original graph fraud-node ratio 15.2539% fell to 4.4089% with the **fixed label rule** alone. The Front Business deposit-cycle fix changed the observed range from 5–15 to 8–20. See `plots/m2_fix_ab.pdf`; changing labels and patterns can alter later background generation, so the one-seed comparisons are not fully isolated causal decompositions.


**Partial constraint audit (RUN-207):** In original LI, 24/34 Front Business instances met the configured 8–20 deposit cycles, while 35/35 Rapid withdrawal counts, 30/30 Overseas deposit counts and 31/31 Synchronised deposit counts were within their respective configured limits. All 31 Synchronised deposit windows were at most 3 hours and all 30 identifiable Overseas transfer-start sequences used a 7-, 14- or 30-day period. All 50 U-turns met configured intermediary counts and observed final return ratios. This is not an overall compliance score: camouflage branch labels and pre-layering amounts are not exported, and several other timing/ratio checks remain unassessed. Range overlap does not prove a camouflage draw.

**Member 2 figure provenance:**

| Figure | Source | Run | Takeaway |
|---|---|---|---|
| `plots/m2_patterns.pdf` | `experiments/m2_pattern_figure.py` | RUN-203 | Five inferred-role examples with recorded layering; crop/enlarge for presentation. |
| `plots/m2_layering.pdf` | `experiments/m2_layering_figure.py` | RUN-205 | Per-instance yielded transaction counts vary with extra layering. |
| `plots/m2_share_vs_patterns.pdf` | `experiments/m2_share_figure.py` | RUN-204 | Targeted and untargeted observed transaction shares vary across the sweep. |
| `plots/m2_homophily.pdf` | `experiments/m2_homophily_figure.py` | RUN-206, RUN-208 | E4 (8,000) and E4b (2,000) are separated; compare configurations within each scale. |
| `plots/m2_fix_ab.pdf` | `experiments/m2_fix_ab_figure.py` | RUN-203, RUN-209 | Label and multigraph fixes are labelled comparisons against original code. |
| `plots/m2_m2_e1_li_distributions.pdf` | `experiments/m2_distribution_plots.py` | RUN-203 | Active-node degree and nominal mixed-currency transaction amounts. |

### Selection, limitations and Q&A (Member 2)
- **Risk weights and selection (code reading):** Paper Eq. 2 and Table 12 p. 30 give base 0.05/0.10 for individual/business, age 0.15, occupation 0.12, business category 0.25, small company 0.10, and jurisdiction 0.20. The code's default candidate-pool mix is 40% from the union of named risk clusters (`tide/patterns/base.py:306-360`); the general pool may overlap, and structural constraints apply afterward. Therefore this is neither a guaranteed 40% of final participants nor score-proportional sampling. The candidate scan itself is not constant time.
- **Injection and target (code reading):** Patterns are injected before background; empty pattern results are skipped and original labels include all endpoints (`tide/graph_generator.py:242-263,558-590`). For a positive target, the requested background budget is `int(fraud / target) - fraud`; a warning compares the rate-derived estimate but the full budget is passed onward (`tide/graph_generator.py:564-590`). A budget is not a guarantee of achieved share.
- **Layering scope (code reading):** The helper is called by Repeated Overseas, Rapid Fund Movement and Front Business (`tide/patterns/repeated_overseas_transfers.py:352`, `tide/patterns/rapid_fund_movement.py:278`, `tide/patterns/front_business_activity.py:223`). U-turn already has a chain; Synchronised does not invoke the extra helper. This distinction is compatible with the paper's inherent-layering wording (Table 13 p. 31).
- **Configured pattern details (code/config):** Repeated Overseas has 5–12 deposits, 15–40 transfers and 4–8 destination entities; Rapid Movement 10–20 inflows and 5–12 withdrawals; Front Business config specifies 8–20 deposit cycles but the original reads other keys and defaults to 5–15 (`tide/patterns/front_business_activity.py:143-147`); U-turn has 4–8 intermediaries; Synchronised has 5–12 coordinators in a 3-hour window (`configs/patterns.yaml`). These are parameters, not guaranteed realized counts. Table 13 p. 31 uses some different quantities and older ranges; sender count and inflow count are not interchangeable.
- **Evidence status:** RUN-201 verifies the wrapper gates. RUN-203–205 and RUN-207 provide original-code experiment and pattern checks, including F7: all 35 LI and 61 HI Rapid instances had a withdrawal before the last recorded non-layering inflow to that account. This ordering does not establish an overdraft. Other findings remain code-reading conclusions or are supported only by explicitly labelled fixed comparisons; the E6 audit cannot recover hidden draws from JSON. The high-homophily configuration differs in its weights; maxima reported there are not default-config maxima.
- **Why inject fraud first?** To construct the patterns before background and size a background budget from the fraud count (paper §3.2; `tide/graph_generator.py:558-590`).
- **Is the share validated?** The share is configurable and the achieved share can differ; the paper acknowledges limited validation against real labelled data (§5.2.3 p. 27). Use transaction edges as the denominator (RUN-002).
- **Can a detector exploit leakage?** The paper excludes risk score and other risky features (Table 15 p. 31); amount and cash patterns can still provide signals, motivating counter-leakage background patterns (Table 14 p. 31).
- **What does homophily mean?** Distinguish node-label fraud homophily and edge-label class-1 homophily, both reported in the generator log (`main.py`); they answer different questions about labels in graph neighborhoods.
- **Why did the risk-base fix leave the graph unchanged?** In this single seed-42 LI comparison, the **fixed risk-base-only** run changes the risk scores of all 1,142 exported business nodes, shifting their observed range from 0.05–0.60 to 0.10–0.65. All other node fields and the recorded cluster sizes match, and the edge and transaction CSVs are byte-identical (RUN-209, RUN-210). This is an empirical result for this configuration, not a guarantee for different thresholds or seeds.
- **What changes are being compared?** The isolated wrapper can retain parallel edges, revise fraud-node labels, use type-specific risk bases, honor front-business cycle keys, and repair age-cluster comparisons. Headline runs retain original behavior; all five modifications are explicitly labelled fixed (DEC-202–204).

---

## 3. Calibration & Validation Against Real Data *(Member 1 Primary)*
- **Empirical Calibration Sources (`Tide.pdf` §4.5.1–4.5.2, §6.4 Table 17 pp. 15–16, 32)**:
  - **2022 U.S. Federal Reserve Payments Study (FRPS, 2021 data)**: Payment averages (`\$60` cards/debit), Transfer averages (`\$1,634` ACH), Withdrawal averages (`\$198` ATM), and noncash transaction volume shares (Table 17: `91%` payments, `7%` transfers, `2%` ATM). Tide intentionally shifts shares (`68% / 12% / 8% / 11%` in Table 5 and `67.97% / 12.41% / 8.43% / 11.19%` in `RUN-002`) so AML-relevant flows (transfers, cash deposits/withdrawals) are sufficiently represented.
  - **BLS Usual Weekly Earnings & ADP Payroll Microdata**: Used to calibrate salary distributions (`median ~$1,636`, `mu=7.4, sigma=0.6`).
- **Unvalidated / Assumed Components**:
  - `Deposit` distribution (`mu=5.3, sigma=1.5`) is explicitly marked as a **modelling assumption** (`Table 4†` p. 16) because FRPS does not track incoming cash deposits.
  - Fraud pattern topologies, structuring ranges, and risk-factor weights (`Table 12`) come from regulatory typology papers (AUSTRAC, US Treasury, JerseyFSC), **not** empirical validation against real labelled bank AML logs (`Tide.pdf` §5.2.3 p. 27).

---

## 4. Computational Architecture, Complexity & Scalability *(Member 3 Primary)*

### 4.1 Four-Step Generation Pipeline (`Tide.pdf` §4.3 Fig. 2 pp. 10–11; `tide/graph_generator.py:558-613`)
1. **Step 1a — Entity & Account Creation (`initialize_entities`, `tide/utils/entity_initialization.py:15-188`)**:
   - Resets PRNGs (`reset_random_seed`, `reset_faker_seed`). Instantiates `INSTITUTION`, `INDIVIDUAL`, owned `BUSINESS` (`15%` probability or explicit count), `ACCOUNT` nodes (`1–3` per individual, `1–5` per business per institution, plus `1` personal cash account per entity and `1` global `cash_account_id`), and `OWNERSHIP` edges. Time: $O(|V|)$.
2. **Step 1b — Pre-computed Clustering (`build_entity_clusters` + `precompute_cluster_accounts`, `tide/utils/clustering.py:127-245`)**:
   - Single sorted pass over `INDIVIDUAL`/`BUSINESS` nodes evaluates single-factor and composite clusters (`entity_clusters`), then resolves direct and owned-business accounts (`account_clusters`). Time: $O(|V|)$.
   - **Why fast**: Pattern injection queries pre-built lists in $O(1)$ dict lookup instead of scanning all $|V|$ graph nodes per pattern ($O(P \cdot |V|)$).
3. **Steps 2–3 — Fraud Pattern Selection & Sequence Generation (`inject_aml_patterns`, `tide/graph_generator.py:183-287`)**:
   - Schedules $P$ pattern tasks (`180` default) via `run_patterns_in_parallel()` (`tide/utils/threading.py:49-81` — **runs sequentially** sorted by `task_index` to preserve determinism with shared `random_instance`). Each pattern selects entities from clusters, generates transactions + 2–5 layering hops, updates `fraudulent`/`legit` clusters, and merges edges into `self.graph`.
4. **Step 4 — Background Aggregation & Export (`simulate_background_activity` + `export_to_csv`, `tide/graph_generator.py:456-593`, `tide/outputs/format.py:45-168`)**:
   - Computes background tx cap from `target_fraud_ratio` (`max_background = fraud / ratio - fraud`), allocates weights across 11 patterns, streams generator edges in `10,000`-edge batches into `nx.DiGraph.add_edges_from()`, computes homophily metrics (`main.py:37-146`), and exports CSVs + `generated_patterns.json`.

### 4.2 Verified Paper-vs-Code Findings & Empirical Profiling Results (`RUN-003` – `RUN-007`)

1. **Near-Linear Scaling Without 8 GB Swap Pressure (`RUN-003` vs. Paper Tables 23–24, `plots/m3_h2_scaling_comparison.pdf`)**:
   - Running `experiments/h2_scalability.py`'s 6 scales (`1k–12k` × 3 seeds) on our Apple M2 Pro (32 GB RAM) drops the generation time exponent from Paper Table 24's $\alpha_{\text{time}} = 1.164$ ($R^2 = 0.976, r = 0.970, p = 0.00137$) to **$\alpha_{\text{time}} = 1.063$ ($R^2 = 0.9997, r = 0.9994, p = 5.03 \times 10^{-7}$)**. Throughput declines smoothly (`153.8 -> 120.9 kElem/s`) without Paper Fig. 11b's sharp 12k crash (`~85 kElem/s`).
   - **Why Paper M2 Air had higher throughput at `1k–5k` (`163–184` vs. `134–154 kElem/s`) but lower at `12k` (`~85` vs. `121 kElem/s`)**: Tide runs single-threaded under Python's GIL (`tide/utils/threading.py:49-81`), so M2 Air and M2 Pro use the same single M2 P-core when neither swaps. However, `experiments/h2_scalability.py` was last updated at commit `c780f19`—before 4,295 insertions across 39 files upgraded `RandomPayments` (`tide/patterns/background/background_activity.py:95,161-232`) from uniform random pairs (`np.random.uniform`, ignoring `self.tx_budget`) to log-normal sampling, temporal burst clustering, 80% hub-routing (causing `nx.DiGraph` collisions that burn CPU without increasing surviving $g$), and full-rate scalar `FraudsterBackground` (`Tide.pdf` §4.5.6). At `8k–12k`, the 8 GB M2 Air hits swap thrashing (`~85 kElem/s`), while our 32 GB M2 Pro stays in RAM (`120.9 kElem/s`).
   - **No software memory cap (`ulimit` / `RLIMIT_RSS` / `RLIMIT_AS` unlimited)**: Neither Tide nor our suite caps RAM (`tide/graph_generator.py:539-552` streams only pre-insertion `10,000`-edge batches, while keeping the full `nx.DiGraph` in RAM). Peak $\Delta$RSS scales linearly at **$\alpha_{\text{mem,delta}} = 0.965$ ($R^2 = 0.99998$, `813–916 B/element`)** vs. Paper's $\alpha_{\text{mem}} = 0.627$, because `psutil` RSS measures only *physical* resident RAM (excluding macOS compressed/swapped pages), so the 8 GB M2 Air plateaued at `3,600 -> 3,700 MB` (`8k -> 12k`, dropping `Peak RSS / element` artificially to `362 B/elem`). Also note `Panel (d)` compares our $\Delta$RSS/element (`916 -> 813 B/elem`) against Paper's total Peak RSS/element (which includes ~120–200 MB of Python/import overhead at small $g$, `1,300 -> 1,100 B/elem` vs. our total Peak RSS/element `1,511 -> 833 B/elem`).
2. **Controlled Modern Config Scaling & `cProfile`/`tracemalloc` Bottlenecks (`RUN-004`, `RUN-005`, `plots/m3_modern_stage_breakdown.pdf`)**:
   - Holding `per_account_per_day: 2` fixed on `configs/graph.yaml` (`1k, 2k, 4k, 8k` × 3 seeds), `generate_graph()` scales at **$\alpha_{\text{time}} = 1.101$ ($R^2 = 0.9982, r = 0.9975, p = 0.0025$)** and core CLI (`gen + homophily + export`) at **$\alpha_{\text{time}} = 1.062$ ($R^2 = 0.9990, r = 0.9986, p = 0.0014$)**, with clean $2\times$ step ratios (`2.08×, 2.24×, 2.42×` for `generate_graph()`).
   - At `8k` (`6.91M` elements, `162.38s` core CLI): Step 4 background generation takes `93.25s` (`57.4%`), CSV+JSON export takes `53.51s` (`33.0%`), homophily takes `10.57s` (`6.5%`), while entity init (`1.04s`), clustering (`0.09s`), and 180 AML patterns (`2.54s`) combined take `<2.3%`.
   - `cProfile` (`8k`, `296.19s`) shows the two dominant hotspots are `export_to_csv` / `csv.DictWriter.writerow` (`34.0%` / `25.5%` cumtime across `12.84M` rows) and per-tx Python RNG/dict construction in scalar background streams (`FraudsterBackground._generate_transactions_stream` `33.6%` cumtime, `random.shuffle` `19.0%`), whereas `RandomPayments` is vectorized via NumPy. `tracemalloc` (`8k`, `6.41M` edges) shows Python heap peaks at **`3,780.2 MiB`** during Step 4 (`3,320.0 MiB` steady heap in `nx.DiGraph` edge dicts).
3. **Dead Full-Graph Double-Copy in `main.py:410-423` Doubles Peak RAM (`RUN-004`)**:
   - After CSV export, `main.py:410-423` unconditionally creates `filter_transactions_only(graph)` (`graph.copy()`) and a second `.copy()` removing isolated nodes—even when `GraphML: False` and `Gpickle: False` (`configs/output.yaml`). At `8k` (seed 42), this unused code adds **`+23.93 s`** and **`+3,845.1 MiB`**, nearly doubling peak RSS from `4,502.9 MiB` (`4.40 GiB`) to **`8,348.0 MiB` (`8.15 GiB`)**!
4. **`nx.DiGraph` Parallel-Edge Overwrites (`tide/graph_generator.py:46`, `RUN-004`, `RUN-011`, `plots/m3_edge_collisions.pdf`)**:
   - Simple-graph semantics overwrite repeated `(src, dest)` transactions: across `1k, 2k, 4k, 8k`, **`20.8%–31.9%`** of yielded transaction edges collapse (`8.68M -> 6.87M` at `8k`) and **`15.4%–27.5%`** of injected fraud edges are overwritten (`8,316 -> 7,032` at `8k`). Overwrites shift the realized fraud rate by only **`+0.0075 pp`** (`0.0941%` pre-overwrite → `0.1015%` post-overwrite on `seed=42`, `RUN-011`); the `0.05% → ~0.10%` gap vs. `target_fraud_ratio` comes primarily from the `15.36M` background budget only filling to `8.16M` (`53.1%`).
5. **Pre-Computed Clustering Speedup (`RUN-006`, `plots/m3_clustering_speedup.pdf`)**:
   - Evaluating 180 pattern queries across `1k, 2k, 4k, 8k` entities takes `984.6 ms -> 7,997.6 ms` via naive $O(|V|)$ graph scan vs. **`1.31 ms -> 9.75 ms`** via Tide's pre-computed `entity_clusters`/`account_clusters` (**`750.5×–820.7×` lookup speedup**, **`82.5×–85.1×`** amortized including the `10.25–87.24 ms` cluster build).
6. **Reproducibility & Paper Discrepancies (`RUN-007`)**:
   - All CSVs (`nodes`, `edges`, `transactions`) are **100% SHA-256 identical** across same-seed subprocesses. `generated_patterns.json` varies due to `metadata.generation_timestamp` (`main.py:393`) and `list(set)`/`list(sources)[0]` in `_analyze_pattern_edges` (`tide/graph_generator.py:342-359`) unless `PYTHONHASHSEED=0` is set.
   - `reset_faker_seed()` (`tide/utils/faker_instance.py:30-40`) hardcodes `configs/graph.yaml:29` (`seed=42`), producing identical initial `Faker` names (`Michelle Miles`) even when `params["random_seed"] = 123`.
   - `configs/graph.yaml:182` sets `num_illicit_patterns: 180` vs. `90` in Paper §4.7 p. 19; `RemoveIsolatedNodes: True` (`configs/output.yaml:12`) drops all `24` `INSTITUTION` nodes during CSV export, yielding `36,629` nodes across 3 node types matching Paper Table 6.

### 4.3 Asymptotic Complexity, Hidden $O(|V|^2)$ Hotspots & Optimization Roadmap
Let $V$ = total nodes (`~4.58 × N_ind`), $E_y$ = yielded transactions, $E_s \le E_y$ = surviving `nx.DiGraph` edges, $P$ = illicit patterns (`num_illicit_patterns`), and $|A_F|, |A_L|$ = fraudulent vs. legitimate accounts:
- **Step 1a (`initialize_entities`, `tide/utils/entity_initialization.py:15-188`)**: $O(|V|)$ time & space (`1.04 s` at `8k`).
- **Step 1b (`build_entity_clusters` + `precompute_cluster_accounts`, `tide/utils/clustering.py:127-245`)**: $O(|V| \log |V|)$ due to deterministic `sorted(graph.nodes(data=True))` + cluster list sorting (`0.09 s` at `8k`).
- **Steps 2–3 (`inject_aml_patterns`, `tide/graph_generator.py:183-287`)**: $O(|V| \log |V| + P \cdot |V| + |E_{\text{fraud}}|)$ (worst-case $O(P \cdot |V| \log |V|)$ when `repeated_overseas_transfers.py:127` falls back to sorting/shuffling all accounts), because `get_mixed_risk_entities()` (`tide/patterns/base.py:338-375`) scans `fallback_pool` ($O(|V|)$) per pattern (`2.54 s` at `8k`).
- **Step 4 (`simulate_background_activity`, `tide/graph_generator.py:456-556`)**: **Overall $O(|A_F|\cdot |A_L| + E_y \log E_y)$ — NOT strictly linear!**
  - `RandomPaymentsTemporal` (`background_activity.py:167-314`): $O(E_{\text{rp}} \log E_{\text{rp}})$ (sorting timestamps + vectorized NumPy sampling + Python yield loop).
  - **Hidden quadratic bomb in `FraudsterBackgroundTemporal` (`fraudster_background.py:106-142`)**: Copies and runs `random.shuffle(legit_accounts)` ($O(|A_L|)$) **inside the loop over every fraudster account** ($O(|A_F|)$) → **$O(|A_F| \cdot |A_L|) = O(|V|^2)$** when $P \propto |V|$! Confirmed empirically by `cProfile` (`RUN-005`): doubling `4k -> 8k` doubled `shuffle` calls (`1,988 -> 4,157`, `2.09×`) while **quadrupling `shuffle` time (`13.49 s -> 56.36 s`, `4.18×`)** and `_randbelow_with_getrandbits` calls (`33.25M -> 123.62M`, `3.72×`), explaining the bending $2\times$ doubling ratios (`2.08× -> 2.24× -> 2.42×`) in `RUN-004`. Moreover (`RUN-011`), over-broad fraud labelling (including `account_36652` and layering intermediaries) + `_get_owned_accounts()` returning outgoing fraud neighbors on `ACCOUNT` nodes inflates the candidate `fraudster_accounts` list **`3.41×`** (`7,107` vs. `2,085` with `layering=False`), executing **`3,564`** budget-capped full shuffles of `30,859` legit accounts at `8k`.
- **Step 5a–5b (Homophily + Export + Dead Copy, `main.py:37-146, 410-423`, `tide/outputs/format.py:45-168`)**: $O(|V| + |E_s|)$ time and space, but with huge Python constant factors: `export_to_csv` traverses `graph.edges(data=True)` **twice** and executes `12.84M` `csv.DictWriter.writerow` calls (`154.3M` `<genexpr>`, `228.1M` `dict.get`, `53.51 s` unprofiled), while `main.py:410-423` builds unused full-graph copies (`+23.93 s`, `+3.85 GiB`).
- **Overall End-to-End Complexity**:
  - **Time:** $O\big(|A_F| \cdot |A_L| + P \cdot |V| + E_y \log E_y\big)$ — practically $O(|V|^2 + E_y \log E_y)$ at large $N$ when $P \propto |V|$ (quadratic term already reaches `19%` of profiled CLI at `8k` and dominates by `16k–32k`).
  - **Space:** $O(|V| + |E_s|)$ with high NetworkX constant (~`543 B/edge` Python heap; `~720–850 B/elem` OS RSS; `~2×` doubled to `8.15 GiB` by `main.py:410-423`).
- **Top Concrete Optimizations (estimated cumulative `8k` CLI speedup: `~186 s -> ~15–25 s` [`8–12×`], peak RAM `8.15 GiB -> ~0.5–4.4 GiB`):**
  1. Guard dead graph copy (`main.py:410-423`) behind `GraphML`/`Gpickle` flags → **1-line fix**, `-24 s`, **`-3.85 GiB` RAM (`-46%`)**.
  2. Eliminate $O(|V|^2)$ per-fraudster `shuffle(legit_accounts)` (`fraudster_background.py:131-140`) via `random.sample` / vectorized NumPy index sampling → removes quadratic scaling, `-20–25 s` unprofiled (`-56 s` profiled) at `8k`.
  3. Batch-vectorize `sample_lognormal` across scalar background patterns (`3.48M` scalar calls at `8k`) → `-10–15 s`.
  4. Single-pass `csv.writer` + `writerows` chunks (or Arrow/Polars) in `tide/outputs/format.py:94-135` → **`4–8×` faster export** (`53.5 s -> ~7–12 s`).
  5. Deterministic multi-core execution via `np.random.SeedSequence.spawn()` + `ProcessPoolExecutor` in `tide/utils/threading.py:49-81` → **`4–6×`** speedup on Step 4.
  6. Columnar NumPy/Arrow transaction buffer instead of storing `6.4M` Python dicts in `nx.DiGraph` → **`10–15×` lower RAM** (`4.75 GiB -> ~0.4–0.5 GiB`) and removes unintended edge collisions.
- **Experimentally Verified Benchmark of #1–#4 (`RUN-009`, `experiments/m3_optimization_benchmark.py`, `8k`, seed `42`, zero upstream edits):**
  - `opt_exact` (`#1 + #3 + #4`): **`170.63 s -> 92.29 s` (`1.85×` faster)**, export `48.19 s -> 13.59 s` (**`3.55×`**), peak RSS `8,066 -> 4,971 MiB` (**`-38.4%`**), with **100% SHA-256 bit-for-bit identity across ALL 4 output files** (`nodes`, `edges`, `transactions`, canonical `patterns`).
  - `opt_full` (`#1 + #2 + #3 + #4`): **`170.63 s -> 74.16 s` (`2.30×` faster)**, Step 4 BG `84.50 s -> 47.59 s` (`1.78×`, saving `18.30 s` at `8k` by killing $O(|V|^2)$ `shuffle`), peak RSS **`-38.3%`**, with **100% SHA-256 identical `nodes` & `patterns`** and statistically indistinguishable transactions (median `\$66.09` vs. `\$66.09`, KS all amounts `6.3e-5, p=1.000`, KS fraud amounts `0.0022, p=1.000`, KS degrees `0.0052, p=0.849`).

---

## 5. Generated Data Summary Statistics & Figure/Table Registry

### 5.1 Baseline Dataset vs. Paper Table 6 (`LI` Variant)

| Metric | Paper Table 6 (`LI`) | `RUN-002` (`configs/graph.yaml`, Seed 42) | `RUN-001` (1k Smoke, Seed 42) |
|---|---:|---:|---:|
| Individuals configured | `8,000` | `8,000` | `1,000` |
| Exported nodes (`generated_nodes.csv`) | `36,629` | `36,629` (`27,517` active) | `4,497` (`3,365` active) |
| Surviving transaction edges | `7,642,030` | `6,385,895` (`+28,598` ownership) | `782,990` (`+3,489` ownership) |
| Fraudulent transaction edges | ~`7,960` *(inferred from 959:1)* | `6,484` (from `7,682` yielded) | `809` (from `1,118` yielded) |
| Illicit ratio (tx edges) | `0.10%` | `0.1015%` | `0.1033%` |
| Class imbalance (`legit:fraud`) | `959:1` | `983.87:1` | `966.85:1` |
| Edge-label fraud homophily (`class_1`) | `0.0023` *(Table 20)* | `0.002617` | `0.002803` |
| Wall-clock time / Peak RSS | N/A | `193.371 s` / `8,458.59 MiB` | `20.725 s` / `1,091.86 MiB` |

### 5.2 Empirical Amounts & Shares vs. Paper Tables 4 & 5 (`RUN-002`)

| Transaction Type | Paper Share (Table 5) | `RUN-002` Share (Count) | Paper Med / Mean (Table 4) | `RUN-002` Med / Mean (IQR) |
|---|---:|---:|---:|---:|
| `PAYMENT` | `68%` | `67.97%` (`4,340,580`) | `$46` / `$218` | `$45.65` / `$226.22` (`$20.19–$104.63`) |
| `TRANSFER` | `12%` | `12.41%` (`792,396`) | `$221` / `$1,863` | `$212.32` / `$1,849.97` (`$53.38–$949.01`) |
| `DEPOSIT` | `11%` | `11.19%` (`714,510`) | `$220` / `$977` | `$220.00` / `$977.93` (`$80.00–$660.00`) |
| `WITHDRAWAL` | `8%` | `8.43%` (`538,409`) | `$130` / `$546` | `$130.00` / `$550.23` (`$70.00–$250.00`) |

### 5.2b Degree Structure, Structuring Overlap & 5-Typology Summary (`RUN-008`)
- **True unweighted active-node degree (`27,517` active nodes):** Total degree `mean=464.14`, `std=602.30`, `median=268.0`, `p90=993.0`, `p99=2,390.0`, `max=41,630` (global cash node `account_36652`, artifactually labelled fraudulent). Top 5% accounts (`1,375` accounts) receive **`46.69%`** of all inflows (business/hub tail). Fraud-labelled accounts (`n=5,591`, `med=959`) have `3.63×` higher median degree than legitimate accounts (`n=21,926`, `med=264`), though `~71%` (`3,975` nodes) of fraud-labelled accounts are layering intermediaries (`RUN-011`).
- **Legit vs. fraud amounts & sub-\$10k CTR structuring zone (`$7,000–$9,999`):** Legit `med=$65.97` (`mean=$535.87`, `IQR=$26.16–$180.00`, `2.19%` in structuring zone) vs. fraud `med=$2,181.24` (`mean=$3,749.75`, `IQR=$1,249.36–$6,137.74`, `12.85%` in structuring zone). Counter-leakage background patterns put `~140k` legitimate transactions inside `[$7k, $9.99k]` alongside `~833` fraud transactions (`~168:1` false-positive ratio for naive threshold rules).
- **Fraud concentration by type & time:** `TRANSFER` holds `0.80%` fraud rate vs. `0.00%` for `PAYMENT`, `0.02%` for `DEPOSIT`, `0.01%` for `WITHDRAWAL`. Across the 51 complete weeks of 2025, surviving weekly background volume rises gently from `~120k` to `~136k` in late December due to `nx.DiGraph` overwrite survivorship bias (later edges replace earlier timestamps on colliding `(src, dest)` pairs).
- **Injected 5-typology breakdown (`180` patterns in `generated_patterns.json`):** `UTurnTransactions` (`50`, med `7` tx, `680 h`), `RapidFundMovement` (`35`, med `74` tx, `173 h`), `FrontBusinessActivity` (`34`, med `60` tx, `391 h`, highest mean value `$368k`), `SynchronisedTransactions` (`31`, med `18` tx, shortest med span `7.4 h`), `RepeatedOverseasTransfers` (`30`, med `61` tx, longest med span `4,527 h`).

### 5.3 Figure & Table Registry

| Asset Path | Source Script / Notebook | Linked Run(s) | Key Slide Takeaway |
|---|---|---|---|
| `plots/m3_h2_scaling_comparison.pdf` | `experiments/m3_generate_plots.py` (`docs/project3/profiling_results.json`) | `RUN-003` | Eliminating 8 GB swap drops time scaling from $\alpha=1.164$ to $\alpha=1.063$ ($R^2=0.9997$) and reveals true linear memory ($\alpha_{\Delta\text{RSS}}=0.965$, ~813–916 B/elem). |
| `plots/m3_modern_stage_breakdown.pdf` | `experiments/m3_generate_plots.py` | `RUN-004` | Controlled `graph.yaml` (`1k, 2k, 4k, 8k`) scales at $\alpha=1.101$; Step 4 (`51%`) + CSV export (`29%`) dominate runtime, while an unused `main.py:410-423` `.copy()` doubles `8k` RAM (`4.4 -> 8.2 GiB`). |
| `plots/m3_clustering_speedup.pdf` | `experiments/m3_generate_plots.py` | `RUN-006` | Pre-computed clustering cuts 180 pattern queries from `8.00 s` to `9.75 ms` at `8k` (`821×` lookup speedup, `82.5×` amortized). |
| `plots/m3_edge_collisions.pdf` | `experiments/m3_generate_plots.py` | `RUN-004`, `RUN-011` | `nx.DiGraph` overwrites `20.8%–31.9%` of yielded tx edges and `15.4%–27.5%` of fraud edges; realized fraud ratio stays near `~0.102%` (`≈ 2×` the `0.05%` target primarily due to the `53.1%`-filled background budget). |
| `plots/m3_dataset_degree_dist.pdf` | `notebooks/analysis.ipynb` (`notebooks/analysis_utils.py`) | `RUN-002`, `RUN-008` | Heavy-tailed hub-and-spoke graph (`27,517` active nodes, true mean `464.1`): top 5% accounts capture `46.7%` of inflows; fraud accounts have `3.6×` higher median degree (`959` vs. `264`) yet heavily overlap legit accounts. |
| `plots/m3_dataset_amount_dist.pdf` | `notebooks/analysis.ipynb` (`notebooks/analysis_utils.py`) | `RUN-002`, `RUN-008` | Empirical per-type medians match Paper Table 4 (`$46 / $212 / $220 / $130`); fraud amounts shift right (`med $2,181` vs. `$66`), but counter-leakage puts `2.19%` of legit volume inside the `$7k–$9.99k` structuring zone. |
| `plots/m3_dataset_imbalance_temporal.pdf` | `notebooks/analysis.ipynb` (`notebooks/analysis_utils.py`) | `RUN-002`, `RUN-008` | Payment/Transfer/Deposit/Withdrawal shares match Paper Table 5 (`68/12/11/8%`), fraud concentrates in `TRANSFER` (`0.80%`), and weekly volume (~`122k`/wk) shows mild year-end survivorship tilt from `DiGraph` overwrites. |
| `plots/m3_optimization_memory_amdahl.pdf` | `experiments/m3_generate_plots.py` (`docs/project3/optimization_benchmark_8k.json`) | `RUN-005`, `RUN-009` | Technical 3-panel version of Slide 3 (GiB units & `RUN-009` labels). |
| `plots/slide1_clustering.pdf` | `experiments/m3_generate_slide_plots.py` | `RUN-006` | Projection-ready single-panel clustering speedup chart (`821×` faster lookup, Slide 1). |
| `plots/slide2_scaling_paper_vs_ours.pdf` | `experiments/m3_generate_slide_plots.py` | `RUN-003`, `RUN-010` | Projection-ready 2-panel H2 scaling comparison (`1k–20k`, `0.21M–11.34M` elements matching/surpassing Paper's `10.23M` x-axis; time $\alpha=1.08$ vs. `1.16`; linear RAM to `8.9 GB` vs. `3.7 GB` swap wall, Slide 2). |
| `plots/slide3_bottlenecks_headroom.pdf` | `experiments/m3_generate_slide_plots.py` | `RUN-009` | Projection-ready 2-panel default `8k` stage breakdown (`171 s`) + non-breaking exact fixes (`#1, #3, #4` → `92 s`, `1.85×`, `-3.3 GB`, Slide 3). |
| `plots/slide4_dataset_overview.pdf` | `experiments/m3_generate_slide_plots.py` (`outputs/baseline_li/`) | `RUN-002`, `RUN-008`, `RUN-011` | Projection-ready 2-panel baseline `8k` amount & degree plot (excluding global cash node `account_36652` and noting layering-hop labels, Slide 5). |
| `plots/slide_backup_collisions.pdf` | `experiments/m3_generate_slide_plots.py` | `RUN-004`, `RUN-011` | Projection-ready 2-panel edge overwrite & realized fraud rate (`≈ 2×` target due to unfilled background budget, Backup A). |
| `plots/slide_backup_struct_parallel.pdf` | `experiments/m3_generate_slide_plots.py` | `RUN-005`, `RUN-009` | Projection-ready 2-panel Q&A chart: Python objects vs. `40 B` compact record (`~12–18.6×` less RAM) + 8-core Amdahl parallel ceiling (`~31 s` vs. `~16 s`, Backup E). |
| `plots/m1_amount_distributions.pdf` | `experiments/m1_generate_plots.py` / `notebooks/analysis.ipynb` | `RUN-002`, `RUN-101` | 2×2 per-type amount densities vs. Paper Table 4 configured log-normals + `$7k–$9.99k` structuring band (Slide 3). |
| `plots/m1_experiments.pdf` | `experiments/m1_generate_plots.py` / `notebooks/analysis.ipynb` | `RUN-101` | Controlled `Exp A–G` sensitivity bar chart showing fraud-ratio cap masking rate until disabled (`481k → 838k`, Slide 4). |
| `plots/slide_m2_patterns.pdf` | `experiments/m2_slide_pattern_figure.py` (`outputs/baseline_li/`) | `RUN-002`, `RUN-203` | 16:9 widescreen 1×5 topology grid of Tide's 5 AML patterns with Okabe-Ito role columns (`Source/Cash`, `Core`, `Layering`, `Destinations`, Slide 7). |

---

## 6. Limitations, Critical Assessment & Q&A Prep

### 6.1 Paper-Acknowledged Limitations (`Tide.pdf` §5.2.3 p. 27)
1. ML benchmark results are not disaggregated by fraud typology (cannot tell which GNN/GBT solves which pattern).
2. Pattern library covers only 5 typologies (excludes trade-based ML, real-estate ML, crypto mixing, etc.).
3. Calibration relies on U.S. sources (FRPS, BLS, ADP), limiting generalizability to non-U.S. banking systems.
4. No validation against real-world AML ground truth due to banking secrecy/privacy barriers—risking **assumption circularity** where detectors evaluated on Tide recover its designers' encoded assumptions (`DAFD_Project_3 (1).pdf` §1 [3]).

### 6.2 Implementation Limitations Found in Our Code Audit
1. **`nx.DiGraph` overwrites parallel edges**: Collapses `20.8%–31.9%` of yielded transactions and overwrites `15.4%–27.5%` of injected fraud edges (`RUN-004`) instead of preserving multi-edges (`MultiDiGraph`), and introduces a late-year timestamp survivorship bias (`RUN-008`).
2. **Unused full-graph copies in `main.py:410-423`**: Allocates `+3.85 GiB` (`+23.9 s`) at `8k` even when `GraphML` and `Gpickle` exports are disabled (`RUN-004`), pushing CLI peak RSS (`8.15 GiB`) past 8 GB laptops.
3. **Single-threaded pattern execution & scalar CSV/RNG bottlenecks**: `run_patterns_in_parallel()` runs sequentially (`tide/utils/threading.py:49-81`); `export_to_csv` / `csv.DictWriter.writerow` (`34.0%` / `25.5%` cumtime at `8k`) and scalar RNG (`FraudsterBackground` `33.6%` cumtime) dominate CPU (`RUN-005`).
4. **Hardcoded `Faker` seed & `PYTHONHASHSEED`-sensitive `generated_patterns.json`**: `reset_faker_seed()` ignores custom config `random_seed` (`tide/utils/faker_instance.py:30-40`), and `_analyze_pattern_edges` converts sets to lists/picks `list(sources)[0]` (`tide/graph_generator.py:342-359`) (`RUN-007`).
5. **Multiset-union degree bug in `experiments/dataset_statistics.py:160`**: Upstream `compute_degree_stats()` uses `pd.Index(tx_df['src']).union(pd.Index(tx_df['dest']))`, preserving edge-multiplicity duplicates (`9.03M` entries vs. `27,517` unique active nodes) and inflating reported mean degree `2.76×` (`1,280.1` vs. true `464.1`) and median degree `3.61×` (`967` vs. `268`) (`RUN-008`).

### 6.3 Q&A Defense Notes
- **Why did `target_fraud_ratio: 0.0005` yield `~0.102%` fraud instead of `0.05%`?** `GraphGenerator` budgets `max_background = fraud / 0.0005 - fraud` (`15,356,318` on `8k` `seed=42`), but the 11 background generators only produce **`8,157,967` (`53.1%` filled)** because low-volume patterns exhaust their natural activity below their fixed weight slice without redistributing unused budget. That unfilled budget already puts the pre-overwrite fraud rate at **`0.0941%`** (`7,682 / 8,165,649`), and `nx.DiGraph` overwrites (`21.8%` legit vs. `15.6%` fraud) add only **`+0.0075 pp`** to reach **`0.1015%`** (`RUN-011`).
- **Why did Paper Table 23 show sub-linear memory ($\alpha=0.627$) and higher `1k–5k` throughput (`163–184` vs. `134–154 kElem/s`), while your M2 Pro showed linear memory ($\alpha_{\Delta\text{RSS}}=0.965$) and faster `12k` throughput?**
  1. *Memory*: Neither Tide nor the OS caps RAM (`RLIMIT_RSS`/`RLIMIT_AS` unlimited); `psutil` RSS reports only physical resident pages, excluding macOS compressed/swapped pages. On an 8 GB M2 Air (macOS ~5 GB), physical RSS hit a hardware wall at `3,600 -> 3,700 MB` (`8k -> 12k`), artificially compressing `Peak RSS / g` to `362 B/elem`, whereas our 32 GB M2 Pro holds the full `nx.DiGraph` in RAM (`813–916 B/elem` $\Delta$RSS). (At small `g`, Paper's total Peak RSS/element also includes fixed Python/import overhead, while our Panel d plots $\Delta$RSS/element.)
  2. *Throughput*: Tide runs single-threaded (`tide/utils/threading.py:49-81`), so both M2 chips use one M2 P-core. Paper Table 23 ran at an earlier commit (`c780f19`), when `RandomPayments` used fast `np.random.uniform`, no burst loops, uniform random targets (few collisions), and ignored `tx_budget`. Current `HEAD` (`522cceb`) adds log-normal sampling, burst clustering, 80% hub-routing (`nx.DiGraph` overwrites burning CPU without adding surviving $g$), and full-rate scalar `FraudsterBackground`, lowering baseline throughput to `121–154 kElem/s`—while avoiding the 8 GB Air's `12k` swap crash (`~85 kElem/s`).
- **Is Tide truly reproducible?** Yes for all exported CSVs (`100%` SHA-256 identical in `RUN-007`); `generated_patterns.json` also requires `PYTHONHASHSEED=0` and ignoring `metadata.generation_timestamp`.

---

## 7. Final Merged Team Slide Deck Plans (`DEC-010` & `DEC-011`)

### Preferred Story-First 15-Minute Cut (`DEC-011`: 13 Main Slides, ~14m 15s + 7 Q&A Backups)
Planned in `slides/storytelling_plan.md`, built in `slides/presentation.tex` → `slides/presentation.pdf` (21 pages, 0 content Overfull warnings), and scripted in `slides/presentation_script.md`:
- **Act I — Member 1: Normal World (Slides 1–4, `0:00–4:40`):** (1) Banking Secrecy Dilemma & 3-Act Map; (2) 11 Background Drivers + 7 Decoys (`600:1` false alarms) + **Clue #1** (unredistributed budget slices); (3) Amounts vs. 2022 U.S. Fed (`$46/$212/$220/$130`) + Honest Gaps (unvalidated deposits, unconverted FX, `0.80%` transfer leak); (4) **Surprise #1** — Daily Rate Masked Until Fraud Cap Is Off (`Exp A–G`).
- **Act II — Member 2: Hidden Crime (Slides 5–8, `4:40–9:25`):** (5) Risk Score as Pool Filter (`16/24` high-risk countries, unused `base_fraud_probability`); (6) 5 Laundering Schemes Visualized (`plots/slide_m2_patterns.pdf`) + FBA/RFM audit catch; (7) Extra Layering (`2–5`/`4–8` hops on 3 schemes) + **Clue #2** (`15.3% → 4.4%` fraud-node label inflation); (8) **Surprise #2** — Clue #1 Paid Off (`2×` fraud rate from `53%` unfilled budget; `0.094%` even in multigraph).
- **Act III — Member 3: Under the Hood & Verdict (Slides 9–13, `9:25–14:15`):** (9) Financial Network Model + `$O(1)` Risk Buckets (`821×`) vs. **Surprise #3a** (`21%` simple-graph edge overwrites); (10) Pipeline Complexity + **Clue #2 Paid Off** (`$O(N^2)$` camouflage shuffle + `+3.7 GB` unused export copy); (11) **Surprise #3b** — Linear Scaling Past 11M (`109 s`, slope `1.08`, exposing Paper's `3.7 GB` swap wall); (12) Submitted 8k Dataset (`36,629` nodes, `6.39M` tx, `0.10%` fraud, deterministic CSVs, `2.8×` stats degree bug); (13) Verdict Answering Slide 1 (Stress Test vs. Real-World Proof).
- **Appendix (Q&A Backups A–G):** (`A`) M1 Table 4/5 + Currency + `Exp A–G`; (`B`) M2 Fix A/B (`plots/m2_fix_ab.pdf`); (`C`) M2 Homophily (`plots/m2_homophily.pdf`); (`D`) M2 E6 Audit & `F1–F13`; (`E`) M3 `8k` Bottlenecks & `1.85×` Non-Breaking Fixes (`plots/slide3_bottlenecks_headroom.pdf`); (`F`) M3 Edge Overwrites & `$N^2$` Shuffle Fix (`plots/slide_backup_collisions.pdf`); (`G`) M3 `40 B` Record, Amdahl & Audit Map (`plots/slide_backup_struct_parallel.pdf`).

*(Earlier 16-main + 6-backup cut remains preserved intact in `slides/final_presentation.{tex,pdf}` and `slides/final_script.md` per `DEC-010`.)*

---

## 8. Final `.zip` Submission Tracker *(Wed Dec 9 before Thu Dec 10, 13:00)*
- [x] `slides/presentation.pdf` (story-first 13+7 cut, `DEC-011`) and `slides/final_presentation.pdf` (16+6 cut, `DEC-010`) compiled and visually verified across all pages.
- [ ] Rehearse team deck (`slides/presentation.pdf` + `slides/presentation_script.md`, target Tue Dec 8) and export final `slides.pdf`.
- [ ] Generated dataset selection finalized (Note: `RUN-002` 8k `generated_nodes.csv` + `generated_transactions.csv` + `generated_patterns.json` zips to **`113.17 MiB` / `118.67 MB`**; verify iCorsi upload limit before deciding between 8k compressed vs. 2k/5k dataset).
- [ ] Final `.zip` verified locally (extracts cleanly, contains `slides.pdf` + dataset) and uploaded to iCorsi.
