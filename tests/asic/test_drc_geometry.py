"""Enclosure ports follow the deck's `ENC a b < v ... OVERLAP`: an inner shape partly outside fails.

These tests run KLayout (`klayout -b`), so they skip where KLayout is not installed.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
ASIC = ROOT/'scripts'/'asic'
# Runs inside KLayout: SSC_TEST_CASES = [{name, rules, shapes: [[layer, [x1, y1, x2, y2]], ...]}].
BATCH = '''
import json, os, sys
sys.path.insert(0, os.environ['SSC_TEST_ASIC'])
import pya
from drc_geometry import check
result = {}
for case in json.loads(os.environ['SSC_TEST_CASES']):
    layout = pya.Layout()
    layout.dbu = .001
    top = layout.create_cell('t')
    for layer, box in case['shapes']:
        top.shapes(layout.layer(layer, 0)).insert(pya.DBox(*box))
    rules = check(layout, top, case['rules'])['rules']
    result[case['name']] = {rule: rules[rule]['errors'] for rule in case['rules']}
with open(os.environ['SSC_TEST_OUT'], 'w') as stream:
    json.dump(result, stream)
'''
# (rule, inner layer, outer layers, context shapes); inner is always the box (0, 0, size, size).
ENCLOSURES = [
    ('2.ACT.E2', 11, [2], 2, [[15, [0, 0, 2, 2]], [12, [.5, -1, 1.5, 3]]]),  # PMOS: P+ ACT under POLY1
    ('2.ACT.E3', 11, [2], 2, [[14, [0, 0, 2, 2]]]),  # NTAP: N+ ACT in NWELL without POLY1
    ('7.CONT.E1', 31, [11], 2, []),
    ('7.CONT.E2', 31, [12], 2, []),
    ('7.CONT.E3', 31, [32], 2, []),
    ('13.PAD.E', 37, [32, 34, 36], 80, []),
]


def run_cases(cases, batch=BATCH, timeout=120):
    with tempfile.TemporaryDirectory() as tmp:
        script, out = Path(tmp)/'batch.py', Path(tmp)/'out.json'
        script.write_text(batch, encoding='utf-8')
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen', PYTHONDONTWRITEBYTECODE='1', SSC_TEST_ASIC=str(ASIC),
                   SSC_TEST_CASES=json.dumps(cases), SSC_TEST_OUT=str(out))
        done = subprocess.run(['klayout', '-b', '-r', str(script)], env=env, capture_output=True, text=True,
                              timeout=timeout)
        if done.returncode or not out.is_file():
            raise AssertionError('KLayout batch failed:\n'+done.stdout+done.stderr)
        return json.loads(out.read_text())


@unittest.skipUnless(shutil.which('klayout'), 'KLayout is not installed')
class EnclosureOverlapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = []
        for rule, inner, outers, size, context in ENCLOSURES:
            margin = 3  # far above every enclosure value except 13.PAD.E's 2.5
            inside = [[inner, [0, 0, size, size]]]+context
            for name, box in [('inside', [-margin, -margin, size+margin, size+margin]),
                              # outer covers the left half only: the inner shape crosses its right edge
                              ('partial', [-margin, -margin, size/2, size+margin]),
                              ('outside', [size+5, -margin, 2*size+5, size+margin]),
                              # outer wholly inside the inner shape: no inner edge crosses it
                              ('island', [size/4, size/4, size*3/4, size*3/4])]:
                cases.append(dict(name=rule+'/'+name, rules=[rule],
                                  shapes=inside+[[outer, box] for outer in outers]))
        # 13.PAD.E with a 20 um hole in every metal under the PAD (C9 0449: Calibre 0).
        ring = [[-3.5, -3.5, 83.5, 30], [-3.5, 50, 83.5, 83.5], [-3.5, 30, 30, 50], [50, 30, 83.5, 50]]
        cases.append(dict(name='13.PAD.E/hole', rules=['13.PAD.E'],
                          shapes=[[37, [0, 0, 80, 80]]]+[[m, box] for m in (32, 34, 36) for box in ring]))
        # 0023-AOI22X1-v3 of the 2026-11-28 C2 corpus, reduced: one 0.6 um contact with 0.5 um ACT and
        # 0.6 um MET1 enclosure shifted right by 0.8 um. Calibre fired 7.CONT.E1 and 7.CONT.E3 (2 each);
        # KLayout before the OVERLAP fix fired neither.
        act, met1 = [11, [0, 0, 2.6, 1.6]], [32, [.9, -.1, 2.7, 1.7]]
        for name, x in [('c2-0023-original', 1.5), ('c2-0023-shifted', 2.3)]:
            cases.append(dict(name=name, rules=['7.CONT.E1', '7.CONT.E3'],
                              shapes=[act, met1, [31, [x, .5, x+.6, 1.1]]]))
        cls.result = run_cases(cases)

    def errors(self, name, rule):
        return self.result[name][rule]

    def test_inner_fully_inside_with_margin_passes(self):
        for rule, *_ in ENCLOSURES:
            with self.subTest(rule=rule):
                self.assertEqual(self.errors(rule+'/inside', rule), 0)

    def test_inner_partly_outside_fails(self):
        for rule, *_ in ENCLOSURES:
            with self.subTest(rule=rule):
                self.assertGreater(self.errors(rule+'/partial', rule), 0)

    def test_inner_without_overlap_is_not_measured(self):
        for rule, *_ in ENCLOSURES:
            with self.subTest(rule=rule):
                self.assertEqual(self.errors(rule+'/outside', rule), 0)

    def test_outer_wholly_inside_inner_is_not_overlap(self):
        # Calibre C9 0439-0449: only 2.ACT.E3 fires, because NTAP is clipped to the NWELL
        # island and every NTAP edge lies on an NWELL edge (distance 0).
        for rule, *_ in ENCLOSURES:
            with self.subTest(rule=rule):
                if rule == '2.ACT.E3':
                    self.assertGreater(self.errors(rule+'/island', rule), 0)
                else:
                    self.assertEqual(self.errors(rule+'/island', rule), 0)
        self.assertEqual(self.errors('13.PAD.E/hole', '13.PAD.E'), 0)

    def test_reduced_c2_case_matches_calibre(self):
        self.assertEqual(self.result['c2-0023-original'], {'7.CONT.E1': 0, '7.CONT.E3': 0})
        shifted = self.result['c2-0023-shifted']
        self.assertGreater(shifted['7.CONT.E1'], 0)
        self.assertGreater(shifted['7.CONT.E3'], 0)


# Runs inside KLayout: one MET1 box per case at the given dbu; records errors of the listed rules or the
# ValueError text (SSC_TEST_CASES = [{name, dbu, rules, shapes}]).
DBU_BATCH = '''
import json, os, sys
sys.path.insert(0, os.environ['SSC_TEST_ASIC'])
import pya
from drc_geometry import check
result = {}
for case in json.loads(os.environ['SSC_TEST_CASES']):
    layout = pya.Layout()
    layout.dbu = case['dbu']
    top = layout.create_cell('t')
    for layer, box in case['shapes']:
        top.shapes(layout.layer(layer, 0)).insert(pya.DBox(*box))
    try:
        rules = check(layout, top, case['rules'])['rules']
        result[case['name']] = {rule: rules[rule]['errors'] for rule in case['rules']}
    except ValueError as error:
        result[case['name']] = {'error': str(error)}
with open(os.environ['SSC_TEST_OUT'], 'w') as stream:
    json.dump(result, stream)
'''


@unittest.skipUnless(shutil.which('klayout'), 'KLayout is not installed')
class WidthClassTests(unittest.TestCase):
    """Deck `WITH WIDTH MET1 >= 10` (SPEC 0021): 10.00 um is wide, 9.99 um narrow; coarse dbu fails closed."""

    @classmethod
    def setUpClass(cls):
        cases = []
        for dbu in (.001, .0005, .01):
            for width in (9.99, 10.0):
                # a second wire 0.79 um away: S1 (narrow, 0.8) fires only for 9.99, S2 (wide, 1.0) only for 10.00
                cases.append(dict(name=f'{dbu}/{width}', dbu=dbu, rules=['8.MET1.S1', '8.MET1.S2'],
                                  shapes=[[32, [0, 0, width, 40]], [32, [width+.79, 0, width+2.79, 40]]]))
        cls.result = run_cases(cases, DBU_BATCH)

    def test_width_boundary(self):
        for dbu in ('0.001', '0.0005'):
            with self.subTest(dbu=dbu):
                self.assertGreater(self.result[dbu+'/9.99']['8.MET1.S1'], 0)
                self.assertEqual(self.result[dbu+'/9.99']['8.MET1.S2'], 0)
                self.assertEqual(self.result[dbu+'/10.0']['8.MET1.S1'], 0)
                self.assertGreater(self.result[dbu+'/10.0']['8.MET1.S2'], 0)

    def test_one_dbu_per_grid_step_is_refused(self):
        # 0.01 um dbu cannot place a sizing threshold between 9.99 and 10.00: no verdict, an input error.
        for width in ('9.99', '10.0'):
            with self.subTest(width=width):
                self.assertIn('WITH WIDTH threshold', self.result['0.01/'+width].get('error', ''))


# Runs inside KLayout: shapes are [layer, datatype, box] or [layer, datatype, 'text']; records errors or
# the ValueError text.
INPUT_BATCH = '''
import json, os, sys
sys.path.insert(0, os.environ['SSC_TEST_ASIC'])
import pya
from drc_geometry import check
result = {}
for case in json.loads(os.environ['SSC_TEST_CASES']):
    layout = pya.Layout()
    layout.dbu = .001
    top = layout.create_cell('t')
    for layer, datatype, shape in case['shapes']:
        shapes = top.shapes(layout.layer(layer, datatype))
        if shape == 'text':
            shapes.insert(pya.DText('VDD', pya.DTrans(1, 1)))
        else:
            shapes.insert(pya.DBox(*shape))
    try:
        rules = check(layout, top, case['rules'])['rules']
        result[case['name']] = {rule: rules[rule]['errors'] for rule in case['rules']}
    except ValueError as error:
        result[case['name']] = {'error': str(error)}
with open(os.environ['SSC_TEST_OUT'], 'w') as stream:
    json.dump(result, stream)
'''


@unittest.skipUnless(shutil.which('klayout'), 'KLayout is not installed')
class InputErrorTests(unittest.TestCase):
    """Fail closed (SPEC 0021, the antenna review's lessons): no verdict from input the port cannot read."""

    @classmethod
    def setUpClass(cls):
        violating = [[32, 0, [0, 0, 2, 40]], [32, 0, [2.79, 0, 4.79, 40]]]  # 8.MET1.S1 at 0.79
        cls.result = run_cases([
            dict(name='plain', rules=['8.MET1.S1'], shapes=violating),
            # the second wire on 32/1: the deck sees the violation, datatype 0 alone would not
            dict(name='datatype-1', rules=['8.MET1.S1'], shapes=[violating[0], [32, 1, [2.79, 0, 4.79, 40]]]),
            dict(name='label-on-datatype-1', rules=['8.MET1.S1'], shapes=violating+[[32, 1, 'text']]),
            dict(name='no-deck-layer', rules=['8.MET1.S1'], shapes=[[235, 0, [0, 0, 10, 10]]]),
        ], INPUT_BATCH)

    def test_plain_case_is_judged(self):
        self.assertGreater(self.result['plain']['8.MET1.S1'], 0)

    def test_other_datatype_on_a_deck_layer_is_an_input_error(self):
        self.assertIn('shapes on 32/1', self.result['datatype-1'].get('error', ''))

    def test_text_label_on_another_datatype_is_not_geometry(self):
        self.assertEqual(self.result['label-on-datatype-1'], self.result['plain'])

    def test_no_shape_on_any_deck_layer_is_an_input_error(self):
        self.assertIn('no polygon on any deck layer', self.result['no-deck-layer'].get('error', ''))


# Runs inside KLayout: cases in the drc_cases.py format (name added); each is judged with flags='error' and
# flags='report' (SPEC 0023). Records the input flag counts, the rule errors, or the ValueError text.
FLAG_BATCH = '''
import json, os, sys
sys.path.insert(0, os.environ['SSC_TEST_ASIC'])
import pya
from drc_geometry import check
result = {}
for case in json.loads(os.environ['SSC_TEST_CASES']):
    layout = pya.Layout()
    layout.dbu = case['dbu']
    top = layout.create_cell('fixture')
    cell = layout.create_cell('leaf') if case['hierarchy'] else top
    for layer, shape in case['shapes']:
        shapes = cell.shapes(layout.layer(layer, 0))
        if isinstance(shape, dict):  # a GDS PATH element (C10 0104/0105), as drc_fixture_test.py writes it
            shapes.insert(pya.DPath([pya.DPoint(*p) for p in shape['path']], shape['width']))
        elif isinstance(shape[0], list):
            shapes.insert(pya.DPolygon([pya.DPoint(*p) for p in shape]))
        else:
            shapes.insert(pya.DBox(*shape))
    if case['hierarchy']:
        middle = layout.create_cell('middle')
        middle.insert(pya.DCellInstArray(cell.cell_index(), pya.DCplxTrans(1, 90, True, 30, 40)))
        top.insert(pya.DCellInstArray(middle.cell_index(), pya.DTrans()))
    record = {}
    for mode in ('error', 'report'):
        try:
            run = check(layout, top, case['rules'], flags=mode)
            record[mode] = {'flags': {k: v['count'] for k, v in run['input_flags'].items()},
                            'rules': {rule: run['rules'][rule]['errors'] for rule in case['rules']}}
        except ValueError as error:
            record[mode] = {'error': str(error)}
    result[case['name']] = record
with open(os.environ['SSC_TEST_OUT'], 'w') as stream:
    json.dump(result, stream)
'''


def plain(name, shapes, rules=('8.MET1.W',)):
    return dict(name=name, rules=list(rules), shapes=shapes, dbu=.001, hierarchy=False)


@unittest.skipUnless(shutil.which('klayout'), 'KLayout is not installed')
class GlobalFlagTests(unittest.TestCase):
    """The deck's FLAG NONSIMPLE/ACUTE/OFFGRID are input checks (SPEC 0023): KLayout gives no verdict where
    Calibre refuses the input or warns, and judges where Calibre neither refuses nor warns."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ASIC))
        import drc_cases_pending
        import reliability
        from drc_cases import cases
        from drc_ports import PORTS
        golden = ROOT/'verification'/'reliability'/'golden'
        by_key = {}
        for name in ('drc-unported-20261128', 'drc-unported-20261128b'):
            pending = json.loads((golden/name/'golden.json').read_text(encoding='utf-8'))
            by_key.update({(e['group'], e['gds']): e for e in pending['fixtures']})
        moved = json.loads((golden/'drc-fixtures-20261128e'/'golden.json').read_text(encoding='utf-8'))
        by_hash = {e['case_sha256']: e for e in moved['fixtures']}
        # C1a 0216-0228: SKEW (moved to drc_cases.py), ACUTE and NONSIMPLE (pending). C10: OFFGRID, ACUTE and
        # NONSIMPLE (pending; two of them GDS PATH elements). Calibre's verdict on the flags is the RUNTIME
        # WARNINGS of the .rep (`runtime_warnings`) or the input refusal. The OFFGRID_* ports run too: a port that
        # reports a vertex takes the place of the flag (drc_geometry.drawn_flags).
        cls.offgrid_ports = sorted(rule for rule, spec in PORTS.items() if spec['kind'] == 'grid')
        cls.fixtures, run = {}, []
        for record in drc_cases_pending.records():
            if record['case']['rule'] in ('ACUTE', 'NONSIMPLE', 'OFFGRID'):
                name = record['group']+'/'+record['gds']
                cls.fixtures[name] = by_key[(record['group'], record['gds'])]
                run.append(dict(record['case'], name=name, rules=['8.MET1.W']+cls.offgrid_ports))
        for index, case in enumerate(cases()):
            if case['rule'] == 'SKEW':
                name = reliability.fixture_name(index, case)
                cls.fixtures[name] = by_hash[reliability.case_sha256(case)]
                run.append(dict(case, name=name, rules=['SKEW']))
        off = [.005, 0, 2.005, 2]
        run += [
            plain('offgrid-PHRI', [[21, off], [32, [0, 0, 4, 4]]]),
            plain('offgrid-NODRC', [[58, off], [32, [0, 0, 4, 4]]]),
            plain('offgrid-MET1', [[32, off]], ['OFFGRID_MET1']),
            # the OFFGRID_MET1 port reads MET1 minus NODRC; Calibre's flag still warns on the drawn vertex
            plain('offgrid-MET1-under-NODRC', [[32, off], [58, [-1, -1, 3, 3]]], ['OFFGRID_MET1']),
            # OFFGRID_PWELL reads PWELL with the substrate merged in: a drawn off-grid PWELL vertex inside it vanishes
            plain('offgrid-PWELL-in-substrate', [[3, off], [32, [-5, -5, -4, -4]], [32, [8, 8, 9, 9]]], ['OFFGRID_PWELL']),
            # Calibre reads no FVTN (16): no rule uses it (OFFGRID_FVTN checks FVTP), so no flag either
            plain('offgrid-FVTN', [[16, off], [32, [0, 0, 4, 4]]]),
            # one outline overlapping itself the same way round: Calibre warns `Non-simple boundary` and
            # judges the merged shape (14 GDS of golden/drc-mutations-20261128)
            plain('same-way-overlap', [[32, [[0, 0], [10, 0], [10, 10], [4, 10], [4, 2], [6, 2], [6, 12], [0, 12]]]]),
        ]
        cls.result = run_cases(run, FLAG_BATCH)

    def test_fixtures_follow_calibre(self):
        self.assertEqual(len(self.fixtures), 28)  # C1a 13 (SKEW 6, ACUTE 3, NONSIMPLE 4) + C10 15
        for name, entry in self.fixtures.items():
            with self.subTest(fixture=name):
                got, warnings = self.result[name], ' '.join(entry.get('runtime_warnings') or [])
                if entry['calibre'] == 'refused':
                    self.assertTrue(entry['refused_reason'].startswith('Non-orientable boundary'))
                    for mode in ('error', 'report'):
                        self.assertIn('self-crossing polygon', got[mode].get('error', ''))
                    continue
                report = got['report']
                # same-way overlap (C10 0085/0106: `Non-simple boundary` warning) is judged, as Calibre judged it
                self.assertEqual(report['flags']['NONSIMPLE'], 0)
                # the tip of a V notch is ACUTE too (C10 0103)
                self.assertEqual(report['flags']['ACUTE'] > 0, 'ACUTE angle' in warnings)
                offgrid = report['flags']['OFFGRID'] + sum(report['rules'].get(rule, 0) for rule in self.offgrid_ports)
                self.assertEqual(offgrid > 0, 'OFFGRID vertex' in warnings)
                if report['flags']['ACUTE'] or report['flags']['OFFGRID']:
                    self.assertIn('FLAG ACUTE / OFFGRID', got['error'].get('error', ''))
                else:
                    self.assertNotIn('error', got['error'])
                if entry['rule'] == 'SKEW':  # judged in report mode, as Calibre judged it next to its warning
                    self.assertEqual(got['report']['rules']['SKEW'] > 0, entry['calibre'] == 'fired')

    def test_offgrid_vertex_no_port_reports_is_an_input_error(self):
        for name in ('offgrid-PHRI', 'offgrid-NODRC', 'offgrid-MET1-under-NODRC', 'offgrid-PWELL-in-substrate'):
            with self.subTest(name=name):
                self.assertIn('FLAG ACUTE / OFFGRID', self.result[name]['error'].get('error', ''))
                self.assertGreater(self.result[name]['report']['flags']['OFFGRID'], 0)
        self.assertEqual(self.result['offgrid-MET1-under-NODRC']['report']['rules']['OFFGRID_MET1'], 0)
        self.assertEqual(self.result['offgrid-PWELL-in-substrate']['report']['rules']['OFFGRID_PWELL'], 0)

    def test_offgrid_vertex_a_port_reports_stays_a_rule_violation(self):
        got = self.result['offgrid-MET1']['error']
        self.assertGreater(got['rules']['OFFGRID_MET1'], 0)
        self.assertEqual(got['flags']['OFFGRID'], 0)

    def test_layer_calibre_does_not_read_is_not_flagged(self):
        self.assertEqual(self.result['offgrid-FVTN']['error']['flags'], {'NONSIMPLE': 0, 'ACUTE': 0, 'OFFGRID': 0})

    def test_same_way_overlap_is_judged(self):
        got = self.result['same-way-overlap']['error']
        self.assertEqual(got['flags'], {'NONSIMPLE': 0, 'ACUTE': 0, 'OFFGRID': 0})


# Runs inside KLayout: writes the case as a GDS (SSC_TEST_GDS), then calls check() with no `flags` argument,
# the way drc_geometry.main() does for drc.py, drc_audit.py and check-mutations.
DEFAULT_BATCH = '''
import json, os, sys
sys.path.insert(0, os.environ['SSC_TEST_ASIC'])
import pya
from drc_geometry import check
result = {}
for case in json.loads(os.environ['SSC_TEST_CASES']):
    layout = pya.Layout()
    layout.dbu = .001
    top = layout.create_cell('t')
    for layer, points in case['shapes']:
        top.shapes(layout.layer(layer, 0)).insert(pya.DPolygon([pya.DPoint(*p) for p in points]))
    layout.write(os.environ['SSC_TEST_GDS'])
    try:
        rules = check(layout, top, case['rules'])['rules']
        result[case['name']] = {rule: rules[rule]['errors'] for rule in case['rules']}
    except ValueError as error:
        result[case['name']] = {'error': str(error)}
with open(os.environ['SSC_TEST_OUT'], 'w') as stream:
    json.dump(result, stream)
'''


@unittest.skipUnless(shutil.which('klayout'), 'KLayout is not installed')
class DefaultModeTests(unittest.TestCase):
    """Review I-1 (SPEC 0023): the default of check() is the gate's mode. A right triangle (two 45 degree
    corners, like C1a 0222) must be an input error when check() is called without `flags` and when drc.py
    runs the expanded profile; if the default became 'report', both tests fail."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.gds = Path(cls.tmp.name)/'acute.gds'
        cases = [dict(name='acute', rules=['8.MET1.W'], shapes=[[32, [[0, 0], [4, 0], [0, 4]]]])]
        os.environ['SSC_TEST_GDS'] = str(cls.gds)
        try:
            cls.result = run_cases(cases, DEFAULT_BATCH)
        finally:
            del os.environ['SSC_TEST_GDS']

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_check_without_flags_refuses_an_acute_input(self):
        self.assertIn('FLAG ACUTE', self.result['acute'].get('error', ''))

    def test_drc_py_writes_no_verdict_for_an_acute_input(self):
        out = Path(self.tmp.name)/'geometry.json'
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen', PYTHONDONTWRITEBYTECODE='1', SSC_DRC_PROFILE='expanded',
                   SSC_GDS=str(self.gds), SSC_TOP='t', SSC_DRC_OUT=str(out))
        done = subprocess.run(['klayout', '-b', '-r', str(ASIC/'drc.py')], env=env, capture_output=True, text=True,
                              timeout=120)
        self.assertNotEqual(done.returncode, 0)
        self.assertFalse(out.exists())
        self.assertIn('FLAG ACUTE', done.stdout+done.stderr)


