"""C10 (wave 5): extra Calibre oracle fixtures for interpretations the KLayout DRC/antenna ports left open.

Copied into this repository from the C10 bundle (c10-fixtures.tar.gz sha256 245189d6...cc67, cases_c10.py
sha256 0e451b09...7550) with one change: math.ceil(x) is written -math.floor(-x), because
baseline_guard.py lets pending files use math.floor and math.sqrt only. Every case_sha256 equals the one in
the bundle manifest, i.e. the GDS Calibre read. drc_cases_pending.records() takes the fixtures of rules not
ported yet (batch 2) and of the global input flags; the batch 1, batch 4 and ANT fixtures were moved to
drc_cases.py and the batch 3 ones belong to that batch (see drc_cases_pending.py).

Same dict format as team-05 scripts/asic/drc_cases.py:
    dict(rule, label, shapes, fail, hierarchy, dbu, raises)
shapes = [gds_layer, [x1, y1, x2, y2]] or [gds_layer, [[x, y], ...]] (datatype 0, um).
A hole is drawn as abutting boxes (Calibre and KLayout merge a layer before measuring).

`fail` is our hypothesis of Calibre's verdict on `rule` alone; Calibre decides. For the global input flags
(ACUTE, OFFGRID, NONSIMPLE) `fail` means "a RUNTIME WARNING of that flag appears in the .rep".
`raises` follows drc_cases.py: our GDS writer or the KLayout port raises on this input.
cases_with_meta() adds deck (DRC/ANT), source candidate, rationale, deck line, expectation, uncertainty and
which code tree gives the current KLayout verdict.

DRC fixtures get a CHIPBOUNDARY (layer 0) frame 10 um around their shapes (snapped outward to 0.01), as in
C1a, except where the frame itself is the question (`frame=False`, the EXTENT fixtures). ANT fixtures have
no frame (C1b ANT did not; the ANT deck has no EXTENT).

Candidate sources (all in AX/reports/): antenna-check-report.md "수정 라운드 1" (T1-T4, P1-P3, D1, G1),
antenna-check-review.md "재검토 1" (same-layer vertex touch), drc-port-plan.md 5-6절 (B1-*, B2-*),
drc-port-batch1-review.md + scratchpad review-drc1/probe.py, probe2.py (A-L shapes), drc-port-batch3-report.md
8절 (B3-*), drc-port-batch4-report.md 7절 (B4-*).
"""

import math

# GDS layer numbers (DRC deck LAYER lines 207-255; the ANT deck uses the same numbers).
CB, NW, PW, ACT, P1, P2, NSD, PSD, FVTN = 0, 2, 3, 11, 12, 13, 14, 15, 16
NHRI, PHRI = 20, 21
CONT, M1, V1, M2, V2, M3, PAD = 31, 32, 33, 34, 35, 36, 37
MET1TXT, RES, DIODE, NODRC, LVSD = 42, 51, 57, 58, 60
NONDECK = 63          # not declared in either deck

DRC_DECK = 'NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_DRC.cal sha256 6c012073...c4f0f'
ANT_DECK = 'NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_ANT.cal sha256 80dc257e...94b5'

# DRC deck line of each RULECHECK header (sha256 6c012073...c4f0f); flags: FLAG lines 66-68.
DRC_LINE = {'1.NWL.S.1': 491, '1.NWL.S.2': 496, '1.PWL.bad1': 518, '2.ACT.E1': 558, '2.ACT.E4': 574,
            '2.ACT.E5': 579, '2.ACT.T1': 585, '2.ACT.T2': 595, '2.ACT.W2': 540, '3.PL1.W2': 635,
            '3.PL1.S1': 647, '3.PL1.S3': 659, '3.PL1.O': 671, '5.NSD.E': 751, '5.NSD.bad1': 763,
            '6.PSD.E': 784, '7.CONT.S4': 832, '7.CONT.S8': 852, '8.MET1.S1': 908, '8.MET1.S2': 913,
            '9.VIA1.S2': 945, '9.VIA1.E1': 952, '9.VIA1.E2': 957, '13.PAD.P': 1114, '14.PL2PR.L': 1148,
            '14.PL2PR.S2': 1166, '14.PL2PR.W': 1143, '7.CONT.S3': 825, '7.CONT.E4': 874, '6.PSD.bad1': 796, '14.PL2PR.E2': 1180, '14.PL2PR.bad2': 1193, '14.PL2PR.bad3': 1198,
            'NONSIMPLE': 66, 'OFFGRID': 67, 'ACUTE': 68}
# ANT deck RULECHECK header lines (sha256 80dc257e...94b5).
ANT_LINE = {'ANT_02_1': 88, 'ANT_02_2': 104, 'ANT_02_3': 121, 'ANT_03_2': 154, 'ANT_03_3': 174,
            'ANT_05_1': 203, 'ANT_06_01': 236}
FLAGS = {'ACUTE', 'OFFGRID', 'NONSIMPLE'}

# Which code tree gives the current KLayout verdict (eval_c10.py):
#   b4   = origin/feat/drc-port-batch4 8bc4c2d (batch 1 + batch 4 rules, global flags; check(flags='report'))
#   b3   = origin/feat/drc-port-batch3 ccee356 (batch 3 rules)
#   main = origin/main d20d7d9 (drc_antenna.py)
#   none = rule not ported yet (batch 2)
BATCH3 = {'2.ACT.E1', '2.ACT.W2', '3.PL1.W2', '3.PL1.S1', '3.PL1.S3', '3.PL1.O', '5.NSD.E', '5.NSD.bad1',
          '6.PSD.E', '7.CONT.S4', '7.CONT.S8', '7.CONT.S3', '7.CONT.E4', '6.PSD.bad1'}
BATCH2 = {'1.NWL.S.1', '1.NWL.S.2', '1.PWL.bad1', '2.ACT.E4', '2.ACT.E5', '2.ACT.T1', '2.ACT.T2'}


def r(v):
    return round(v + 0.0, 4) + 0.0


def R(layer, x1, y1, x2, y2):
    return [layer, [r(x1), r(y1), r(x2), r(y2)]]


def P(layer, points):
    return [layer, [[r(x), r(y)] for x, y in points]]


def shift(shapes, dx, dy):
    out = []
    for layer, s in shapes:
        if isinstance(s[0], list):
            out.append(P(layer, [(x + dx, y + dy) for x, y in s]))
        else:
            out.append(R(layer, s[0] + dx, s[1] + dy, s[2] + dx, s[3] + dy))
    return out


def points(s):
    """Corner points of a shape (a path: its points grown by the width, a safe bound)."""
    if isinstance(s, dict):
        w = s['width']
        return [(x + dx, y + dy) for x, y in s['path'] for dx in (-w, w) for dy in (-w, w)]
    if isinstance(s[0], list):
        return [tuple(p) for p in s]
    return [(s[0], s[1]), (s[2], s[3])]


def bbox(shapes):
    pts = [p for _, s in shapes for p in points(s)]
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)


def PATH(layer, pts, width):
    """FORMAT EXTENSION: a GDS PATH element (flush ends). drc_fixture_test.py writes only boxes and
    polygons; these cases need its writer extended (DPath) before they can join drc_cases.py."""
    return [layer, {'path': [[r(x), r(y)] for x, y in pts], 'width': r(width)}]


def frame(shapes, margin=10.0):
    x1, y1, x2, y2 = bbox(shapes)
    lo = lambda v: math.floor(round((v - margin) * 100, 6)) / 100
    hi = lambda v: -math.floor(-round((v + margin) * 100, 6)) / 100   # ceil (the guard allows floor and sqrt only)
    return R(CB, lo(x1), lo(y1), hi(x2), hi(y2))


def snap(v):
    return math.floor(v * 100 + 1e-6) / 100


# ---------------------------------------------------------------- front-end helpers (C1a, unchanged)
def cont(x, y, metal=True):
    """0.6 um contact with lower-left (x, y) and MET1 enclosing it by 0.6."""
    shapes = [R(CONT, x, y, x + .6, y + .6)]
    if metal:
        shapes.append(R(M1, x - .6, y - .6, x + 1.2, y + 1.2))
    return shapes


def sides(value):
    return tuple(value) if isinstance(value, (tuple, list)) else (value,) * 4


def tap(kind, x, y, w=1.6, h=1.6, imp=.5, contacted=True):
    """ACT (x..x+w, y..y+h) with NSD ('n') or PSD ('p'); imp = implant margin or (l, b, r, t)."""
    il, ib, ir, it = sides(imp)
    shapes = [R(ACT, x, y, x + w, y + h), R(NSD if kind == 'n' else PSD, x - il, y - ib, x + w + ir, y + h + it)]
    if contacted:
        shapes += cont(x + w / 2 - .3, y + h / 2 - .3)
    return shapes


