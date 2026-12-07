#!/usr/bin/env python3
"""Summarize patterns and RFM withdrawal timing from annotated pattern JSON."""
import argparse
import collections
import datetime
import json
import statistics
from pathlib import Path
import pandas as pd

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('runs', nargs='+', help='Run names in outputs/m2')
args = parser.parse_args()
rows = []
for run in args.runs:
    if Path(run).name != run:
        parser.error('Use run names, not paths')
    patterns = json.loads((Path('outputs/m2') / run / 'generated_patterns.json').read_text())['patterns']
    if any('is_layering' not in t for p in patterns for t in p['transactions']):
        raise ValueError(f'{run}: missing is_layering annotation')
    by = collections.defaultdict(list)
    affected = comparisons = violating = 0
    for pattern in patterns:
        typ = pattern['pattern_type']
        by[typ].append(len(pattern['transactions']))
        if typ != 'RapidFundMovement':
            continue
        tx = pattern['transactions']
        bad = False
        for w in (t for t in tx if t['transaction_type'].endswith('WITHDRAWAL')):
            inflows = [t for t in tx if t['dest'] == w['src'] and t['transaction_type'].endswith('TRANSFER') and not t['is_layering']]
            if not inflows:
                continue
            comparisons += 1
            if datetime.datetime.fromisoformat(w['timestamp']) < max(datetime.datetime.fromisoformat(t['timestamp']) for t in inflows):
                violating += 1
                bad = True
        affected += bad
    for typ, values in sorted(by.items()):
        rows.append(dict(run=run, pattern_type=typ, instances=len(values), yielded_transactions=sum(values),
                         mean_transactions=statistics.mean(values), std_transactions=statistics.stdev(values) if len(values)>1 else None,
                         rfm_affected_patterns=affected if typ == 'RapidFundMovement' else None,
                         rfm_early_withdrawals=violating if typ == 'RapidFundMovement' else None,
                         rfm_comparable_withdrawals=comparisons if typ == 'RapidFundMovement' else None))
out = Path('outputs/m2/summary')
out.mkdir(parents=True, exist_ok=True)
path = out/'pattern_checks.csv'
frame = pd.DataFrame(rows)
if path.exists():
    old = pd.read_csv(path)
    frame = pd.concat([old[~old['run'].isin(args.runs)],frame], ignore_index=True)
frame.to_csv(path,index=False)
print(frame[frame['run'].isin(args.runs)].to_string(index=False))
