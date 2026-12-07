#!/usr/bin/env python3
"""Audit deposit amounts; plausible camouflage is not a known draw label."""
import collections
import json
from pathlib import Path
import pandas as pd
import yaml

pats=json.loads(Path('outputs/m2/m2_e1_li/generated_patterns.json').read_text())['patterns']
config=yaml.safe_load(Path('configs/patterns.yaml').read_text())
graph=yaml.safe_load(Path('outputs/m2/m2_e1_li/config.yaml').read_text())
bg=graph['backgroundPatterns']['amount_distributions']['deposit']; legit_min,legit_max=bg['min'],bg['max']
# Only ranges with a directly identifiable transaction phase are compared.
# RFM withdrawal amounts are scaled after sampling, so this reports the final
# observed range; it does not claim the hidden sampling draw violated its range.
rows=[]
for p in pats:
 typ=p['pattern_type']; txs=p['transactions']
 if any('is_layering' not in t for t in txs): raise ValueError('Missing is_layering annotation')
 if typ=='FrontBusinessActivity':
  selected=[t for t in txs if t['transaction_type'].endswith('DEPOSIT')];lo,hi=config['frontBusiness']['transaction_params']['deposit_amount_range'];dist='deposit';phase='deposit'
 elif typ=='RepeatedOverseasTransfers':
  selected=[t for t in txs if t['transaction_type'].endswith('DEPOSIT')];lo,hi=config['repeatedOverseas']['deposit_params']['amount_range'];dist='deposit';phase='deposit'
 elif typ=='SynchronisedTransactions':
  selected=[t for t in txs if t['transaction_type'].endswith('DEPOSIT')];lo,hi=config['synchronisedTransactions']['transaction_params']['deposit_amount_range'];dist='deposit';phase='deposit'
 elif typ=='RapidFundMovement':
  selected=[t for t in txs if t['transaction_type'].endswith('WITHDRAWAL')];lo,hi=config['rapidMovement']['transaction_params']['withdrawals']['amount_range'];dist='withdrawal';phase='withdrawal (post-scaling)'
 elif typ=='UTurnTransactions':
  selected=txs[:1];lo,hi=config['uTurnTransactions']['transaction_params']['initial_amount_range'];dist='transfer';phase='first transfer'
 else:continue
 bg=graph['backgroundPatterns']['amount_distributions'][dist];legit_min,legit_max=bg['min'],bg['max']
 for tx in selected:
  amount=tx['amount'];in_range=lo<=amount<=hi
  plausible=not in_range and legit_min<=amount<=legit_max
  rows.append(dict(pattern_type=typ,phase=phase,pattern_id=p['pattern_id'],amount=amount,in_pattern_range=in_range,outside_but_legitimate_range=plausible,outside_both=not (in_range or plausible)))
 # Non-layering final transfers are observed after layering decay: compare only
 # as output ranges, not as direct tests of the hidden pre-layering amounts.
 if typ in ('RepeatedOverseasTransfers','RapidFundMovement'):
  if typ=='RepeatedOverseasTransfers': lo,hi=config['repeatedOverseas']['transaction_params']['transfer_amount_range']
  else: lo,hi=config['rapidMovement']['transaction_params']['inflows']['amount_range']
  bg=graph['backgroundPatterns']['amount_distributions']['transfer']; legit_min,legit_max=bg['min'],bg['max']
  for tx in (t for t in txs if t['transaction_type'].endswith('TRANSFER') and not t['is_layering']):
   amount=tx['amount'];in_range=lo<=amount<=hi;plausible=not in_range and legit_min<=amount<=legit_max
   rows.append(dict(pattern_type=typ,phase='final transfer (after layering)',pattern_id=p['pattern_id'],amount=amount,in_pattern_range=in_range,outside_but_legitimate_range=plausible,outside_both=not (in_range or plausible)))
df=pd.DataFrame(rows); out=Path('outputs/m2/summary');out.mkdir(parents=True,exist_ok=True)
df.to_csv(out/'pattern_amounts.csv',index=False)
s=df.groupby(['pattern_type','phase'],as_index=False).agg(observations=('amount','size'),within_pattern=('in_pattern_range','sum'),outside_pattern_within_legitimate=('outside_but_legitimate_range','sum'),outside_both=('outside_both','sum'))
s['outside_pattern_within_legitimate_percent']=100*s.outside_pattern_within_legitimate/s.observations
s.to_csv(out/'pattern_amounts_summary.csv',index=False)
print(s.to_string(index=False)); print('Range overlap is not proof of camouflage: draw types are not exported and Synchronised does not use the camouflage helper.')
