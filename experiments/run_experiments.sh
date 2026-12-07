#!/bin/bash
# Member 1 (run from the repo root: ./experiments/run_experiments.sh): runs the seven experiment configs (about 20 seconds each) and
# writes one results table per run into runs/<name>/summary.txt
set -e
for cfg in configs/exp_*.yaml; do
  name=$(basename "$cfg" .yaml)
  echo ">>> $name"
  python main.py --config "$cfg" --output-dir "runs/$name" > "runs_$name.log" 2>&1 || { echo "FAILED, see runs_$name.log"; exit 1; }
  mv "runs_$name.log" "runs/$name/log.txt"
  rm -f "runs/$name/generated_edges.csv"   # duplicate of the transactions file
  python experiments/analyze_amounts.py "runs/$name/generated_transactions.csv" | tee "runs/$name/summary.txt"
done
echo "Done. Results are in the runs/ folder."
