"""Deck emptiness analysis (SPEC 0025): operator semantics, the committed analysis, and the Calibre cross-check.

The cross-check needs no KLayout: fixture layers come from the fixture definitions, mutation and chip layers
from verification/asic/drc-vacuity-corpus.json (KLayout census bound to the goldens by geometry/file hash).
The census test runs KLayout and skips where it is not installed. The deck test needs SSC_TEST_NSPL_KIT.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts'))
from asic import drc_vacuity as v
from asic.flow import drc_decision

ROOT = Path(__file__).resolve().parents[2]
CATALOG = json.loads((ROOT/'verification/asic/drc-rules.json').read_text(encoding='utf-8'))
LAYERS = '''LAYER A 1
LAYER B 2
LAYER C 3
LAYER D 4
'''
MACROS = '''DMACRO Two_check l1 l2 {
NOT INTERACT l1 l2
NOT l1 l2
}
DMACRO Space_check l v {
EXT l < v ABUT < 90 SINGULAR REGION
}
'''


def rules(body, defs=''):
    """Analyse one rule R with the given body (plus derived layers) on the four-layer test deck."""
    deck = LAYERS+defs+MACROS+'R {\n'+body+'\n}\n'
    return v.analyze(deck)['rules']['R']


def when(body, defs=''):
    return rules(body, defs)['empty_when']


class OperatorTests(unittest.TestCase):
    def test_boolean_operators(self):
        self.assertEqual(when('A AND B'), [['A'], ['B']])
        self.assertEqual(when('A OR B'), [['A', 'B']])
        self.assertEqual(when('A XOR B'), [['A', 'B']])
        self.assertEqual(when('A NOT B'), [['A']])
        self.assertEqual(when('AND A B'), [['A'], ['B']])                     # prefix forms
        self.assertEqual(when('NOT (A AND C) B'), [['A'], ['C']])
        self.assertEqual(when('(A OR B) AND (C OR D)'), [['A', 'B'], ['C', 'D']])

    def test_selection_needs_the_second_layer_only_when_positive(self):
        for op in ['INTERACT', 'INSIDE', 'ENCLOSE', 'CUT', 'TOUCH', 'COIN EDGE', 'COINCIDENT INSIDE EDGE',
                   'INSIDE EDGE', 'TOUCH EDGE', 'WITH EDGE']:
            self.assertEqual(when(f'A {op} B'), [['A'], ['B']], op)
        # An empty B lets all of A through: these are empty only when A is.
        for op in ['NOT INTERACT', 'NOT INSIDE', 'OUTSIDE', 'NOT OUTSIDE', 'OUTSIDE EDGE', 'NOT COIN EDGE',
                   'NOT COIN INSIDE EDGE', 'NOT WITH EDGE', 'NOT ENCLOSE', 'NOT TOUCH EDGE']:
            self.assertEqual(when(f'A {op} B'), [['A']], op)
        self.assertEqual(when('NOT INTERACT A B'), [['A']])
        self.assertEqual(when('INTERACT A B'), [['A'], ['B']])
        # A count constraint can be met with no B shape (== 0, < 2): only A decides.
        self.assertEqual(when('A INTERACT B == 0'), [['A']])
        self.assertEqual(when('ENCLOSE A B < 2'), [['A']])

    def test_measurements(self):
        self.assertEqual(when('INT A < 1 ABUT < 90 SINGULAR REGION'), [['A']])
        self.assertEqual(when('EXT A B < 1 ABUT < 90 SINGULAR REGION'), [['A'], ['B']])
        self.assertEqual(when('ENC A B < 1 ABUT < 90 SINGULAR OVERLAP REGION'), [['A'], ['B']])
        self.assertEqual(when('EXT [A] B == 4.5 OPPOSITE'), [['A'], ['B']])
        self.assertEqual(when('EXT A < 4 REGION NOT CONNECTED SINGULAR ABUT>0<90'), [['A']])
        self.assertEqual(when('INT (NOT A B) < 0.5 ABUT < 90'), [['A']])

    def test_one_layer_operations(self):
        for body in ['SIZE A BY 2 INSIDE OF B STEP 0.3 TRUNCATE 0.3 BEVEL 4', 'SIZE (SIZE A BY 1) BY 2 UNDEROVER',
                     'HOLES A', 'DONUT A', 'COPY A', 'RECTANGLE A == 2 BY == 2', 'NOT RECTANGLE A == 1 BY == 1',
                     'WITH WIDTH A > 2', 'LENGTH A >= 60', 'CONVEX EDGE A ANGLE1 != 90 ANGLE2 != 90',
                     'EXPAND EDGE A INSIDE BY 0.5', 'OFFGRID A 10']:
            self.assertEqual(when(body), [['A']], body)

    def test_extent_is_never_empty(self):
        defs = 'BULK:1 = EXTENT\nBULK = SIZE BULK:1 BY 0.01\nSUB = BULK NOT A\nW = B OR SUB\n'
        self.assertEqual(when('W AND C', defs), [['C']])
        self.assertEqual(when('C NOT INTERACT W', defs), [['C']])
        self.assertEqual(when('W NOT C', defs), [])

    def test_net_and_dfm_operations_need_every_input_empty(self):
        result = rules('NET AREA RATIO A B > 200')
        self.assertEqual(result['empty_when'], [['A', 'B']])
        self.assertTrue(result['conservative'])
        result = rules('X = A AND C\nDFM PROPERTY X B overlap abut also multi region\n'
                       '    [w = length(B)/2] < 720')
        self.assertEqual(result['empty_when'], [['A', 'B'], ['B', 'C']])

    def test_macros_locals_and_outputs(self):
        self.assertEqual(when('CMACRO Two_check A B'), [['A']])
        self.assertEqual(when('X = CMACRO Space_check A 1\nNOT INTERACT X B'), [['A']])
        self.assertEqual(when('A AND B\nC AND D'), [['A', 'C'], ['A', 'D'], ['B', 'C'], ['B', 'D']])
        # A local name shadows a derived layer of the same name.
        self.assertEqual(when('P = C AND D\nP NOT A', defs='P = A AND B\n'), [['C'], ['D']])
        self.assertEqual(when('Q NOT B', defs='Q = A INTERACT C\n'), [['A'], ['C']])  # forward use is fine

    def test_unknown_operations_fail_closed(self):
        for body in ['DRAWN SKEW', 'A AND B NOT C', 'FROB A B', 'INT A < 1 PROJECTING', 'SIZE A BY 1 AND B',
                     'X = A AND B\nX = C', 'A AND UNDEFINED', 'CMACRO Space_check A', 'A INTERACT B BY NET',
                     'X = CMACRO Two_check A B\nCOPY X', 'EXTENT A', 'A AND (B']:
            result = rules(body)
            self.assertEqual(result['empty_when'], [], body)
            self.assertTrue(result['fail_closed'], body)
        # An unknown operation anywhere a rule depends on closes the rule, even under NOT's second operand.
        result = rules('A NOT Z', defs='Z = DRAWN SKEW\n')
        self.assertEqual(result['empty_when'], [])
        self.assertTrue(result['fail_closed'])

    def test_deck_reader_rejects_unreviewed_statements(self):
        with self.assertRaises(ValueError):
            v.analyze(LAYERS+'LAYER MAP 5 DATATYPE 1 7\nR { A }\n')
        with self.assertRaises(ValueError):
            v.analyze(LAYERS+'VARIABLE X 3\nR { A }\n')
        with self.assertRaises(ValueError):
            v.analyze(LAYERS+'A = B AND C\nR { A }\n')  # a name both LAYER and derived

    def test_verdicts(self):
        analysis = {'layers': {'A': 1, 'B': 2, 'C': 3},
                    'rules': {'X': {'empty_when': [['A'], ['B', 'C']]}, 'Y': {'empty_when': []}}}
        self.assertEqual(v.verdicts(analysis, ['X', 'Y'], {2, 3}),
                         {'impossible': {'X': ['A(1)']}, 'marker_absent': {}, 'possible': ['Y']})
        self.assertEqual(v.verdicts(analysis, ['X'], {1, 2}), {'impossible': {}, 'marker_absent': {}, 'possible': ['X']})
        self.assertEqual(v.verdicts(analysis, ['X'], {1})['impossible'], {'X': ['B(2)', 'C(3)']})
        analysis['rules']['Z'] = {'empty_when': [[]]}                 # cannot come from the deck: refuse it
        with self.assertRaises(ValueError):
            v.verdicts(analysis, ['Z'], set())

    def test_missing_esd_marker_with_esd_devices_is_not_impossible(self):
        analysis = {'layers': {'ESD': 52, 'ESDI': 26, 'ESDD': 59, 'ACTi': 11},
                    'rules': {'R': {'empty_when': [['ACTi'], ['ESD']]}}}
        self.assertEqual(v.verdicts(analysis, ['R'], {11})['impossible'], {'R': ['ESD(52)']})        # no device
        self.assertEqual(v.verdicts(analysis, ['R'], {11, 26})['marker_absent'], {'R': ['ESD(52)']})  # implant only
        self.assertEqual(v.verdicts(analysis, ['R'], {11, 59})['marker_absent'], {'R': ['ESD(52)']})
        self.assertEqual(v.verdicts(analysis, ['R'], {26})['impossible'], {'R': ['ACTi(11)']})        # real reason wins
        self.assertEqual(v.verdicts(analysis, ['R'], {11, 26, 52})['possible'], ['R'])

    def test_formula_limit_closes_the_rule_only(self):
        original = v.FORMULA_LIMIT
        try:
            v.FORMULA_LIMIT = 2
            result = rules('A AND B\nC AND D')     # each output has two terms; joining the outputs needs four
        finally:
            v.FORMULA_LIMIT = original
        self.assertEqual(result['empty_when'], [])
        self.assertTrue(result['fail_closed'])
        try:
            v.FORMULA_LIMIT = 2
            self.assertEqual(rules('A AND B')['empty_when'], [['A'], ['B']])   # the limit itself is fine
        finally:
            v.FORMULA_LIMIT = original


class CommittedAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.analysis = v.load()

    def test_covers_every_active_rule_of_the_pinned_deck(self):
        from asic.drc_catalog import SOURCE_SHA, CALIBRE
        self.assertEqual(self.analysis['deck'], {'path': CALIBRE, 'sha256': SOURCE_SHA})
        self.assertEqual(set(self.analysis['rules']), {r['id'] for r in CATALOG['rules']})
        for rule in CATALOG['rules']:
            self.assertEqual(self.analysis['rules'][rule['id']]['source_line'], rule['source_line'], rule['id'])

    def test_fail_closed_and_conservative_operations(self):
        failed = {name for name, r in self.analysis['rules'].items() if r['fail_closed']}
        self.assertEqual(failed, {'SKEW'})  # DRAWN SKEW
        conservative = {name for name, r in self.analysis['rules'].items() if r['conservative']}
        self.assertEqual(conservative, {'3.PL1.ANT', '19.IO.W1'})  # NET AREA RATIO, DFM PROPERTY

    def test_known_conditions(self):
        rules = self.analysis['rules']
        self.assertEqual(rules['1.PWL.bad1']['empty_when'], [])        # PWELL includes PSUB (EXTENT)
        self.assertEqual(rules['15.CAP.bad1']['empty_when'], [['ACTi'], ['CAP']])
        self.assertEqual(rules['15.CAP.bad2']['empty_when'], [['CAP'], ['POLY1i', 'POLY2i']])
        self.assertEqual(rules['19.IO.S3']['empty_when'], [['CONTi'], ['ESD']])
        self.assertEqual(rules['23.NPW.E']['empty_when'], [['ACTi'], ['DIODE']])
        self.assertEqual(rules['5.NSD.bad1']['empty_when'], [['NSDi']])  # NOT INTERACT: only NSD decides
        for name in [r for r in rules if r.startswith(('16.PNP', '17.NPN'))]:
            self.assertIn(['BJT'], rules[name]['empty_when'], name)
        for name in [r for r in rules if r.startswith(('19.IO', '20.LU'))]:
            self.assertIn(['ESD'], rules[name]['empty_when'], name)
        self.assertEqual(self.analysis['layers']['CAP'], 53)
        self.assertEqual(self.analysis['layers']['ESD'], 52)

    def test_esd_rules_on_the_chip_are_the_open_marker_item(self):
        """The 17-pad chip has ESD devices (ESDI 26, ESDD 59) but no ESD marker (52): those 16 rules are
        marker_absent, listed by the open item esd-marker-absent, and never counted as impossible."""
        corpus = json.loads(v.CORPUS.read_text(encoding='utf-8'))
        chip = next(r for r in corpus['gds'] if r['sha256'].startswith('181d5a48'))
        self.assertTrue({26, 59} <= v.present(chip) and 52 not in v.present(chip))
        result = v.verdicts(self.analysis, v.unported(CATALOG), v.present(chip))
        marker = set(result['marker_absent'])
        self.assertEqual(marker, {r for r in v.unported(CATALOG) if r.startswith(('19.IO', '20.LU'))})
        self.assertEqual(len(marker), 16)
        items = {i['id']: i for i in json.loads(
            (ROOT/'verification/reliability/unverified.json').read_text(encoding='utf-8'))['items']}
        for rule in marker:
            self.assertIn(rule.split('.', 1)[1].split('.', 1)[1], items['esd-marker-absent']['what'], rule)
        self.assertEqual((len(result['impossible']), len(result['possible'])), (38, 0))  # 2.ACT.T1/T2 ported (C15)

    @unittest.skipUnless(os.environ.get('SSC_TEST_NSPL_KIT'), 'needs SSC_TEST_NSPL_KIT (unpacked kit folder)')
    def test_equals_the_kit_deck_analysis(self):
        v.validate(os.environ['SSC_TEST_NSPL_KIT'])


class CalibreCrossCheckTests(unittest.TestCase):
    """Calibre fired a rule on a GDS whose layers the analysis says cannot trigger it = analysis error."""

    @classmethod
    def setUpClass(cls):
        cls.runs, cls.unbound = v.golden_runs()
        cls.result = v.cross_check(v.load(), cls.runs)

    def test_every_golden_run_is_bound(self):
        self.assertEqual(self.unbound, [])
        sources = {run['source'] for run in self.runs}
        for name in ['drc-fixtures-20261128', 'drc-fixtures-20261128b', 'drc-fixtures-20261128c',
                     'drc-fixtures-20261128e', 'drc-unported-20261128', 'drc-mutations-20261128',
                     'drc-mutations-20261128b', 'chip-openflow-20261128', 'chip-openflow17-20261128',
                     'chip-v2-20261128', 'chip-openflow17b-20261129', 'drc-vacuity-20261129']:
            self.assertIn(name, sources)
        # Fixture DRC runs (ANT deck fixtures excluded) + Calibre-read mutations + chips + layer-removed (C14).
        self.assertGreaterEqual(len(self.runs), 3248)  # 2026-11-29: 1,649 + 1,414 + 8 + 177

    def test_no_contradiction_with_calibre(self):
        self.assertEqual(self.result['contradictions'], [])
        self.assertGreaterEqual(self.result['fired_pairs'], 9791)
        # Calibre fired every active rule somewhere. By itself this shows only that no condition is too strong where
        # Calibre fired; it does not prove "absent layers -> 0". DirectEvidenceTests below covers that with the C14
        # layer-removed golden (drc-vacuity-20261129), and pins the few (rule, layer) pairs still open.
        self.assertEqual(self.result['fired_rules'], sorted(v.load()['rules']))

    def test_a_wrong_condition_is_caught(self):
        analysis = json.loads(json.dumps(v.load()))
        analysis['rules']['1.PWL.bad1']['empty_when'] = [['CAP']]    # claims: no CAP, no 1.PWL.bad1
        result = v.cross_check(analysis, self.runs, ['1.PWL.bad1'])
        self.assertTrue(result['contradictions'])


class DirectEvidenceTests(unittest.TestCase):
    """C14 (golden/drc-vacuity-20261129): fixtures where Calibre fired a rule, rerun with one GDS layer removed."""

    @classmethod
    def setUpClass(cls):
        cls.analysis = v.load()
        cls.runs, _ = v.golden_runs()
        cls.c14 = [run for run in cls.runs if 'removed_layer' in run]
        corpus = json.loads(v.CORPUS.read_text(encoding='utf-8'))
        chip = next(r for r in corpus['gds'] if r['sha256'].startswith('b0f6a841'))  # the flow's 17-pad chip (C13)
        verdict = v.verdicts(cls.analysis, v.unported(CATALOG), v.present(chip))
        cls.claimed = dict(verdict['impossible'], **verdict['marker_absent'])

    def test_every_layer_removed_run_is_bound(self):
        self.assertEqual(len(self.c14), 177)   # all bound: the rebuilt definition has the golden's case_sha256

    def test_each_chip_claim_was_confirmed_by_calibre(self):
        """Every unported rule the chip calls impossible or marker-absent has a run where Calibre fired it on the
        source fixture and reported 0 once the chip's reason layer (CAP/BJT/DIODE/ESD) was removed."""
        evidence = v.direct_evidence(self.analysis, self.runs)
        self.assertTrue(self.claimed)
        for rule, reason in self.claimed.items():
            layers = {int(item.split('(')[1].rstrip(')')) for item in reason}
            with self.subTest(rule=rule):
                self.assertTrue([gds for gds, layer in evidence.get(rule, []) if layer in layers], reason)
        self.assertGreaterEqual(sum(len(found) for found in evidence.values()), 111)

    def test_open_weak_conditions_are_pinned(self):
        """(rule, layer) pairs a wrongly added condition [layer] could still hide in: 196 before C14, 7 after.
        Calibre also reports 0 for these once the layer is removed (a real condition the analysis does not use,
        or a geometry effect), so neither direct nor indirect evidence separates them. The analysis does not
        claim them, so they cannot make a rule look impossible; a change that adds one would go unnoticed."""
        rules = sorted(self.claimed)
        before = v.weak_conditions(self.analysis, [r for r in self.runs if 'removed_layer' not in r], rules)
        after = v.weak_conditions(self.analysis, self.runs, rules)
        self.assertEqual(len(before), 196)
        self.assertEqual(after, {('17.NPN.E1', 'NWELLi'), ('17.NPN.W2', 'NWELLi'), ('19.IO.S1', 'NSDi'),
                                 ('19.IO.S2', 'NSDi'), ('19.IO.W1', 'POLY1i'), ('19.IO.W2', 'NSDi'),
                                 ('19.IO.W2', 'POLY1i')})


