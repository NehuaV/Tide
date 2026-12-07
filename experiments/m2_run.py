#!/usr/bin/env python3
"""Run unchanged Tide with explicitly selected in-memory comparison patches.

Patch locations and original lines are checked before execution; a changed upstream
source fails closed. No source file is modified. Run from the Tide repository root.
"""
import argparse
import importlib.abc
import importlib.machinery
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATCHES = {'main.py': [('multigraph',
              234,
              ['    for u, v, attrs in filtered.edges(data=True):\n'],
              ['    for u, v, key, attrs in filtered.edges(keys=True, data=True) if filtered.is_multigraph() else '
               '((u, v, None, attrs) for u, v, attrs in filtered.edges(data=True)):\n']),
             ('multigraph',
              237,
              ['            edges_to_remove.append((u, v))\n'],
              ['            edges_to_remove.append((u, v, key) if filtered.is_multigraph() else (u, v))\n']),
             ('multigraph',
              268,
              ['    for u, v, attrs in filtered.edges(data=True):\n'],
              ['    for u, v, key, attrs in filtered.edges(keys=True, data=True) if filtered.is_multigraph() else '
               '((u, v, None, attrs) for u, v, attrs in filtered.edges(data=True)):\n']),
             ('multigraph',
              270,
              ['            edges_to_remove.append((u, v))\n'],
              ['            edges_to_remove.append((u, v, key) if filtered.is_multigraph() else (u, v))\n'])],
 'tide/datastructures/attributes.py': [('annotate', 64, [], ['    is_layering: bool = False\n'])],
 'tide/entities/base.py': [('risk_base',
                            17,
                            ['    def _calculate_base_risk_score(self, common_attrs: dict[str, Any]) -> float:\n'],
                            ['    def _calculate_base_risk_score(self, common_attrs: dict[str, Any], risk_key: '
                             'str) -> float:\n']),
                           ('risk_base',
                            19,
                            ['        base_risk = self.risk_weights.get("base_risk", 0.05)\n'],
                            ['        base_risk = self.risk_weights.get(risk_key, '
                             'self.risk_weights.get("base_risk", 0.05 if risk_key == "base_individual" else '
                             '0.10))\n'])],
 'tide/entities/individual.py': [('risk_base',
                                  16,
                                  ['        score = self._calculate_base_risk_score(common_attrs)\n'],
                                  ['        score = self._calculate_base_risk_score(common_attrs, '
                                   '"base_individual")\n'])],
 'tide/entities/business.py': [('risk_base',
                                21,
                                ['        score = self._calculate_base_risk_score(common_attrs)\n'],
                                ['        score = self._calculate_base_risk_score(common_attrs, '
                                 '"base_business")\n'])],
 'tide/graph_generator.py': [('multigraph',
                              45,
                              ['        self.graph = nx.DiGraph()\n'],
                              ['        self.graph = nx.MultiDiGraph()\n']),
                             ('label_rule',
                              254,
                              ['            # Mark nodes as fraudulent and update clusters\n',
                               '            fraudulent_nodes = {src for src, _, _ in edges}.union(\n',
                               '                {dest for _, dest, _ in edges})\n'],
                              ['            # Mark nodes as fraudulent and update clusters.\n',
                               '            # Layering intermediaries are every destination of a layering hop\n',
                               '            # (this includes the source of the final, non-layering hop of a\n',
                               '            # layered chain). The origin of a chain is a layering source that\n',
                               "            # is never a layering destination. Label the pattern's core\n",
                               '            # participants and chain origins, never intermediaries or cash.\n',
                               '            layering_srcs = set()\n',
                               '            layering_dests = set()\n',
                               '            core_nodes = set()\n',
                               '            for src, dest, attrs in edges:\n',
                               "                if getattr(attrs, 'is_layering', False):\n",
                               '                    layering_srcs.add(src)\n',
                               '                    layering_dests.add(dest)\n',
                               '                else:\n',
                               '                    core_nodes.update((src, dest))\n',
                               '            chain_origins = layering_srcs - layering_dests\n',
                               '            fraudulent_nodes = ((core_nodes | chain_origins)\n',
                               '                                - layering_dests - {self.cash_account_id})\n']),
                             ('annotate',
                              313,
                              ["                'currency': attrs_dict.get('currency', 'EUR')\n"],
                              ["                'currency': attrs_dict.get('currency', 'EUR'),\n",
                               "                'is_layering': attrs_dict.get('is_layering', False)\n"])],
 'tide/patterns/base.py': [('annotate', 643, [], ['            tx_attrs.is_layering = True\n'])],
 'tide/patterns/front_business_activity.py': [('fba_cycles',
                                               145,
                                               ['        min_deposits = tx_params.get("min_deposits", 5)\n',
                                                '        max_deposits = tx_params.get("max_deposits", 15)\n'],
                                               ['        min_deposits = tx_params.get("min_deposit_cycles", '
                                                'tx_params.get("min_deposits", 5))\n',
                                                '        max_deposits = tx_params.get("max_deposit_cycles", '
                                                'tx_params.get("max_deposits", 15))\n'])],
 'tide/utils/clustering.py': [('age_clusters',
                               22,
                               ['                                   str(data.get("age_group")).upper() in '
                                'HIGH_RISK_AGE_GROUPS),\n'],
                               ['                                   getattr(data.get("age_group"), "name", '
                                'data.get("age_group")) in HIGH_RISK_AGE_GROUPS),\n']),
                              ('age_clusters',
                               44,
                               ['                          str(data.get("age_group")).upper() == '
                                '"EIGHTEEN_TO_TWENTY_FOUR"),\n'],
                               ['                          getattr(data.get("age_group"), "name", '
                                'data.get("age_group")) == "EIGHTEEN_TO_TWENTY_FOUR"),\n']),
                              ('age_clusters',
                               46,
                               ['                          str(data.get("age_group")).upper() == '
                                '"SIXTY_FIVE_PLUS"),\n'],
                               ['                          getattr(data.get("age_group"), "name", '
                                'data.get("age_group")) == "SIXTY_FIVE_PLUS"),\n'])]}


