"""SPEC 0026: layer RC in estimated.spef and OpenRCX extraction in the flow (asic-estimated-sta, asic-pex)."""
import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts'))
sys.path.insert(0, str(ROOT/'scripts/asic'))
from asic.flow import stage_log, estimated_sta, pex_sta, pex_scope, lef_widths, spef_rc, RCX  # noqa: E402

try:
    import numpy  # noqa: F401
    import scipy  # noqa: F401
    HAVE_SCIPY = True
except ImportError:
    HAVE_SCIPY = False

SPEF = '''*SPEF "ieee 1481-1999"
*C_UNIT 1 PF
*R_UNIT 1 OHM
*D_NET a {ca}
*CONN
*P a I
*I u1:A I
*CAP
1 a:1 {ca}
*RES
1 a a:1 {ra}
2 a:1 u1:A {ra}
*END
*D_NET b {cb}
*CONN
*I u1:Y O
*CAP
1 b:1 {cb}
*RES
1 u1:Y b:1 1.5
*END
'''

LOG = '''SSC_STAGE asic-estimated-timing 100
worst slack max 49.100
worst slack min 1.600
SSC_STAGE asic-pex 200
Found {un} unannotated drivers.
Found 0 partially unannotated drivers.
worst slack max {setup}
worst slack min {hold}
SSC_STAGE complete 300
'''

DEF = '''VERSION 5.8 ;
DESIGN t ;
UNITS DISTANCE MICRONS 1000 ;
{ndr}NETS 1 ;
- n1 ( u1 A ) ( u2 Y ) + USE SIGNAL {netrule}
  + ROUTED MET1 ( 1000 1000 ) ( 9000 * ){rect} ;
END NETS
END DESIGN
'''

LEF = '''LAYER MET1
  TYPE ROUTING ;
  WIDTH 1.0 ;
END MET1
LAYER VIA1
  TYPE CUT ;
  WIDTH 0.8 ;
END VIA1
LAYER MET2
  TYPE ROUTING ;
  WIDTH 1.0 ;
END MET2
'''


def write(text, suffix='.spef'):
    f = tempfile.NamedTemporaryFile('w', suffix=suffix, delete=False)
    f.write(text)
    f.close()
    return Path(f.name)


def pex_log(setup='48.0', hold='1.5', un=0):
    return stage_log(LOG.format(setup=setup, hold=hold, un=un), 'asic-pex')


GOOD = SPEF.format(ca='0.002', cb='0.001', ra='2.0')


