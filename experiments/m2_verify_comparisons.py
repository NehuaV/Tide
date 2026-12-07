#!/usr/bin/env python3
"""Verify small-file E1 versus fixed-run comparisons using saved SHA-256s."""
import json
from pathlib import Path
import pandas as pd

base=Path('outputs/m2');s=pd.read_csv(base/'summary/combined_summary.csv').set_index('run')
a=s.loc['m2_e1_li'];risk=s.loc['fixab_risk_base'];multi=s.loc['fixab_multigraph']
for name in ['generated_edges.csv','generated_transactions.csv']:
    key='sha256_'+name
    assert a[key]==risk[key],f'{name} hashes differ'
original=pd.read_csv(base/'m2_e1_li/generated_nodes.csv',dtype=str,keep_default_na=False)
fixed=pd.read_csv(base/'fixab_risk_base/generated_nodes.csv',dtype=str,keep_default_na=False)
assert original.drop(columns='risk_score').equals(fixed.drop(columns='risk_score'))
changed=original.risk_score.ne(fixed.risk_score)
print('Changed risk-score rows by node type:',original.loc[changed,'node_type'].value_counts().to_dict())
for name,frame in [('original',original),('fixed risk base',fixed)]:
    business=frame[frame.node_type.eq('NodeType.BUSINESS')]
    scores=pd.to_numeric(business.risk_score)
    print(name,'business score range:',scores.min(),scores.max())
assert json.loads(a.clusters)==json.loads(risk.clusters)
print('Recorded entity cluster sizes match:',a.clusters)
print('Edge and transaction SHA-256 match:',a['sha256_generated_edges.csv'],a['sha256_generated_transactions.csv'])
print('Fixed multigraph: background',int(multi.surviving_background),'budget',int(multi.background_budget),'shortfall',int(multi.background_budget-multi.surviving_background),'fraud share %',100*multi.illicit_share)