class FlowDecisionTests(unittest.TestCase):
    def audit(self, status, possible=(), errors=0, ported=0):
        return {'status': status, 'errors': errors, 'unported': 3, 'unported_possible': list(possible),
                'unported_impossible': {r: ['CAP(53)'] for r in ['a', 'b', 'c'][:3-len(possible)]},
                'rule_states': {'verified': 5, 'ported': ported, 'unported': 0}}

    def test_decision(self):
        self.assertEqual(drc_decision({'core': self.audit('pass'), 'chip': self.audit('pass')})['status'], 'pass')
        result = drc_decision({'core': self.audit('pass'), 'chip': self.audit('incomplete', ['x'])})
        self.assertEqual((result['status'], result['unported_possible']), ('unsupported', ['x']))
        self.assertEqual(drc_decision({'core': self.audit('fail', errors=2)})['status'], 'fail')
        self.assertEqual(drc_decision({'core': {'status': 'fail', 'error': 'no result.json'}})['status'], 'fail')
        self.assertEqual(drc_decision({})['status'], 'fail')
        marker = dict(self.audit('incomplete'), unported_marker_absent={'19.IO.S3': ['ESD(52)']})
        result = drc_decision({'chip': marker})
        self.assertEqual((result['status'], result['unported_marker_absent']), ('unsupported', ['19.IO.S3']))
        self.assertIn('esd-marker-absent', result['detail'])


