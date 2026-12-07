#!/usr/bin/env python3
"""Compare E4 and E4b homophily in separately labelled scale panels."""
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
e4=['m2_e4_low','m2_e4_high']
e4b=[f'm2_e4b_r{r}_ci{c}' for r in (15,40,80) for c in (0,1)]
if not set(e4+e4b).issubset(df.index):
    raise SystemExit('Run m2_metrics.py for both E4 and all six E4b configurations first.')
fig,axes=plt.subplots(2,2,figsize=(13,8),constrained_layout=True)
labels4=['Low','High']
labels4b=[f'{r}%\n{"clustered" if c else "random"}' for r in (15,40,80) for c in (0,1)]
for col,(runs,labels,title) in enumerate([(e4,labels4,'E4: 8,000 individuals'),(e4b,labels4b,'E4b: 2,000 individuals')]):
    sub=df.loc[runs];x=np.arange(len(runs))
    axes[0,col].bar(x,sub['node_fraud_homophily'],color='#0072B2')
    axes[0,col].set_title(title);axes[0,col].set_ylabel('Node-label fraud homophily')
    axes[1,col].bar(x,sub['edge_fraud_homophily'],color='#D55E00')
    axes[1,col].set_ylabel('Edge-label class-1 homophily')
    for row in (0,1): axes[row,col].set_xticks(x,labels)
    axes[1,col].set_xlabel('Configuration' if col==0 else 'High-risk pool ratio / intermediary selection')
fig.suptitle('Homophily by experiment and graph scale',fontsize=16)
fig.text(.5,-.01,'E4 and E4b differ in graph size and configuration; compare settings within each panel.',ha='center',fontsize=10)
fig.savefig('plots/m2_homophily.pdf',bbox_inches='tight')