# Runs inside KLayout: every drc_cases.py fixture of the listed rules, placed in a child cell under each of
# the 8 rotations/reflections; records [rule, label, rotation, mirror, fired, fail].
ORIENTATION_BATCH = '''
import json, os, sys
sys.path.insert(0, os.environ['SSC_TEST_ASIC'])
import pya
from drc_cases import cases
from drc_geometry import check
rules = set(json.loads(os.environ['SSC_TEST_CASES']))
result = []
for case in json.loads(json.dumps(cases())):
    if case['rule'] not in rules:
        continue
    for rotation in (0, 90, 180, 270):
        for mirror in (False, True):
            layout = pya.Layout()
            layout.dbu = case['dbu']
            top, leaf = layout.create_cell('t'), layout.create_cell('leaf')
            for layer, shape in case['shapes']:
                shapes = leaf.shapes(layout.layer(layer, 0))
                if isinstance(shape[0], list):
                    shapes.insert(pya.DPolygon([pya.DPoint(*p) for p in shape]))
                else:
                    shapes.insert(pya.DBox(*shape))
            top.insert(pya.DCellInstArray(leaf.cell_index(), pya.DCplxTrans(1, rotation, mirror, 12.34, -5.67)))
            # flags='report': C10 0092-0094 have 45-degree (ACUTE) corners; Calibre warned and judged them
            try:
                errors = check(layout, top, [case['rule']], flags='report')['rules'][case['rule']]['errors'] > 0
            except ValueError:
                errors = 'input error'
            result.append([case['rule'], case['label'], rotation, mirror, errors, case['fail']])
with open(os.environ['SSC_TEST_OUT'], 'w') as stream:
    json.dump(result, stream)
'''
# DRC deck batch 3 (SPEC 0021): rules built on edges (LENGTH, COIN/INSIDE/EXPAND EDGE, edge enclosure) and the
# rest of the batch. Their Calibre fixtures carry one rotated+mirrored child each; this runs all 8.
BATCH3_RULES = ['2.ACT.W2', '2.ACT.E1', '2.ACT.bad1', '2.ACT.bad2', '2.ACT.bad3', '3.PL1.W2', '3.PL1.S1', '3.PL1.S2',
                '3.PL1.S3', '3.PL1.S4', '3.PL1.O', '5.NSD.E', '5.NSD.bad1', '6.PSD.E', '6.PSD.bad1', '7.CONT.S3',
                '7.CONT.S4', '7.CONT.S6', '7.CONT.S7', '7.CONT.S8', '7.CONT.E4']


