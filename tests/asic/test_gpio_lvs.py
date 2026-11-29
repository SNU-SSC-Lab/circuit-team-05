"""GPIO pad LVS and chip LVS: kit-deck resistors, diodes, flattening and wrong-circuit cases.

Unit tests need nothing. Netgen tests skip without Netgen. KitGpioTests extract the kit GPIO
cells with KLayout and compare them with the kit auCdl (golden/gpio-lvs-20261128/cdl); they run
with SSC_TEST_NSPL_KIT set to the unpacked kit folder, and on GitHub Actions with the kit asic.yml
fetches before the unit tests. ChipRunTests take a finished
`run_asic.py --target chip` result folder in SSC_TEST_CHIP_RUN (chip GDS, chip-plan.json,
lvs/schematic.spice, lvs/cells.spice) and change the source or the layout on purpose.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts'))
sys.path.insert(0, str(ROOT/'scripts/asic'))
import chip_lvs
import lvs_reduce
import run_physical

SETUP = ROOT/'verification/asic/netgen_setup.tcl'
PADS = ROOT/'verification/reliability/golden/gpio-lvs-20261128/cdl'


def kit_folder():
    """SSC_TEST_NSPL_KIT, or on GitHub Actions the kit asic.yml already fetched (fetch_pdk.py marker = pinned sha)."""
    named = os.environ.get('SSC_TEST_NSPL_KIT')
    if named:
        return named
    temp = os.environ.get('RUNNER_TEMP')
    if os.environ.get('GITHUB_ACTIONS') == 'true' and temp:
        marker, kit = Path(temp)/'nspl/.nspl-archive.sha256', Path(temp)/'nspl/NSPL_05CMOS_PDK_260820'
        pinned = '2e49115a08f6af96c1f8433130ad4316551b5eba9001a3133905b544166af954'
        if marker.is_file() and marker.read_text().strip() == pinned and kit.is_dir():
            return str(kit)
    return None
CELLS = ['PIC', 'POB4', 'POB8', 'POB24', 'PBCT4', 'PBCT8', 'PANA', 'PVDD', 'PVSS']
# sha256 of the Virtuoso auCdl files as received (K1, 2026-11-28); the golden README lists them too.
K1_SHA256 = {
    'PANA': 'c9a870d3c4e045195619750b87027768525d54aadf4f377d69fb55165732bb23',
    'PBCT4': '8ce20fd3d38b5aaf88865986570cfc217b8e0b13803bd27af70c25fbb9fcf9da',
    'PBCT8': '5fbf4449a2b34af82bc899a077d92bdefbcb2bf188d4435b0987d779d32c77b7',
    'PIC': '5aaf21559d6f80d62608cfa49c9af1f6f8340cf2f6c6cf982cdea17b10709f85',
    'POB24': '42e3b0b6b51dd9cb1bb42b30ab38062ef1b57ec38e3c617f957e350619f16b8c',
    'POB4': 'a312d27404ef311556264804f31fcf6db2ae28ff7b69916c0fc826bf9ad600fb',
    'POB8': '3f9625aef38951f139fd604d3b3820b6e6223f0f188944c74aaa5fc05f2b3eff',
    'PVDD': '5fd4397ade28d6eee9235168e948dd8bd8fa1cca98dc90e79fe74d8528239bfb',
    'PVSS': '82ec6d658585f2c42c50a042f6c95d5c0c9c7c9b49a5a0fc9d54457e00f45ac4',
}
# Layout side as extract.py writes PANA (ten resistor stripes, one diode of each kind).
PANA_LAYOUT = '.SUBCKT PANA PAD VSS VDD PADR\n' + ''.join(
    f'R${i} PAD PADR p2res W=2u L=10u\n' for i in range(1, 11)) + \
    'D$11 PAD VDD pdiode W=120u L=10u\nD$12 VSS PAD ndiode W=120u L=10u\n.ENDS PANA\n'
PANA_CDL = """.SUBCKT PANA PAD PADR VDD VSS
*.PININFO PAD:B PADR:B VDD:B VSS:B
DD1 VSS PAD ndiode m=12 w=10u l=10u
RR0 PAD PADR $[p2res] m=1 w=20u l=10u
DD0 PAD VDD pdiode m=12 w=10u l=10u
.ENDS
"""


def reduce_text(text, flatten=None):
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder/'in.spice').write_text(text, encoding='utf-8')
        summary = lvs_reduce.reduce_netlist(folder/'in.spice', folder/'out.spice', flatten)
        return (folder/'out.spice').read_text(encoding='utf-8'), summary


def device_lines(text):
    return [line for line in text.splitlines() if line and line[0] in 'MRDmrd']


def netgen():
    try:
        return run_physical.executable('netgen')
    except ValueError:
        return None


def verdict(layout, source, top, flatten=True):
    """'match', 'mismatch' or 'error' (reduction refused, Netgen setup error or no completion)."""
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder/'layout.spice').write_text(layout, encoding='utf-8')
        (folder/'source.spice').write_text(source, encoding='utf-8')
        try:
            lvs_reduce.reduce_netlist(folder/'layout.spice', folder/'layout.r.spice', top if flatten else None)
            lvs_reduce.reduce_netlist(folder/'source.spice', folder/'source.r.spice', top if flatten else None)
        except ValueError:
            return 'error'
        (folder/'run.tcl').write_text(run_physical.NETGEN_SCRIPT, encoding='utf-8')
        env = dict(os.environ, SSC_TOP=top, SSC_EXTRACTED=str(folder/'layout.r.spice'),
                   SSC_SCHEMATIC=str(folder/'source.r.spice'), SSC_SETUP=str(SETUP))
        console = subprocess.run([netgen(), '-batch', 'source', str(folder/'run.tcl')], cwd=folder, env=env,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600, check=True,
                                 text=True, errors='replace').stdout
        if not (folder/'netgen-complete.txt').is_file() or re.search(chip_lvs.CONSOLE_ERROR, console, re.M):
            return 'error'
        report = (folder/'lvs.log').read_text(encoding='utf-8', errors='replace')
        matched = run_physical.lvs_verdict(report, json.loads((folder/'lvs.json').read_text()), top)
        return 'match' if matched else 'mismatch'


class PadCdlTests(unittest.TestCase):
    def test_pad_cdl_is_the_unedited_virtuoso_output(self):
        import hashlib
        for cell, digest in K1_SHA256.items():
            self.assertEqual(hashlib.sha256((PADS/(cell+'.cdl')).read_bytes()).hexdigest(), digest, cell)
        self.assertEqual(sorted(p.stem for p in PADS.glob('*.cdl')), sorted(CELLS))


class PassiveTests(unittest.TestCase):
    def test_cdl_and_extractor_forms_read_the_same(self):
        text, summary = reduce_text(PANA_CDL)
        self.assertIn('RR0 PAD PADR p2res W=20u L=10u', text)
        self.assertIn('DD0 PAD VDD pdiode W=120u L=10u', text)  # m=12 multiplies W (C4c PANA)
        self.assertIn('DD1 VSS PAD ndiode W=120u L=10u', text)
        layout, summary = reduce_text(PANA_LAYOUT)
        self.assertEqual(summary['PANA']['passive_in'], 12)
        self.assertEqual(summary['PANA']['passive_after_parallel'], 3)
        self.assertIn('R$1 PAD PADR p2res W=20u L=10u', layout)

    def test_parallel_resistors_need_same_nets_and_length(self):
        text = '.SUBCKT T A B C\nR1 A B p2res W=2u L=10u\nR2 B A p2res W=2u L=10u\nR3 A B p2res W=2u L=11u\n' \
               'R4 A C p2res W=2u L=10u\n.ENDS\n'
        out, summary = reduce_text(text)
        self.assertEqual(summary['T']['passive_after_parallel'], 3)
        self.assertIn('R1 A B p2res W=4u L=10u', out)

    def test_diodes_never_merge(self):
        text = '.SUBCKT T A B\nD1 A B pdiode W=10u L=10u\nD2 A B pdiode W=10u L=10u\n.ENDS\n'
        _out, summary = reduce_text(text)
        self.assertEqual(summary['T']['passive_after_parallel'], 2)

    def test_cdl_header_lines(self):
        text = '*.BIPOLAR\n.PARAM\n.SUBCKT T A Y VDD VSS\nXI1 A Y VDD VSS / INV\n.ENDS\n' \
               '.SUBCKT INV A Y VDD VSS\nM1 Y A VSS VSS nmos4 W=1u L=0.5u\nM2 Y A VDD VDD pmos4 W=2u L=0.5u\n.ENDS\n'
        out, _summary = reduce_text(text)
        self.assertIn('XI1 A Y VDD VSS INV', out)

    def test_unsupported_input_fails(self):
        for text in ['.PARAM x=1\n'+PANA_CDL,
                     PANA_CDL.replace('$[p2res]', '$[p2hres]'),
                     PANA_CDL.replace('ndiode m=12', 'ndio m=12'),
                     PANA_CDL.replace('m=1 w=20u', 'r=5k w=20u'),
                     PANA_CDL.replace('$[p2res] m=1 w=20u l=10u', '1000'),
                     PANA_CDL.replace('m=12 w=10u l=10u', 'm=12 w=10u', 1),
                     PANA_CDL.replace('m=12 w=10u', 'm=1.5 w=10u', 1),
                     PANA_CDL.replace('RR0 PAD PADR', 'CC0 PAD PADR'),
                     PANA_CDL.replace('DD1 VSS PAD', 'dd0 VSS PAD')]:  # DD0/dd0: one name in two spellings
            with self.assertRaises(ValueError, msg=text):
                reduce_text(text)


class FlattenTests(unittest.TestCase):
    NEST = ('.SUBCKT TOP A Y VDD VSS\nXI1 A n VDD VSS / INV\nXI2 n Y VDD VSS / INV\n.ENDS\n'
            '.SUBCKT INV IN OUT VDD VSS\nMN OUT IN VSS VSS nmos4 W=1u L=0.5u\nMP OUT IN VDD VDD pmos4 W=2u L=0.5u\n'
            'R1 IN mid p2res W=1u L=2u\nR2 mid OUT p2res W=1u L=2u\n.ENDS\n')

    def test_paths_and_ports(self):
        out, summary = reduce_text(self.NEST, 'TOP')
        self.assertEqual(list(summary), ['TOP'])
        self.assertIn('MN/XI1 n A VSS VSS nmos4', out)
        self.assertIn('R1/XI2 n XI2/mid p2res', out)
        self.assertNotIn('INV', out.replace('XI', ''))

    def test_refuses_what_it_cannot_map(self):
        for text in [self.NEST.replace('/ INV\nXI2', '/ BUF\nXI2'),            # unknown subcircuit
                     self.NEST.replace('XI2 n Y VDD VSS', 'XI2 n Y VDD'),      # port count
                     self.NEST.replace('R1 IN mid', 'R1 IN a/b'),              # '/' already in a name
                     self.NEST.replace('XI1 A n VDD VSS / INV', 'XI1 A n VDD VSS / INV x=1'),
                     self.NEST.replace('MN OUT IN', 'XL OUT IN VDD VSS INV\nMN OUT IN')]:  # recursion
            with self.assertRaises(ValueError, msg=text):
                reduce_text(text, 'TOP')
        with self.assertRaises(ValueError):
            reduce_text(self.NEST, 'NOPE')

    def test_duplicate_subcircuit_stops(self):
        # Review 2026-11-29 I-1: two INV definitions (W 1u/2u and 9u/9u). Flattening used to take the first
        # one silently and match a W=1u/2u layout; it must stop like the unflattened path does.
        duplicate = self.NEST + ('.SUBCKT INV IN OUT VDD VSS\nMN OUT IN VSS VSS nmos4 W=9u L=0.5u\n'
                                 'MP OUT IN VDD VDD pmos4 W=9u L=0.5u\n.ENDS\n')
        for top in (None, 'TOP'):
            with self.assertRaises(ValueError, msg=top):
                reduce_text(duplicate, top)
        with self.assertRaises(ValueError):  # spelled in another case
            reduce_text(self.NEST + '.SUBCKT inv A B C D\n.ENDS\n', 'TOP')


class ChipSourceTests(unittest.TestCase):
    PLAN = {'pads': [{'number': 1, 'net': 'VDD', 'master': 'PVDD'}, {'number': 3, 'net': 'VSS', 'master': 'PVSS'},
                     {'number': 2, 'net': 'IN[0]', 'master': 'PIC'}, {'number': 4, 'net': 'OUT', 'master': 'POB4'}],
            'nc_pads': [{'number': 5}], 'top': 'chip'}

    def build(self, plan=None, core='.SUBCKT core IN[0] OUT VDD VSS\n.ENDS\n'):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'schematic.spice'
            path.write_text(core, encoding='utf-8')
            return chip_lvs.build_source(plan or self.PLAN, path, 'core')

    def test_top_follows_the_plan(self):
        text = self.build()
        top = text.split('.SUBCKT chip ', 1)[1]
        self.assertTrue(top.startswith('VDD VSS IN[0] OUT\n'))
        self.assertIn('XPAD01 VDD VSS PVDD', top)
        self.assertIn('XPAD02 IN[0] VDD VSS core_IN_0 PIC', top)
        self.assertIn('XPAD04 core_OUT OUT VDD VSS POB4', top)
        self.assertIn('XCORE core_IN_0 core_OUT VDD VSS core', top)
        self.assertNotIn('XPAD05', top)  # NC position: frame pad only, no device
        self.assertEqual(text.count('.SUBCKT INV2 '), 1)  # shared by PIC and POB4, identical

    def test_console_errors_fail_core_and_chip_lvs(self):
        # Review 2026-11-29 M-3: flow.py's core LVS uses the same pattern as the chip LVS.
        for line in ('Error: unknown command', 'SSC_NETGEN_ERROR: x', 'Warning:  There were errors reading the setup file'):
            self.assertRegex(line, re.compile(chip_lvs.CONSOLE_ERROR, re.M))
        flow = (ROOT/'scripts/asic/flow.py').read_text(encoding='utf-8')
        self.assertIn('re.search(chip_lvs.CONSOLE_ERROR, console, re.M)', flow)
        self.assertIn("for name in ('SSC_JOIN_NETS', 'SSC_TOPS'):", flow)  # M-2: core extraction never joins nets

    def test_unplanned_masters_and_missing_pins_stop(self):
        plan = json.loads(json.dumps(self.PLAN))
        plan['pads'][2]['master'] = 'PANA'
        with self.assertRaises(ValueError):
            self.build(plan)
        with self.assertRaises(ValueError):
            self.build(core='.SUBCKT core OUT VDD VSS\n.ENDS\n')


@unittest.skipUnless(netgen(), 'Netgen is not installed')
class NetgenPassiveTests(unittest.TestCase):
    def test_kit_pana_shape_matches(self):
        self.assertEqual(verdict(PANA_LAYOUT, PANA_CDL, 'PANA'), 'match')

    def test_wrong_size_or_direction_fails(self):
        for old, new in [('w=20u l=10u', 'w=19.99u l=10u'), ('w=20u l=10u', 'w=20u l=10.01u'),
                         ('pdiode m=12', 'pdiode m=11'), ('ndiode m=12 w=10u l=10u', 'ndiode m=12 w=10u l=9.99u'),
                         ('DD1 VSS PAD', 'DD1 PAD VSS'), ('DD0 PAD VDD pdiode', 'DD0 PAD VDD ndiode'),
                         ('RR0 PAD PADR', 'RR0 PAD VDD')]:
            with self.subTest(new):
                self.assertEqual(verdict(PANA_LAYOUT, PANA_CDL.replace(old, new), 'PANA'), 'mismatch')

    def test_series_resistors_merge_only_when_equal(self):
        # Review 2026-11-29 M-1: Netgen merges equal series resistors (deck line 81 direction); unequal stay apart.
        one = '.SUBCKT T A B\nR1 A B p2res W=4u L=24u\n.ENDS\n'
        two = '.SUBCKT T A B\nR1 A m p2res W=4u L={0}u\nR2 m B p2res W=4u L={1}u\n.ENDS\n'
        self.assertEqual(verdict(two.format(12, 12), one, 'T'), 'match')
        self.assertEqual(verdict(two.format(10, 14), one, 'T'), 'mismatch')
        self.assertEqual(verdict(two.format(12, 12).replace('R2 m B p2res W=4u', 'R2 m B p2res W=2u'), one, 'T'),
                         'mismatch')

    def test_resistor_ends_and_parallel_split_are_free(self):
        self.assertEqual(verdict(PANA_LAYOUT, PANA_CDL.replace('RR0 PAD PADR', 'RR0 PADR PAD'), 'PANA'), 'match')
        self.assertEqual(verdict(PANA_LAYOUT, PANA_CDL.replace('m=1 w=20u', 'm=2 w=10u'), 'PANA'), 'match')


# Wrong kit auCdl (one cell each) that must not match the kit GDS, and legal rewrites that must.
GPIO_MUTATIONS = [
    ('g1', 'PIC', [('$[p2res] m=1 w=4u l=24u', '$[p2res] m=1 w=4u l=23u')], 'mismatch'),          # resistor L
    ('g2', 'PIC', [('$[p2res] m=1 w=4u l=24u', '$[p2res] m=1 w=3.9u l=24u')], 'mismatch'),        # resistor W
    ('g3', 'PIC', [('RR1 PAD net019', 'RR1 PAD net017')], 'mismatch'),                            # resistor end
    ('g4', 'PIC', [('MNM1 PAD VSS VSS VSS nmos4 W=60u L=700n m=16',
                    'MNM1 PAD VSS VSS VSS nmos4 W=60u L=700n m=15')], 'mismatch'),                 # ESD fingers
    ('g5', 'PIC', [('MM0 net019 VSS VSS VSS nmos4 W=5u', 'MM0 net019 VSS VSS VSS nmos4 W=4.9u')], 'mismatch'),
    ('g6', 'POB4', [('MPM0 PAD net3 VDD VDD pmos4 W=60u', 'MPM0 PAD net3 VDD VDD pmos4 W=59u')], 'mismatch'),
    ('g7', 'POB4', [('XI1 A net3 VDD VSS / INV2', 'XI1 net3 A VDD VSS / INV2')], 'mismatch'),      # connection
    ('g8', 'POB24', [('MNM0 PAD net3 VSS VSS', 'MNM0 PAD net3 VDD VSS')], 'mismatch'),            # source net
    ('g9', 'PBCT4', [('MNM0 PAD net7 VSS VSS', 'MNM0 PAD net3 VSS VSS')], 'mismatch'),            # wrong gate
    ('g10', 'PANA', [('pdiode m=12 w=10u l=10u', 'pdiode m=11 w=10u l=10u')], 'mismatch'),        # diode size
    ('g11', 'PANA', [('ndiode m=12 w=10u l=10u', 'ndiode m=12 w=10u l=9u')], 'mismatch'),
    ('g12', 'PANA', [('DD1 VSS PAD ndiode', 'DD1 PAD VSS ndiode')], 'mismatch'),                  # diode direction
    ('g13', 'PANA', [('$[p2res] m=1 w=20u l=10u', '$[p2res] m=1 w=20u l=11u')], 'mismatch'),
    ('g14', 'PVDD', [('MM0 VDD VSS VSS VSS nmos4 W=720u L=700n m=2',
                      'MM0 VDD VSS VSS VSS nmos4 W=720u L=700n m=1')], 'mismatch'),               # clamp width
    ('g15', 'PVSS', [('MM0 VDD VSS VSS VSS nmos4 W=720u L=700n m=3',
                      'MM0 VDD VSS VSS VSS nmos4 W=720u L=800n m=3')], 'mismatch'),
    ('g16', 'PANA', [('$[p2res] m=1 w=20u', '$[p2res] m=2 w=10u')], 'match'),                     # same parallel W
    ('g17', 'PVDD', [('MM0 VDD VSS VSS VSS nmos4 W=720u L=700n m=2',
                      'MM0 VDD VSS VSS VSS nmos4 W=1440u L=700n m=1')], 'match'),                  # same parallel W
]


@unittest.skipUnless(netgen() and shutil.which('klayout') and kit_folder(),
                     'needs Netgen, KLayout and SSC_TEST_NSPL_KIT (unpacked kit folder)')
class KitGpioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        env = dict(os.environ, SSC_GDS=str(Path(kit_folder())/'ETRI_NSPL_GPIO_250610.gds'),
                   SSC_TOPS=','.join(CELLS), SSC_SPICE_DIR=cls.tmp.name, SSC_JOIN_NETS='VDD,VSS',
                   QT_QPA_PLATFORM='offscreen')
        subprocess.run(['klayout', '-b', '-r', str(ROOT/'scripts/asic/extract.py')], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, timeout=900, check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def layout(self, cell):
        return (Path(self.tmp.name)/(cell+'.spice')).read_text(encoding='utf-8')

    def source(self, cell, edits=()):
        text = (PADS/(cell+'.cdl')).read_text(encoding='utf-8')
        for old, new in edits:
            self.assertEqual(text.count(old), 1, (cell, old))
            text = text.replace(old, new)
        return text

    def test_nine_cells_match_their_cdl(self):
        for cell in CELLS:
            with self.subTest(cell):
                self.assertEqual(verdict(self.layout(cell), self.source(cell), cell), 'match')
        summary = json.loads((Path(self.tmp.name)/'PANA.json').read_text())
        self.assertEqual(summary['device_classes'], {'p2res': 10, 'pdiode': 1, 'ndiode': 1})

    def test_wrong_cdls_fail_and_legal_rewrites_match(self):
        for case, cell, edits, want in GPIO_MUTATIONS:
            with self.subTest(case=case, cell=cell):
                self.assertEqual(verdict(self.layout(cell), self.source(cell, edits), cell), want)

    def test_lone_pad_needs_the_rail_join(self):
        # Without VIRTUAL CONNECT NAME the two VSS rails of a lone pad are two VSS nets on one substrate.
        # Calibre aborted on supply error there (C4); the extractor stops instead of picking one.
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, SSC_GDS=str(Path(kit_folder())/'ETRI_NSPL_GPIO_250610.gds'),
                       SSC_TOP='PIC', SSC_SPICE=str(Path(folder)/'PIC.spice'), QT_QPA_PLATFORM='offscreen')
            env.pop('SSC_TOPS', None)
            env.pop('SSC_JOIN_NETS', None)
            run = subprocess.run(['klayout', '-b', '-r', str(ROOT/'scripts/asic/extract.py')], env=env,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('substrate taps on 2 nets', run.stdout)


# One NMOS (source on a VSS substrate tap) drawn with datatype 0, plus optional extra shapes.
TINY_NMOS = '''
import os, pya
layout = pya.Layout(); layout.dbu = 0.001
top = layout.create_cell('T')
def box(layer, x0, y0, x1, y1, datatype=0):
    top.shapes(layout.layer(layer, datatype)).insert(pya.DBox(x0, y0, x1, y1))
box(11, 0, 0, 6, 2); box(14, -0.5, -0.5, 6.5, 2.5); box(12, 2.75, -1, 3.25, 3)
box(11, 8, 0, 10, 2); box(15, 7.5, -0.5, 10.5, 2.5)
for x in (0.5, 5, 8.5):
    box(31, x, 0.5, x+0.5, 1)
box(32, 0.25, 0.25, 1.25, 4.5); box(32, 0.25, 3.5, 9.25, 4.5); box(32, 8.25, 0.25, 9.25, 4.5)
box(32, 4.75, 0.25, 5.75, 1.25)
top.shapes(layout.layer(42, 0)).insert(pya.DText('VSS', 0.75, 4))
top.shapes(layout.layer(42, 0)).insert(pya.DText('D', 5.25, 0.75))
top.shapes(layout.layer(41, 0)).insert(pya.DText('G', 3, 2.5))
extra = os.environ.get('EXTRA', '')
if extra == 'metal1-datatype1':   # bridges D to the VSS bar on MET1 datatype 1
    box(32, 4.75, 0.25, 5.75, 4.5, datatype=1)
elif extra == 'text-datatype1':   # a text only, no shape
    top.shapes(layout.layer(42, 1)).insert(pya.DText('X', 5.25, 0.75))
elif extra == 'cap-datatype1':
    box(53, 0, 0, 1, 1, datatype=1)
layout.write(os.environ['OUT'])
'''


@unittest.skipUnless(shutil.which('klayout'), 'needs KLayout')
class DatatypeTests(unittest.TestCase):
    """Review 2026-11-29 I-2: the deck reads every datatype of its layer numbers; we read datatype 0 only."""

    def extract(self, extra):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder/'make.py').write_text(TINY_NMOS, encoding='utf-8')
            env = dict(os.environ, OUT=str(folder/'t.gds'), EXTRA=extra, QT_QPA_PLATFORM='offscreen')
            subprocess.run(['klayout', '-b', '-r', str(folder/'make.py')], env=env, check=True, timeout=120,
                           stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
            env = dict(os.environ, SSC_GDS=str(folder/'t.gds'), SSC_TOP='T', SSC_SPICE=str(folder/'t.spice'),
                       QT_QPA_PLATFORM='offscreen')
            for name in ('SSC_TOPS', 'SSC_JOIN_NETS'):
                env.pop(name, None)
            run = subprocess.run(['klayout', '-b', '-r', str(ROOT/'scripts/asic/extract.py')], env=env,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300)
            spice = (folder/'t.spice').read_text() if (folder/'t.spice').is_file() else ''
            return run.returncode, run.stdout, spice

    def test_datatype_zero_extracts(self):
        for extra in ('', 'text-datatype1'):  # a text on another datatype is not a shape
            with self.subTest(extra or 'plain'):
                code, log, spice = self.extract(extra)
                self.assertEqual(code, 0, log)
                self.assertRegex(spice, r'(?m)^M\S+ D G VSS VSS nmos4 ')

    def test_other_datatype_shapes_stop(self):
        for extra, layer in (('metal1-datatype1', '32/1'), ('cap-datatype1', '53/1')):
            with self.subTest(extra):
                code, log, _spice = self.extract(extra)
                self.assertNotEqual(code, 0)
                self.assertIn('non-zero datatype', log)
                self.assertIn(layer, log)


# Remove the top-level metal that joins the core supply ring to the pad ring (chip.py routes).
CUT_FEED = '''
import json, os, pya
layout = pya.Layout(); layout.read(os.environ['GDS'])
top = layout.cell('ternary8_sop28')
net = os.environ['NET']
for route in json.loads(open(os.environ['ASSEMBLY']).read())['routes']:
    if route['net'] != net or 'box' not in route or route.get('layer') not in (34, 36):
        continue
    box = pya.DBox(*route['box']).to_itype(layout.dbu)
    shapes = top.shapes(layout.layer(route['layer'], 0))
    for shape in list(shapes.each_overlapping(box)):
        shapes.erase(shape)
options = pya.SaveLayoutOptions(); options.gds2_write_timestamps = False
layout.write(os.environ['OUT'], options)
'''


@unittest.skipUnless(netgen() and shutil.which('klayout') and os.environ.get('SSC_TEST_CHIP_RUN'),
                     'needs Netgen, KLayout and SSC_TEST_CHIP_RUN (a run_asic.py --target chip result folder)')
class ChipRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flow = Path(os.environ['SSC_TEST_CHIP_RUN'])
        cls.tmp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.tmp.name)
        for name in ('schematic.spice', 'cells.spice'):
            shutil.copyfile(cls.flow/'lvs'/name, cls.folder/name)
        plan = dict(json.loads((cls.flow/'chip-plan.json').read_text()), top='ternary8_sop28')
        cls.plan = plan
        cls.source = chip_lvs.build_source(plan, cls.folder/'schematic.spice', 'v_ternary8_top')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def compare(self, name, source=None, gds=None):
        path = self.folder/(name+'.spice')
        path.write_text(source or self.source, encoding='utf-8')
        return chip_lvs.compare(gds or self.flow/'ternary8_sop28.gds', 'ternary8_sop28', path,
                                self.folder/name)['status']

    def edit(self, old, new):
        self.assertEqual(self.source.count(old), 1, old)
        return self.source.replace(old, new)

    def test_chip_matches_and_wrong_sources_fail(self):
        self.assertEqual(self.compare('same'), 'pass')
        pics = [r for r in sorted(self.plan['pads'], key=lambda r: r['number']) if r['master'] == 'PIC']
        a, b = pics[0], pics[1]
        line_a = f"XPAD{a['number']:02d} {a['net']} VDD VSS {chip_lvs.core_net(a['net'])} PIC"
        line_b = f"XPAD{b['number']:02d} {b['net']} VDD VSS {chip_lvs.core_net(b['net'])} PIC"
        swapped = self.edit(line_a, line_a.replace(chip_lvs.core_net(a['net']), chip_lvs.core_net(b['net'])))
        swapped = swapped.replace(line_b, line_b.replace(chip_lvs.core_net(b['net']), chip_lvs.core_net(a['net'])))
        vss = [r for r in self.plan['pads'] if r['master'] == 'PVSS'][0]
        cases = {
            'pad-core-swap': swapped,                                                     # two inputs crossed
            'pad-resistor': self.edit('$[p2res] m=1 w=4u l=24u', '$[p2res] m=1 w=4u l=20u'),
            'pad-esd': self.edit('MNM1 PAD VSS VSS VSS nmos4 W=60u L=700n m=16',
                                 'MNM1 PAD VSS VSS VSS nmos4 W=60u L=700n m=14'),
            'missing-pvss': self.edit(f"XPAD{vss['number']:02d} VDD VSS PVSS\n", ''),     # one clamp less
        }
        for name, source in cases.items():
            with self.subTest(name):
                self.assertEqual(self.compare(name, source), 'fail')

    def test_cut_supply_feed_fails(self):
        # The core ring joined to the pad ring only through the substrate would be a hidden open if the
        # substrate joined every tap net; the soft connection (deck SCONNECT) keeps the core VSS apart.
        for net in ('VSS', 'VDD'):
            with self.subTest(net):
                gds = self.folder/f'cut-{net}.gds'
                script = self.folder/'cut.py'
                script.write_text(CUT_FEED, encoding='utf-8')
                env = dict(os.environ, GDS=str(self.flow/'ternary8_sop28.gds'), OUT=str(gds), NET=net,
                           ASSEMBLY=str(self.flow/'ternary8_sop28.json'), QT_QPA_PLATFORM='offscreen')
                subprocess.run(['klayout', '-b', '-r', str(script)], env=env, check=True, timeout=300,
                               stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
                self.assertEqual(self.compare(f'cut-{net}', gds=gds), 'fail')


if __name__ == '__main__':
    unittest.main()
