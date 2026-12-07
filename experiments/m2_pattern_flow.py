#!/usr/bin/env python3
"""Check uniquely identifiable synchronised transfers in LI pattern metadata."""
import datetime as dt
import json
from pathlib import Path
import pandas as pd
import yaml
pats=json.loads(Path('outputs/m2/m2_e1_li/generated_patterns.json').read_text())['patterns'];cfg=yaml.safe_load(Path('configs/patterns.yaml').read_text())['synchronisedTransactions']['transaction_params']
rows=[]
for p in (p for p in pats if p['pattern_type']=='SynchronisedTransactions'):
 tx=p['transactions']
 if any('is_layering' not in t for t in tx): raise ValueError('Missing is_layering annotation')
 deps=[t for t in tx if t['transaction_type'].endswith('DEPOSIT')]; transfers=[t for t in tx if t['transaction_type'].endswith('TRANSFER')]
 if not deps:continue
 last=max(dt.datetime.fromisoformat(t['timestamp']) for t in deps)
 lo,hi=cfg['transfer_delay_hours'];matched=0; compliant=0;ratio_min=1.0;ratio_max=0.0
 for t in transfers:
  candidates=[d for d in deps if d['dest']==t['src']]
  if len(candidates)!=1 or candidates[0]['amount']<=0:continue
  ratio=t['amount']/candidates[0]['amount'];ratio_min=min(ratio_min,ratio);ratio_max=max(ratio_max,ratio);matched+=1;compliant+=.85-1e-9<=ratio<=.95+1e-9
 delays=[(dt.datetime.fromisoformat(t['timestamp'])-last).total_seconds()/3600 for t in transfers]
 # Each transfer receives up to 30 minutes extra jitter after the sampled delay.
 window_ok=bool(delays) and all(lo<=d<=hi+.5 for d in delays)
 rows.append(dict(pattern_id=p['pattern_id'],transfers=len(transfers),uniquely_matched=matched,ratio_compliant=compliant,delay_window_compliant=window_ok,ratio_min=ratio_min if matched else None,ratio_max=ratio_max if matched else None))
out=Path('outputs/m2/summary');out.mkdir(parents=True,exist_ok=True);d=pd.DataFrame(rows);d.to_csv(out/'pattern_flow.csv',index=False)
print('Synchronised delay bounds incl. 30-minute code jitter:',d.delay_window_compliant.sum(),'/',len(d));print('Uniquely matched transfer ratios in 0.85–0.95:',d.ratio_compliant.sum(),'/',d.uniquely_matched.sum(),'of',d.transfers.sum(),'total');print('Observed ratio bounds:',d.ratio_min.min(),d.ratio_max.max())
