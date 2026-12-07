#!/usr/bin/env python3
"""Check uniquely paired Front Business deposit and first-hop timing."""
import datetime as dt
import json
from pathlib import Path
import pandas as pd
pats=json.loads(Path('outputs/m2/m2_e1_li/generated_patterns.json').read_text())['patterns']; rows=[]
for p in (p for p in pats if p['pattern_type']=='FrontBusinessActivity'):
 tx=p['transactions']
 if any('is_layering' not in t for t in tx):raise ValueError('Missing is_layering annotation')
 deps=sorted((t for t in tx if t['transaction_type'].endswith('DEPOSIT')),key=lambda x:x['timestamp']);marked=[t for t in tx if t['is_layering']];dests={t['dest'] for t in marked};roots=sorted((t for t in marked if t['src'] not in dests),key=lambda x:x['timestamp'])
 # Exclude endpoint-reuse cases where root identification is incomplete.
 if len(deps)!=len(roots) or not deps:
  rows.append(dict(pattern_id=p['pattern_id'],status='ambiguous',pairs=0,within_window=None));continue
 delays=[(dt.datetime.fromisoformat(r['timestamp'])-dt.datetime.fromisoformat(d['timestamp'])).total_seconds()/3600 for d,r in zip(deps,roots)]
 # Deposits are separated by at least 12h and first hops occur within 6h.
 if not all(0<=delay<12 for delay in delays):
  rows.append(dict(pattern_id=p['pattern_id'],status='ambiguous',pairs=len(delays),within_window=None));continue
 ratios=[r['amount']/d['amount'] for d,r in zip(deps,roots) if d['amount']>0]
 rows.append(dict(pattern_id=p['pattern_id'],status='checked',pairs=len(delays),within_window=all(.5<=delay<=6 for delay in delays),min_hours=min(delays),max_hours=max(delays),first_hop_to_deposit_min=min(ratios) if ratios else None,first_hop_to_deposit_max=max(ratios) if ratios else None))
out=Path('outputs/m2/summary');out.mkdir(parents=True,exist_ok=True);d=pd.DataFrame(rows);d.to_csv(out/'pattern_front_timing.csv',index=False)
checked=d[d.status.eq('checked')];print(d.status.value_counts().to_string());print('Instances with all paired delays 0.5–6h:',int(checked.within_window.sum()),'/',len(checked));print('Checked pairs:',int(checked.pairs.sum()),'hours:',checked.min_hours.min(),checked.max_hours.max());print('First-hop/deposit proxy range:',checked.first_hop_to_deposit_min.min(),checked.first_hop_to_deposit_max.max())