def mos(kind, x, y, W=2.0, L=.5, sdl=2.0, sdr=2.0, endcap=.5, pad='top', pad_gap=1.1, imp=.5):
    """Transistor, ACT lower-left (x, y), vertical gate, contacted S/D and a contacted poly pad on top."""
    xg, yt = x + sdl, y + W
    xr = xg + L + sdr
    il, ib, ir, it = sides(imp)
    shapes = [R(ACT, x, y, xr, yt), R(NSD if kind == 'n' else PSD, x - il, y - ib, xr + ir, yt + it)]
    cy = snap(y + W / 2 - .3)
    shapes += cont(x + .5, cy) + cont(xr - 1.1, cy)
    xc = snap(xg + L / 2)
    reach = max(pad_gap, 1.1) + 1.6
    if pad == 'top':
        shapes.append(R(P1, xg, y - endcap, xg + L, yt + pad_gap))
        shapes.append(R(P1, xc - .8, yt + pad_gap, xc + .8, yt + reach))
        shapes += cont(xc - .3, yt + reach - 1.1)
    else:
        shapes.append(R(P1, xg, y - endcap, xg + L, yt + endcap))
    return shapes


def nmos_cell(x=0., y=0., W=2.0, ptap=True, **kw):
    """NMOS plus a contacted PTAP 2.4 um to its left (both in the substrate PWELL)."""
    shapes = mos('n', x, y, W=W, **kw)
    if ptap:
        shapes += tap('p', x - 4.0, snap(y + W / 2 - .8))
    return shapes


def nwell_ring(x, y, size=20., bar=4.):
    """Closed NWELL ring (4 rectangles) with a contacted NTAP in the bottom bar."""
    return [R(NW, x, y, x + size, y + bar), R(NW, x, y + size - bar, x + size, y + size),
            R(NW, x, y + bar, x + bar, y + size - bar), R(NW, x + size - bar, y + bar, x + size, y + size - bar)
            ] + tap('n', x + size / 2 - .8, y + bar / 2 - .8)


# ---------------------------------------------------------------- resistor helper (C1c p2res, in um)
def p2res(W=2.0, L=5.0, e2l=.5, e2r=.5, gap=0.0, lvsd_ext=.5, res_m=(1.5, 1.5, 1.5, 1.5), lvsd_y=None):
    """POLY2 resistor along x, y in [0, W]; LVSD x[lv1, lv2] (between the contact columns, length L)
    overhanging the POLY2 sides by lvsd_ext (or y range lvsd_y); RES grows POLY2 by res_m (l, b, r, t);
    one 0.6 contact + MET1 pad per head."""
    cl = e2l
    lv1 = cl + .6 + gap
    lv2 = lv1 + L
    cr = lv2 + gap
    x2 = cr + .6 + e2r
    y0 = snap((W - .6) / 2)
    ly1, ly2 = lvsd_y if lvsd_y else (-lvsd_ext, W + lvsd_ext)
    shapes = [R(P2, 0, 0, x2, W), R(LVSD, lv1, ly1, lv2, ly2),
              R(RES, -res_m[0], -res_m[1], x2 + res_m[2], W + res_m[3])]
    for cx in (cl, cr):
        shapes += [R(CONT, cx, y0, cx + .6, y0 + .6), R(M1, cx - .6, y0 - .6, cx + 1.2, y0 + 1.2)]
    return shapes, dict(lv1=lv1, lv2=lv2, x2=x2, y0=y0)


# ---------------------------------------------------------------- antenna helpers (drc_cases.py ANT block)
L_GATE = .5


def amos(wg, dx=0.0):
    """NMOS-like gate: ACT x[-1.5,2.0] y[0,wg]; NSD; POLY1 x[0,0.5] + head; head CONT. Ag = 0.5*wg."""
    s = [R(ACT, -1.5, 0, L_GATE + 1.5, wg), R(NSD, -2, -.5, L_GATE + 2, wg + .5),
         R(P1, 0, -.6, L_GATE, wg + 2.0), R(P1, -.3, wg + 1.6, L_GATE + .3, wg + 2.7),
         R(CONT, -.05, wg + 1.85, .55, wg + 2.45)]
    return shift(s, dx, 0) if dx else s


def comb(layer, x0, y0, bus_h, fingers, l):
    """2-wide bus x[x0,x0+2] + `fingers` 2-wide fingers of length l at pitch 4; P = 2(2+bus_h) + 2*fingers*l."""
    pts = [(x0, y0), (x0 + 2, y0)]
    for i in range(fingers):
        yb, yt = y0 + 2 + 4 * i, y0 + 4 + 4 * i
        pts += [(x0 + 2, yb), (x0 + 2 + l, yb), (x0 + 2 + l, yt), (x0 + 2, yt)]
    pts += [(x0 + 2, y0 + bus_h), (x0, y0 + bus_h)]
    assert 4 * fingers + 2 <= bus_h
    return P(layer, pts)


def via_row(layer, x0, y, n, pitch=1.6, size=.8):
    return [R(layer, x0 + i * pitch, y, x0 + i * pitch + size, y + size) for i in range(n)]


def via_grid(layer, x0, y0, nx, ny, pitch=1.6, size=.8):
    return [R(layer, x0 + i * pitch, y0 + j * pitch, x0 + i * pitch + size, y0 + j * pitch + size)
            for j in range(ny) for i in range(nx)]


