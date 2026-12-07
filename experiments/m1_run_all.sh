#!/bin/bash
# Member 1 sweep runner (run from the repo root):
#   bash experiments/m1_run_all.sh
# Runs all 7 parameter-sensitivity configs (configs/m1_exp_*.yaml), writes
# outputs/m1/<name>/, removes duplicate generated_edges.csv if requested via
# KEEP_EDGES=0, and writes summary.txt using experiments/m1_analyze_amounts.py.
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON_BIN=".venv/bin/python"
if [[ ! -x "$PYTHON_BIN" ]]; then
  PYTHON_BIN="python3"
fi

mkdir -p outputs/m1

for cfg in configs/m1_exp_*.yaml; do
  name=$(basename "$cfg" .yaml)
  dest="outputs/m1/$name"
  if [[ -e "$dest" ]]; then
    echo "Refusing to overwrite existing $dest (remove it first to rerun)" >&2
    exit 1
  fi
  mkdir -p "$dest"
  cp "$cfg" "$dest/config.yaml"
  echo ">>> Running $name"
  PYTHONHASHSEED=0 "$PYTHON_BIN" main.py --config "$cfg" --output-dir "$dest" > "$dest/log.txt" 2>&1
  rm -f "$dest/generated_edges.csv"  # keep generated_transactions.csv + generated_nodes.csv + patterns
  "$PYTHON_BIN" experiments/m1_analyze_amounts.py --tx-csv "$dest/generated_transactions.csv" | tee "$dest/summary.txt"
done

echo "Done. Results are in outputs/m1/ and plots can be refreshed via:"
echo "  $PYTHON_BIN experiments/m1_generate_plots.py"
