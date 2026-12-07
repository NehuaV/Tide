#!/usr/bin/env python3
"""Check RFM withdrawal-start delay against identifiable source-side inflow times."""
import datetime as dt
import json
from pathlib import Path
import pandas as pd
import yaml
pats=json.loads(Path('outputs/m2/m2_e1_li/generated_patterns.json').read_text())['patterns'];p=yaml.safe_load(Path('configs/patterns.yaml').read_text())['rapidMovement']['transaction_params'];lo,hi=p['inflow_to_withdrawal_delay'];rows=[]
for pat in (x for x in pats if x['pattern_type']=='RapidFundMovement'):
 tx=pat['transactions']
 if any('is_layering' not in t for t in tx):raise ValueError('Missing is_layering annotation')
 marked=[t for t in tx if t['is_layering']]; dests={t['dest'] for t in marked};roots=[t for t in marked if t['src'] not in dests]; finals=[t for t in tx if t['transaction_type'].endswith('TRANSFER') and not t['is_layering']]; withdrawals=[t for t in tx if t['transaction_type'].endswith('WITHDRAWAL')]
 if not roots or len(roots)!=len(finals) or not withdrawals:
  rows.append(dict(pattern_id=pat['pattern_id'],status='ambiguous',delay_hours=None,within_nominal=None,within_jitter_bound=None));continue
 last=max(dt.datetime.fromisoformat(t['timestamp']) for t in roots);first=min(dt.datetime.fromisoformat(t['timestamp']) for t in withdrawals);delay=(first-last).total_seconds()/3600
 rows.append(dict(pattern_id=pat['pattern_id'],status='checked',delay_hours=delay,within_nominal=lo<=delay<=hi,within_jitter_bound=lo<=delay<=hi+24))
out=Path('outputs/m2/summary');out.mkdir(parents=True,exist_ok=True);d=pd.DataFrame(rows);d.to_csv(out/'pattern_rapid_timing.csv',index=False);checked=d[d.status.eq('checked')]
print(d.status.value_counts().to_string());print('Within nominal delay:',int(checked.within_nominal.sum()),'/',len(checked));print('Within necessary delay + 24h jitter:',int(checked.within_jitter_bound.sum()),'/',len(checked),'observed range',checked.delay_hours.min(),checked.delay_hours.max())
