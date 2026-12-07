#!/usr/bin/env python3
"""Measure unambiguous layering paths using exported transaction endpoints.

A path is kept only if every intermediary has exactly one incoming marked hop
and exactly one outgoing marked hop or final non-layering transfer in its pattern.
Reused intermediary nodes and truncated paths are excluded; this is a subset.
"""
from collections import Counter, defaultdict
import json, statistics
from pathlib import Path
import pandas as pd
rows=[]
for folder in sorted(Path('outputs/m2').glob('m2_e3_*')):
 p=json.loads((folder/'generated_patterns.json').read_text())['patterns']
 if any('is_layering' not in t for pat in p for t in pat['transactions']): raise ValueError(f'{folder}: missing is_layering annotation')
 for typ in ('RepeatedOverseasTransfers','RapidFundMovement','FrontBusinessActivity'):
  lengths=[]; roots=0
  for pat in (x for x in p if x['pattern_type']==typ):
   marked=[t for t in pat['transactions'] if t.get('is_layering')]
   ins=Counter(t['dest'] for t in marked); outgoing=defaultdict(list)
   destinations=set(ins)
   for t in pat['transactions']:
    if t['src'] in destinations and t['transaction_type'].endswith('TRANSFER'): outgoing[t['src']].append(t)
   for t in marked:
    if t['src'] in destinations: continue
    roots+=1; count=1; cur=t; seen={t['src']}; valid=True
    while cur.get('is_layering'):
     node=cur['dest']; choices=outgoing[node]
     if node in seen or ins[node]!=1 or len(choices)!=1: valid=False; break
     seen.add(node); nxt=choices[0]
     if nxt['timestamp'] < cur['timestamp']: valid=False; break
     cur=nxt; count+=1
    if valid: lengths.append(count)
  rows.append({'run':folder.name,'pattern_type':typ,'unambiguous_paths':len(lengths),'candidate_roots':roots,'mean_hops':statistics.mean(lengths) if lengths else None})
Path('outputs/m2/summary').mkdir(parents=True, exist_ok=True)
pd.DataFrame(rows).to_csv('outputs/m2/summary/chain_lengths.csv',index=False)
print(pd.DataFrame(rows).to_string(index=False))
