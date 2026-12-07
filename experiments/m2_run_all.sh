#!/bin/bash
# Run from the Tide repository root. Cleanup is a separate explicit operation.
set -euo pipefail
cd "$(dirname "$0")/.."
set_name=${1:-}
if [[ "$set_name" == cleanup ]]; then
  run=${2:?Usage: m2_run_all.sh cleanup RUN_NAME}
  [[ "$run" =~ ^(m2_e(1|2|3|4|4b)_[a-zA-Z0-9_]+|fixab_[a-z_]+)$ ]] || { echo 'Invalid run name' >&2; exit 1; }
  [[ "$run" != m2_e1_li ]] || { echo 'Baseline files must be retained' >&2; exit 1; }
  rm -i "outputs/m2/$run/generated_edges.csv" "outputs/m2/$run/generated_transactions.csv"
  exit
fi
runs=()
case "$set_name" in
 e1) runs=(m2_e1_li m2_e1_hi);;
 e2) for mode in fixed target; do for n in 45 90 180 320; do runs+=("m2_e2_${mode}_${n}"); done; done;;
 e3) runs=(m2_e3_off m2_e3_default m2_e3_deep m2_e3_target_off m2_e3_target_on);;
 e4) runs=(m2_e4_low m2_e4_high);;
 e4b) for n in 15 40 80; do for c in 0 1; do runs+=("m2_e4b_r${n}_ci${c}"); done; done;;
 fixab) runs=(fixab_multigraph fixab_label_rule fixab_risk_base fixab_fba_cycles fixab_age_clusters fixab_all);;
 *) echo 'Usage: experiments/m2_run_all.sh {e1|e2|e3|e4|e4b|fixab|cleanup RUN_NAME}' >&2; exit 2;;
esac
for run in "${runs[@]}"; do
  dest="outputs/m2/$run"
  [[ ! -e "$dest" ]] || { echo "Refusing to overwrite $dest" >&2; exit 1; }
done
for run in "${runs[@]}"; do
  config="configs/$run.yaml"
  args=()
  if [[ "$run" == fixab_* ]]; then config=configs/m2_e1_li.yaml; args=(--fix "${run#fixab_}"); fi
  dest="outputs/m2/$run"
  mkdir -p "$dest"
  cp "$config" "$dest/config.yaml"
  printf 'Starting %s at %s\n' "$run" "$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
  PYTHONHASHSEED=0 /usr/bin/time -l .venv/bin/python experiments/m2_run.py ${args[@]+"${args[@]}"} --config "$config" --output-dir "$dest" 2>&1 | tee "$dest/log.txt"
done