@unittest.skipUnless(shutil.which('klayout'), 'KLayout is not installed')
class OrientationTests(unittest.TestCase):
    """Edge results keep their verdict under every cell rotation and reflection (SPEC 0021 batch 3)."""

    @classmethod
    def setUpClass(cls):
        cls.result = run_cases(BATCH3_RULES, ORIENTATION_BATCH)

    def test_every_orientation_gives_the_calibre_verdict(self):
        self.assertEqual(len(self.result), (142+33)*8)  # C1a moved fixtures + C10 fixtures
        self.assertEqual({row[0] for row in self.result}, set(BATCH3_RULES))
        wrong = [row[:4] for row in self.result if row[4] != row[5]]
        self.assertEqual(wrong, [])


# Runs inside KLayout: shapes are [layer, box] or [layer, [[x, y], ...]] at dbu 0.001; records errors and
# first marker boxes of the listed rules.
SHAPE_BATCH = '''
import json, os, sys
sys.path.insert(0, os.environ['SSC_TEST_ASIC'])
import pya
from drc_geometry import check
result = {}
for case in json.loads(os.environ['SSC_TEST_CASES']):
    layout = pya.Layout()
    layout.dbu = .001
    top = layout.create_cell('t')
    for layer, shape in case['shapes']:
        shapes = top.shapes(layout.layer(layer, 0))
        if isinstance(shape[0], list):
            shapes.insert(pya.DPolygon([pya.DPoint(*p) for p in shape]))
        else:
            shapes.insert(pya.DBox(*shape))
    rules = check(layout, top, case['rules'], flags='report')['rules']  # 45-degree shapes are ACUTE
    result[case['name']] = {rule: [rules[rule]['errors'], rules[rule]['first_boxes_um']] for rule in case['rules']}
with open(os.environ['SSC_TEST_OUT'], 'w') as stream:
    json.dump(result, stream)
'''


