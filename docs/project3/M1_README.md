# Member 1 — Legitimate Behaviour & Calibration

Reformatted and standardized artifacts for **Member 1** (source upload commit `d0347981e2b6f020da2455ddcd2f3f50bbed68d9`), aligned with `AGENTS.md` and `notebooks/analysis.ipynb`.

| File | Purpose |
|---|---|
| `configs/m1_exp_*.yaml` (`A`–`G`) | Seven controlled 1,000-individual configs (`22` fraud patterns, `seed=42`, `365` days) varying transaction rate, type mix, counter-leakage weights, and `target_fraud_ratio` (`0.0005` vs. `null`) |
| `experiments/m1_run_all.sh` | Reproducible runner executing all 7 configs into `outputs/m1/<name>/` and summarizing each with `m1_analyze_amounts.py` |
| `experiments/m1_analyze_amounts.py` | CLI comparing empirical per-type counts, shares, medians, means, currency shares, and `$7,000–$9,999` structuring overlap against Paper Tables 4, 5, and 17 |
| `experiments/m1_generate_plots.py` | Exports slide-ready Okabe-Ito vector PDFs (`plots/m1_amount_distributions.pdf`, `plots/m1_experiments.pdf`) via `notebooks/analysis_utils.py` |
| `docs/project3/m1_results.json` | Git-tracked structured ledger of all 7 experiment runs (`RUN-101` in `docs/project3/RESULTS_LOG.md`) |

## Reproduce (from Repository Root)

```bash
# Refresh vector PDF figures from existing baseline_li + m1_results.json
.venv/bin/python experiments/m1_generate_plots.py

# Summarize any generated_transactions.csv
.venv/bin/python experiments/m1_analyze_amounts.py --tx-csv outputs/baseline_li/generated_transactions.csv

# Re-run all 7 parameter-sensitivity experiments (~20 s per run)
bash experiments/m1_run_all.sh
```
