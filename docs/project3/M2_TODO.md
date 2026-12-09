# Member 2 — work plan inside the team repo (for agents)

**Owner:** Member 2 (fraud patterns and injection). **Written:** 2026-12-07.
**Deadline:** slides (PDF) + data zip on iCorsi by **Thu 10 Dec 2026, 13:00**. Member 3 assembles the zip on Wed 9 Dec.
**Goal:** Member 2's section (entity selection, 5 patterns, layering, illicit share) uses the same code, metrics, documentation and slide template as Member 3. Headline numbers come from the **original Tide code**. Member 2's bug fixes appear only as a clearly labelled comparison.

This file supersedes `../../../M2_ALIGNMENT_PLAN.md` wherever they disagree (the branch and in-code flags in that plan were rejected).

---

## 1. Where you are working

| Path (relative to `prj_3/`) | What it is | What you may do |
|---|---|---|
| `Tide/` | **The team repo.** Member 3's clone of `github.com/NehuaV/Tide`, branch `master`. The generator is the original upstream Tide `522cceb`; Member 3 added profiling, notebook, plots and slides in `3b8100e`. On macOS this folder is also reachable as `tide/`. | Work here. Add new files only (see §2). |
| `Tide_member_2/` | Member 2's old repo. Upstream (`bd0021c`) + fixes (`9e6a2d1`, `4063add`) + experiment scripts and configs (`8ff520b`). | **Read-only source.** Port from it; never edit it. |
| `Tide_member_2/out/` | Patched-code outputs: every run keeps `generated_nodes.csv`, `generated_patterns.json`, `log.txt` and `config.yaml`; `m2_e1_li/` is kept in full (~2 GB). | Read-only. These are the "patched" comparison data. |
| `Tide_member_2/m2_results/` | Summaries of the patched runs (`combined_summary.csv` etc.) and PNG figures. | Read-only. |
| `prj_3/*.md` | Member 2's notes: `README.md` (team roles), `TODO_member2.md`, `M2_READING_AND_CODE_NOTES.md`, `M2_SECTION_4_FINDINGS.md` (findings F1–F13), `M2_EXPERIMENT_RESULTS.md`, `RUNS.md`, `M2_NOTE_TO_MEMBER3.md` (corrections sent to Member 3). | Read as sources. Content moves into `Tide/docs/project3/`. |
| `prj_3/2603.01863v1.pdf` | The Tide paper (also `Tide/Tide.pdf`). | Cite sections, tables and pages. |

