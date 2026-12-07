# Member 1: legitimate behaviour and calibration

Files added for the Member 1 part of DAFD Project 3.

| File | Purpose |
|---|---|
| `experiments/analyze_amounts.py` | Per transaction type: count, share, median and mean amount, compared with Tables 4 and 5 of the Tide paper |
| `configs/exp_A..G_*.yaml` | Seven experiment configs: copies of `graph.yaml` (1,000 individuals, 22 fraud patterns, seed 42) with one setting changed each |
| `experiments/run_experiments.sh` | Runs all seven configs and writes `runs/<name>/summary.txt` |
| `experiments/plot_member1.py` | Produces the two figures in `plots/` from the runs |
| `runs/*/summary.txt` | Results of the seven runs (the generated CSVs are not included because of their size) |
| `plots/member1_*.png` | Figures used in the slides |

## Reproduce (run everything from the repo root)

```
pip install -r requirements.txt numpy pandas matplotlib
./experiments/run_experiments.sh        # about 20 seconds per run
python experiments/plot_member1.py
```

To check the full default dataset against the paper:

```
python main.py --config configs/graph.yaml
python experiments/analyze_amounts.py
```
