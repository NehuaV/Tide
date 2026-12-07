#!/usr/bin/env python3
"""Check identifiable overseas transfer start intervals; skip ambiguous roots."""
import datetime as dt
import json
from pathlib import Path
import pandas as pd
import yaml
pats=json.loads(Path('outputs/m2/m2_e1_li/generated_patterns.json').read_text())['patterns']; cfg=yaml.safe_load(Path('configs/patterns.yaml').read_text())['repeatedOverseas']['transaction_params'];allowed=cfg['transfer_interval_days'];rows=[]
for p in (x for x in pats if x['pattern_type']=='RepeatedOverseasTransfers'):
 tx=p['transactions']
 if any('is_layering' not in t for t in tx): raise ValueError('Missing is_layering annotation')
 deps=[t for t in tx if t['transaction_type'].endswith('DEPOSIT')]; accounts={t['dest'] for t in deps}; destinations={t['dest'] for t in tx if t['is_layering']}
 if len(accounts)!=1 or accounts & destinations:
  rows.append(dict(pattern_id=p['pattern_id'],status='ambiguous',roots=None,interval_days=None,compliant=None));continue
 account=next(iter(accounts)); roots=sorted(dt.datetime.fromisoformat(t['timestamp']) for t in tx if t['src']==account and t['transaction_type'].endswith('TRANSFER'))
 if len(roots)<2:
  rows.append(dict(pattern_id=p['pattern_id'],status='insufficient',roots=len(roots),interval_days=None,compliant=None));continue
 differences=[(b-a).total_seconds()/86400 for a,b in zip(roots,roots[1:])]
 compliant=any(all(abs(d-v)<1e-9 for d in differences) for v in allowed)
 rows.append(dict(pattern_id=p['pattern_id'],status='checked',roots=len(roots),interval_days=differences[0],compliant=compliant))
out=Path('outputs/m2/summary');out.mkdir(parents=True,exist_ok=True);d=pd.DataFrame(rows);d.to_csv(out/'pattern_periodicity.csv',index=False)
print(d.status.value_counts().to_string());print('Compliant checked patterns:',int(d.loc[d.status=='checked','compliant'].sum()),'/',int((d.status=='checked').sum()));print('Intervals:',d.loc[d.status=='checked','interval_days'].value_counts().to_dict())
