#!/usr/bin/env python3
"""Plot E2 transaction fraud share and budget versus surviving background."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
sys.path.insert(0, str(Path.cwd() / 'notebooks'))
from analysis_utils import setup_slide_style

setup_slide_style()
df = pd.read_csv('outputs/m2/summary/combined_summary.csv')
df = df[df['run'].str.startswith('m2_e2_')].copy()
if len(df) != 8:
    raise SystemExit('Analyze all eight E2 runs with m2_metrics.py first.')
fig, (ax, budget) = plt.subplots(1, 2, figsize=(12, 4.8), constrained_layout=True)
for mode, color, label in [('fixed', '#0072B2', 'No target'), ('target', '#D55E00', 'Target 0.05%')]:
    subset = df[df['run'].str.startswith('m2_e2_' + mode + '_')].sort_values('requested_patterns')
    ax.plot(subset['requested_patterns'], 100 * subset['illicit_share'], marker='o', color=color, label=label)
ax.axhline(.05, color='#555555', linestyle='--', linewidth=1, label='Configured target')
ax.set(xlabel='Requested patterns', ylabel='Fraudulent transactions (%)', title='E2: observed transaction share')
ax.legend()
target = df[df['run'].str.startswith('m2_e2_target_')].sort_values('requested_patterns')
budget.plot(target['requested_patterns'], target['background_budget']/1e6, marker='o', color='#0072B2', label='Requested budget')
budget.plot(target['requested_patterns'], target['surviving_background']/1e6, marker='o', color='#D55E00', label='Surviving background')
budget.set(xlabel='Requested patterns', ylabel='Background transactions (millions)', title='Budget versus surviving edges')
budget.legend()
fig.suptitle('Original Tide, 2,000 individuals, seed 42')
fig.savefig('plots/m2_share_vs_patterns.pdf')