CENSUS_FIXTURE = r'''
import pya, os
layout = pya.Layout()
layout.dbu = 0.001
top = layout.create_cell('T')
leaf = layout.create_cell('L')
other = layout.create_cell('U')                       # not under T: Calibre does not read it
leaf.shapes(layout.layer(11, 0)).insert(pya.DBox(0, 0, 1, 1))
top.insert(pya.DCellInstArray(leaf.cell_index(), pya.DTrans(5, 5)))
top.shapes(layout.layer(32, 7)).insert(pya.DPath([pya.DPoint(0, 0), pya.DPoint(5, 0)], 1))   # datatype 7
top.shapes(layout.layer(42, 0)).insert(pya.DText('VDD', 0, 0))                                 # text only
top.shapes(layout.layer(53, 0)).insert(pya.DText('CAP', 1, 1))
other.shapes(layout.layer(56, 0)).insert(pya.DBox(0, 0, 1, 1))
layout.write(os.environ['SSC_OUT'])
'''


@unittest.skipUnless(shutil.which('klayout'), 'KLayout is not installed')
class CensusTests(unittest.TestCase):
    def test_texts_do_not_count_and_every_datatype_does(self):
        with tempfile.TemporaryDirectory() as work:
            script, gds = Path(work)/'make.py', Path(work)/'t.gds'
            script.write_text(CENSUS_FIXTURE, encoding='utf-8')
            subprocess.run(['klayout', '-b', '-r', str(script)], check=True, timeout=120,
                           env=dict(os.environ, QT_QPA_PLATFORM='offscreen', SSC_OUT=str(gds)))
            record = v.census([{'gds': gds, 'top': 'T'}])[0]
        self.assertEqual(v.present(record), {11, 32})
        self.assertEqual(record['top'], 'T')

    @unittest.skipUnless(os.environ.get('SSC_TEST_NSPL_KIT'), 'needs SSC_TEST_NSPL_KIT (unpacked kit folder)')
    def test_drc_audit_reports_unported_verdicts(self):
        """drc_audit.py end to end: ACT and MET1 only (datatype 0, the geometry check refuses others), so
        CAP/BJT/ESD rules cannot fire."""
        with tempfile.TemporaryDirectory() as work:
            script, gds = Path(work)/'make.py', Path(work)/'t.gds'
            script.write_text(CENSUS_FIXTURE.replace('layout.layer(32, 7)', 'layout.layer(32, 0)'), encoding='utf-8')
            subprocess.run(['klayout', '-b', '-r', str(script)], check=True, timeout=120,
                           env=dict(os.environ, QT_QPA_PLATFORM='offscreen', SSC_OUT=str(gds)))
            subprocess.run([sys.executable, str(ROOT/'scripts/asic/drc_audit.py'), '--pdk',
                            os.environ['SSC_TEST_NSPL_KIT'], '--gds', str(gds), '--top', 'T',
                            '--out', str(Path(work)/'audit')], capture_output=True, timeout=600)
            result = json.loads((Path(work)/'audit/result.json').read_text())
            layers = json.loads((Path(work)/'audit/layers.json').read_text())
            summary = (Path(work)/'audit/summary.md').read_text(encoding='utf-8')
        self.assertNotIn('error', result)
        self.assertEqual(result['layers_present'], [11, 32])
        self.assertEqual(v.present(layers), {11, 32})
        unported = v.unported(CATALOG)
        self.assertEqual(sorted(result['unported_possible']+list(result['unported_impossible'])), sorted(unported))
        # 1.PWL.bad1 (PWELL includes PSUB: never impossible) is ported since batch 2 (SPEC 0021); the unported
        # rules left all need a layer this GDS lacks (2.ACT.T1: NWELL, PSD; 2.ACT.T2: NSD).
        self.assertEqual(result['unported_possible'], [])
        for rule in [r for r in unported if r.startswith(('15.CAP', '16.PNP', '19.IO'))]:
            self.assertIn(rule, result['unported_impossible'])
        self.assertNotEqual(result['status'], 'pass')
        self.assertIn('위반 불가', summary)


if __name__ == '__main__':
    unittest.main()