@unittest.skipUnless(shutil.which('klayout'), 'KLayout is not installed')
class Batch3ReviewTests(unittest.TestCase):
    """Batch 3 review (2026-11-28): shapes the C1a fixtures do not cover, kept as regression cases."""

    @classmethod
    def setUpClass(cls):
        tap = [[11, [-10, -10, -8, -8]], [15, [-10.5, -10.5, -7.5, -7.5]]]
        # 3.PL1.W2: poly with a vertical left side and a 45-degree right side; below y=26.51 the vertical side
        # lies on the ACT edge, so it is not an A edge. The deck leaves the gate area no projecting pair spans.
        poly45 = [[20.41, 17.15], [21.71, 17.15], [72.94, 68.38], [72.94, 95.73], [20.41, 95.73]]
        acts45 = [[20.41, 26.51, 157.94, 41.39], [18.72, 32.21, 62.73, 59.01]]
        cls.result = run_cases([
            # EXT POLY1 < 0.6 SINGULAR: two field POLY1 bars touching at one vertex
            dict(name='s1-corner-touch', rules=['3.PL1.S1'],
                 shapes=tap+[[12, [0, 0, .6, 5]], [12, [.6, 5, 1.2, 10]]]),
            dict(name='s1-apart', rules=['3.PL1.S1'],
                 shapes=tap+[[12, [0, 0, .6, 5]], [12, [1.2, 5, 1.8, 10]]]),
            dict(name='w2-45-degree', rules=['3.PL1.W2'],
                 shapes=[[12, poly45]]+[[11, a] for a in acts45]+[[14, [16.72, 15.15, 159.94, 97.73]]]),
            # NSD|PSD boundary on the NWELL edge under one poly: NGATE abuts PGATE; the contact sits on the
            # PGATE 0.3 from the NGATE. Deck: NGATE and PGATE are measured apart, so NGATE fires.
            dict(name='s3-abutting-gates', rules=['7.CONT.S3'],
                 shapes=[[11, [0, 0, 10, 4]], [14, [-1, -1, 5, 5]], [15, [5, -1, 11, 5]], [2, [5, -3, 14, 7]],
                         [12, [-1, 1.5, 11, 2.5]], [31, [5.3, 1.7, 5.9, 2.3]], [32, [4.7, 1.1, 6.5, 2.9]]]),
        ], SHAPE_BATCH)

    def test_singular_corner_touch_is_a_space_violation(self):
        # C1b corner-touch-singular: Calibre fires on the same EXT ... SINGULAR; the zero-area pair must stay.
        self.assertGreater(self.result['s1-corner-touch']['3.PL1.S1'][0], 0)
        self.assertEqual(self.result['s1-apart']['3.PL1.S1'][0], 0)

    def test_gate_length_keeps_the_uncovered_45_degree_part(self):
        # `gate NOT B` with B from pairs of A edges inside one POLY1-over-ACT polygon (SPEC 0021 batch 3) leaves
        # the corner (20.41,26.51)-(31.07,32.21) uncovered: the vertical side below y=32.21 is on the ACT edge,
        # so no A edge faces the 45-degree side there. A shortcut that covered it (review I-2) hid it. Calibre
        # has not judged this shape; the value guards the KLayout model.
        errors, boxes = self.result['w2-45-degree']['3.PL1.W2']
        self.assertGreater(errors, 0)
        self.assertIn([20.41, 26.51, 31.07, 32.21], boxes)

    def test_ngate_and_pgate_are_measured_apart(self):
        self.assertGreater(self.result['s3-abutting-gates']['7.CONT.S3'][0], 0)