class FlowPexTests(unittest.TestCase):
    def test_stage_log_splits_the_two_timing_reports(self):
        log = LOG.format(setup='48.000', hold='1.500', un=0)
        self.assertIn('49.100', stage_log(log, 'asic-estimated-timing'))
        self.assertNotIn('48.000', stage_log(log, 'asic-estimated-timing'))
        self.assertIn('48.000', stage_log(log, 'asic-pex'))
        self.assertEqual(stage_log(log, 'absent'), '')

    def test_spef_totals(self):
        rc = spef_rc(write(GOOD))
        self.assertEqual(rc, {'d_nets': 2, 'zero_c_nets': 0, 'zero_c_wired_nets': 0, 'total_c': 0.003, 'resistors': 3,
                              'resistance_sum': 5.5})

    def test_estimated_spef_without_rc_fails(self):
        # wire-rc-zero: the 2026-11-28 flow wrote estimated.spef with every C and R at 0
        log = stage_log(LOG.format(setup='1', hold='1', un=0), 'asic-estimated-timing')
        zero = estimated_sta(log, write(SPEF.format(ca='0', cb='0', ra='0')))
        self.assertEqual(zero['status'], 'fail')
        self.assertIn('no wire RC', zero['detail'])
        # one wired net with C, another wired net without C (review 2026-11-29 I1)
        self.assertEqual(estimated_sta(log, write(SPEF.format(ca='0.002', cb='0', ra='2.0')))['status'], 'fail')
        good = estimated_sta(log, write(GOOD))
        self.assertEqual(good['status'], 'pass')
        self.assertEqual(good['slacks_ns'], [49.1, 1.6])

    def test_pex_check(self):
        rules = RCX/'rcx_typical.rules'
        ok = pex_sta(pex_log(), write(GOOD), rules)
        self.assertEqual(ok['status'], 'pass', ok.get('detail'))
        self.assertEqual(ok['slacks_ns'], [48.0, 1.5])
        self.assertEqual(ok['unannotated_drivers'], (0, 0))
        self.assertEqual(ok['rules_sha256'], hashlib.sha256(rules.read_bytes()).hexdigest())
        self.assertEqual(pex_sta(pex_log(hold='-0.1'), write(GOOD), rules)['status'], 'fail')
        zero_net = pex_sta(pex_log(), write(SPEF.format(ca='0.002', cb='0', ra='2.0')), rules)
        self.assertEqual(zero_net['status'], 'fail')
        self.assertIn('1 of 2 wired nets without C', zero_net['detail'])
        self.assertEqual(pex_sta('', Path(tempfile.gettempdir())/'no-such.spef', rules)['status'], 'fail')

    def test_review_counterexamples_fail(self):
        # review 2026-11-29 I1: a one-net SPEF read into a 468-net design leaves 467 drivers unannotated
        rules = RCX/'rcx_typical.rules'
        one_net = '*SPEF "x"\n*C_UNIT 1 PF\n*R_UNIT 1 OHM\n*D_NET a 0.002\n*CONN\n*P a I\n*CAP\n1 a:1 0.002\n*RES\n1 a a:1 2.0\n*END\n'
        partial = pex_sta(pex_log(un=467), write(one_net), rules)
        self.assertEqual(partial['status'], 'fail')
        self.assertIn('467 unannotated', partial['detail'])
        # every resistor value 0
        r_zero = pex_sta(pex_log(), write(SPEF.format(ca='0.002', cb='0.001', ra='0').replace('1.5', '0')), rules)
        self.assertEqual(r_zero['status'], 'fail')
        self.assertIn('resistance sum 0', r_zero['detail'])
        # annotation report missing from the log
        self.assertEqual(pex_sta('worst slack max 48.0\nworst slack min 1.5\n', write(GOOD), rules)['status'], 'fail')

    def test_lef_widths(self):
        self.assertEqual(lef_widths(write(LEF, '.lef')), {'MET1': 1.0, 'MET2': 1.0})

    def test_scope_fails_closed_on_ndr_taper_and_wide_wires(self):
        # review 2026-11-29 I2: structures where OpenRCX was not shown to match Calibre must not pass silently
        widths = {'MET1': 1.0, 'MET2': 1.0}
        clean = DEF.format(ndr='', netrule='', rect='')
        self.assertEqual(pex_scope(write(clean, '.def'), widths), [])
        rules = RCX/'rcx_typical.rules'
        self.assertEqual(pex_sta(pex_log(), write(GOOD), rules, write(clean, '.def'), widths)['status'], 'pass')
        cases = {
            'non-default rules': DEF.format(ndr='NONDEFAULTRULES 1 ;\n- W2 + LAYER MET1 WIDTH 2000 ;\nEND NONDEFAULTRULES\n',
                                            netrule='', rect=''),
            'non-default or taper': DEF.format(ndr='', netrule='+ NONDEFAULTRULE W2', rect=''),
            'taper': DEF.format(ndr='', netrule='', rect='').replace('ROUTED MET1', 'ROUTED MET1 TAPERRULE W2'),
            'wider than': DEF.format(ndr='', netrule='', rect=' NEW MET1 ( 5000 1000 ) RECT ( -1500 -1500 1500 1500 )'),
        }
        for word, text in cases.items():
            with self.subTest(word=word):
                problems = pex_scope(write(text, '.def'), widths)
                self.assertTrue(any(word.split()[0] in p for p in problems), problems)
                self.assertEqual(pex_sta(pex_log(), write(GOOD), rules, write(text, '.def'), widths)['status'], 'fail')
        # review 2026-11-29 R1-I1: a wide power wire (plane-like) under signal routing also fails; the flow's 2 um
        # followpins and ring pass
        power = ('SPECIALNETS 1 ;\n- VDD ( * VDD ) + USE POWER\n  + ROUTED MET1 {w} + SHAPE FOLLOWPIN ( 0 0 ) ( 90000 0 )\n'
                 '    NEW MET1 0 + SHAPE STRIPE ( 500 0 ) VIA12\n  ;\nEND SPECIALNETS\n')
        self.assertEqual(pex_scope(write(DEF.format(ndr=power.format(w=2000), netrule='', rect=''), '.def'), widths), [])
        wide = pex_scope(write(DEF.format(ndr=power.format(w=21000), netrule='', rect=''), '.def'), widths)
        self.assertTrue(any('special-net wires wider than 2.0 um' in p and 'widest 21.0 um' in p for p in wide), wide)
        # a min-area patch no wider than the default width is routing, not a wide wire
        patch = DEF.format(ndr='', netrule='', rect=' NEW MET1 ( 5000 1000 ) RECT ( -500 -900 500 900 )')
        self.assertEqual(pex_scope(write(patch, '.def'), widths), [])

    def test_kit_mipt_must_match_the_manifest(self):
        # review 2026-11-29 M3: rules made from one kit must not be used with another kit's stack
        rules = RCX/'rcx_typical.rules'
        other = pex_sta(pex_log(), write(GOOD), rules, mipt=write('process = OTHER\n', '.mipt'))
        self.assertEqual(other['status'], 'fail')
        self.assertIn('MIPT differs', other['detail'])
        missing = pex_sta(pex_log(), write(GOOD), rules, mipt=Path(tempfile.gettempdir())/'no-such.mipt')
        self.assertIn('MIPT missing', missing['detail'])


class RulesFilesTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((RCX/'manifest.json').read_text(encoding='utf-8'))

    def test_files_match_manifest(self):
        # LF content (a Windows checkout with core.autocrlf may write CRLF)
        for name, digest in self.manifest['files'].items():
            with self.subTest(name=name):
                self.assertEqual(hashlib.sha256((RCX/name).read_bytes().replace(b'\r\n', b'\n')).hexdigest(), digest)

    def test_layer_rc_tcl_uses_the_manifest_values(self):
        tcl = (RCX/'layer_rc.tcl').read_text(encoding='utf-8')
        for layer, v in self.manifest['layer_rc']['typical'].items():
            with self.subTest(layer=layer):
                m = re.search(rf'set_layer_rc -layer {layer} -resistance (\S+) -capacitance (\S+)', tcl)
                # R = r_sheet / default width (ohm/um) in kohm/um; C in pF/um
                self.assertAlmostEqual(float(m[1]), v['r_sheet'] / v['width_um'] / 1000, places=9)
                self.assertAlmostEqual(float(m[2]), v['c_ff_per_um'] / 1000, places=8)
        for cut, ohm in self.manifest['via_ohm']['typical'].items():
            m = re.search(rf'set_layer_rc -via {cut} -resistance (\S+)', tcl)
            self.assertAlmostEqual(float(m[1]), ohm / 1000, places=9)
        self.assertIn('set layer_ohm {MET1 0.08 MET2 0.08 MET3 0.05 VIA1 1.125 VIA2 0.84375}', tcl)

    def test_rules_have_three_metal_layers(self):
        for corner in ('typical', 'bestRC', 'worstRC'):
            text = (RCX/f'rcx_{corner}.rules').read_text()
            self.assertIn('Extraction Rules for OpenRCX', text)
            for metal in (1, 2, 3):
                self.assertIn(f'Metal {metal} OVER 0', text)
                self.assertIn(f'Metal {metal} RESOVER', text)


