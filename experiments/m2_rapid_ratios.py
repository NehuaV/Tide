#!/usr/bin/env python3
"""Measure an RFM withdrawal/root-edge proxy; hidden original inflows are unavailable."""
import json
from pathlib import Path
import pandas as pd
import yaml
pats=json.loads(Path('outputs/m2/m2_e1_li/generated_patterns.json').read_text())['patterns'];cfg=yaml.safe_load(Path('configs/patterns.yaml').read_text())['rapidMovement']['validation_params'];lo,hi=cfg['outflow_ratio_range'];rows=[]
for p in (x for x in pats if x['pattern_type']=='RapidFundMovement'):
 tx=p['transactions']
 if any('is_layering' not in t for t in tx):raise ValueError('Missing is_layering annotation')
 marked=[t for t in tx if t['is_layering']];dests={t['dest'] for t in marked}
 roots=[t for t in marked if t['src'] not in dests];final=[t for t in tx if t['transaction_type'].endswith('TRANSFER') and not t['is_layering']]
 # Equal inferred root/final counts is a useful check, not proof of chain identity.
 if not roots or len(roots)!=len(final):
  rows.append(dict(pattern_id=p['pattern_id'],status='ambiguous',inflows=len(roots),outflow_ratio=None,proxy_within_target=None));continue
 amount=sum(t['amount'] for t in roots);outflow=sum(t['amount'] for t in tx if t['transaction_type'].endswith('WITHDRAWAL'))
 ratio=outflow/amount if amount else None
 rows.append(dict(pattern_id=p['pattern_id'],status='checked',inflows=len(roots),outflow_ratio=ratio,proxy_within_target=ratio is not None and lo<=ratio<=hi))
out=Path('outputs/m2/summary');out.mkdir(parents=True,exist_ok=True);d=pd.DataFrame(rows);d.to_csv(out/'pattern_rapid_ratios.csv',index=False)
print(d.status.value_counts().to_string());print('Proxy inside configured target range:',int(d.loc[d.status=='checked','proxy_within_target'].sum()),'/',int((d.status=='checked').sum()));print('Observed range',d.outflow_ratio.min(),d.outflow_ratio.max());print('Proxy is not a compliance check: first-hop amounts already include decay; hidden original inflows are unavailable.')