INSERT_ANCHORS = {('tide/datastructures/attributes.py', 64): ('    is_fraudulent: bool = False\n',
                                             '    edge_type: EdgeType = EdgeType.TRANSACTION\n'),
 ('tide/patterns/base.py', 643): ('            )\n', '\n')}


def patched_source(path, enabled):
    lines = path.read_text().splitlines(keepends=True)
    relative = path.relative_to(ROOT).as_posix()
    for flag, index, old, new in reversed(PATCHES.get(relative, [])):
        if flag in enabled:
            if lines[index:index + len(old)] != old:
                raise RuntimeError(f"Upstream source changed: {relative}:{index + 1}")
            if not old and (lines[index - 1], lines[index]) != INSERT_ANCHORS[(relative, index)]:
                raise RuntimeError(f"Upstream insertion anchor changed: {relative}:{index + 1}")
            lines[index:index + len(old)] = new
    return ''.join(lines)


class PatchLoader(importlib.machinery.SourceFileLoader):
    def get_code(self, fullname):
        path = Path(self.path)
        return compile(patched_source(path, ENABLED), str(path), 'exec')


class PatchFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if not fullname.startswith('tide.'):
            return None
        spec = importlib.machinery.PathFinder.find_spec(fullname, path)
        if spec and spec.origin and Path(spec.origin).is_file():
            try:
                rel = Path(spec.origin).relative_to(ROOT).as_posix()
            except ValueError:
                return None
            if rel in PATCHES:
                spec.loader = PatchLoader(fullname, spec.origin)
        return spec


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--fix', action='append', default=[], choices=['multigraph','label_rule','risk_base','fba_cycles','age_clusters','all'])
    parser.add_argument('--no-annotate', action='store_true')
    options, remaining = parser.parse_known_args()
    ENABLED.update(options.fix)
    if 'all' in ENABLED:
        ENABLED.update(('multigraph','label_rule','risk_base','fba_cycles','age_clusters'))
    if not options.no_annotate:
        ENABLED.add('annotate')
    elif 'label_rule' in ENABLED:
        parser.error('--fix label_rule requires annotation')
    sys.path.insert(0, str(ROOT))
    sys.meta_path.insert(0, PatchFinder())
    sys.argv = [str(ROOT / 'main.py'), *remaining]
    main_path = ROOT / 'main.py'
    namespace = {'__name__': '__main__', '__file__': str(main_path), '__package__': None, '__builtins__': __builtins__}
    exec(compile(patched_source(main_path, ENABLED), str(main_path), 'exec'), namespace)


ENABLED = set()
if __name__ == '__main__':
    main()
