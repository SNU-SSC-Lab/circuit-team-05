"""SPEC 0026: real DSPF annotation syntax and lossless offline calibration conversion."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/asic'))
from rcx_reference import convert  # noqa: E402
try:
    from pex_compare import read_dspf, read_spef
    HAVE_NUMPY = True
except ImportError:
    HAVE_NUMPY = False

MANIFEST = {'nets': [{'net': name, 'ports': [name, name + '_BL']} for name in ['aNet', 'bNet']]}
DSPF = '''*|DSPF 1.5
.subckt TEST ANET ANET_BL BNET BNET_BL
*|NET ANET 3e-15
*|P (ANET X 0.0)
*|P (ANET_BL B 0.0)
*|S (ANET:6)
*|S (ANET:7 10 20)
cA ANET:7 VSS 1f
rA1 ANET_BL ANET:6 1
rA2 ANET:6 ANET:7 2
rA3 ANET:7 ANET 3
cc_1 ANET:6 BNET 2f
*|NET BNET 2.5e-15
*|P (BNET X 0.0)
*|P (BNET_BL B 0.0)
cB BNET VSS .5f
rB BNET_BL BNET 4
.ends
'''


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.manifest = self.folder / 'manifest.json'
        self.dspf = self.folder / 'reference.spf'
        self.output = self.folder / 'reference.spef'
        self.manifest.write_text(json.dumps(MANIFEST))
        self.dspf.write_text(DSPF)

    def test_conversion_keeps_names_all_segments_and_lf(self):
        report = convert(self.manifest, self.dspf, self.output)
        self.assertEqual((report['nets'], report['ports'], report['resistors'], report['physical_capacitors']),
                         (2, 4, 4, 3))
        self.assertEqual(report['accuracy_verdict'], 'not_assessed')
        self.assertNotIn(b'\r', self.output.read_bytes())
        self.assertIn('*P aNet_BL I', self.output.read_text())
        self.assertEqual(json.loads(self.output.with_suffix('.spef.json').read_text()), report)

    @unittest.skipUnless(HAVE_NUMPY, 'numpy required for independent network reader')
    def test_coordinate_free_node_is_coupling_not_ground(self):
        nets = read_dspf(self.dspf)
        self.assertEqual(nets['ANET'].cc['BNET'], 2.)
        self.assertEqual(nets['BNET'].cc['ANET'], 2.)
        self.assertEqual(nets['ANET'].gnd, 1.)
        self.assertEqual(nets['BNET'].gnd, .5)
        self.assertAlmostEqual(nets['ANET'].r_between('ANET', 'ANET_BL'), 6.)

    @unittest.skipUnless(HAVE_NUMPY, 'numpy required for independent network reader')
    def test_independent_roundtrip_preserves_capacitance_and_endpoint_resistance(self):
        original = read_dspf(self.dspf)
        convert(self.manifest, self.dspf, self.output)
        translated = read_spef(self.output)
        self.assertEqual(set(original), set(translated))
        for name in original:
            a, b = original[name], translated[name]
            self.assertEqual(set(a.ports), set(b.ports))
            self.assertEqual(dict(a.cc), dict(b.cc))
            self.assertEqual(a.gnd, b.gnd)
            self.assertAlmostEqual(a.r_between(*a.ports), b.r_between(*b.ports))

    def test_net_can_be_named_after_either_port(self):
        self.dspf.write_text(DSPF.replace('*|NET ANET ', '*|NET ANET_BL '))
        self.assertEqual(convert(self.manifest, self.dspf, self.output)['nets'], 2)

    def test_bad_networks_fail_before_writing(self):
        cases = {
            'missing port': DSPF.replace('*|P (ANET X 0.0)\n', ''),
            'duplicate port': DSPF.replace('*|P (ANET X 0.0)', '*|P (ANET X 0.0)\n*|P (ANET X 0.0)'),
            'duplicate element': DSPF.replace('rA2 ', 'rA1 '),
            'unknown net': DSPF.replace('*|NET ANET ', '*|NET UNKNOWN '),
            'unmapped coupling': DSPF.replace('cc_1 ANET:6', 'cc_1 UNKNOWN'),
            'broken R path': DSPF.replace('rA2 ANET:6 ANET:7 2\n', ''),
            'foreign R': DSPF.replace('rA2 ANET:6 ANET:7 2', 'rA2 ANET:6 BNET 2'),
            'negative R': DSPF.replace('rB BNET_BL BNET 4', 'rB BNET_BL BNET -4'),
            'non-finite R': DSPF.replace('rB BNET_BL BNET 4', 'rB BNET_BL BNET 1e999'),
            'header mismatch': DSPF.replace('*|NET ANET 3e-15', '*|NET ANET 9e-15'),
            'device endpoint': DSPF.replace('*|P (ANET X', '*|I (ANET X'),
            'isolated cap': DSPF.replace('*|S (ANET:6)', '*|S (ANET:8)\n*|S (ANET:6)').replace('cA ANET:7', 'cA ANET:8'),
        }
        for label, text in cases.items():
            with self.subTest(label=label):
                self.dspf.write_text(text)
                with self.assertRaises(ValueError):
                    convert(self.manifest, self.dspf, self.output)
                self.assertFalse(self.output.exists())
                self.assertFalse(self.output.with_suffix('.spef.json').exists())

    def test_case_colliding_manifest_fails(self):
        data = {'nets': MANIFEST['nets'] + [{'net': 'ANET', 'ports': ['ANET', 'ANET_BL']}]}
        self.manifest.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'collide'):
            convert(self.manifest, self.dspf, self.output)

    def test_does_not_overwrite_existing_output(self):
        self.output.write_bytes(b'preserved')
        with self.assertRaisesRegex(ValueError, 'already exists'):
            convert(self.manifest, self.dspf, self.output)
        self.assertEqual(self.output.read_bytes(), b'preserved')

    def test_cli_validation_also_runs_with_python_optimization(self):
        self.dspf.write_text(DSPF.replace('*|P (ANET X 0.0)\n', ''))
        run = subprocess.run([sys.executable, '-O', str(ROOT / 'scripts/asic/rcx_reference.py'),
                              str(self.manifest), str(self.dspf), str(self.output)], capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertFalse(self.output.exists())


if __name__ == '__main__':
    unittest.main()