class EvidenceTests(unittest.TestCase):
    """golden/pex-openrcx-20261129: the record the pex and pnr-sta rows cite (values copied from the runs)."""

    def setUp(self):
        self.s = json.loads((ROOT/'verification/reliability/golden/pex-openrcx-20261129/summary.json').read_text(encoding='utf-8'))

    def test_same_inputs_as_the_calibre_reference(self):
        sha = self.s['meta']['inputs_sha256']
        self.assertEqual(sha['c5_patterns.def'], '41f5eb72bfff9643dd5775912c2cfb5ac6e0530f6ab32aa04e1389db04046533')
        self.assertEqual(sha['final.def'], '77e823d01476c16ded7c20964c0367f3227a6fe8038146c1653570c6cf40991d')
        self.assertEqual(sha['final.v'], '1ffd0df62cfd19918932dd9c11f1b55ed84f7b30b68f171b9550b87e0cad3d35')

    def test_three_corners_and_72_endpoints(self):
        for corner in ('typical', 'bestRC', 'worstRC'):
            with self.subTest(corner=corner):
                self.assertEqual(self.s['core'][corner]['matched'], 468)
                self.assertEqual(self.s['patterns'][corner]['nets'], 374)
                self.assertEqual(self.s['patterns'][corner]['compared'], 368)
                for kind in ('setup', 'hold'):
                    sta = self.s['sta'][corner][kind]
                    self.assertEqual(sta['common'], 72)
                    if kind == 'hold' or corner != 'bestRC':
                        self.assertEqual(sta['ref_worst_endpoint'], sta['test_worst_endpoint'])
                # bestRC setup: Calibre _822_/D 48.4225 ns, OpenRCX _769_/D (Calibre has _769_/D 36 ps above, 5th)
                self.assertEqual((self.s['sta']['bestRC']['setup']['ref_worst_endpoint'],
                                  self.s['sta']['bestRC']['setup']['test_worst_endpoint']), ('_822_/D', '_769_/D'))
                self.assertLess(self.s['sta'][corner]['setup']['max_abs_diff_ns'], 0.2)
                self.assertLess(self.s['sta'][corner]['hold']['max_abs_diff_ns'], 0.15)
        self.assertEqual(self.s['estimated']['sta_typical']['setup']['common'], 72)
        self.assertGreater(self.s['estimated']['core_typical']['sum_ctot_test_fF'], 0)


@unittest.skipUnless(HAVE_SCIPY, 'rcx_rules.py needs numpy and scipy (offline rule generation only)')
class SolverTests(unittest.TestCase):
    MIPT = '''base = SUBSTRATE { zbottom = -1 thickness = 1 }
dielectric = D0 { diel_type = planar eps = 4 thickness = 0.9 }
conductor = MET1 { thickness = 0.6 r_sheet = 0.08 }
dielectric = D1 { measured_from = D0 thickness_type = relative diel_type = planar eps = 4 thickness = 1.1 }
conductor = MET2 { thickness = 0.68 r_sheet = 0.08 }
dielectric = TOP { measured_from = D1 thickness_type = relative diel_type = planar eps = 4 thickness = 10 }
'''

    def setUp(self):
        import rcx_rules
        self.r = rcx_rules
        self.stack = rcx_rules.Stack(self.MIPT)

    def test_stack_heights_follow_measured_from(self):
        self.assertEqual(self.stack.cond['MET1'][:2], (0.9, 1.5))
        self.assertAlmostEqual(self.stack.cond['MET2'][0], 2.0)

    def test_wide_plate_approaches_parallel_plate(self):
        C, _ = self.r.solve(self.stack, [('MET1', 0, 100.0)], hmin=0.02, ratio=1.3)
        plate = 4 * self.r.EPS0_FF_PER_UM / 0.9
        self.assertAlmostEqual(C[0, 0] / 100, plate, delta=plate * 0.05)  # + fringe of the two edges

    def test_single_line_within_two_percent_of_sakurai_tamaru(self):
        C, _ = self.r.solve(self.stack, [('MET1', 0, 1.0)], hmin=0.01, ratio=1.2)
        st = 4 * self.r.EPS0_FF_PER_UM * (1.15 * 1.0 / 0.9 + 2.8 * (0.6 / 0.9) ** 0.222)
        self.assertAlmostEqual(C[0, 0], st, delta=st * 0.02)

    def test_grid_refinement_converges(self):
        # review 2026-11-29 M2: halving the edge spacing changes a single line by < 0.5 %
        coarse, _ = self.r.solve(self.stack, [('MET1', 0, 1.0)], hmin=0.02, ratio=1.2)
        fine, _ = self.r.solve(self.stack, [('MET1', 0, 1.0)], hmin=0.01, ratio=1.2)
        self.assertLess(abs(coarse[0, 0] / fine[0, 0] - 1), 0.005)

    def test_symmetric_and_coupling_positive(self):
        C, _ = self.r.solve(self.stack, [('MET1', 0, 1.0), ('MET1', 2.0, 3.0)], hmin=0.02, ratio=1.3)
        self.assertAlmostEqual(C[0, 1], C[1, 0], places=6)
        self.assertLess(C[0, 1], 0)
        self.assertAlmostEqual(C[0, 0], C[1, 1], places=5)


if __name__ == '__main__':
    unittest.main()
