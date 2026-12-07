#!/usr/bin/env python3
"""Plot mean yielded transactions by pattern type for E3 layering settings."""
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path.cwd() / 'notebooks'))
from analysis_utils import setup_slide_style

setup_slide_style()
df=pd.read_csv('outputs/m2/summary/pattern_checks.csv')
names=['m2_e3_off','m2_e3_default','m2_e3_deep']
sub=df[df.run.isin(names)]
if set(sub.run) != set(names):
    raise SystemExit('Run m2_pattern_check.py on E3 off, default, and deep first.')
types=['RepeatedOverseasTransfers','RapidFundMovement','FrontBusinessActivity','UTurnTransactions','SynchronisedTransactions']
labels=['Overseas','Rapid movement','Front business','U-turn','Synchronised']
fig,ax=plt.subplots(figsize=(11,5),constrained_layout=True)
x=np.arange(len(types)); width=.25
for idx,(name,label,color) in enumerate(zip(names,['Off','2–5 hops','4–8 hops'],['#0072B2','#E69F00','#009E73'])):
    vals=sub[sub.run.eq(name)].set_index('pattern_type').reindex(types)['mean_transactions']
    ax.bar(x+(idx-1)*width, vals, width, label=label,color=color)
ax.set_xticks(x,labels); ax.set_ylabel('Mean yielded transactions per instance')
ax.set_title('Layering settings change generated pattern instances')
ax.legend(title='Extra layering')
fig.savefig('plots/m2_layering.pdf')
