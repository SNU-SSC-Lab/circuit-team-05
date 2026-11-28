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
from asic.flow import stage_log, estimated_sta, pex_sta, spef_rc, RCX  # noqa: E402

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
worst slack max {setup}
worst slack min {hold}
SSC_STAGE complete 300
'''


def write(text):
    f = tempfile.NamedTemporaryFile('w', suffix='.spef', delete=False)
    f.write(text)
    f.close()
    return Path(f.name)


class FlowPexTests(unittest.TestCase):
    def test_stage_log_splits_the_two_timing_reports(self):
        log = LOG.format(setup='48.000', hold='1.500')
        self.assertIn('49.100', stage_log(log, 'asic-estimated-timing'))
        self.assertNotIn('48.000', stage_log(log, 'asic-estimated-timing'))
        self.assertIn('48.000', stage_log(log, 'asic-pex'))
        self.assertEqual(stage_log(log, 'absent'), '')

    def test_spef_totals(self):
        rc = spef_rc(write(SPEF.format(ca='0.002', cb='0.001', ra='2.0')))
        self.assertEqual(rc, {'d_nets': 2, 'zero_c_nets': 0, 'zero_c_wired_nets': 0, 'total_c': 0.003, 'resistors': 3,
                              'resistance_sum': 5.5})

    def test_estimated_spef_without_rc_fails(self):
        # wire-rc-zero: the 2026-11-28 flow wrote estimated.spef with every C and R at 0
        log = stage_log(LOG.format(setup='1', hold='1'), 'asic-estimated-timing')
        zero = estimated_sta(log, write(SPEF.format(ca='0', cb='0', ra='0')))
        self.assertEqual(zero['status'], 'fail')
        self.assertIn('no wire RC', zero['detail'])
        good = estimated_sta(log, write(SPEF.format(ca='0.002', cb='0.001', ra='2.0')))
        self.assertEqual(good['status'], 'pass')
        self.assertEqual(good['slacks_ns'], [49.1, 1.6])

    def test_pex_check(self):
        rules = RCX/'rcx_typical.rules'
        ok = pex_sta(stage_log(LOG.format(setup='48.0', hold='1.5'), 'asic-pex'), write(SPEF.format(ca='0.002', cb='0.001', ra='2.0')), rules)
        self.assertEqual(ok['status'], 'pass')
        self.assertEqual(ok['slacks_ns'], [48.0, 1.5])
        self.assertEqual(ok['rules_sha256'], hashlib.sha256(rules.read_bytes()).hexdigest())
        neg = pex_sta(stage_log(LOG.format(setup='48.0', hold='-0.1'), 'asic-pex'), write(SPEF.format(ca='0.002', cb='0.001', ra='2.0')), rules)
        self.assertEqual(neg['status'], 'fail')
        zero_net = pex_sta(stage_log(LOG.format(setup='48.0', hold='1.5'), 'asic-pex'), write(SPEF.format(ca='0.002', cb='0', ra='2.0')), rules)
        self.assertEqual(zero_net['status'], 'fail')
        self.assertIn('1 of 2 wired nets without C', zero_net['detail'])
        missing = pex_sta('', Path(tempfile.gettempdir())/'no-such.spef', rules)
        self.assertEqual(missing['status'], 'fail')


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


@unittest.skipUnless(HAVE_SCIPY, 'rcx_rules.py needs numpy and scipy (offline rule generation only)')
class SolverTests(unittest.TestCase):
    MIPT = '''base = SUBSTRATE { zbottom = -1 thickness = 1 }
dielectric = D0 { diel_type = planar eps = 4 thickness = 0.9 }
conductor = MET1 { thickness = 0.6 r_sheet = 0.08 }
dielectric = D1 { measured_from = D0 thickness_type = relative diel_type = planar eps = 4 thickness = 1.1 }
conductor = MET2 { thickness = 0.68 r_sheet = 0.08 }
dielectric = AIR { measured_from = D1 thickness_type = relative diel_type = planar eps = 1 thickness = 10 }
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

    def test_symmetric_and_coupling_positive(self):
        C, _ = self.r.solve(self.stack, [('MET1', 0, 1.0), ('MET1', 2.0, 3.0)], hmin=0.02, ratio=1.3)
        self.assertAlmostEqual(C[0, 1], C[1, 0], places=6)
        self.assertLess(C[0, 1], 0)
        self.assertAlmostEqual(C[0, 0], C[1, 1], places=5)


if __name__ == '__main__':
    unittest.main()