# Runs inside KLayout: shapes are [layer, box] or [layer, ['text', x, y]] (a label) at dbu 0.001; records the
# rule errors or the ValueError text.
BATCH2_BATCH = '''
import json, os, sys
sys.path.insert(0, os.environ['SSC_TEST_ASIC'])
import pya
from drc_geometry import check
result = {}
for case in json.loads(os.environ['SSC_TEST_CASES']):
    layout = pya.Layout()
    layout.dbu = .001
    top = layout.create_cell('t')
    for layer, shape in case['shapes']:
        if shape[0] == 'text':
            top.shapes(layout.layer(layer, 0)).insert(pya.DText('VDD', pya.DTrans(shape[1], shape[2])))
        else:
            top.shapes(layout.layer(layer, 0)).insert(pya.DBox(*shape))
    try:
        rules = check(layout, top, case['rules'])['rules']
        result[case['name']] = {rule: rules[rule]['errors'] for rule in case['rules']}
    except ValueError as error:
        result[case['name']] = {'error': str(error)}
with open(os.environ['SSC_TEST_OUT'], 'w') as stream:
    json.dump(result, stream)
'''
# DRC deck batch 2 (SPEC 0021): well, tap and poly-antenna rules.
BATCH2_RULES = ['1.NWL.S.1', '1.NWL.S.2', '1.NWL.bad2', '1.PWL.bad1', '1.PWL.bad2', '2.ACT.E4', '2.ACT.E5', '3.PL1.ANT']


