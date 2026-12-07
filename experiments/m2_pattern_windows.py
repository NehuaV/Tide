#!/usr/bin/env python3
"""Audit identifiable U-turn and Synchronised constraints in E1 metadata."""
import datetime as dt
import json
from pathlib import Path
import pandas as pd
import yaml

pats=json.loads(Path('outputs/m2/m2_e1_li/generated_patterns.json').read_text())['patterns']
cfg=yaml.safe_load(Path('configs/patterns.yaml').read_text())
rows=[]
def record(p, label, val, low, high):
    rows.append(dict(pattern_type=p['pattern_type'],pattern_id=p['pattern_id'],constraint=label,observed=val,min=low,max=high,compliant=(val is not None and low<=val<=high)))
for p in pats:
    tx=p['transactions']; typ=p['pattern_type']
    if not all('is_layering' in t for t in tx):
        raise ValueError('Missing is_layering annotation')
    if typ=='UTurnTransactions':
        c=cfg['uTurnTransactions']; t=c['transaction_params']; n=p['num_intermediaries']
        record(p,'intermediary count',n,c['min_intermediaries'],c['max_intermediaries'])
        # The last transfer is a return proportional to the amount before it.
        if len(tx)>=2 and tx[-2]['amount']>0:
            ratio=tx[-1]['amount']/tx[-2]['amount']
            record(p,'return ratio',ratio,*t['return_percentage_range'])
        if len(tx)>=2 and all(a['dest']==b['src'] for a,b in zip(tx,tx[1:])):
            timestamps=[dt.datetime.fromisoformat(z['timestamp']) for z in tx]
            delays=[(b-a).total_seconds()/86400 for a,b in zip(timestamps,timestamps[1:])]
            low,high=t['international_delay_days']
            record(p,'maximum observed hop delay days',max(delays),low,high)
            record(p,'minimum observed hop delay days',min(delays),low,high)
    elif typ=='SynchronisedTransactions':
        c=cfg['synchronisedTransactions']['transaction_params']; deposits=[x for x in tx if x['transaction_type'].endswith('DEPOSIT')]
        if deposits:
            dates=[dt.datetime.fromisoformat(x['timestamp']) for x in deposits]
            hours=(max(dates)-min(dates)).total_seconds()/3600
            record(p,'deposit synchronization hours',hours,0,c['sync_window_hours'])
out=Path('outputs/m2/summary');out.mkdir(parents=True,exist_ok=True)
df=pd.DataFrame(rows);df.to_csv(out/'pattern_windows.csv',index=False)
s=df.groupby(['pattern_type','constraint'],as_index=False).agg(instances=('compliant','size'),compliant=('compliant','sum'),observed_min=('observed','min'),observed_max=('observed','max'))
s['compliance_percent']=100*s['compliant']/s['instances'];s.to_csv(out/'pattern_windows_summary.csv',index=False)
print(s.to_string(index=False));print('Amounts and hidden camouflage draws are not audited.')