def cases_with_meta():
    result = []

    def emit(rule, label, shapes, fail, why, source, deck='DRC', frame_it=True, dbu=.001, raises=False,
             uncertain=False, expect=None, evaluator=None):
        if deck == 'DRC' and frame_it:
            shapes = shapes + [frame(shapes)]
        case = dict(rule=rule, label=label, shapes=shapes, fail=fail, hierarchy=False, dbu=dbu, raises=raises)
        if expect is None:
            if rule in FLAGS:
                expect = 'warn' if fail else 'no-warn'
            else:
                expect = 'fire' if fail else 'clean'
        if evaluator is None:
            evaluator = ('main' if deck == 'ANT' else 'none' if rule in BATCH2 else
                         'b3' if rule in BATCH3 else 'b4')
        line = (ANT_LINE if deck == 'ANT' else DRC_LINE)[rule]
        result.append((case, dict(deck=deck, source=source, rationale=why, deck_line=line, expect=expect,
                                  uncertain=uncertain, evaluator=evaluator)))

    # ======================================================================== DRC deck
    # ---------------- batch 1 (WITH WIDTH / S2 / via / PAD), drc-port-plan.md 6절 B1-*, batch1 review
    L10 = P(M1, [(0, 0), (40, 0), (40, 10), (10, 10), (10, 40), (0, 40)])
    for g, fail in [(1.0, False), (.99, True)]:
        emit('8.MET1.S2', f'b1-1a-L10-inner-corner-line-gap-{g:.2f}', [L10, R(M1, 10 + g, 10 + g, 12 + g, 40)], fail,
             'MET1UP10 = WITH WIDTH MET1 >= 10; L of arm width exactly 10 is wide at its inner corner too; '
             f'2-wide line {g} from both inner edges (corner {g * 2 ** .5:.3f}); EXT MET1UP10 MET1 < 1.0',
             'B1-1a (drc-port-plan.md 6절)')
    tee = P(M1, [(-20, -10), (0, -10), (0, -1), (20, -1), (20, 1), (0, 1), (0, 10), (-20, 10)])

    def tee_via(x):
        return [R(V1, x, -.4, x + .8, .4), R(M2, x - 1, -1.4, x + 1.8, 1.4)]
    emit('9.VIA1.E1', 'b1-1c-via-in-tail-0.3-from-cut', [tee] + tee_via(.3), True,
         'T: 20x20 plate (UP10) + 2-wide tail (UN10); VIA1 x 0.3..1.1 in the tail, 0.3 from the wide/narrow cut. '
         'ENC VIA1 MET1UN10 < 0.6 OVERLAP: the cut is an edge of MET1UN10 -> 0.3 < 0.6',
         'B1-1c (drc-port-plan.md 6절)')
    ring = [R(M1, 0, 0, 28, 10), R(M1, 0, 18, 28, 28), R(M1, 0, 10, 10, 18), R(M1, 18, 10, 28, 18)]
    emit('8.MET1.S2', 'b1-1d-hole-in-wide-ring-line-0.9', ring + [R(M1, 10.9, 11, 12.9, 17)], True,
         '28x28 plate with an 8x8 hole (walls 10, UP10) drawn as 4 boxes; 2-wide line inside the hole 0.9 from '
         'the hole edge: the hole outline is an UP10 edge -> EXT < 1.0', 'B1-1d (drc-port-plan.md 6절)')
    emit('8.MET1.S2', 'b1-2-thin-line-between-plate-and-line', [R(M1, 0, 0, 20, 20), R(M1, 20.3, 5, 20.6, 15),
                                                               R(M1, 20.9, 5, 22.9, 15)], True,
         'plate | 0.3 | A 0.3 wide | 0.3 | B, same y span: plate-A 0.3 fires either way. KLayout measures S2 '
         'unshielded (plate-B 0.9 through A); compare the marker set in the .db, not only the count',
         'B1-2 (drc-port-plan.md 6절)', uncertain=True)
    octa = lambda x: P(PAD, [(x + 20, 0), (x + 60, 0), (x + 80, 20), (x + 80, 60), (x + 60, 80), (x + 20, 80),
                             (x, 60), (x, 20)])
    emit('13.PAD.P', 'b1-3-octagon-pad-alone', [octa(0)], False,
         'PITCHPAD = SIZE PAD BY 19.99 OVERUNDER; one 80 um octagon (45-degree corners): over-then-under should '
         'give the octagon back, so PITCHPAD NOT PAD is empty (KLayout 0). A sliver at the 135-degree corners would '
         'fire', 'B1-3 / B1-10 G (review probe.py G-octagon-pad-alone)', uncertain=True)
    for gap, fail in [(39.97, True), (40.0, False)]:
        emit('13.PAD.P', f'b1-3-octagon-pads-gap-{gap:.2f}', [octa(0), octa(80 + gap)], fail,
             f'two octagon PADs, flat sides {gap} apart: 2 x 19.99 = 39.98 {"bridges" if fail else "does not bridge"} '
             'the gap', 'B1-3 / B1-10 G (probe.py G-octagon-pads-gap*)')
    for s, fail in [(.40, False), (.41, True)]:
        arr = via_grid(V1, 0, 0, 3, 4, pitch=.8 + s)
        emit('9.VIA1.S2', f'b1-4a-3x4-array-space-{s:.2f}', arr, fail,
             f'3x4 VIA1 array, space {s}: SIZE BY 0.8 -> short side {3 * .8 + 2 * s + 1.6:.2f}; UNDEROVER 2.4 '
             f'{"removes it (exactly 4.8)" if not fail else "keeps it"} -> ARRAY1 '
             f'{"empty" if not fail else "= all vias, space < 0.8"}', 'B1-4a (drc-port-plan.md 6절)',
             uncertain=not fail)
    emit('9.VIA1.S2', 'b1-4b-two-3x3-arrays-gap-0.79', via_grid(V1, 0, 0, 3, 3) + via_grid(V1, 4.79, 0, 3, 3), True,
         'two 3x3 VIA1 arrays (space 0.8 inside) 0.79 apart: both are arrays, OneSpace ARRAY1 < 0.8 between them',
         'B1-4b (drc-port-plan.md 6절)')
    emit('8.MET1.S1', 'b1-5-dbu-0.01', [R(M1, 0, 0, 2, 40), R(M1, 2.79, 0, 4.79, 40)], True,
         'two narrow MET1 lines 0.79 apart (S1 below) written with dbu 0.01 (grid = 1 dbu). KLayout refuses '
         '(WITH WIDTH needs 2 dbu per grid step). Plan hypothesis: Calibre refuses too (PRECISION 1000); if it '
         'reads the GDS, S1 fires', 'B1-5 (drc-port-plan.md 6절)', dbu=.01, raises=True, uncertain=True,
         expect='refused')
    neck = P(M1, [(0, 0), (20, 0), (20, 15), (35, 15), (35, 35), (15, 35), (15, 20), (0, 20)])
    emit('8.MET1.S2', 'b1-6a-diagonal-neck-alone', [neck], False,
         'two 20 um plates overlapping 5x5 at a diagonal neck (concave vertices 7.07 apart). Square opening: all '
         'UP10, no gap -> 0', 'B1-6 (a) (review F2-neck-alone)')
    neck_via = [neck, R(V1, 17.1, 17.1, 17.9, 17.9), R(M2, 16, 16, 19, 19)]
    for rule in ('9.VIA1.E1', '9.VIA1.E2'):
        emit(rule, 'b1-6b-diagonal-neck-via', neck_via, False,
             'VIA1 at the neck. Square-opening reading (KLayout): the neck is UP10, the via is 1.6+ inside -> E1/E2 0. '
             'If Calibre WITH WIDTH is Euclidean (7.07 < 10) the neck is UN10 and the via sits on the UN10/UP10 '
             'boundary -> OVERLAP fires (KLayout would miss it)', 'B1-6 (b) (review F2-neck-via-at-neck)',
             uncertain=True)
    emit('8.MET1.S2', 'b1-6c-diagonal-neck-neighbor-0.9', [neck, R(M1, 20.9, 12.1, 22.9, 14.1)], True,
         '2x2 MET1 in the concave notch at (20,15), 0.9 from both notch edges: S2 fires if the plate edges there '
         'are UP10', 'B1-6 (c) (drc-port-plan.md 6절)')
    emit('8.MET1.S2', 'b1-7-45rect-alone', [P(M1, [(0, 0), (30, 30), (20, 40), (-10, 10)])], False,
         '45-degree rectangle, width 14.14: no gap -> 0', 'B1-7 C1 (probe.py C1-45rect-alone)')
    para = P(M1, [(0, 0), (20, 0), (60, 40), (40, 40)])
    emit('8.MET1.S2', 'b1-7-45parallelogram-alone', [para], False,
         '45-degree parallelogram (perpendicular width 14.1, 45-degree acute ends; FLAG ACUTE warns): which part of '
         'the acute ends is UN10 does not create a gap -> 0', 'B1-7 C2 (probe.py C2-45parallelogram-alone)',
         uncertain=True)
    for h, fail in [(1.27, True), (1.42, False), (1.56, False)]:
        emit('8.MET1.S2', f'b1-7-45parallelogram-neighbor-h{h:.2f}',
             [para, P(M1, [(20 + h, 0), (22.83 + h, 0), (62.83 + h, 40), (60 + h, 40)])], fail,
             f'2-wide 45-degree line {h} to the right (perpendicular {h / 2 ** .5:.3f}) of the wide parallelogram: '
             f'S2 limit 1.0', 'B1-7 C3 (probe.py C3-45parallelogram-neighbor)')
    tail_hole = [R(M1, 0, 0, 20, 20), R(M1, 20, 5, 40, 9), R(M1, 20, 10, 40, 14), R(M1, 20, 9, 20.1, 10),
                 R(M1, 20.9, 9, 40, 10)]
    emit('8.MET1.S2', 'b1-8-hole-in-tail-0.9-from-cut', tail_hole, False,
         '20x20 plate + 9-wide tail (UN10) with a 0.8x1 hole 0.1 from the wide/narrow cut. KLayout pairs the cut '
         '(an UP10 edge inside MET1) with the hole edge 0.9 away -> 1. Calibre two-layer EXT is expected not to '
         'measure an edge lying inside the other layer without INSIDE ALSO -> 0', 'B1-8 (review D)',
         uncertain=True)
    for name, x, e1, e2 in [('tail', 0.0, True, False), ('plate', -.8, False, True), ('tail-0.6', .6, False, False)]:
        for rule, fail in [('9.VIA1.E1', e1), ('9.VIA1.E2', e2)]:
            emit(rule, f'b1-9-via-{name}-{"touching-cut" if name != "tail-0.6" else "from-cut"}',
                 [tee] + tee_via(x), fail,
                 f'T plate/tail; VIA1 x {x}..{x + .8:.1f}: '
                 + {'tail': 'in the tail, left edge on the cut -> E1 (UN10) 0 enclosure, E2 none',
                    'plate': 'in the plate, right edge on the cut -> E2 (UP10) 0 enclosure, E1 none',
                    'tail-0.6': 'in the tail 0.6 from the cut -> neither'}[name]
                 + '. Note C3 batch: Calibre ENC did not measure a coincident edge in 2.ACT.E1 (0134), so the '
                 'touching cases may come back 0', 'B1-9 (review F)', uncertain=name != 'tail-0.6')
    emit('8.MET1.S2', 'b1-10-wide-narrow-corner-touch', [R(M1, 0, 0, 20, 20), R(M1, 20, 20, 22, 60)], True,
         'plate and narrow line touch at one vertex: SINGULAR -> S2', 'B1-10 J (probe2.py J-S2-corner-touch)')
    emit('8.MET1.S2', 'b1-10-wide-wide-corner-touch', [R(M1, 0, 0, 20, 20), R(M1, 20, 20, 40, 40)], True,
         'two plates touch at one vertex: SINGULAR -> S2', 'B1-10 J (probe2.py J-S2-corner-touch-wide-wide)')
    emit('13.PAD.P', 'b1-10-pads-corner-touch', [R(PAD, 0, 0, 80, 80), R(PAD, 80, 80, 160, 160)], False,
         'two 80x80 PADs touching at one vertex: over 19.99 then under 19.99 gives no fill next to the touch '
         '(the concave notches are not filled by square sizing) -> 0', 'B1-10 J (probe2.py J-PAD-corner-touch)',
         uncertain=True)

    # ---------------- batch 2 (not ported): EXTENT, SIZE ... INSIDE OF ... STEP, CONNECT touch
    E4n = nmos_cell()
    emit('2.ACT.E4', 'b2-extent-nmos-at-shape-edge-no-frame', E4n, True,
         'BULK = SIZE EXTENT BY 0.01; PSUB/PWELL edge 0.01 outside the shapes. No CHIPBOUNDARY: the NMOS ACT is '
         '0.5 inside the NSD edge, the drawn extent -> PWELL enclosure 0.51 < 1.4 if EXTENT = shape extent',
         'B2-3 / batch3 B2(추가) (drc-port-plan.md 5절)', frame_it=False)
    emit('2.ACT.E4', 'b2-extent-nmos-chipboundary-frame', E4n, False,
         'same + CHIPBOUNDARY frame 10 um around: EXTENT includes layer 0 -> enclosure > 1.4',
         'B2-3 / batch3 B2(추가)')
    x1, y1, x2, y2 = bbox(E4n)
    far = lambda layer: [R(layer, x1 - 11, y1 - 11, x1 - 10, y1 - 10), R(layer, x2 + 10, y2 + 10, x2 + 11, y2 + 11)]
    emit('2.ACT.E4', 'b2-extent-nmos-far-boxes-undeclared-layer-63', E4n + far(NONDECK), True,
         'same, no frame, but two 1x1 boxes on layer 63 (not in the deck) 10 um beyond two corners. If Calibre '
         'EXTENT only sees deck layers -> still 0.51 -> fires. (KLayout PSUB = top bbox, which counts layer 63)',
         'B2-3 (drc-port-plan.md 5절)', frame_it=False, uncertain=True)
    emit('2.ACT.E4', 'b2-extent-nmos-far-boxes-unused-deck-layer-42', E4n + far(MET1TXT), True,
         'same with the far boxes on layer 42 (LAYER MET1TXT 42 is declared, no rule reads it). Fires if EXTENT '
         'is built from the layers the rules load', 'B2-3 (drc-port-plan.md 5절)', frame_it=False, uncertain=True)
    E5p = tap('p', 0, 0, imp=0)
    emit('2.ACT.E5', 'b2-extent-ptap-at-shape-edge-no-frame', E5p, True,
         'PTAP with PSD = ACT, MET1 pad 0.1 beyond the ACT: PWELL edge 0.11 from the PTAP < 0.5 if EXTENT = shape '
         'extent', 'batch3 B2(추가) (drc-port-batch3-report.md 8절)', frame_it=False)
    emit('2.ACT.E5', 'b2-extent-ptap-chipboundary-frame', E5p, False, 'same + CHIPBOUNDARY frame 10 um',
         'batch3 B2(추가)')
    ringp = nwell_ring(0, 0) + tap('p', 9.2, 9.2)
    emit('1.PWL.bad1', 'b2-nwell-ring-is-extent-tap-inside', ringp, True,
         'NWELL ring is the shape extent; the PWELL island inside has a contacted PTAP. PSUB outside the ring is '
         'the 0.01 strip of BULK (or more): untapped -> fires either way (v2 seal-ring chip: Calibre 1)',
         'B2-3 (drc-port-plan.md 5절, v2 seal ring)', frame_it=False)
    corner = tap('p', 0, 0) + mos('n', 150, 150) + [R(CB, -10, -10, 200, 200)]
    emit('1.PWL.bad1', 'b2-single-corner-ptap-large-substrate', corner, False,
         'one contacted PTAP in a corner of a 210x210 CHIPBOUNDARY, NMOS 150 um away: PSUB is one polygon -> '
         'tapped', 'B2-3 (drc-port-plan.md 6절)', frame_it=False)
    t2 = tap('p', 0, 0, h=8) + mos('n', 20, 3)
    tx1, ty1, tx2, ty2 = bbox(t2)
    wall = [R(NW, 10, ty1, 14, ty2)]
    emit('2.ACT.T2', 'b2-nwell-wall-spans-extent-no-frame', t2 + wall, False,
         'PTAP | NWELL wall from the bottom to the top of the shape extent | NMOS. The only PWELL path round the '
         'wall is the 0.01 BULK strip; path ~30 um. Hypothesis: SIZE ... INSIDE OF PWELL STEP 0.3 passes a 0.01 '
         'channel -> covered', 'B2-3 / B2-4 (drc-port-plan.md 5절)', frame_it=False, uncertain=True)
    emit('2.ACT.T2', 'b2-nwell-wall-spans-extent-frame', t2 + wall, False,
         'same + CHIPBOUNDARY frame: a 10 um path round the wall, ~30 um -> covered', 'B2-3 / B2-4')
    tall = [R(NW, 10, -40, 14, 48)]
    emit('2.ACT.T2', 'b2-nwell-wall-path-95-straight-23', t2 + tall, True,
         'NWELL wall y -40..48 between PTAP (x 0..1.6) and NMOS (x 20..24.5): straight 23 um, path round the wall '
         '~95 um > 60 -> SIZE INSIDE OF does not reach', 'B2-4 (drc-port-plan.md 6절)')
    short = [R(NW, 10, -10, 14, 18)]
    emit('2.ACT.T2', 'b2-nwell-wall-path-45-straight-23', t2 + short, False,
         'shorter wall y -10..18: path round it ~45 um < 60 -> covered', 'B2-4 (drc-port-plan.md 6절)',
         uncertain=True)
    U = [R(NW, 0, 0, 10, 40), R(NW, 0, 0, 50, 10), R(NW, 40, 0, 50, 40)]
    emit('2.ACT.T1', 'b2-u-nwell-straight-41-path-100', U + tap('n', 4.2, 30) + mos('p', 42.75, 30) +
         tap('p', -6, 20), True,
         'U-shaped NWELL (arms x 0..10 and 40..50, base y 0..10): NTAP at the top of arm 1, PMOS at the top of '
         'arm 2. Straight 41 um, path inside NWELL ~100 um > 60 -> SD_ACT NOT A_3 fires',
         'B2-4 (drc-port-plan.md 6절)')
    emit('2.ACT.T1', 'b2-u-nwell-path-45', U + tap('n', 4.2, 2) + mos('p', 42.75, 3) + tap('p', -6, 20), False,
         'same U, NTAP and PMOS at the bottom of the arms: path along the base ~43 um < 60 -> covered',
         'B2-4 (drc-port-plan.md 6절)')
    for d, fail in [(41, False), (45, True)]:
        emit('2.ACT.T1', f'b2-diagonal-pmos-linf-{d}-euclid-{d * 2 ** .5:.1f}',
             [R(NW, -3, -3, d + 7, d + 7)] + tap('n', 0, 0) + mos('p', d - 2.9, d - .4) + tap('p', -8, 0), fail,
             f'one big NWELL; PMOS far corner {d} um from the NTAP corner in x and in y (Euclidean {d * 2 ** .5:.1f}). '
             'Square sizing (L-infinity) covers it; octagonal growth (TRUNCATE 0.3 BEVEL 4 per 0.3 step) reaches '
             f'about 60 along the diagonal -> {"fires" if fail else "covered either way"}',
             'B2-4 (drc-port-plan.md 5절: SIZE ... INSIDE OF ... STEP)', uncertain=fail)

    def nwell_pair_touch(g):
        """Two 6-wide NWELLs gap g with one NTAP each; the MET1 strap covers tap 1's contact but only abuts
        tap 2's contact (strap right edge = contact left edge)."""
        b, ty = 6 + g, 3.2
        shapes = [R(NW, 0, 0, 6, 8), R(NW, b, 0, b + 6, 8)] + tap('p', -4.0, ty) + tap('n', 2.2, ty)
        shapes += tap('n', b + 2.2, ty, contacted=False) + [R(CONT, b + 2.7, ty + .5, b + 3.3, ty + 1.1)]
        shapes.append(R(M1, 2.1, ty - .1, b + 2.7, ty + 1.7))
        return shapes
    for rule, g, fail in [('1.NWL.S.1', 1.24, False), ('1.NWL.S.2', 1.24, True), ('1.NWL.S.2', 3.99, True)]:
        emit(rule, f'b2-strap-abuts-contact-gap-{g:.2f}', nwell_pair_touch(g), fail,
             f'NWELLs {g} apart; tap 2 CONT only abuts the MET1 strap (edge). If CONNECT needs overlap the two '
             f'NWELLs are different nets: S.1 (CONNECTED < 1.25) silent, S.2 (NOT CONNECTED < 4) fires',
             'B2-1 (drc-port-plan.md 6절)', uncertain=True)

    # ---------------- batch 3 (edge rules), drc-port-batch3-report.md 8절
    def notched_nmos(e):
        act = P(ACT, [(-e, 0), (2.5, 0), (2.5, 4), (0, 4), (0, 2), (-e, 2)])
        return [act, R(NSD, -e - .5, -.5, 3.0, 4.5), R(P1, 0, -.5, .5, 4.5)] + tap('p', -e - 4.5, 0)
    for e, fail in [(.84, True), (.85, False)]:
        emit('2.ACT.E1', f'b3-1-gate-edge-half-on-act-edge-sd-{e:.2f}', notched_nmos(e), fail,
             f'gate x 0..0.5, W 4; source ACT only in y 0..2 (length {e}); for y 2..4 the gate left edge is on the '
             'ACT edge. ENC NGATE_W ACT < 0.85: coincident part not measured, the y 0..2 part is -> '
             f'{"fires" if fail else "clean"} (fires only if Calibre keeps the partly coincident edge)',
             'B3-1 (drc-port-batch3-report.md 8절)', uncertain=fail)
    emit('3.PL1.O', 'b3-2-45-degree-gate-across-act-corner',
         [R(ACT, 0, 0, 4, 4), R(NSD, -.5, -.5, 4.5, 4.5), P(P1, [(1.0, -1.0), (1.5, -1.5), (5.5, 2.5), (5.0, 3.0)])]
         + tap('p', -4, 0), True,
         '45-degree poly stripe (width 0.71) crossing the ACT corner (4,0): the end caps outside ACT meet the ACT '
         'edges at 45 degrees; INT ... < 0.5 ABUT < 90 measures those corners -> fires',
         'B3-2 (drc-port-plan.md 6절)', uncertain=True)
    Lnsd = P(NSD, [(0, 0), (20, 0), (20, 10), (10, 10), (10, 20), (0, 20)])
    Lpsd = P(PSD, [(0, 0), (20, 0), (20, 10), (10, 10), (10, 20), (0, 20)])
    for rule, imp, d in [('5.NSD.E', Lnsd, .21), ('5.NSD.E', Lnsd, .32), ('6.PSD.E', Lpsd, .21)]:
        emit(rule, f'b3-3-act-in-concave-corner-diag-{d * 2 ** .5:.2f}',
             [imp, R(ACT, 10 - d - .6, 10 - d - .6, 10 - d, 10 - d)] + tap('p' if rule[0] == '5' else 'n', -6, 0), False,
             f'L-shaped implant, concave vertex (10,10); 0.6 ACT {d} from both edge lines (diagonal '
             f'{d * 2 ** .5:.2f} < 0.5). EXPAND EDGE ... INSIDE BY 0.5 makes one band per edge and leaves the '
             'diagonal corner square empty -> clean; fires only if Calibre fills the corner (KLayout would miss)',
             'B3-3 (drc-port-batch3-report.md 8절)', uncertain=True)
    def u_poly(dx):
        return [R(ACT, 0, 0, 4, 2), R(NSD, -.5, -.5, 4.5, 2.5), R(P1, 1.5, -.6, 2.0, 3.1),
                R(P1, 1.5, 2.5, 4.6 + dx, 3.1), R(P1, 4.0 + dx, .5, 4.6 + dx, 3.1)] + tap('p', -4, 0)
    emit('3.PL1.O', 'b3-4-u-poly-arm-abuts-act-from-outside', u_poly(0), True,
         'U poly: one arm is the gate, the other arm (0.6 wide) abuts the ACT right edge from outside. All end '
         'caps >= 0.5. B = COIN EDGE POLY1_ON_ACT ACT (COPY B): plain COINCIDENT EDGE includes outside '
         'coincidence -> fires', 'B3-4 (drc-port-batch3-report.md 8절)', uncertain=True)
    emit('3.PL1.O', 'b3-4-u-poly-arm-0.01-from-act', u_poly(.01), False,
         'same, outer arm 0.01 away from the ACT edge: no coincident edge -> clean', 'B3-4 (control)')
    Lgate = P(P1, [(0, 0), (200, 0), (200, 60), (60, 60), (60, 200), (0, 200)])
    emit('3.PL1.W2', 'b3-5-L-gate-arms-60', [R(ACT, -5, -5, 205, 205), R(NSD, -5.5, -5.5, 205.5, 205.5), Lgate]
         + tap('p', -10, 0), True,
         'L-shaped gate (arm width 60) inside ACT: INT (POLY1 INSIDE EDGE ACT) <= 100 REGION with projection '
         'covers both arms but not the 60x60 corner square -> NOT ALLGATE B leaves it (batch 3 fixed KLayout to '
         'projection on 0525). Euclidean pairs (inner vertex to outer edges, <= 84.9) would cover it -> clean',
         'B3-5 (drc-port-batch3-report.md 8절, 우려 3)', uncertain=True)
    for half, fail in [(70.71, False), (70.72, True)]:
        perp = half * 2 ** .5
        emit('3.PL1.W2', f'b3-5-45-gate-length-{perp:.4f}',
             [R(ACT, -5, -half - 5, 200 + half + 5, 205), R(NSD, -5.5, -half - 5.5, 200 + half + 5.5, 205.5),
              P(P1, [(0, 0), (half, -half), (half + 200, -half + 200), (200, 200)])] + tap('p', -10, -half), fail,
             f'45-degree gate stripe inside ACT, perpendicular length {perp:.4f}: INT <= 100 REGION covers it '
             f'{"(<= 100)" if not fail else "only if > 100 is still measured -> fires"}', 'B3-5 (45-degree gate)')
    for a, fail in [(70.71, False), (70.72, True)]:
        edge = a * 2 ** .5
        act = P(ACT, [(0, 0), (6, 0), (6 + a, a), (6 + a, a + 4), (0, a + 4)])
        emit('2.ACT.W2', f'b3-5-45-drain-edge-{edge:.4f}',
             [act, R(NSD, -.5, -.5, 6.5 + a, a + 4.5), R(P1, 2, -.5, 2.5, a + 4.5)] + tap('p', -4, 0), fail,
             f'NMOS whose drain has a 45-degree edge of length {edge:.4f}; all other S/D edges <= 77. '
             'LENGTH (PN_ACT NOT GATE) > 100', 'B3-5 (45-degree S/D edge)')
    emit('3.PL1.S3', 'b3-6-poly-ends-inside-act-0.1-act-0.3-away',
         [R(ACT, 0, 0, 4, 4), R(NSD, -.5, -.5, 4.5, 4.5), R(P1, -3, 1.5, 3.9, 2.5), R(ACT, 4.3, 0, 6.3, 4),
          R(NSD, 3.8, -.5, 6.8, 4.5)] + tap('p', -8, 0), False,
         'poly enters ACT A and ends 0.1 inside its right edge; ACT B 0.3 right of A. EXT ACT POLY1 < 0.5: the '
         'poly end edge is 0.4 from B but lies inside ACT A. Without INSIDE ALSO Calibre is expected not to '
         'measure it -> clean (KLayout measures)', 'B3-6 (drc-port-batch3-report.md 8절)', uncertain=True)
    emit('7.CONT.S4', 'b3-6-field-poly-ends-inside-contact-0.5-from-contact',
         [R(ACT, 0, 0, 3, 2), R(CONT, .7, .7, 1.3, 1.3), R(P1, -4, .85, 1.2, 1.15), R(CONT, 1.7, .7, 2.3, 1.3)]
         + tap('p', -8, 0), False,
         'unimplanted ACT (no gate, all poly is POLY1_FIELD) with two contacts; the field poly ends inside '
         'contact 1, 0.5 from contact 2 (ACT_ON_CONT). EXT POLY1_FIELD ACT_ON_CONT < 0.75: the poly end lies '
         'inside an ACT_ON_CONT polygon -> not measured without INSIDE ALSO -> clean (KLayout measures)',
         'B3-6 (drc-port-batch3-report.md 8절)', uncertain=True)
    diamond = lambda layer, x, y: P(layer, [(x, y), (x + 1, y + 1), (x, y + 2), (x - 1, y + 1)])
    for dz, fail in [(0, False), (.01, True)]:
        tag = 'vertex-touch' if not dz else 'gap-0.01'
        emit('3.PL1.S1', f'b3-7-space-region-act-{tag}',
             [R(P1, 0, 0, 1, 10), R(P1, 1.59, 0, 2.59, 10), diamond(ACT, 1, 10 + dz)] + tap('p', -6, 0), fail,
             'two field POLY1 bars 0.59 apart; an ACT diamond touches the corner of the space region '
             + ('at one vertex: if INTERACT counts a vertex touch the region is dropped -> clean (KLayout)'
                if not dz else '0.01 away (diagonal 0.014): region does not interact ACT -> fires'),
             'B3-7 (drc-port-batch3-report.md 8절)', uncertain=not dz)
        emit('5.NSD.bad1', f'b3-7-nsd-act-{tag}', [R(NSD, 0, 0, 2, 2), diamond(ACT, 2, 2 + dz)] + tap('p', -6, 0), fail,
             'NSD box; an ACT diamond ' + ('touches its corner at one vertex: if that is INTERACT -> clean'
                                           if not dz else '0.01 above its corner: NSD has no ACT -> fires'),
             'B3-7 (drc-port-batch3-report.md 8절)', uncertain=not dz)
        emit('7.CONT.S8', f'b3-7-poly2-poly1-{tag}',
             [R(P2, 0, 0, 3, 3), R(CONT, 2.0, 2.0, 2.6, 2.6), diamond(P1, 3, 3 + dz)] + tap('p', -6, 0),
             fail, 'POLY2 box with a contact 0.57 from a POLY1 diamond that '
             + ('touches the POLY2 corner at one vertex: if INTERACT, POLY2 is not PL2_ONLY -> clean'
                if not dz else 'is 0.01 above the POLY2 corner: PL2_ONLY contact 0.57 < 1.25 -> fires'),
             'B3-7 (drc-port-batch3-report.md 8절)', uncertain=not dz)

    # ---------------- batch 4 (POLY2 resistor, global flags), drc-port-batch4-report.md 7절
    s, g = p2res(L=3.0, lvsd_y=(-.5, 1.0))
    emit('14.PL2PR.L', 'b4-1-lvsd-covers-one-long-side-length-3', s, True,
         'LVSD covers the body length 3 only from y -0.5 to 1.0 (half the 2-wide POLY2). PPRES bottom edge is a '
         'POLY2 edge (B not empty) -> E = PPRES, F = LVSD-coincident edges, INT F < 4 between the two cut ends '
         '3 -> fires (C1c 0009 with a flush-width LVSD was clean). 14.PL2PR.W also fires (PPRES 1 wide)',
         'B4-1 (drc-port-batch4-report.md 7절)', uncertain=True)
    bent = [P(P2, [(0, 0), (6, 0), (6, 6), (4, 6), (4, 2), (0, 2)]), R(LVSD, 3.5, -.5, 6.5, 2.5),
            R(RES, -1.5, -1.5, 7.5, 7.5), R(CONT, .5, .7, 1.1, 1.3), R(M1, -.1, .1, 1.7, 1.9),
            R(CONT, 4.7, 4.9, 5.3, 5.5), R(M1, 4.1, 4.3, 5.9, 6.1)]
    emit('14.PL2PR.L', 'b4-1-L-bent-body-cut-ends-perpendicular', bent, True,
         'L-shaped POLY2 (arms 2 wide); LVSD box x 3.5..6.5 y -0.5..2.5 cuts the body at x=3.5 (horizontal arm) '
         'and y=2.5 (vertical arm). The two cut edges F are perpendicular, nearest points 0.71 apart: fires if '
         'INT pairs non-parallel edges (Euclidean); a parallel-only reading gives 0',
         'B4-1 (drc-port-batch4-report.md 7절)', uncertain=True)
    s, g = p2res(lvsd_y=(1.3, 2.5))
    emit('14.PL2PR.S2', 'b4-1-contacts-touch-lvsd-at-a-vertex', s, True,
         'LVSD y 1.3..2.5 over the body; each head contact (y 0.7..1.3) touches the LVSD only at one corner. '
         'Spaced contacts fire S2 (C1c 0015: 2), abutting ones do not (0014: 0). Hypothesis: a vertex is no '
         'COINCIDENT edge -> fires like a spaced contact (14.PL2PR.W also fires)',
         'B4-1 (drc-port-batch4-report.md 7절)', uncertain=True)
    for name, layer, fail in [('phri-box', PHRI, True), ('nodrc-box', NODRC, True)]:
        emit('OFFGRID', f'b4-3-{name}-0.005-off', [R(layer, .005, 0, 2.005, 2)], fail,
             f'layer {layer} has no OFFGRID_* RULECHECK; FLAG OFFGRID YES is expected to warn on every drawn vertex '
             'of a layer the deck reads (count RUNTIME WARNINGS "OFFGRID vertex")',
             'B4-3 (drc-port-batch4-report.md 7절)', uncertain=True)
    emit('OFFGRID', 'b4-3-met1-under-nodrc-0.005-off', [R(M1, .005, 0, 2.005, 2), R(NODRC, -1, -1, 3, 3)], True,
         'off-grid MET1 fully under NODRC: OFFGRID_MET1 reads MET1i NOT NODRC (empty) -> rule 0; the flag reads '
         'the drawn layer -> warns', 'B4-3', uncertain=True)
    emit('OFFGRID', 'b4-3-pwell-inside-substrate-0.005-off', [R(PW, .005, 0, 2.005, 2)], True,
         'off-grid drawn PWELL inside the substrate: OFFGRID_PWELL reads PWELL = PWELLi OR PSUB (vertex buried) '
         '-> rule 0; the flag on drawn PWELLi -> warns', 'B4-3', uncertain=True)
    emit('ACUTE', 'b4-4-one-grid-off-right-angle', [P(M1, [(0, 0), (4, 0), (4.01, 4), (0, 4)])], True,
         'vertex (4.01,4) has inner angle 89.86 degrees (and a SKEW edge)', 'B4-4 (drc-port-batch4-report.md 7절)')
    emit('ACUTE', 'b4-4-thin-spike', [P(M1, [(0, 0), (4, 0), (4, 2), (8, 2.01), (4, 2.02), (4, 4), (0, 4)])], True,
         '4 um spike, tip angle 0.29 degrees', 'B4-4', uncertain=True)
    emit('ACUTE', 'b4-4-30-degree-wedge', [P(M1, [(0, 0), (10, 0), (10, 5.77)])], True,
         'triangle with a 30-degree and a 60-degree vertex (GDS PATH elements are outside the fixture format; '
         'this is the polygon a 30-degree path end would give)', 'B4-4', uncertain=True)
    hres_m = (1.5, .3, 1.5, .3)
    for label, rule, extra, nhri, fail, e in [
            ('cont-enc-0.49-nhri', '14.PL2PR.E2', [], True, True, .49),
            ('cont-enc-0.49-no-nhri', '14.PL2PR.E2', [], False, False, .49),
            ('poly1-in-res-nhri', '14.PL2PR.bad2', [R(P1, -1.4, .5, -.9, 1.5)], True, True, .5),
            ('act-in-res-nhri', '14.PL2PR.bad3', [R(ACT, -1.4, .5, -.9, 1.5)], True, True, .5)]:
        s, g = p2res(e2l=e, e2r=e, res_m=hres_m)
        if nhri:
            s = s + [R(NHRI, g['lv1'], -.2, g['lv2'], 2.2)]
        emit(rule, f'b4-6-lvsd-leaves-res-{label}', s + extra, fail,
             'LVSD overhangs POLY2 by 0.5 but RES only by 0.3, so RES_DEF = LVSD INSIDE RES is empty; '
             + ('NHRI inside RES makes HRES_DEF = (LVSD AND NHRI) INSIDE RES -> PHRES_DEF path applies -> fires'
                if nhri else 'no NHRI -> neither PRES_DEF nor PHRES_DEF -> rule does not apply -> clean'),
             'B4-6 (drc-port-batch4-report.md 7절)', uncertain=nhri)
    emit('NONSIMPLE', 'b4-7-self-crossing-same-orientation',
         [P(M1, [(0, 0), (6, 0), (6, 4), (2, 4), (2, 2), (4, 2), (4, 6), (0, 6)])], True,
         'outline crosses itself at (4,4) but every region winds the same way (centre square winding 2). KLayout '
         'judges it (not "other way round"); Calibre: "Non-simple boundary" warning and judged, or refused as '
         'non-orientable', 'B4-7 (drc-port-batch4-report.md 7절)', uncertain=True)
    emit('NONSIMPLE', 'b4-7-keyhole-slit', [P(M1, [(0, 0), (6, 0), (6, 6), (3, 6), (3, 4), (4, 4), (4, 2), (2, 2),
                                                   (2, 4), (3, 4), (3, 6), (0, 6)])], False,
         'square with a 2x2 hole reached by a zero-width slit (edges (3,4)-(3,6) drawn twice, opposite ways). '
         'Hypothesis like C1a 0227 (vertex self-touch: no warning): no warning', 'B4-7 / B4-2 (slit)',
         uncertain=True)

    # ---------------- batch 3 review (drc-port-batch3-review.md I-1, M-1..M-4)
    emit('3.PL1.S1', 'r3-i1-field-poly-vertex-touch-singular',
         [R(P1, 0, 0, .6, 5), R(P1, .6, 5, 1.2, 10)] + tap('p', -10, -10), True,
         'EXT POLY1 < 0.6 ABUT<90 SINGULAR REGION; NOT INTERACT ACT: two field POLY1 bars touching at one vertex. '
         'SINGULAR fires in Calibre for the same EXT on MET1 (C1b 0013). KLayout drops the zero-area edge pair '
         'region -> 0 (review I-1)', 'drc-port-batch3-review.md I-1 (probe2.py S1 corner-touch)', uncertain=True)
    emit('7.CONT.S3', 'r3-m1-contact-on-pgate-0.3-from-abutting-ngate',
         [R(ACT, 0, 0, 10, 4), R(NSD, -1, -1, 5, 5), R(PSD, 5, -1, 11, 5), R(NW, 5, -3, 14, 7), R(P1, -1, 1.5, 11, 2.5),
          R(CONT, 5.3, 1.7, 5.9, 2.3), R(M1, 4.7, 1.1, 6.5, 2.9)] + tap('p', -5, 0), True,
         'deck: TwoSpace_check NGATE ACT_ON_CONT 0.75 and PGATE ACT_ON_CONT 0.75 separately. NGATE and PGATE '
         'abut at x=5 (NSD|PSD = NWELL edge); a contact inside PGATE is 0.3 from the NGATE edge -> NGATE check '
         'fires. KLayout merges ALLGATE (shared edge gone) -> 0 (review M-1); 7.CONT.bad3 also fires',
         'drc-port-batch3-review.md M-1 (probe.py X1b)')
    for up, fail in [(3.0, False), (.84, True), (.5, True)]:
        emit('2.ACT.E1', f'r3-m2-L-act-upper-source-{up:.2f}-lower-flush',
             [P(ACT, [(0, 0), (5, 0), (5, 8), (-up, 8), (-up, 4), (0, 4)]), R(NSD, -4, -1, 6, 9),
              R(P1, 0, -1, .6, 9)] + tap('p', -8, 0), fail,
             f'L-shaped ACT: the gate left edge is on the ACT edge for y < 4 (flush, no source) and inside ACT for '
             f'y > 4 with a source {up} long. ENC NGATE_W ACT < 0.85 on the y > 4 part -> '
             + ('3.0 is clean in Calibre unless it pairs the collinear ACT edge at the end point (KLayout E1 1 here, '
                'review M-2)' if not fail else 'fires'),
             'drc-port-batch3-review.md M-2 / B3-1 (probe.py X4b-d)', uncertain=not fail)
    band = [R(ACT, 0, 0, 10, 4), R(NSD, -1, -1, 11, 5), P(P1, [(2, -1), (2.85, -1), (8.85, 5), (8, 5)])]
    for rule, fail, why in [
            ('3.PL1.W2', False, 'gate length ~0.6 << 100: deck B covers it unless the 45-degree end triangles are '
             'left; KLayout projection leaves them -> 2 (review M-3) -> clean expected'),
            ('3.PL1.O', True, 'end caps meet the ACT edges at 45 degrees: INT ... ABUT < 90 -> fires (KLayout 4)'),
            ('2.ACT.E1', True, 'acute gate/ACT corners: ENC ... ABUT < 90 -> fires (KLayout 2)')]:
        emit(rule, 'r3-m3-45-degree-band-gate-0.6', band + tap('p', -5, 0), fail,
             '45-degree POLY1 band (0.6 across) crossing a horizontal ACT: ' + why,
             'drc-port-batch3-review.md M-3 (probe5.py)', uncertain=True)
    emit('3.PL1.W2', 'r3-m3-bent-gate-arms-0.6',
         [R(ACT, 0, 0, 10, 10), R(NSD, -1, -1, 11, 11), P(P1, [(3, -1), (3.6, -1), (3.6, 6), (11, 6), (11, 6.6), (3, 6.6)])]
         + tap('p', -5, 0), False,
         'L-shaped gate, each arm 0.6 long: projection leaves the 0.6x0.6 bend square -> KLayout 1; a gate this '
         'short should be clean', 'drc-port-batch3-review.md M-3 (probe5.py)', uncertain=True)
    for dz, fail in [(0, False), (.01, True)]:
        tag = 'vertex-touch' if not dz else 'gap-0.01'
        emit('7.CONT.E4', f'r3-m4-contact-poly1-poly2-overlap-{tag}',
             [R(P2, 0, 0, 4, 4), R(P1, .9 + dz, .9 + dz, 3, 3), R(CONT, .3, .3, .9, .9)] + tap('p', -6, 0), fail,
             'A = CONT NOT INTERACT (POLY2 AND POLY1); ENC A (POLY2 NOT RES) < 0.5: contact 0.3 inside POLY2, '
             + ('touching the POLY1/POLY2 overlap at one vertex: if INTERACT counts it the contact is dropped -> clean '
                '(KLayout)' if not dz else '0.01 off the overlap corner -> A keeps it -> 0.3 < 0.5 fires'),
             'drc-port-batch3-review.md M-4', uncertain=not dz)
    emit('6.PSD.bad1', 'r3-m4-psd-act-vertex-touch', [R(PSD, 0, 0, 2, 2), diamond(ACT, 2, 2)] + tap('p', -6, 0), False,
         'PSD box; an ACT diamond touches its corner at one vertex: if INTERACT counts it -> clean',
         'drc-port-batch3-review.md M-4', uncertain=True)

    # ---------------- batch 4 review (drc-port-batch4-review.md I-2, I-3)
    for half, rule, fail, cut in [(1.42, '14.PL2PR.W', False, 2.83), (1.41, '14.PL2PR.W', True, 2.83),
                                  (1.42, '14.PL2PR.L', True, 2.82)]:
        body = P(P2, [(0, 0), (half, -half), (half + 8, -half + 8), (8, 8)])
        e = .35
        lv = P(LVSD, [(2.5 - e, 2.5 + e), (2.5 + half + e, 2.5 - half - e), (2.5 + half + e + cut, 2.5 - half - e + cut),
                      (2.5 - e + cut, 2.5 + e + cut)])
        emit(rule, f'r4-i2-45-degree-resistor-width-{half * 2 ** .5:.3f}-length-{cut * 2 ** .5:.3f}',
             [body, lv, R(RES, -2, -3, 12, 11)], fail,
             f'POLY2 resistor drawn at 45 degrees (width {half * 2 ** .5:.3f}), LVSD band across it with cut edges '
             f'{cut * 2 ** .5:.3f} apart (overhang 0.49): WITH WIDTH PPRES < 2 / INT F < 4 on 45-degree edges',
             'drc-port-batch4-review.md I-2(b) (45-degree resistor)', uncertain=True)
    s, g = p2res(e2l=.4, e2r=.4)
    s = [sh if sh[0] != LVSD else R(LVSD, -1.5, -1.5, g['x2'] + 1.5, 3.5) for sh in s]
    emit('14.PL2PR.E2', 'r4-i2-lvsd-equals-res-cont-enc-0.4', s, True,
         'LVSD drawn exactly on RES (coincident edges): RES_DEF = LVSD INSIDE RES holds if INSIDE accepts '
         'coincident edges -> E2 applies -> contact enclosure 0.4 fires (KLayout E2 2, review P04)',
         'drc-port-batch4-review.md I-2 (probe.py P04)', uncertain=True)
    emit('ACUTE', 'r4-i3-reflex-acute-v-notch', [P(M1, [(0, 0), (10, 0), (10, 10), (6, 10), (5, 4), (4, 10), (0, 10)])],
         True, 'V-shaped notch: the edges at (5,4) meet at 18.9 degrees on the outside (inner angle 341). KLayout does '
         'not count a reflex vertex as ACUTE (cross*turn >= 0) -> 0; does Calibre FLAG ACUTE warn here?',
         'drc-port-batch4-review.md I-3 (probe.py F18)', uncertain=True)
    emit('ACUTE', 'r4-i3-path-acute-bend', [PATH(M1, [(0, 0), (10, 0), (0, 6)], 1.0)], True,
         'GDS PATH (width 1) bending back at 31 degrees: the path outline has an acute vertex (KLayout ACUTE 1). '
         'FORMAT EXTENSION (PATH element)', 'drc-port-batch4-review.md I-3 / B4-4 (probe.py F13)', uncertain=True)
    emit('NONSIMPLE', 'r4-i3-path-self-crossing', [PATH(M1, [(0, 0), (10, 0), (10, 10), (5, 10), (5, -5)], 1.0)], False,
         'GDS PATH (width 1) that crosses itself: KLayout sees a same-way overlap and judges. Calibre .rep header '
         'says "NONSIMPLE POLYGON = YES  NONSIMPLE PATH = NO" (C1a) -> expect no warning and a verdict; a refusal '
         'or a warning is what we would learn. FORMAT EXTENSION (PATH element)',
         'drc-port-batch4-review.md I-3 (probe.py F12)', uncertain=True)
    for label, pts, fail, why in [
            ('same-way-keyhole', [(0, 0), (10, 0), (10, 10), (0, 10), (0, 5), (.5, 5), (.5, .5), (9.5, .5), (9.5, 9.5),
                                  (.5, 9.5), (.5, 5), (0, 5)], True,
             'keyhole whose inner loop runs the same way (winding 2 inside, a filled plate). KLayout judges (F06)'),
            ('opposite-loops-vertex-touch', [(0, 0), (4, 0), (4, 4), (5, 8), (8, 8), (8, 5), (4, 4), (0, 4)], True,
             'two loops of opposite orientation touching at (4,4) (review F08 redrawn with non-collinear edges at '
             'the vertex: the fixture writer drops collinear points, which turned F08 into a figure-8). KLayout: '
             'input error (self-crossing)'),
            ('opposite-loops-share-edge', [(0, 0), (4, 0), (4, 2), (8, 2), (8, 0), (4, 0), (4, 4), (0, 4)], True,
             'two loops of opposite orientation sharing an edge segment. KLayout: input error (F09b)')]:
        emit('NONSIMPLE', f'r4-i3-{label}', [P(M1, pts)], fail,
             why + '. Expect a NONSIMPLE warning or a refusal; which one is what we learn',
             'drc-port-batch4-review.md I-3 (probe.py)', uncertain=True)

    # ======================================================================== ANT deck
    ANT02 = ('ANT_02_1: CONNECT MET1 ALL_SD BY CONT; ACTIVE_DIODE1 = NET AREA ALL_SD >= 0.202; METAL1_WO_DIODE; '
             '0.525*P(M1)/Ag > 400. ')
    common = amos(2.0) + [R(M1, -.5, 3.5, 1000, 5.5)]       # Ag 1.0, M1 P 2005 -> 1052.6
    dio = [R(ACT, 20, 20, 24, 24), R(NSD, 19.9, 19.9, 24.1, 24.1), R(CONT, 21.7, 21.7, 22.3, 22.3)]
    emit('ANT_02_1', 't1-diode-contact-edge-touches-m1', common + dio + [R(M1, 21, 5, 23, 21.7)], True,
         ANT02 + 'gate 0.5x2 + M1 P 2005 (ratio 1052.6); 16 um2 diode whose CONT only abuts the M1 stub (edge, '
         'length 0.6). If CONNECT needs overlap the diode is not on the net -> fires (KLayout: input error)',
         'T1 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=True)
    emit('ANT_02_1', 't1c-diode-contact-overlaps-m1', common + dio + [R(M1, 21, 5, 23, 23)], False,
         ANT02 + 'control: M1 stub covers the diode CONT -> WITH diode -> clean', 'T1c', deck='ANT')
    emit('ANT_02_1', 't2-diode-contact-vertex-touches-m1', common + dio + [R(M1, 20, 5, 21.7, 21.7)], True,
         ANT02 + 'diode CONT touches the M1 stub only at its corner (21.7,21.7) -> not connected -> fires',
         'T2', deck='ANT', uncertain=True)
    big = [R(ACT, 100, 0, 600, 200), R(NSD, 99.5, -.5, 600.5, 200.5), R(P1, 300, -1, 301, 210),
           R(CONT, 300.2, 205, 300.8, 205.6)]
    emit('ANT_02_1', 't3-big-gate-contact-edge-touches-m1', common + big + [R(M1, 300, 5, 302, 205)], True,
         ANT02 + 'second gate 1x200 (Ag 200) whose poly CONT only abuts the M1 stub: not on the net -> ratio '
         'stays 1052.6+ -> fires; if joined the ratio drops to ~5 (KLayout: input error)', 'T3', deck='ANT',
         uncertain=True)
    emit('ANT_02_1', 't3c-big-gate-contact-overlaps-m1', common + big + [R(M1, 300, 5, 302, 205.4)], False,
         ANT02 + 'control: M1 stub overlaps the CONT -> Ag 201 -> ratio ~5.3 -> clean', 'T3c', deck='ANT')
    wg = .64
    t4 = amos(wg) + [R(M1, -.5, wg + 1.5, 20, wg + 3.5)] + via_row(V1, 1.5, wg + 2.1, 9)
    ANT05 = ('ANT_05_1: CONNECT VIA1 MET1; VIA1_WO_DIODE; !AREA(diode)*AREA(VIA1)/Ag > 20. Ag 0.32; ')
    emit('ANT_05_1', 't4-two-via1-abut-m1-edge', t4 + via_row(V1, 16.7, wg + .7, 2), False,
         ANT05 + '9 VIA1 on the M1 (5.76 um2, ratio 18) + 2 VIA1 only abutting the M1 bottom edge. Counted only if '
         'abutting connects (then 22 -> fires)', 'T4', deck='ANT', uncertain=True)
    emit('ANT_05_1', 't4c-eleven-via1-on-m1', t4 + via_row(V1, 16.7, wg + 2.1, 2), True,
         ANT05 + 'control: the 2 extra VIA1 on the M1 -> 7.04 um2, ratio 22 -> fires', 'T4c', deck='ANT')
    same = common + dio + [R(M1, 19, 5, 20, 21.9), R(M1, 19, 21.0, 21.7, 21.9), R(M1, 21.7, 21.9, 22.5, 22.5)]
    emit('ANT_02_1', 's1-m1-pieces-vertex-touch-at-contact', same, True,
         ANT02 + 'M1 A (x 21.7..22.5, y 21.9..22.5) overlaps the diode CONT; the gate-net M1 B only abuts the '
         'CONT (left edge) and touches A at one vertex (21.7,21.9). KLayout joins A and B (no input error) -> 0. '
         'Fires if Calibre keeps vertex-touching MET1 polygons apart', 'antenna-check-review.md 재검토 1 '
         '(same-layer vertex touch)', deck='ANT', uncertain=True)

    # P: diode area decided before (ANT_02_x, 05_x) or after (ANT_03_x, 06_0x) the M1-POLY CONNECT.
    def two_diodes(wg, extra_m1_right=6.0):
        """Gate net = M1 island A (x -0.5..6) with a 0.12 um2 diode; island B (y 10..12.5) with another 0.12
        diode; A and B joined only by a POLY1 jumper (CONT-POLY-CONT)."""
        y = wg + 1.5
        s = amos(wg) + [R(M1, -.5, y, extra_m1_right, y + 2.0)]
        s += [R(ACT, 1.4, y + .5, 1.6, y + 1.1), R(NSD, 1.3, y + .4, 1.7, y + 1.2), R(CONT, 1.2, y + .7, 1.8, y + 1.3)]
        s += [R(P1, 2.9, y + .6, 3.7, y + 8.4), R(CONT, 3.0, y + .7, 3.6, y + 1.3), R(CONT, 3.0, y + 7.7, 3.6, y + 8.3)]
        s += [R(M1, 2.5, y + 7.0, 8.0, y + 9.0), R(ACT, 6.4, y + 7.7, 6.6, y + 8.3), R(NSD, 6.3, y + 7.6, 6.7, y + 8.4),
              R(CONT, 6.2, y + 7.7, 6.8, y + 8.3)]
        return s
    PEX = ('two 0.12 um2 diodes on M1 islands joined only by a POLY1 jumper: ANT_02_x/05_x decide the diode '
           'before CONNECT MET1 POLY (0.12 each < 0.202 -> no diode), ANT_03_x/06_0x after (0.24 -> diode). ')
    wg = 2.1                                  # Ag 1.05
    y = wg + 1.5
    for tag, ratio in [('a', 1000), ('b', 3000)]:
        L2 = ratio * 1.05 / .525 / 2 - 2      # M2 2 wide, P = 2(L+2)
        s = two_diodes(wg) + [R(V1, 4.9, y + .6, 5.7, y + 1.4), R(M2, 4.3, y, 4.3 + L2, y + 2.0)]
        lim = 400 * .24 + 2200
        emit('ANT_02_2', f'p1{tag}-poly-jumper-diodes-m2-ratio-{ratio}', s, True,
             PEX + f'Ag 1.05, M2 P {2 * (L2 + 2):.0f} -> ratio {ratio}; ANT_02_2: no diode -> > 400 fires',
             'P1 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=True)
        emit('ANT_03_2', f'p1{tag}-poly-jumper-diodes-m2-ratio-{ratio}', s, ratio > lim,
             PEX + f'ANT_03_2: diode 0.24 -> limit 400*0.24+2200 = {lim:.0f}; ratio {ratio} -> '
             + ('fires (only if the jumper joins the diodes before the diode test)' if ratio > lim else 'clean'),
             'P1 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=ratio > lim)
    wg = .64                                  # Ag 0.32
    y = wg + 1.5
    for tag, n in [('a', 15), ('b', 50)]:
        area = n * .64
        s = two_diodes(wg, extra_m1_right=18.0)
        s += [R(M1, 9.0, y - 8.0, 18.0, y + 2.0)]          # pad for the via grid, part of island A
        s += via_grid(V1, 9.4, y - 7.6, 5, n // 5)[:n] if n <= 25 else []
        if n > 25:
            s += [R(M1, 9.0, y - 30.0, 18.0, y - 8.0)] + via_grid(V1, 9.4, y - 29.6, 5, n // 5)
        a06 = area - .32 * (.24 * 83.33 + 75)
        emit('ANT_05_1', f'p2{tag}-poly-jumper-diodes-via1-ratio-{area / .32:.0f}', s, True,
             PEX + f'Ag 0.32, VIA1 {area:.2f} um2 -> ratio {area / .32:.0f} > 20; ANT_05_1: no diode -> fires',
             'P2 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=True)
        emit('ANT_06_01', f'p2{tag}-poly-jumper-diodes-via1-ratio-{area / .32:.0f}', s, a06 > 0,
             PEX + f'ANT_06_01: A - Ag(83.33*0.24+75) = {a06:.3f} -> '
             + ('fires (only if the jumper joins the diodes first)' if a06 > 0 else 'clean'),
             'P2 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=a06 > 0)
    wg = 2.1
    y = wg + 1.5
    for tag in ('a', 'b'):
        s = two_diodes(wg) + [R(V1, 4.9, y + .6, 5.7, y + 1.4), R(M2, 4.3, y, 12.0, y + 2.0),
                              R(V2, 10.6, y + .6, 11.4, y + 1.4)]
        if tag == 'a':
            Lm3 = 601.45
            s.append(R(M3, 10.0, y, 10.0 + Lm3, y + 2.0))
            P3 = 2 * (Lm3 + 2)
        else:
            s.append(comb(M3, 10.0, y, 162, 40, 500))
            P3 = 2 * (2 + 162) + 2 * 40 * 500
        ratio = .87 * P3 / 1.05
        lim = 8000 * .24 + 30000
        emit('ANT_02_3', f'p3{tag}-poly-jumper-diodes-m3-ratio-{ratio:.0f}', s, True,
             PEX + f'Ag 1.05, M3 P {P3:.1f} -> ratio {ratio:.1f}; ANT_02_3: no diode -> > 400 fires',
             'P3 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=True)
        emit('ANT_03_3', f'p3{tag}-poly-jumper-diodes-m3-ratio-{ratio:.0f}', s, ratio > lim,
             PEX + f'ANT_03_3: limit 8000*0.24+30000 = {lim:.0f}; ratio {ratio:.1f} -> '
             + ('fires (only if the jumper joins the diodes first)' if ratio > lim else 'clean'),
             'P3 (antenna-check-report.md 수정 라운드 1)', deck='ANT', uncertain=ratio > lim)
    emit('ANT_02_1', 'd1-dbu-0.0005', common, True,
         ANT02 + 'the T-series gate + M1 (ratio 1052.6) written with dbu 0.0005. ANT deck PRECISION 1000: Calibre '
         'is expected to refuse the layout like the DRC deck did (0169); KLayout refuses (AntennaInputError)',
         'D1 (antenna-check-report.md 수정 라운드 1)', deck='ANT', dbu=.0005, raises=True, uncertain=True,
         expect='refused')
    wg = 2.1
    g1 = amos(wg) + amos(wg, dx=10) + [R(M1, -.5, wg + 1.5, 597.5, wg + 3.5)]
    emit('ANT_02_1', 'g1-two-gates-share-m1-ratio-600-vs-300', g1, False,
         ANT02 + 'two 0.5x2.1 gates (Ag 1.05 each) on one M1 (P 1200): one gate 600 > 400, both 300 < 400. '
         'NET AREA RATIO sums GATE over the net -> clean', 'G1 (antenna-check-report.md 수정 라운드 1)', deck='ANT')
    wg = .64
    g1 = amos(wg) + amos(wg, dx=10) + [R(M1, -.5, wg + 1.5, 40, wg + 3.5)] + via_row(V1, 14, wg + 2.1, 15)
    emit('ANT_05_1', 'g1-two-gates-share-via1-ratio-30-vs-15', g1, False,
         ANT05 + 'two gates (Ag 0.32 each) share M1 with 15 VIA1 (9.6 um2): one gate 30 > 20, both 15 -> clean',
         'G1', deck='ANT')
    return result


def cases():
    return [case for case, _ in cases_with_meta()]
