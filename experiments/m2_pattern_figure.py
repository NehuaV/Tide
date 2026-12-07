#!/usr/bin/env python3
"""Show five small baseline patterns; role labels are inferred from transaction phases."""
from collections import Counter
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd

import sys
sys.path.insert(0, str(Path.cwd() / 'notebooks'))
from analysis_utils import setup_slide_style
setup_slide_style()
out=Path('plots'); folder=Path('outputs/m2/m2_e1_li')
out.mkdir(exist_ok=True)
patterns=json.loads((folder/'generated_patterns.json').read_text())['patterns']
if any('is_layering' not in t for p in patterns for t in p['transactions']):
 raise ValueError('Missing is_layering annotation in pattern JSON')
nodes=pd.read_csv(folder/'generated_nodes.csv',usecols=['node_id','country_code','node_type']).fillna('')
info=nodes.set_index('node_id').to_dict('index')
types=['RepeatedOverseasTransfers','RapidFundMovement','FrontBusinessActivity','UTurnTransactions','SynchronisedTransactions']
colors={'source/cash':'#7b60a2','core':'#287fb2','layering':'#e2a23c','other':'#73a76b'}
fig,axes=plt.subplots(5,2,figsize=(17,23),constrained_layout=True)
for row,typ in enumerate(types):
 p=min((p for p in patterns if p['pattern_type']==typ),key=lambda p:p['num_transactions']); tx=p['transactions']; g=nx.DiGraph()
 for t in tx: g.add_edge(t['src'],t['dest'],layering=t.get('is_layering',False))
 deps=[t for t in tx if t['transaction_type'].endswith('DEPOSIT')]; wd=[t for t in tx if t['transaction_type'].endswith('WITHDRAWAL')]; transfers=[t for t in tx if t['transaction_type'].endswith('TRANSFER')]
 layering={t['dest'] for t in tx if t.get('is_layering')}; sources={t['src'] for t in deps}; core={t['dest'] for t in deps}|{t['src'] for t in wd};
 if typ=='SynchronisedTransactions' and transfers: core.add(Counter(t['dest'] for t in transfers).most_common(1)[0][0])
 if typ=='UTurnTransactions': sources={tx[0]['src']}; core={tx[-1]['dest']}
 if typ=='RapidFundMovement': sources={t['dest'] for t in wd}; core={t['src'] for t in wd}
 role={n:('source/cash' if n in sources else 'core' if n in core else 'layering' if n in layering else 'other') for n in g}
 # Force layout retains graph structure; role and country labels are restricted to key endpoints.
 columns={'source/cash':0, 'core':1, 'layering':2, 'other':3}
 pos={}
 for role_name,x in columns.items():
  members=sorted(n for n in g if role[n]==role_name)
  for i,n in enumerate(members): pos[n]=(x, (i-(len(members)-1)/2)/max(1,len(members)-1))
 ax=axes[row,0]
 for role_name,c in colors.items():
  ns=[n for n in g if role[n]==role_name]; nx.draw_networkx_nodes(g,pos,nodelist=ns,node_size=55,node_color=c,ax=ax)
 for flag,col in [(False,'#8b949b'),(True,colors['layering'])]:
  es=[(u,v) for u,v,d in g.edges(data=True) if d['layering']==flag]; nx.draw_networkx_edges(g,pos,edgelist=es,edge_color=col,arrows=True,arrowsize=6,width=.8,alpha=.75,ax=ax)
 labels={n:(str(n).replace('account_','a').replace('individual_','i')+(' ['+str(info.get(n,{}).get('country_code',''))+']' if info.get(n,{}).get('country_code') else '')) for n in g if role[n] in ('source/cash','core')}
 nx.draw_networkx_labels(g,pos,labels=labels,font_size=6,ax=ax); ax.set_title(f'{typ}: {len(tx)} transactions'); ax.axis('off')
 phase=[]
 for t in tx:
  if t.get('is_layering'): phase.append('layering')
  elif t['transaction_type'].endswith('DEPOSIT'): phase.append('deposit')
  elif t['transaction_type'].endswith('WITHDRAWAL'): phase.append('withdrawal')
  else: phase.append('transfer')
 phasecolors={'layering':'#e2a23c','deposit':'#7b60a2','withdrawal':'#c25555','transfer':'#287fb2'}
 t=pd.to_datetime([x['timestamp'] for x in tx],format='mixed'); a=axes[row,1]
 for name,col in phasecolors.items():
  indexes=[i for i,x in enumerate(phase) if x==name]
  if indexes: a.scatter(t[indexes],indexes,s=13,c=col,label=name)
 a.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M')); a.tick_params(axis='x',rotation=20,labelsize=7); a.set(ylabel='Transaction (time order)',title='Timeline by phase'); a.grid(alpha=.15); a.legend(loc='best',fontsize=7)
from matplotlib.lines import Line2D
handles=[Line2D([0],[0],marker='o',color='none',markerfacecolor=c,markeredgecolor='none',label=n,markersize=7) for n,c in colors.items()]
fig.legend(handles=handles,loc='lower center',ncol=4,fontsize=10)
fig.suptitle('Five examples: inferred endpoint roles and recorded phases',fontsize=16)
fig.savefig(out/'m2_patterns.pdf')
