import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('m2_metrics', Path('experiments/m2_metrics.py'))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_transaction_denominator_and_background(tmp_path):
    (tmp_path/'config.yaml').write_text('graph_scale:\n  individuals: 2\npattern_frequency:\n  num_illicit_patterns: 1\ntarget_fraud_ratio: 0.25\n')
    (tmp_path/'log.txt').write_text('''Built entity clusters: [('high_risk_score', 1)]
Done injecting AML patterns. Added 2 fraudulent transaction edges.
Graph Summary: 3 nodes, 5 edges
Node-label homophily: edge=0.5, fraud=0.25, fraud_node_ratio=0.5
Edge-label homophily: overall=0.5, class_0=0.5, class_1=0.75
  1.25 real 1.2 user
  123456 maximum resident set size
''')
    p = {'patterns':[{'pattern_type':'Test', 'transactions':[{'is_layering': True}]}]}
    (tmp_path/'generated_patterns.json').write_text(json.dumps(p))
    (tmp_path/'generated_nodes.csv').write_text('node_type,is_fraudulent\nNodeType.ACCOUNT,True\nNodeType.INDIVIDUAL,False\n')
    (tmp_path/'generated_transactions.csv').write_text('is_fraudulent,is_layering\nTrue,True\nFalse,False\nFalse,False\n')
    (tmp_path/'generated_edges.csv').write_text('edge_type\ntransaction\nownership\n')
    row = module.summarize(tmp_path)
    assert row['transactions'] == 3
    assert row['illicit_share'] == 1/3
    assert row['background_budget'] == 6
    assert row['surviving_background'] == 2
    assert row['patterns_Test'] == 1
