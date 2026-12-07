#!/usr/bin/env python3
"""Summarize completed Member 2 runs. Large CSV passes must be user-run.

Run from Tide: .venv/bin/python experiments/m2_metrics.py m2_e1_li m2_e1_hi
"""
import argparse
import ast
import collections
import hashlib
import json
import re
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path('outputs/m2')


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def summarize(folder):
    cfg = yaml.safe_load((folder / 'config.yaml').read_text())
    log = (folder / 'log.txt').read_text()
    pats = json.loads((folder / 'generated_patterns.json').read_text())['patterns']
    if any('is_layering' not in tx for p in pats for tx in p['transactions']):
        raise ValueError(f'{folder}: pattern JSON lacks is_layering; regenerate with annotation')
    nodes = pd.read_csv(folder / 'generated_nodes.csv', low_memory=False)
    counts = collections.Counter()
    txpath = folder / 'generated_transactions.csv'
    for chunk in pd.read_csv(txpath, usecols=['is_fraudulent', 'is_layering'], chunksize=250000):
        if 'is_layering' not in chunk.columns:
            raise ValueError(f'{folder}: transaction CSV lacks is_layering')
        fraud = chunk['is_fraudulent'].astype(str).str.lower().eq('true')
        counts['fraud'] += int(fraud.sum())
        counts['transactions'] += len(chunk)
    def match(pattern):
        m = re.search(pattern, log)
        if not m:
            raise ValueError(f'{folder}: missing log field {pattern}')
        return m.groups()
    graph_nodes, graph_edges = map(int, match(r'Graph Summary: (\d+) nodes, (\d+) edges'))
    yielded = int(match(r'Added ([\d,]+) fraudulent transaction edges')[0].replace(',', ''))
    node_h, node_ratio = map(float, match(r'Node-label homophily: edge=[\d.]+, fraud=([\d.]+), fraud_node_ratio=([\d.]+)'))
    edge_h = float(match(r'Edge-label homophily: overall=[\d.]+, class_0=[\d.]+, class_1=([\d.]+)')[0])
    elapsed = float(match(r'([\d.]+) real\s+')[0])
    rss = int(match(r'\s+(\d+)\s+maximum resident set size')[0])
    cluster_match = match(r'Built entity clusters: (\[.*\])')[0]
    clusters = dict(ast.literal_eval(cluster_match))
    target = cfg.get('target_fraud_ratio')
    fraud, total = counts['fraud'], counts['transactions']
    budget = int(yielded / target) - yielded if target else None
    result = dict(run=folder.name, individuals=cfg['graph_scale']['individuals'],
                  requested_patterns=cfg['pattern_frequency']['num_illicit_patterns'], injected_patterns=len(pats),
                  graph_nodes=graph_nodes, graph_edges=graph_edges, exported_nodes=len(nodes),
                  accounts=int(nodes['node_type'].astype(str).str.endswith('ACCOUNT').sum()),
                  fraud_nodes=int(nodes['is_fraudulent'].astype(str).str.lower().eq('true').sum()),
                  node_fraud_homophily=node_h, node_fraud_ratio_graph=node_ratio, edge_fraud_homophily=edge_h,
                  transactions=total, fraud_transactions=fraud, legitimate_transactions=total-fraud,
                  illicit_share=fraud/total if total else None, legitimate_per_fraud=(total-fraud)/fraud if fraud else None,
                  yielded_fraud=yielded, fraud_yield_minus_surviving=yielded-fraud,
                  target=target, background_budget=budget, surviving_background=total-fraud,
                  seconds=elapsed, peak_rss_bytes=rss, clusters=json.dumps(clusters, sort_keys=True))
    types = collections.Counter(p['pattern_type'] for p in pats)
    for typ, count in types.items():
        result[f'patterns_{typ}'] = count
        result[f'yielded_edges_{typ}'] = sum(len(p['transactions']) for p in pats if p['pattern_type'] == typ)
    for filename in ('generated_nodes.csv', 'generated_edges.csv', 'generated_transactions.csv', 'generated_patterns.json'):
        result[f'sha256_{filename}'] = digest(folder / filename)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', nargs='+', help='Names under outputs/m2')
    args = parser.parse_args()
    dest = ROOT / 'summary'
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / 'combined_summary.csv'
    rows = []
    for name in args.runs:
        if Path(name).name != name:
            parser.error('run names must be single path components')
        print(f'Processing {name}', flush=True)
        rows.append(summarize(ROOT / name))
    new = pd.DataFrame(rows)
    if path.exists():
        old = pd.read_csv(path)
        new = pd.concat([old[~old['run'].isin(new['run'])], new], ignore_index=True)
    new.to_csv(path, index=False)
    print(f'Saved {path}', flush=True)


if __name__ == '__main__':
    main()
