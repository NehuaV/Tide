"""Regression checks for optional source transformations."""
from pathlib import Path
import importlib.util

spec = importlib.util.spec_from_file_location('m2_run', Path('experiments/m2_run.py'))
m2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m2)


def test_unselected_sources_unchanged():
    for name in m2.PATCHES:
        path = m2.ROOT / name
        assert m2.patched_source(path, set()) == path.read_text()


def test_each_patch_produces_valid_python_and_is_selective():
    for flag in ('annotate', 'multigraph', 'label_rule', 'risk_base', 'fba_cycles', 'age_clusters'):
        for name, patches in m2.PATCHES.items():
            path = m2.ROOT / name
            transformed = m2.patched_source(path, {flag})
            compile(transformed, str(path), 'exec')
            assert (transformed != path.read_text()) == any(p[0] == flag for p in patches)


def test_combined_patches_compile():
    flags = {'annotate', 'multigraph', 'label_rule', 'risk_base', 'fba_cycles', 'age_clusters'}
    for name in m2.PATCHES:
        path = m2.ROOT / name
        compile(m2.patched_source(path, flags), str(path), 'exec')


def test_parallel_graph_filters_and_annotation():
    import networkx as nx
    from tide.datastructures.enums import EdgeType
    ns = {'__name__': 'm2_test_main', '__file__': str(m2.ROOT/'main.py')}
    exec(compile(m2.patched_source(m2.ROOT/'main.py', {'multigraph'}), str(m2.ROOT/'main.py'), 'exec'), ns)
    graph = nx.MultiDiGraph()
    graph.add_edge('a','b',edge_type=EdgeType.OWNERSHIP)
    graph.add_edge('a','b',edge_type=EdgeType.TRANSACTION)
    graph.add_edge('a','b',edge_type=EdgeType.TRANSACTION)
    filtered = ns['filter_transactions_only'](graph)
    assert filtered.number_of_edges() == 2
    assert all(d['edge_type'] == EdgeType.TRANSACTION for _,_,d in filtered.edges(data=True))


def test_individual_fixes_actually_change_expected_source():
    """Exercise the option boundaries even if the upstream source moves."""
    for flag, name, needle in [
        ('multigraph', 'tide/graph_generator.py', 'self.graph = nx.MultiDiGraph()'),
        ('label_rule', 'tide/graph_generator.py', 'chain_origins = layering_srcs - layering_dests'),
        ('risk_base', 'tide/entities/business.py', 'self._calculate_base_risk_score(common_attrs, "base_business")'),
        ('fba_cycles', 'tide/patterns/front_business_activity.py', 'tx_params.get("min_deposit_cycles"'),
        ('age_clusters', 'tide/utils/clustering.py', 'getattr(data.get("age_group"), "name"'),
        ('annotate', 'tide/datastructures/attributes.py', 'is_layering: bool = False'),
    ]:
        path=m2.ROOT/name
        assert needle not in m2.patched_source(path, set())
        assert needle in m2.patched_source(path, {flag})


def test_runtime_fraud_labels_and_risk_age_switches():
    """Behavioral comparison in clean interpreters, including shared cash nodes."""
    import subprocess
    import sys
    program = r'''
import importlib.util, sys, datetime
spec=importlib.util.spec_from_file_location('m2_wrapper','experiments/m2_run.py')
w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
fixed=sys.argv[1]=='on'; w.ENABLED.add('annotate')
if fixed:w.ENABLED.update({'label_rule','risk_base','age_clusters'})
sys.meta_path.insert(0,w.PatchFinder())
from tide.graph_generator import GraphGenerator
from tide.datastructures.attributes import TransactionAttributes
from tide.datastructures.enums import TransactionType, AgeGroup, NodeType
from tide.entities.base import Entity
from tide.utils.clustering import evaluate_entity_clustering
G=GraphGenerator({'random_seed':42,'pattern_frequency':{'random':True,'num_illicit_patterns':1}})
G.cash_account_id='cash';G.graph.add_nodes_from(['cash','sender','hop','receiver'])
def tx(layer=False):
 return TransactionAttributes(timestamp=datetime.datetime(2025,1,1),amount=10,transaction_type=TransactionType.TRANSFER,is_fraudulent=True,is_layering=layer)
class Pattern:
 pattern_name='Test'
 def inject_pattern(self,nodes):return [('sender','hop',tx(True)),('hop','receiver',tx()),('receiver','cash',tx())]
G.pattern_manager.patterns={'Test':Pattern()}; assert G.inject_aml_patterns()==3
labels={n:G.graph.nodes[n].get('is_fraudulent',False) for n in ['cash','sender','hop','receiver']}
assert labels==({'cash':False,'sender':True,'hop':False,'receiver':True} if fixed else {'cash':True,'sender':True,'hop':True,'receiver':True}),labels
entity=Entity({'risk_weights':{'base_individual':0.05,'base_business':0.10}})
score=entity._calculate_base_risk_score({},'base_business') if fixed else entity._calculate_base_risk_score({})
assert score == (0.10 if fixed else 0.05)
clusters,_=evaluate_entity_clustering({'node_type':NodeType.INDIVIDUAL,'age_group':AgeGroup.EIGHTEEN_TO_TWENTY_FOUR},0.5)
assert ('high_risk_age_groups' in clusters) == fixed
'''
    for flag in ('off', 'on'):
        subprocess.run([sys.executable, '-c', program, flag], check=True, capture_output=True, text=True)


def test_insertion_anchor_rejects_upstream_drift(tmp_path, monkeypatch):
    import pytest
    path=tmp_path/'tide/datastructures/attributes.py'
    path.parent.mkdir(parents=True)
    original=(m2.ROOT/'tide/datastructures/attributes.py').read_text().splitlines(keepends=True)
    index=next(i for flag,i,old,new in m2.PATCHES['tide/datastructures/attributes.py'] if flag=='annotate')
    original[index-1] = '    unexpected: bool = False\n'
    path.write_text(''.join(original))
    monkeypatch.setattr(m2, 'ROOT', tmp_path)
    with pytest.raises(RuntimeError, match='insertion anchor'):
        m2.patched_source(path, {'annotate'})