Read first: `Tide/AGENTS.md` (Member 3's agent guide: documentation protocol, known quirks) and `prj_3/AGENTS.md` (run rules below).

## 2. Rules

1. **Never modify existing files** under `tide/`, `main.py`, `configs/`, `tools/`, `experiments/` or `notebooks/`. Never modify `slides/member3_*`, `plots/m3_*` or `plots/slide*`.
2. **Exceptions:** you may **append** to `docs/project3/RESULTS_LOG.md` and `docs/project3/DECISIONS.md`. You may **fill section 2** of `docs/project3/REPORT_AND_SLIDES_KB.md` (marked "Member 2 Primary"). Touch nothing else in those files.
3. **New files use the `m2_` prefix:**
   - `experiments/m2_*.py`, `configs/m2_*.yaml`, `plots/m2_*.pdf`, `outputs/m2/<run>/`;
   - `slides/member2/` (decks) and `slides/member2/notes/` (speaker notes), `tests/test_m2_*.py`.
   Before creating a file, check that the name is free.
4. **Entry numbering:** `RUN-2xx` and `DEC-2xx`, so you never collide with Member 3's numbers (they use RUN-001…010 and DEC-001…008).
5. **Long commands:** any command expected to take more than one minute (every 2k or 8k generation, big CSV passes) is **not run by you**. Write it in a script, give the user the command and working directory (`prj_3/Tide`), and wait for their report. Quick checks (tests, 300–1,000-individual runs under a minute, small parsing) you may run.
6. **Run every generation from `Tide/`.** `main.py:154` loads `configs/patterns.yaml` by relative path. Also note Member 3's quirk 5: Faker always reads the seed from `configs/graph.yaml`.
7. **Do not install `forex-python`.** Decided: Member 3's runs have currency conversion disabled, and ours must match. State it once on a slide or in Q&A.
8. **Git:** working on `master` is fine, but only add new files. Commit only when the user asks, and never push.
9. **Evidence standard:** follow `Tide/AGENTS.md` §4 for every claim: `file:line` for code, section/table/page for the paper, and a `RUN-` entry for every number.
10. **Labels:** every number from patched behaviour must be labelled "fixed" or "patched", with the fixes that were on. Unlabelled numbers mean the original code.

## 3. Decisions already made (do not reopen)

| # | Decision |
|---|---|
| D1 | Work in Member 3's repo; keep Member 2's experiments; **no change to upstream code**. |
| D2 | Fixes are applied by a **runtime wrapper** (`experiments/m2_run.py`) that patches imported Tide objects in memory, only when asked on the command line. With no fix requested, its output must be byte-identical to `python main.py`. |
| D3 | The wrapper **always adds the `is_layering` annotation** (metadata only, consumes no randomness), unless `--no-annotate` is passed. Everything else in the output must stay byte-identical. |
| D4 | **Rerun** E1–E4, plus the new E4b, Fix A/B and E6, on original code for the headline numbers. The old patched runs remain as the labelled "fixed" comparison. |
| D5 | Environment `Tide/.venv`, Python 3.12, Member 3's packages (DEC-001). |
| D6 | No `forex-python`. |
| D7 | Metric definitions = Member 3's (see §6). |

---

## 4. Tasks

**Status updated 2026-12-07:** checked items are complete; unchecked items with a **Partial** note still have gaps. Phases 7 and 8 remain excluded from the completed work. RUN-211 records that large CSVs were removed after analysis, except the full LI baseline.

### Phase 0 — Environment
- [x] From `Tide/`:
  ```bash
  uv venv --python /opt/homebrew/bin/python3.12 .venv
  ```
  Install `requirements.txt` plus numpy, pandas, scipy, psutil, matplotlib, seaborn, jupyter, ipykernel and setuptools (versions in DEC-001). Install pytest too.
  ```bash
  uv pip install -e . --no-build-isolation --no-deps
  ```
  `.venv/` is gitignored.
- [x] Smoke check (quick): `import tide, networkx, pandas` works; `.venv/bin/python main.py --help` runs.
- [x] Append `DEC-201` (environment: same stack as DEC-001, no forex-python, reason).

### Phase 1 — The wrapper `experiments/m2_run.py`

**CLI:** same arguments as `main.py` (`--config`, `--output-config`, `--output-dir`, file names), plus:
- `--fix {multigraph,label_rule,risk_base,fba_cycles,age_clusters,all}`, repeatable;
- `--no-annotate`.

The config files stay plain upstream-schema YAML; fixes are chosen only on the command line.

**How to patch.** `main.py` keeps its CLI logic inline under `if __name__ == "__main__":` (`main.py:289`), so you cannot import it and patch its functions in place. Recommended:
1. Apply all `tide.*` patches first, by assigning to module, class and dict attributes.
2. Then run `main.py` with `runpy.run_path("main.py", run_name="__main__")` and a rewritten `sys.argv`. Modules that `main.py` imports from `tide` resolve to the already-patched objects in `sys.modules`.
3. For functions *defined in* `main.py` (only needed for `multigraph`), use a context manager that patches the `networkx` behaviour they rely on. Or, if cleaner, read `main.py`'s source, run it with only those function definitions replaced, and document the approach in DEC-202. Never write to `main.py`.

**The six patches.** Port each from `git -C ../Tide_member_2 diff bd0021c 4063add -- tide main.py` (exact old→new code):

| Flag | Target (original code) | Change |
|---|---|---|
| annotate (default on) | `tide/datastructures/attributes.py` `TransactionAttributes`; `tide/patterns/base.py` `generate_layering_transactions` (~line 640); `tide/graph_generator.py` `_analyze_pattern_edges` (~line 310); `tide/outputs/format.py:82-89` | Add the `is_layering: bool = False` field and set it to `True` on layering hops. Add `is_layering` to each JSON transaction and to the CSV columns. The CSV header comes from the dataclass fields (`format.py:82`), so check that the column appears and that every other column and row is unchanged. A dataclass field can't simply be added at runtime: consider a subclass swapped in where `TransactionAttributes` is referenced, or patch the field list used by `format.py`. Pick one and document it. |
| `multigraph` | `graph_generator.py:46` `nx.DiGraph()`; `main.py` `filter_transactions_only` (~232) and `filter_by_institution_country` (~266) | Use `nx.MultiDiGraph`, and remove edges by `(u, v, key)`. On a multigraph, `remove_edges_from([(u, v)])` removes only **one** parallel edge, so the filters must be keyed. Check the homophily loops in `main.py` and the CSV export count every parallel edge. |
| `label_rule` | `graph_generator.py:255-263` (in `inject_aml_patterns`) | Fraud nodes per pattern = endpoints of non-layering edges + chain origins (layering sources that are never layering destinations), minus all layering destinations, minus the global cash node. Needs `annotate`. You will probably have to replace the whole `inject_aml_patterns` method with a copy that differs only in this block; diff your copy against the original to prove that. |
| `risk_base` | `tide/entities/base.py:18`, `individual.py:17`, `business.py:22` | Base risk read from `risk_weights.base_individual` (0.05) and `base_business` (0.10) instead of the missing `base_risk`. Keep `max_score` from the config. |
| `fba_cycles` | `tide/patterns/front_business_activity.py:146-147` | Read `min_deposit_cycles` / `max_deposit_cycles` first, falling back to `min_deposits` / `max_deposits`. |
| `age_clusters` | `tide/utils/clustering.py` `SINGLE_FACTOR_CLUSTERS["high_risk_age_groups"]`, `COMPOSITE_CLUSTERS["intermediaries"]` (two age lambdas) | Compare `getattr(age_group, "name", age_group)` rather than `str(age_group).upper()`. |

Leave out the sorted-list determinism tweak from `9e6a2d1`. Add it only if gate G1 still passes with it on.

**Gates.** Each needs a 300-individual config, `configs/m2_gate.yaml` (copy `graph.yaml`; `individuals: 300`, `num_illicit_patterns: 60`, `target_fraud_ratio: null`, `per_account_per_day: 0.2`, seed 42). It must finish in under a minute; if it doesn't, reduce it.
- [x] **G1 (no-op):** `m2_run.py --no-annotate` vs `main.py`, same config → identical SHA-256 for `generated_nodes.csv`, `generated_edges.csv` and `generated_transactions.csv`. In `generated_patterns.json`, everything except `metadata.generation_timestamp` must be identical (Member 3's quirk 6).
- [x] **G2 (annotation only):** default `m2_run.py` vs `main.py` → nodes CSV identical. Transactions and edges CSV identical once the `is_layering` column is dropped. JSON identical once the `is_layering` keys and the timestamp are dropped.
- [x] **G3 (fidelity):** `m2_run.py --fix all` vs `Tide_member_2`'s code (run `main.py` from inside `Tide_member_2/` with the same gate config copied there as `configs/m2_gate.yaml`) → identical CSV hashes. If the only difference is ordering caused by the sorted-list tweak, compare sorted rows and record that in the RUN entry. **Observed:** CSV hashes matched (RUN-201); the old `main.py` was invoked from the Tide root to respect the parent run rule, rather than copying a config into the read-only old repo.
- [ ] Tests: `tests/test_m2_wrapper.py`. **Partial:** wrapper and metrics tests pass (8 tests), including keyed multigraph filtering and selected fixes on/off; the full old test suite was not ported and not every fix has a behavioral on/off test. Port `Tide_member_2/tests/test_multigraph_fixes.py`, adapted to the wrapper (each fix on and off). Run them under `.venv`.
- [x] Append `DEC-202` (wrapper design and how `main.py` is executed), `DEC-203` (annotation), `DEC-204` (the revised fraud-label rule and why: cash node and layering intermediaries were labelled). Append `RUN-201` with the G1–G3 results.

### Phase 2 — Port analysis scripts and configs
- [x] Copy each `Tide_member_2/configs/m2_e*.yaml` to `Tide/configs/` unchanged (all 17; `m2_small.yaml` too). First check none exist. These configs are upstream-schema; their `graph.yaml`-derived values differ from `Tide/configs/graph.yaml` only in non-random `pattern_frequency` counts and comments, which have no effect with `random: true`.
- [x] New configs:
  - **E4b:** `m2_e4b_r{15,40,80}_ci{0,1}.yaml` (6 files). Base: `graph.yaml` with `individuals: 2000`; vary only `fraud_selection_config.high_risk_ratio` ∈ {0.15, 0.40, 0.80} and `layering_config.use_clustered_intermediaries` ∈ {false, true}. Find the exact key names in `tide/patterns/base.py` `get_mixed_risk_entities` and `generate_layering_transactions`.
  - **Fix A/B:** no new configs. Use `m2_e1_li.yaml` with the different `--fix` options (§Phase 3).
- [ ] Port `Tide_member_2/scripts/m2_{metrics,analyze,pattern_check,chain_lengths,distribution_plots,pattern_figure}.py` to `experiments/m2_*.py`:
  - **Status:** the six scripts exist with adapted functionality; the shared `load_tide_run` helper is not used, and not every script independently validates the annotation.
  - load runs with `notebooks/analysis_utils.load_tide_run` where it fits;
  - apply the §6 metric definitions;
  - read `is_layering` from the CSV/JSON and fail with a clear message if it is missing;
  - write numbers to `outputs/m2/summary/*.csv` and figures to `plots/m2_*.pdf`.
- [x] Do **not** edit `notebooks/analysis_utils.py`. Wrap or copy any helper you need into `experiments/m2_*.py`.

### Phase 3 — Run script (the user runs it)
- [x] Write `experiments/m2_run_all.sh`, modelled on `Tide_member_2/scripts/m2_run_experiments.sh`:
  - stop on the first error;
  - refuse to overwrite an existing output directory;
  - snapshot the config;
  - run `/usr/bin/time -l` and `tee` the log into `outputs/m2/<run>/log.txt`;
  - accept a set name so the user can run sets separately.
- [x] Sets:

| Set | Runs | Command form | Size |
|---|---|---|---|
| `e1` | `m2_e1_li`, `m2_e1_hi` | `m2_run.py` (annotation only) | 8k |
| `e2` | `m2_e2_{fixed,target}_{45,90,180,320}` (8) | same | 2k |
| `e3` | `m2_e3_{off,default,deep,target_off,target_on}` (5) | same | 2k |
| `e4` | `m2_e4_{low,high}` | same | 8k |
| `e4b` | 6 configs from Phase 2 | same | 2k |
| `fixab` | `m2_e1_li` × {`--fix multigraph`, `--fix label_rule`, `--fix risk_base`, `--fix fba_cycles`, `--fix age_clusters`, `--fix all`} → `outputs/m2/fixab_<fix>/` | wrapper with fixes | 8k |

- [x] **Disk:** each 8k run writes about 2 GB of CSV. After a set has been analysed (Phase 4), the user may delete `generated_edges.csv` / `generated_transactions.csv`, except in `outputs/m2/m2_e1_li/`. Put the delete command in the script as a separate, explicit, opt-in step; never run it yourself.
- [x] Give the user one command per set, with the working directory `prj_3/Tide`. Wait for each report before analysing that set.

### Phase 4 — Analysis (after each set is reported done)
- [ ] For every run, record in `outputs/m2/summary/combined_summary.csv`: **Partial:** all 29 runs have core transaction, pattern, cluster, homophily, budget and timing metrics; per-type edge counts are yielded pattern edges, not surviving edges attributable to a type.
  - accounts, transactions, fraud transactions, illicit share, imbalance;
  - requested vs injected patterns; patterns and fraud edges per type;
  - fraud nodes and fraud-node share; both homophily metrics (from the log); cluster sizes (from the log);
  - **background budget vs background actually generated** (budget = fraud / target − fraud; generated = transactions − fraud);
  - runtime and peak RSS.
- [x] **E1:** table of original vs paper (LI 0.10%, HI 0.19%) vs config target, plus the "fixed" column from `Tide_member_2/m2_results` (labelled). Cross-check `m2_e1_li` against Member 3's RUN-002 (6,385,895 transactions, 6,484 fraud): they must match, or the setup differs.
- [x] **E2:** share vs N with and without a target, plus a budget-vs-generated panel.
- [ ] **E3:** fraud edges per pattern type (F1: only ROT, RFM and FBA change), path lengths, time spans, F7 timing check. **Partial:** yielded counts, unambiguous path lengths and timing checks are logged in RUN-205; per-type time-span summaries are not included.
- [x] **E4 / E4b:** homophily metrics, cluster sizes and fraud-node counts. E4b gives the single-variable result.
- [ ] **Fix A/B:** one table, original vs each fix alone vs all fixes: share, fraud-node ratio, both homophily metrics, cluster sizes, FBA deposit counts. **Partial:** results are logged in RUN-209–210 and the combined summary, but the FBA counts and cluster sizes are not consolidated into one table. Expected (verify, don't assume):
  - `multigraph` moves the share only slightly (around 0.094–0.110%, not 0.05%);
  - `label_rule` takes the fraud-node ratio from about 0.15 to about 0.04.
- [ ] **E6:** new `experiments/m2_pattern_compliance.py`. **Partial:** RUN-207 records observable count, timing, amount-range and ratio checks; hidden camouflage draws, pre-layering amounts and some per-pattern constraints cannot be established from the exported JSON. For each instance in `outputs/m2/m2_e1_li/generated_patterns.json`, check the current `configs/patterns.yaml` constraints:
  - amount ranges (excluding camouflage draws: an amount outside the pattern range but inside the legitimate distribution counts as camouflage, and the share is reported separately);
  - deposit, hop and coordinator counts; timing windows; outflow and return ratios; periodic interval.
  Report the compliance % per constraint and per pattern. Expected to surface F2 (FBA cycles, original code) and F7 (RFM timing).
- [x] Append one `RUN-2xx` per set (template: `Tide/AGENTS.md` §3.2), including exact commands, the commit (`git rev-parse --short HEAD`), the fixes used and output hashes.

### Phase 5 — Figures (`plots/m2_*.pdf`, use `analysis_utils.setup_slide_style()`)
- [ ] `m2_patterns.pdf`: one instance of each of the 5 patterns from `outputs/m2/m2_e1_li`, with a topology panel and a timeline panel: **Partial:** the PDF exists (RUN-203), but country labels are limited to inferred key endpoints and the dense overview needs cropping/enlargement for slides.
  - nodes laid out left to right by role, with country codes;
  - layering hops coloured from `is_layering`.
  Start from `analysis_utils.plot_pattern_instance` and `Tide_member_2/scripts/m2_pattern_figure.py`, but write the result in `experiments/m2_pattern_figure.py`.
- [x] `m2_layering.pdf` (E3), `m2_share_vs_patterns.pdf` (E2 + budget), `m2_fix_ab.pdf` (bar chart), `m2_homophily.pdf` (E4/E4b).

### Phase 6 — Knowledge base
- [x] Fill `REPORT_AND_SLIDES_KB.md` §2 from `prj_3/M2_READING_AND_CODE_NOTES.md`, `M2_SECTION_4_FINDINGS.md` and the new RUN entries:
  - Eq. 2 and Table 12; clusters; mixed sampling (`high_risk_ratio` 0.40, first candidate that fits); the 5 patterns with config values vs Table 13;
  - layering; injection order and budget; findings F1–F13 with `file:line` references.
  Replace the open note about `max_score`: `min(score, max_score)` at `tide/entities/individual.py:26` and `business.py:49`; the code default is 0.9 but the config sets 1.0; the cap never binds (maximum reachable score 0.52 individual, 0.60 business on original code).
- [x] Add Member 2 Q&A answers (from `prj_3/TODO_member2.md` §7) under §2. Mark which findings were confirmed on data and which come only from reading the code.

### Phase 7 — Slides

**Status 2026-12-09 (DEC-215, supersedes DEC-214):** `origin/master` `0afdc8f` deleted `final_presentation.*`; the team deck is now the 13-slide `slides/presentation.tex` (Member 2 = slides 5–8 + Backups B–D, 4:40–9:25). Done: Member 2 part rebuilt on that layout and retimed to **4:45** (≈4:42 estimated). Since DEC-216 the only copies are the merged deck `slides/member2/member2_merged_presentation.{tex,pdf}` and its notes `slides/member2/notes/member2_merged_script.md`. Remaining: rehearse with a timer; send the slide 5/8 and Backup B/C text corrections to the team for `presentation.tex`. `0afdc8f` pulled on 2026-12-09. This supersedes the 4-slide / 4:30 plan below.
- [ ] **Blocked on the team:** confirm the deck uses Member 3's Beamer template. If confirmed:
  - create `slides/member2_slides.tex` reusing the preamble from `slides/member3_slides.tex` (copy it; do not `\input` their file);
  - write the speaker notes in `slides/member2_script.md`, in Member 3's format.
- [ ] 4 slides, about 4:30 in total (~65 s each). Order in the team deck: Member 1 → Member 2 → Member 3. Member 3's slide 1 covers only the cluster precomputation speed-up.
  1. **Entity selection.**
     - Eq. 2 + Table 12 weights; entities → risk score → clusters → mixed sampling (40% high-risk / 60% general) → first candidate that fits.
     - The risk score is a cluster filter, not a sampling weight (F3, F5, F13).
     - End on the hand-off: "these clusters are precomputed once (Member 3)".
  2. **The five patterns.** `m2_patterns.pdf` + compact Table 13 with config values; camouflage 15–25%; structuring below 10k; one line on §5.1 validation + E6 compliance.
  3. **Layering and labels.**
     - Mechanism; E3 result (F1: affects 3 patterns, not 4).
     - Original labels include the cash node and every layering intermediary (Fix A/B fraud-node ratio).
     - One line: "Fixes applied only in a separate wrapper; headline numbers use the original code."
  4. **Illicit share and homophily.**
     - E1 vs paper vs target.
     - The target is missed because background generators don't fill the budget (budget vs generated); overwrites add only a little.
     - E2; E4/E4b.
     - Takeaway: class balance is a configuration choice.
- [ ] Backup slides: Fix A/B table, findings list with `file:line`, E6 compliance table.
- [ ] Export the PDF. The user rehearses twice with a timer and cuts until it fits 4:30.

### Phase 8 — Hand-off for the zip
- [ ] Write `docs/project3/M2_ZIP_CONTENTS.md` listing, with sizes:
  - `configs/m2_*.yaml` and `outputs/m2/summary/`;
  - each run's `generated_patterns.json`, `log.txt` and `generated_nodes.csv`;
  - `plots/m2_*.pdf`;
  - optionally the compressed `m2_e1_li` transactions, if iCorsi's limit allows. Member 3's 8k RUN-002 dataset is the main dataset; don't duplicate it.
- [ ] Check every number on Member 2's slides against a `RUN-2xx` entry (or a labelled patched source).

---

## 5. User actions outside the repo (not for the agent)
- Send `prj_3/M2_NOTE_TO_MEMBER3.md` to Member 3. It corrects "halves the fraud rate", the cause of the target miss, the "fraud hides in hubs" panel, the shuffle cost, and 10 → 11 background patterns.
- Ask the team to confirm the Beamer template and the M1 → M2 → M3 order.
- Ask Member 1 whether their numbers came from the original code (they appear to: 36,629 nodes, 6.39 M transactions).

## 6. Metric definitions (from Member 3; use them everywhere)
| Metric | Definition |
|---|---|
| Illicit share | fraudulent / **transaction** edges (`generated_transactions.csv`), not all graph edges |
| Imbalance | legitimate : fraudulent transactions |
| Degree | count per unique active node (`analysis_utils`, corrected in RUN-008); never `experiments/dataset_statistics.py` (inflates the mean 2.8×) |
| Homophily | the two lines `main.py` logs (node-label `fraud`, edge-label `class_1`) |
| Overwrites | on original-code runs, report both fraud edges yielded and fraud edges kept |

## 7. Done when
- G1–G3 pass and are logged. `tide/`, `main.py` and every pre-existing file except the three allowed docs are unchanged; check with `git status` and `git diff --stat`.
- All sets in Phase 3 have run, been analysed, and been logged as `RUN-2xx`.
- `plots/m2_*.pdf`, KB §2, `slides/member2_slides.tex` + PDF and `M2_ZIP_CONTENTS.md` exist.
- Every Member 2 slide number traces to a RUN entry, and every patched number is labelled.