def ntap(x, y, metal=True):
    """Contacted N+ tap 1.6 um square at (x, y); MET1 over the contact unless metal=False."""
    shapes = [[11, [x, y, x+1.6, y+1.6]], [14, [x-.5, y-.5, x+2.1, y+2.1]], [31, [x+.5, y+.5, x+1.1, y+1.1]]]
    return shapes+([[32, [x-.1, y-.1, x+1.7, y+1.7]]] if metal else [])


@unittest.skipUnless(shutil.which('klayout'), 'KLayout is not installed')
class Batch2Tests(unittest.TestCase):
    """Batch 2: every Calibre fixture under 8 orientations, the EXTENT of the read layers, the inputs C15 judged,
    and the inputs no Calibre result covers (input errors, not verdicts)."""

    @classmethod
    def setUpClass(cls):
        cls.orientations = run_cases(BATCH2_RULES, ORIENTATION_BATCH)
        ptap = [[11, [-4, 0, -2.4, 1.6]], [15, [-4.5, -.5, -1.9, 2.1]], [31, [-3.5, .5, -2.9, 1.1]],
                [32, [-4.1, -.1, -2.3, 1.7]]]
        nmos = [[11, [0, 0, 4.5, 2]], [14, [-.5, -.5, 5, 2.5]], [12, [2, -.5, 2.5, 2.5]]]
        wells = [[2, [0, 10, 6, 18]], [2, [8, 10, 14, 18]]]  # two NWELLs 2 um apart
        cls.result = run_cases([
            # EXTENT: a label far away does not widen the substrate (top.bbox() did), a CHIPBOUNDARY box does
            dict(name='extent-plain', rules=['2.ACT.E4'], shapes=ptap+nmos),
            dict(name='extent-far-label', rules=['2.ACT.E4'], shapes=ptap+nmos+[[32, ['text', 60, 60]]]),
            dict(name='extent-frame', rules=['2.ACT.E4'], shapes=ptap+nmos+[[0, [-20, -20, 30, 30]]]),
            # two NWELL pieces that meet at one vertex, unstrapped taps: two nets 0 apart (C15 0016)
            dict(name='nwell-vertex', rules=['1.NWL.S.1', '1.NWL.S.2'],
                 shapes=ptap+[[2, [0, 10, 6, 18]], [2, [6, 18, 12, 26]]]+ntap(2, 12)+ntap(8, 20)),
            # one NWELL holding contacted taps of two nets, another NWELL 2 um away on a third net: S.2 in
            # every reading
            dict(name='sconnect-third-net', rules=['1.NWL.S.2'],
                 shapes=ptap+[[2, [0, 10, 6, 30]], [2, [8, 10, 14, 30]]]+ntap(2, 12)+ntap(2, 26)+ntap(10, 12)),
            # the same, the neighbour strapped to the upper tap (C15 0018 had it on the lower one)
            dict(name='sconnect-upper-tap', rules=['1.NWL.S.2'],
                 shapes=ptap+[[2, [0, 10, 6, 30]], [2, [8, 10, 14, 30]]]+ntap(2, 12)+ntap(2, 26)+ntap(10, 26)
                 + [[32, [1.9, 25.9, 11.7, 27.7]]]),
            # lowest tap and leftmost tap on different nets
            dict(name='sconnect-low-left', rules=['1.NWL.S.2'],
                 shapes=ptap+[[2, [0, 10, 20, 18]], [2, [22, 10, 28, 18]]]+ntap(10, 12)+ntap(2, 13)+ntap(24, 12)),
            dict(name='two-wells', rules=['1.NWL.S.2'], shapes=ptap+wells+ntap(2, 12)+ntap(10, 12)),
            # the tap contact only abuts the N+ tap: it does not join (C15 0019), so the right NWELL is untapped
            dict(name='contact-abuts-tap', rules=['1.NWL.S.2'],
                 shapes=ptap+wells+ntap(2, 12)+[[11, [10, 12, 11.6, 13.6]], [14, [9.5, 11.5, 12.1, 14.1]],
                                                [31, [11.6, 12.5, 12.2, 13.1]], [32, [11.5, 12.4, 12.3, 13.2]]]),
            # the tap contact meets the N+ tap at one vertex: no Calibre result
            dict(name='contact-vertex-tap', rules=['1.NWL.S.2'],
                 shapes=ptap+wells+ntap(2, 12)+[[11, [10, 12, 11.6, 13.6]], [14, [9.5, 11.5, 12.1, 14.1]],
                                                [31, [11.6, 13.6, 12.2, 14.2]], [32, [11.5, 12.4, 12.3, 14.3]]]),
            # two PWELL islands (holes of one NWELL) that meet at one vertex, neither tapped (C15 0017)
            dict(name='pwell-vertex', rules=['1.PWL.bad1'],
                 shapes=ptap+[[2, [10, 0, 30, 4]], [2, [10, 4, 14, 20]], [2, [10, 20, 30, 24]], [2, [26, 4, 30, 20]],
                              [2, [14, 12, 20, 20]], [2, [20, 4, 26, 12]]]),
            # Mutation 0054-CLKBUFX4-v3 of drc-mutations-20261128, reduced: POLY1 moved up onto the N+ tap row,
            # which is now an NMOS lying wholly in an NWELL that reaches the EXTENT on three sides. Calibre fired
            # 2.ACT.bad2 and not 2.ACT.E4. The plain enclosure kind fired 2.ACT.E4 here (the NMOS edge against
            # the outer edge of the 0.01 um substrate band, 0.52 < 1.4).
            dict(name='e4-nmos-in-nwell', rules=['2.ACT.E4', '2.ACT.bad2'],
                 shapes=[[2, [-1.31, 18, 33.3, 37.4]], [11, [-.8, 35.1, 32.8, 36.9]], [14, [-1.3, 34.6, 33.3, 37.4]],
                         [12, [18.4, 20, 18.9, 35.4]], [11, [-.8, -.9, 32.8, .9]], [15, [-1.3, -1.4, 33.3, 1.4]],
                         [31, [-.3, -.3, .3, .3]], [32, [-.9, -1, .9, 1]]]),
        ], BATCH2_BATCH)

    def test_every_orientation_gives_the_calibre_verdict(self):
        self.assertEqual(len(self.orientations), (56+11+7)*8)  # C1a moved fixtures + C10 + C15 B fixtures
        self.assertEqual({row[0] for row in self.orientations}, set(BATCH2_RULES))
        # C15 0018 (an NWELL with taps of two nets) is judged only where its neighbour's net is that of the
        # lowest, then leftmost tap, as Calibre ran it; turned so that it is not, it is an input error
        taps = [row for row in self.orientations if row[1] == 'c15-b3-nwell-taps-of-two-nets']
        self.assertEqual([row[4] for row in taps if row[2:4] == [0, False]], [False])
        self.assertTrue({row[4] for row in taps} <= {False, 'input error'})
        self.assertEqual([row[:4] for row in self.orientations if row[4] != row[5] and row not in taps], [])

    def test_extent_is_the_read_layers(self):
        # NMOS ACT 0.5 inside the NSD edge, the extent: PWELL enclosure 0.51 < 1.4 (C10 0031)
        self.assertGreater(self.result['extent-plain']['2.ACT.E4'], 0)
        self.assertEqual(self.result['extent-far-label'], self.result['extent-plain'])
        self.assertEqual(self.result['extent-frame']['2.ACT.E4'], 0)

    def test_nmos_wholly_outside_pwell_is_not_measured(self):
        self.assertEqual(self.result['e4-nmos-in-nwell'], {'2.ACT.E4': 0, '2.ACT.bad2': 1})

    def test_two_wells_are_judged(self):
        self.assertGreater(self.result['two-wells']['1.NWL.S.2'], 0)  # different nets 2 um apart

    def test_inputs_c15_judged(self):
        self.assertEqual(self.result['nwell-vertex']['1.NWL.S.1'], 0)  # two nets: not S.1
        self.assertGreater(self.result['nwell-vertex']['1.NWL.S.2'], 0)
        self.assertGreater(self.result['sconnect-third-net']['1.NWL.S.2'], 0)
        self.assertGreater(self.result['contact-abuts-tap']['1.NWL.S.2'], 0)
        self.assertGreater(self.result['pwell-vertex']['1.PWL.bad1'], 0)

    def test_inputs_without_calibre_evidence_are_errors(self):
        for name, text in [('sconnect-upper-tap', 'other than its lowest tap'),
                           ('sconnect-low-left', 'lowest and leftmost taps are on different nets'),
                           ('contact-vertex-tap', 'meets NTAP at a vertex only')]:
            with self.subTest(name=name):
                self.assertIn(text, self.result[name].get('error', ''))


