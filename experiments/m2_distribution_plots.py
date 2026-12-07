#!/usr/bin/env python3
"""Stream an annotated run and plot active-node degree and transaction amounts.

Large-file pass: user must run from Tide, e.g. .venv/bin/python
experiments/m2_distribution_plots.py m2_e1_li
"""
import argparse
from collections import Counter
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path.cwd()/'notebooks'))
from analysis_utils import setup_slide_style

p=argparse.ArgumentParser(description=__doc__);p.add_argument('run');args=p.parse_args()
if Path(args.run).name != args.run: p.error('run must be a single name')
folder=Path('outputs/m2')/args.run; path=folder/'generated_transactions.csv'
counts=Counter();bins=np.concatenate(([0],np.logspace(-2,9,100),[np.inf])); amounts={False:np.zeros(len(bins)-1,dtype='int64'),True:np.zeros(len(bins)-1,dtype='int64')}
for chunk in pd.read_csv(path,usecols=['src','dest','amount','is_fraudulent','is_layering'],chunksize=250000):
 counts.update(chunk.src.value_counts().to_dict());counts.update(chunk.dest.value_counts().to_dict())
 fraud=chunk.is_fraudulent.astype(str).str.lower().eq('true')
 for label in (False,True):
  vals=pd.to_numeric(chunk.loc[fraud==label,'amount'],errors='coerce').dropna().to_numpy()
  amounts[label]+=np.histogram(vals,bins)[0]
out=Path('outputs/m2/summary');out.mkdir(parents=True,exist_ok=True)
degree=Counter(counts.values());pd.DataFrame([{'degree':k,'active_nodes':v} for k,v in sorted(degree.items())]).to_csv(out/(args.run+'_degree_distribution.csv'),index=False)
pd.DataFrame({'lower':bins[:-1],'upper':bins[1:],'legitimate':amounts[False],'fraud':amounts[True]}).to_csv(out/(args.run+'_amount_histogram.csv'),index=False)
setup_slide_style(); fig,(ax,bx)=plt.subplots(1,2,figsize=(11,4.6),constrained_layout=True)
ax.scatter(list(degree.keys()),list(degree.values()),s=10,color='#0072B2');ax.set_xscale('log');ax.set_yscale('log');ax.set(xlabel='Transaction degree per active node',ylabel='Active nodes',title='Total in + out degree')
centers=np.sqrt(bins[1:-2]*bins[2:-1])
for label,color in [(False,'#0072B2'),(True,'#D55E00')]:
 values=amounts[label][1:-1];total=amounts[label].sum();bx.plot(centers,values/total if total else values,color=color,label='Fraud' if label else 'Legitimate')
bx.set_xscale('log');bx.set(xlabel='Transaction amount (nominal currency units)',ylabel='Share of label transactions per bin',title='Amounts by transaction label');bx.legend()
fig.savefig('plots/m2_'+args.run+'_distributions.pdf')
print(f'Active nodes: {len(counts)}; mean total degree: {sum(counts.values())/len(counts):.6f}' if counts else 'No active nodes')
