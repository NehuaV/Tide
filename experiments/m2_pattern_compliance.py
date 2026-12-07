#!/usr/bin/env python3
"""Check identifiable count constraints in annotated pattern metadata.

This partial audit does not infer hidden random draws, return ratios, hop
identities or camouflage. Unchecked constraints are explicitly marked.
"""
import collections
import json
from pathlib import Path
import pandas as pd
import yaml

run=Path('outputs/m2/m2_e1_li')
pats=json.loads((run/'generated_patterns.json').read_text())['patterns']
cfg=yaml.safe_load(Path('configs/patterns.yaml').read_text())
if any('is_layering' not in tx for p in pats for tx in p['transactions']):
    raise SystemExit('Pattern metadata lacks is_layering annotation')
rows=[]
for p in pats:
    typ=p['pattern_type']; tx=p['transactions']
    if typ=='FrontBusinessActivity':
        k=cfg['frontBusiness']['transaction_params']; lo,hi=k['min_deposit_cycles'],k['max_deposit_cycles']; kind='deposit cycles'; count=sum(t['transaction_type'].endswith('DEPOSIT') for t in tx)
    elif typ=='RepeatedOverseasTransfers':
        k=cfg['repeatedOverseas']['deposit_params']; lo,hi=k['min_deposits'],k['max_deposits']; kind='deposit count'; count=sum(t['transaction_type'].endswith('DEPOSIT') for t in tx)
    elif typ=='RapidFundMovement':
        k=cfg['rapidMovement']['transaction_params']['withdrawals'];lo,hi=k['min_withdrawals'],k['max_withdrawals'];kind='withdrawal count'; count=sum(t['transaction_type'].endswith('WITHDRAWAL') for t in tx)
    elif typ=='SynchronisedTransactions':
        k=cfg['synchronisedTransactions']; lo,hi=k['min_coordinating_entities'],k['max_coordinating_entities'];kind='coordinator deposits';count=sum(t['transaction_type'].endswith('DEPOSIT') for t in tx)
    else:
        continue
    rows.append({'pattern_type':typ,'pattern_id':p['pattern_id'],'constraint':kind,'observed':count,'min':lo,'max':hi,'compliant':lo<=count<=hi})
out=Path('outputs/m2/summary');out.mkdir(parents=True,exist_ok=True)
df=pd.DataFrame(rows);df.to_csv(out/'pattern_compliance_counts.csv',index=False)
summary=df.groupby(['pattern_type','constraint'],as_index=False).agg(instances=('compliant','size'),compliant=('compliant','sum'),observed_min=('observed','min'),observed_max=('observed','max'))
summary['compliance_percent']=100*summary['compliant']/summary['instances']
summary.to_csv(out/'pattern_compliance_summary.csv',index=False)
print(summary.to_string(index=False))
print('Count checks complete; additional checks follow. This audit cannot recover hidden draws.')

# Complete the reproducible E6 workflow with separately documented checks.
# None of these helpers infers hidden camouflage or pre-layering amounts.
import runpy
for helper in ('m2_pattern_windows.py','m2_pattern_flow.py','m2_periodicity.py','m2_pattern_amounts.py','m2_rapid_ratios.py','m2_front_timing.py','m2_rapid_timing.py'):
    print(f'\nRunning {helper}', flush=True)
    runpy.run_path(str(Path('experiments')/helper),run_name='__main__')

# One registry distinguishes checked percentages from unavailable provenance.
summary_rows = []
for _, row in summary.iterrows():
    summary_rows.append(dict(pattern_type=row.pattern_type, constraint=row.constraint,
                             tested=int(row.instances), passed=int(row.compliant),
                             compliance_percent=row.compliance_percent, basis='recorded counts'))
windows = pd.read_csv(out/'pattern_windows_summary.csv')
for _, row in windows.iterrows():
    summary_rows.append(dict(pattern_type=row.pattern_type, constraint=row.constraint,
                             tested=int(row.instances), passed=int(row.compliant),
                             compliance_percent=row.compliance_percent, basis='recorded metadata'))
period = pd.read_csv(out/'pattern_periodicity.csv'); checked = period[period.status.eq('checked')]
summary_rows.append(dict(pattern_type='RepeatedOverseasTransfers',constraint='source transfer-start period',tested=len(checked),passed=int(checked.compliant.sum()),compliance_percent=100*checked.compliant.mean() if len(checked) else None,basis='inferred source; ambiguous skipped'))
flow = pd.read_csv(out/'pattern_flow.csv')
summary_rows.append(dict(pattern_type='SynchronisedTransactions',constraint='observable delay including 30-minute jitter',tested=len(flow),passed=int(flow.delay_window_compliant.sum()),compliance_percent=100*flow.delay_window_compliant.mean() if len(flow) else None,basis='necessary bound, hidden delay unavailable'))
tested=int(flow.uniquely_matched.sum());passed=int(flow.ratio_compliant.sum())
summary_rows.append(dict(pattern_type='SynchronisedTransactions',constraint='uniquely matched transfer/deposit ratio',tested=tested,passed=passed,compliance_percent=100*passed/tested if tested else None,basis='matched recorded transfers'))
front = pd.read_csv(out/'pattern_front_timing.csv'); front = front[front.status.eq('checked')]
summary_rows.append(dict(pattern_type='FrontBusinessActivity',constraint='inferred deposit-to-first-hop delay 0.5–6 h',tested=len(front),passed=int(front.within_window.sum()),compliance_percent=100*front.within_window.mean() if len(front) else None,basis='uniquely inferred roots; ambiguous skipped'))
rapid = pd.read_csv(out/'pattern_rapid_timing.csv'); rapid = rapid[rapid.status.eq('checked')]
summary_rows.append(dict(pattern_type='RapidFundMovement',constraint='observed delay including 24-hour generation jitter',tested=len(rapid),passed=int(rapid.within_jitter_bound.sum()),compliance_percent=100*rapid.within_jitter_bound.mean() if len(rapid) else None,basis='necessary bound; hidden base delay unavailable'))
amounts = pd.read_csv(out/'pattern_amounts_summary.csv')
for _, row in amounts.iterrows():
    summary_rows.append(dict(pattern_type=row.pattern_type, constraint=f'observed amount in nominal range: {row.phase}',
                             tested=int(row.observations), passed=int(row.within_pattern),
                             compliance_percent=100*row.within_pattern/row.observations if row.observations else None,
                             basis=f'observed range only; {int(row.outside_pattern_within_legitimate)} outside nominal within legitimate bounds; draw labels unknown'))
for typ,constraint in [('FrontBusinessActivity','individual deposit/transfer pairing and hidden outflow draw'),('RepeatedOverseasTransfers','hidden camouflage labels and exact post-layering transfer matching'),('RapidFundMovement','pre-layering inflow amount and hidden target outflow'),('UTurnTransactions','hidden camouflage label'),('SynchronisedTransactions','hidden base delay draw')]:
    summary_rows.append(dict(pattern_type=typ,constraint=constraint,tested=None,passed=None,compliance_percent=None,basis='not identifiable from exported JSON'))
registry=pd.DataFrame(summary_rows);registry.to_csv(out/'e6_constraint_summary.csv',index=False)
print('\nSaved observable-check registry:',out/'e6_constraint_summary.csv')
