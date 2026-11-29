"""SOP28 plan from verification/asic/pinmap.toml: 17 used pads, 11 NC, same placement as team 3 candidate A."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts'))
from asic.pinplan import make_plan, tcl

PINMAP = ROOT/'verification/asic/pinmap.toml'
# Core die of the current flow (width+32, height+72 for 247,564.8 um2 at 30 %).
WIDTH, HEIGHT = 940.8, 1008

# Team 3 candidate A (circuit-team-03 src/physical/chiptop/pinmap_candidateA.tsv), number -> (side, net, master).
TEAM3 = {1: ('left', 'VDD', 'PVDD'), 2: ('left', 'CLK', 'PIC'), 3: ('left', 'VSS', 'PVSS'),
         4: ('left', 'RST_N', 'PIC'), 5: ('left', 'IN_VALID', 'PIC'), 6: ('left', 'IN[0]', 'PIC'),
         7: ('left', 'IN[1]', 'PIC'), 8: ('bottom', 'IN[2]', 'PIC'), 9: ('bottom', 'IN[3]', 'PIC'),
         15: ('right', 'VSS', 'PVSS'), 16: ('right', 'OUT[0]', 'POB4'), 17: ('right', 'OUT[1]', 'POB4'),
         18: ('right', 'OUT[2]', 'POB4'), 19: ('right', 'OUT[3]', 'POB4'), 20: ('right', 'OUT_VALID', 'POB4'),
         21: ('right', 'VDD', 'PVDD'), 22: ('top', 'IN_READY', 'POB4')}
NC = [10, 11, 12, 13, 14, 23, 24, 25, 26, 27, 28]


def plan_from(text):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/'pinmap.toml'
        path.write_text(text)
        return make_plan(path, WIDTH, HEIGHT)


BASE = PINMAP.read_text()


class RepositoryPinmapTests(unittest.TestCase):
    def setUp(self):
        self.plan = make_plan(PINMAP, WIDTH, HEIGHT)

    def test_status_approved_but_budget_review_stays(self):
        self.assertEqual(self.plan['status'], 'approved')
        self.assertTrue(self.plan['pin_budget_review_required'])

    def test_seventeen_used_and_eleven_nc_within_contract(self):
        self.assertEqual(self.plan['used_pins'], 17)
        self.assertLessEqual(self.plan['used_pins'], self.plan['guide_used_pin_limit'])
        self.assertEqual(self.plan['guide_used_pin_limit'], 25)
        self.assertEqual([row['number'] for row in self.plan['nc_pads']], NC)

    def test_same_assignment_as_team3_candidate_a(self):
        got = {row['number']: (row['side'], row['net'], row['master']) for row in self.plan['pads']}
        self.assertEqual(got, TEAM3)

    def test_every_frame_position_once(self):
        numbers = sorted([row['number'] for row in self.plan['pads']]+[row['number'] for row in self.plan['nc_pads']])
        self.assertEqual(numbers, list(range(1, 29)))
        centers = sorted(tuple(row['pad']) for row in self.plan['pads']+self.plan['nc_pads'])
        self.assertEqual(len(set(centers)), 28)

    def test_counterclockwise_numbering(self):
        pads = {row['number']: row['pad'] for row in self.plan['pads']+self.plan['nc_pads']}
        self.assertEqual(pads[1], [140, 1355])
        self.assertEqual(pads[7], [140, 545])
        self.assertEqual(pads[8], [545, 140])
        self.assertEqual(pads[14], [1355, 140])
        self.assertEqual(pads[15], [1760, 545])
        self.assertEqual(pads[21], [1760, 1355])
        self.assertEqual(pads[22], [1355, 1760])
        self.assertEqual(pads[28], [545, 1760])

    def test_top_gpio_is_rotated_180(self):
        # R180 like team 3: the POB4 core-side pin (local x 6.75) lands at pad x + 60 - 6.75.
        row = next(r for r in self.plan['pads'] if r['number'] == 22)
        self.assertEqual(row['gpio'], [1408.25, 1458.5])

    def test_core_pins_follow_pad_order_on_each_side(self):
        pins = {p['name']: p for p in self.plan['core_pins']}
        self.assertEqual(len(pins), 13)
        left = [r['net'] for r in sorted(self.plan['pads'], key=lambda r: -r['pad'][1])
                if r['side'] == 'left' and 'core' in r]
        ys = [pins[name]['point'][1] for name in left]
        self.assertEqual(ys, sorted(ys, reverse=True))
        self.assertEqual(pins['IN_READY']['layer'], 'MET2')
        self.assertEqual(pins['IN_READY']['point'][1], HEIGHT-3)
        for pin in pins.values():
            self.assertTrue(0 <= pin['point'][0] <= WIDTH and 0 <= pin['point'][1] <= HEIGHT)

    def test_power_pads_strap_to_core_and_have_no_core_pin(self):
        power = [r for r in self.plan['pads'] if r['net'] in ('VDD', 'VSS')]
        self.assertEqual(sorted(r['number'] for r in power), [1, 3, 15, 21])
        self.assertTrue(all(r['side'] in ('left', 'right') and 'core' not in r for r in power))

    def test_tcl_places_only_signal_pins(self):
        self.assertEqual(tcl(self.plan).count('place_pin'), 13)


class PinmapValidationTests(unittest.TestCase):
    def test_position_listed_twice_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'exactly once'):
            plan_from(BASE.replace('nc_pads = [10,', 'nc_pads = [1, 10,'))

    def test_missing_position_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'exactly once'):
            plan_from(BASE.replace('nc_pads = [10,', 'nc_pads = ['))

    def test_used_pins_over_limit_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'used pins'):
            plan_from(BASE.replace('guide_used_pin_limit = 25', 'guide_used_pin_limit = 16'))

    def test_power_on_top_is_rejected(self):
        text = BASE.replace('vdd_pads = [1, 21]', 'vdd_pads = [1, 21, 23]').replace('nc_pads = [10, 11, 12, 13, 14, 23,',
                                                                                    'nc_pads = [10, 11, 12, 13, 14,')
        with self.assertRaisesRegex(ValueError, 'left or right'):
            plan_from(text)


if __name__ == '__main__':
    unittest.main()
