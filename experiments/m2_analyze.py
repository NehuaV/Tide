#!/usr/bin/env python3
"""Create E1 comparison table; fixed values are explicitly labelled."""
from pathlib import Path
import pandas as pd

summary=pd.read_csv('outputs/m2/summary/combined_summary.csv').set_index('run')
old=Path('../Tide_member_2/m2_results/transaction_summary.csv')
fixed=pd.read_csv(old).set_index('run') if old.exists() else None
rows=[]
for kind,paper in [('li',0.10),('hi',0.19)]:
    key='m2_e1_'+kind
    if key not in summary.index:
        raise SystemExit(f'Summarize {key} first')
    r=summary.loc[key]
    row=dict(run=key, original_transactions=int(r.transactions),original_fraud_transactions=int(r.fraud_transactions),
             original_share_percent=100*r.illicit_share,original_legitimate_per_fraud=r.legitimate_per_fraud,
             config_target_percent=100*r.target,paper_table6_percent=paper)
    if fixed is not None and key in fixed.index:
        row['patched_all_fixes_share_percent']=100*fixed.loc[key,'transaction_fraud_share']
        row['patched_source']=str(old)
    rows.append(row)
out=Path('outputs/m2/summary');out.mkdir(parents=True,exist_ok=True)
frame=pd.DataFrame(rows);frame.to_csv(out/'e1_comparison.csv',index=False)
print(frame.to_string(index=False))