@unittest.skipUnless(shutil.which('klayout'), 'KLayout is not installed')
class TapDistanceTests(unittest.TestCase):
    """2.ACT.T1/T2 (SPEC 0021 batch 2, C15): the bevel step polygon and every Calibre fixture under 8
    orientations."""

    @classmethod
    def setUpClass(cls):
        cls.result = run_cases(['2.ACT.T1', '2.ACT.T2'], ORIENTATION_BATCH, timeout=600)  # about 80 s

    def test_every_orientation_gives_the_calibre_verdict(self):
        self.assertEqual(len(self.result), (18+8+15)*8)  # C1a + C10 + C15 A fixtures
        self.assertEqual([row[:4] for row in self.result if row[4] != row[5]], [])

    def test_step_polygon_is_the_calibre_bevel(self):
        import ast
        tree = ast.parse((ASIC/'drc_geometry.py').read_text(encoding='utf-8'))
        quadrant = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                        and getattr(node.targets[0], 'id', '') == 'BEVEL_QUADRANT')
        # C15 0001/0002/0004 markers: face slopes 18/88 and 66/98, vertex 200 x (282, 118) from the tap
        self.assertEqual(quadrant, ((300, 30), (282, 118), (216, 216), (118, 282), (30, 300)))


if __name__ == '__main__':
    unittest.main()
