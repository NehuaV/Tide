#!/usr/bin/env python3
"""Compare the original E1 LI run and one-at-a-time fixed wrappers."""
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path.cwd()/'notebooks'))
from analysis_utils import setup_slide_style

setup_slide_style()
df=pd.read_csv('outputs/m2/summary/combined_summary.csv').set_index('run')
runs=['m2_e1_li','fixab_multigraph','fixab_label_rule','fixab_risk_base','fixab_fba_cycles','fixab_age_clusters','fixab_all']
if not set(runs).issubset(df.index):
    raise SystemExit('Summarize E1 LI and all six fixab runs with m2_metrics.py first.')
s=df.loc[runs]; names=['Original','Multigraph','Labels','Risk base','FBA cycles','Age clusters','All fixes'];x=np.arange(len(names))
fig,(ax,bx)=plt.subplots(2,1,figsize=(11,8),sharex=True,constrained_layout=True)
ax.bar(x,100*s.illicit_share,color=['#0072B2']+['#D55E00']*6);ax.set_ylabel('Fraud transactions (%)');ax.set_title('Original vs separately applied fixes')
bx.bar(x,100*s.node_fraud_ratio_graph,color=['#0072B2']+['#D55E00']*6);bx.set_ylabel('Fraud-labelled graph nodes (%)');bx.set_xticks(x,names,rotation=20,ha='right')
fig.savefig('plots/m2_fix_ab.pdf')
