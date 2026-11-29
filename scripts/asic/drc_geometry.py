"""KLayout geometry ports of named NSPL checks, not qualified full-process DRC."""
import json
import math
import os
from pathlib import Path
import pya

import drc_antenna
from drc_ports import PORTS, DRAWN_LAYERS

LAYERS = dict(CHIPBOUNDARY=0, KEY=1, NWELL=2, PWELL=3, HNWELL=4, HPWELL=5,
              DWELL=6, DNWELL=7, DPWELL=8, ACT=11, POLY1=12, POLY2=13, NSD=14,
              PSD=15, FVTN=16, FVTP=17, VTN=18, VTP=19, NHRI=20, PHRI=21,
              NPI=22, PPI=23, NDRIFT=24, PDRIFT=25, ESDI=26, TGOX=27, JISO=28,
              TISO=29, CONT=31, MET1=32, VIA1=33, MET2=34, VIA2=35, MET3=36,
              PAD=37, RES=51, ESD=52, CAP=53, HVMS=54, HVMA=55, BJT=56,
              DIODE=57, NODRC=58, ESDD=59, LVSD=60)
MASKED = set('NWELL HNWELL HPWELL DWELL DNWELL DPWELL ACT POLY1 POLY2 NSD PSD FVTN FVTP VTN VTP NHRI PHRI NPI PPI NDRIFT PDRIFT TGOX JISO TISO CONT MET1 VIA1 MET2 VIA2 MET3 PAD'.split())
# Deck lines 425-437 in drc_antenna.py's form (a, b, by): the CONNECTs that make the nets of 1.NWL.S.1/S.2
# (through SCONNECT NTAP NWELL BY CONT) and 3.PL1.ANT.
DECK_CONNECT = [('MET3', 'MET2', 'VIA2'), ('MET2', 'MET1', 'VIA1'), ('MET1', 'NISD', 'CONT'),
                ('MET1', 'PISD', 'CONT'), ('MET1', 'NTAP', 'CONT'), ('MET1', 'PTAP', 'CONT'),
                ('MET1', 'PAREA', 'CONT'), ('MET1', 'NAREA', 'CONT'), ('PAREA', 'PGATE', None),
                ('NAREA', 'NGATE', None)]

def interacting_strict(region, other):
    """Calibre INTERACT as the C10 fixtures show it (2026-11-28): polygons sharing area or a boundary segment
    with `other`. One shared vertex is not an interaction (C10 0065·0066·0067·0096·0098: Calibre treats
    vertex-only contact as apart; a shared edge counts, C1a 0207). KLayout `interacting` also takes vertices."""
    touching = region.interacting(other)
    shared = (touching.edges() & other.edges()).with_length(1, None, False)
    return touching.overlapping(other) | touching.interacting(shared)


def collinear_parts(edges):
    """A function: edge -> the parts of it that lie on `edges` (collinear overlap, either direction)."""
    lines = {}

    def line(edge):
        dx, dy = edge.dx(), edge.dy()
        step = math.gcd(abs(dx), abs(dy)) or 1
        ux, uy = dx//step, dy//step
        if ux < 0 or ux == 0 and uy < 0:
            ux, uy = -ux, -uy
        return (ux, uy, uy*edge.p1.x-ux*edge.p1.y), ux*edge.p1.x+uy*edge.p1.y, ux*edge.p2.x+uy*edge.p2.y

    for edge in edges.each():
        key, t1, t2 = line(edge)
        lines.setdefault(key, []).append((min(t1, t2), max(t1, t2)))
    for key, spans in lines.items():
        spans.sort()
        merged = [list(spans[0])]
        for lo, hi in spans[1:]:
            if lo <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], hi)
            else:
                merged.append([lo, hi])
        lines[key] = merged

    def parts(edge):
        key, t1, t2 = line(edge)
        lo, hi = min(t1, t2), max(t1, t2)
        result = []
        for a, b in lines.get(key, []):
            s, e = max(a, lo), min(b, hi)
            if e > s:
                # back to points on the edge, keeping its direction
                f1, f2 = (s-t1)/(t2-t1), (e-t1)/(t2-t1)
                p = lambda f: pya.Point(round(edge.p1.x+f*edge.dx()), round(edge.p1.y+f*edge.dy()))
                result.append(pya.Edge(p(min(f1, f2)), p(max(f1, f2))))
        return result
    return parts


def inside_wholly(edge, region):
    """True when the whole edge lies inside `region` (its interior, not on the boundary)."""
    return edge.length() > 0 and pya.Edges([edge]).inside_part(region).length() == edge.length()



# 2.ACT.T1/T2 (`SIZE ... INSIDE OF WELL STEP 0.3 TRUNCATE 0.3 BEVEL 4`, three times, 60 um in all: 198 steps of
# 0.3 um and three of 0.2 um). Each step grows the region by one polygon (Minkowski sum) and cuts it back to the
# well. The polygon is a 0.3 um square whose corners are cut by four bevel faces (BEVEL 4): in the first
# quadrant its vertices are BEVEL_QUADRANT (dbu, for a 300 dbu step). Calibre's markers give it (C15): the
# free growth's edges have the slopes of its faces (0001, 0004: 409/2000 = 18/88; 0002: 472/703, about 66/98)
# and its vertex in 0002 lies 200 x (282, 118) dbu from the tap corner; this growth's markers are within 0.005
# um of Calibre's there. Reach in free space: 60.00 um on the axes, 61.14 at 22.7 degrees, 61.10 at 45.
# Around a well corner Calibre reaches further than this growth (marker 0011: about 0.5 um, 0013: 0.04 um,
# with the same face slopes), which no tested construction explains; there this growth can report a
# violation Calibre does not, and in 0011 and 0013 its uncovered piece holds Calibre's.
BEVEL_QUADRANT = ((300, 30), (282, 118), (216, 216), (118, 282), (30, 300))


def bevel_polygon(step):
    """The growth of one step of `step` dbu: BEVEL_QUADRANT scaled to the step (rounded to the grid) and
    mirrored into the other quadrants."""
    quarter = [(round(x*step/300), round(y*step/300)) for x, y in BEVEL_QUADRANT]
    points = quarter+[(-x, y) for x, y in reversed(quarter)]
    points += [(-x, -y) for x, y in points]
    return pya.Polygon([pya.Point(x, y) for x, y in points])


def tap_reach(taps, well, sd, scale):
    """SD_ACT NOT A_3 for 2.ACT.T1/T2. The deck's growth (bevel_polygon per step) is exact but slow on a chip, so
    it runs only where two fast bounds disagree. The bevel polygon holds the disc of 0.2998 um and lies in the
    disc of 0.3057 um (its vertex (282, 118)). KLayout's octagon sizing (mode 1) at 0.70 of a step reaches at
    most 0.70/cos 45 = 0.99 of a step from the region, which gives the inner bound; any sizing by 1.03 of a
    step covers the disc of 1.019 steps, which gives the outer bound. Both bounds size only the newest ring
    (enough for disc sums). An SD piece the inner growth covers is covered; one the outer growth misses is a
    violation; the rest are grown exactly, on the well polygons that hold them (and any a step can reach)."""
    steps = []
    for total in (2.0, 29.0, 29.0):
        count, rest = divmod(scale(total), scale(.3))
        steps += [scale(.3)]*count+([rest] if rest else [])
    seed = taps & well

    def grow(start, region, targets, size, whole=False):
        """Step growth inside region until targets are covered or it stops. The bounds size only the last
        step's new ring (fast on a chip); the exact growth sizes the whole region, since the Minkowski sum of a
        ring gathers thousands of rounding jogs over 200 steps (100 s on one fixture)."""
        grown = start
        front = start
        for step in steps:
            if (targets-grown).is_empty():
                break
            new = (size(grown if whole else front, step) & region)-grown
            if new.is_empty():
                break
            grown = grown+new
            grown.merge()
            if whole:
                # clipping to the well rounds the crossings to the grid; the jogs (under 1 dbu) would stay
                # on the boundary and pile up (15,000 vertices, 200 s on C10 0045)
                grown = grown.smoothed(1)
            front = new
        return grown
    sizing = (lambda factor, mode: (lambda front, step: front.sized(int(step*factor), int(step*factor), mode)))
    inner = grow(seed, well, sd, sizing(.70, 1))
    left = sd-inner
    if left.is_empty():
        return left
    outer = grow(seed, well, left, sizing(1.03, 1))
    missed = left-outer
    unsure = left-missed
    if unsure.is_empty():
        return missed
    # exact growth on the well polygons that hold the unsure pieces, and the ones a step can reach from them
    near = well.interacting(unsure)
    while True:
        wider = well.interacting(near.sized(scale(.31)))
        if wider.count() == near.count():
            break
        near = wider
    shapes = {}
    exact = grow(seed & near, near, unsure, lambda grown, step: grown.minkowski_sum(
        shapes.setdefault(step, bevel_polygon(step))), whole=True)
    return missed+(unsure-exact)

def drawn_flags(layout, top, reg):
    """The deck's global input flags (FLAG NONSIMPLE/OFFGRID/ACUTE YES, lines 66-68) on the drawn shapes of
    DRAWN_LAYERS (datatype 0, before NODRC and merging): {flag: {count, first_points_um}}.

    NONSIMPLE: an outline that crosses itself so that parts of it wind both ways round. Calibre refuses such
    input (`Non-orientable boundary`): C1a 0225/0226 and all 81 refused GDS of golden/drc-mutations-20261128.
    An outline that overlaps itself the same way round is not flagged: Calibre warns `Non-simple boundary`
    and judges the merged shape (14 GDS of that golden). Neither is a vertex touch (C1a 0227).
    ACUTE: a vertex whose two edges meet at below 90 degrees, also at a reflex vertex (the tip of a V notch)
    (Calibre RUNTIME WARNING: C1a 0218-0222, C10 0103).
    OFFGRID: a vertex off the 0.01 um grid on a layer whose OFFGRID_* port reports nothing: PHRI and NODRC
    have no such port, and a port reads its layer merged and minus NODRC, while Calibre warns for every
    drawn vertex. FLAG SKEW is the SKEW rule (drc_ports.py)."""
    dbu, grid = layout.dbu, round(.01/layout.dbu)
    processor = pya.EdgeProcessor()
    found = {flag: {'count': 0, 'first_points_um': []} for flag in ('NONSIMPLE', 'ACUTE', 'OFFGRID')}

    def note(flag, layer, point):
        found[flag]['count'] += 1
        if len(found[flag]['first_points_um']) < 30:
            found[flag]['first_points_um'].append([layer, round(point.x*dbu, 6), round(point.y*dbu, 6)])

    def area(polygons):
        return sum(polygon.area() for polygon in polygons)
    for name in DRAWN_LAYERS:
        index = layout.find_layer(LAYERS[name], 0)
        if index is None:
            continue
        drawn = pya.Region(top.begin_shapes_rec(index))
        drawn.merged_semantics = False
        offgrid = drawn.grid_check(grid, grid)
        ported = any(spec['kind'] == 'grid' and spec['layers'] == [name] for spec in PORTS.values())
        if offgrid.count() and not (ported and reg[name].grid_check(grid, grid).count()):
            for pair in offgrid.each():
                note('OFFGRID', name, pair.first.p1)
        shapes = top.begin_shapes_rec(index)
        shapes.shape_flags = pya.Shapes.SPolygons | pya.Shapes.SPaths  # a box is simple and has no acute angle
        while not shapes.at_end():
            polygon = shapes.shape().polygon.transformed(shapes.trans())
            shapes.next()
            # Area with wrap count > 0 against != 0: a part winding the other way round is only in the second.
            positive = area(processor.simple_merge_p2p([polygon], False, False, 1))
            if positive and area(processor.simple_merge_p2p([polygon], False, False, -1)) > positive:
                note('NONSIMPLE', name, polygon.bbox().center())
                continue
            points = [(point.x, point.y) for point in polygon.each_point_hull()]
            for (ax, ay), (bx, by), (cx, cy) in zip(points[-1:]+points[:-1], points, points[1:]+points[:1]):
                # The two edges at b form an angle below 90 (dot > 0), on the inside or, at a reflex vertex,
                # on the outside: Calibre warned at the tip of a narrow V notch too (C10 0103).
                if (ax-bx)*(cx-bx)+(ay-by)*(cy-by) > 0:
                    note('ACUTE', name, pya.Point(bx, by))
    return found


def check(layout, top, selected=None, flags='error'):
    """Named geometry ports on top. flags='error': a global input flag (drawn_flags) is an input error
    (ValueError, no verdict). flags='report' (fixture test only): ACUTE and OFFGRID are only reported in
    `input_flags` and the rules are judged, so that a rule can be compared with Calibre, which warns and
    judges. NONSIMPLE is an error in both: Calibre refuses that input."""
    if flags not in ('error', 'report'):
        raise ValueError('flags must be error or report')
    if top is None or top.is_empty():
        raise ValueError('missing or empty DRC top')
    grid = .01/layout.dbu
    if abs(grid-round(grid)) > 1e-7 or grid < 1:
        raise ValueError('GDS dbu cannot represent the 0.01 um process grid exactly')
    if grid < 2:
        # WITH WIDTH >= 10 keeps a 10.00 um wire and drops a 9.99 um one (C1b fixtures); with integer
        # sizing that needs a threshold between two grid steps, so at least two dbu per grid step.
        raise ValueError('GDS dbu cannot represent the WITH WIDTH threshold: dbu must be at most half the 0.01 um grid')
    scale = lambda x: round(x/layout.dbu)
    # The deck's `LAYER MET1i 32` reads every datatype of layer 32; this port reads datatype 0 only. A
    # polygon under the top on another datatype of a deck layer number would be skipped without a word,
    # so it is an input error (as in drc_antenna.py, SPEC 0020). Text labels are not geometry: a Region
    # of texts counts 0 polygons.
    for index in layout.layer_indexes():
        info = layout.get_info(index)
        if info.layer in LAYERS.values() and info.datatype != 0 and pya.Region(top.begin_shapes_rec(index)).count():
            raise ValueError(f'shapes on {info.layer}/{info.datatype}: the deck reads every datatype of layer '
                             f'{info.layer}, this check reads datatype 0 only')
    raw = {}
    for name, number in LAYERS.items():
        index = layout.find_layer(number, 0)
        raw[name] = pya.Region() if index is None else pya.Region(top.begin_shapes_rec(index)).merged()
    if not any(value.count() for value in raw.values()):
        # Nothing on any deck layer (wrong layer numbers, or only marker/text layers): zero markers would
        # not mean a clean layout, so there is no verdict.
        raise ValueError('no polygon on any deck layer number (datatype 0): nothing to check')
    reg = {name: (value-raw['NODRC'] if name in MASKED else value) for name, value in raw.items()}
    # Deck `BULK:1 = EXTENT`, `BULK = SIZE BULK:1 BY 0.01`. EXTENT spans the polygons of the layers Calibre
    # reads (DRAWN_LAYERS), not the layers the deck leaves unread (C10 0033: far boxes on layer 63, not in the
    # deck; 0034: on layer 42, declared but read by no rule; Calibre fires 2.ACT.E4 on both; top.bbox() counts
    # them). A CHIPBOUNDARY (layer 0) frame is read (C10 0032, 0036: clean). Text labels are left out as well:
    # an assumption no Calibre fixture covers yet (SPEC 0021 batch 2, limits).
    extent = pya.Box()
    for name in DRAWN_LAYERS:
        extent = extent+raw[name].bbox()
    if extent.empty():
        # Only polygons on unread layers (FVTN 16): Calibre took EXTENT as the 1 x 1 um box at the origin
        # (fixture 0168-OFFGRID_FVTN-source-does-not-check-layer-16: its 1.PWL.bad1 marker is -0.01..1.01).
        extent = pya.Box(0, 0, scale(1), scale(1))
    bulk = pya.Region(extent).sized(scale(.01))
    psub = bulk-(reg['NWELL'] | reg['HNWELL'] | reg['DNWELL'])-(raw['PWELL'] | reg['HPWELL'] | reg['DPWELL'])-reg['DWELL']
    reg['PWELL'] = (raw['PWELL'] | psub)-raw['NODRC']
    # After PWELL takes the substrate in: OFFGRID_PWELL reads that layer (drawn_flags compares with it).
    input_flags = drawn_flags(layout, top, reg)
    if input_flags['NONSIMPLE']['count']:
        raise ValueError('self-crossing polygon (outline winding both ways round), which Calibre refuses as '
                         'input: '+str(input_flags['NONSIMPLE']['first_points_um'][:3]))
    if flags == 'error' and (input_flags['ACUTE']['count'] or input_flags['OFFGRID']['count']):
        raise ValueError('global input flag (FLAG ACUTE / OFFGRID), no verdict on this input: '
                         + str({flag: value['first_points_um'][:3] for flag, value in input_flags.items()
                                if value['count']}))
    reg['RESNW'] = reg['NWELL'] & reg['RES']
    reg['NACT'], reg['PACT'] = reg['ACT'] & reg['NSD'], reg['ACT'] & reg['PSD']
    reg['NMOS'] = reg['NACT'].interacting(reg['POLY1'])
    reg['PMOS'] = reg['PACT'].interacting(reg['POLY1'])
    reg['NTAP'] = (reg['NACT'] & reg['NWELL']).not_interacting(reg['POLY1'])
    reg['PTAP'] = (reg['PACT']-reg['NWELL']).not_interacting(reg['POLY1'])
    reg['CONTACTED_NTAP'] = reg['NTAP'].interacting(reg['CONT'])
    reg['POLY1_ON_ACT'] = reg['POLY1'].interacting(reg['POLY1'] & reg['ACT'])
    reg['POLY1_NOT_ACT'] = reg['POLY1']-reg['POLY1_ON_ACT']
    reg['POLY1_CAP'] = reg['POLY1'].interacting(reg['CAP'])
    reg['IO_GATE_POLY'] = reg['POLY1_ON_ACT'] & reg['ESD']
    reg['ALLGATE'] = ((reg['NACT'] & reg['POLY1'])-reg['NWELL']) | (reg['PACT'] & reg['POLY1'] & reg['NWELL'])
    reg['POLY1_ON_CONT'] = reg['CONT'].interacting(reg['POLY1'])
    reg['POLY2_ON_CONT'] = reg['CONT'].interacting(reg['POLY2'])
    reg['POLY1_NOT_POLY2'] = reg['POLY1']-reg['POLY2']
    reg['CONT_OR_VIA1'] = reg['CONT'] | reg['VIA1']
    reg['VIA1_OR_VIA2'] = reg['VIA1'] | reg['VIA2']
    reg['MET1_AND_MET2'] = reg['MET1'] & reg['MET2']
    reg['MET2_AND_MET3'] = reg['MET2'] & reg['MET3']
    reg['ACTIVE_OR_POLY'] = reg['ACT'] | reg['POLY1'] | reg['POLY2']
    # Deck `MET1UP10 = WITH WIDTH MET1 >= 10`, `MET1UN10 = WITH WIDTH MET1 < 10` (same for MET2/MET3).
    # WITH WIDTH keeps parts, not whole polygons: the 2 um tail of a 20 um plate is UN10 (C1b 0014,
    # 0030, 0128). The wide part is the opening (size down, then up) by just under half of 10 um, so a
    # 10.00 um wire stays wide and a 9.99 um wire does not (C1b width-10.00/9.99 fixtures).
    half = scale(10/2)-1
    for metal in ('MET1', 'MET2', 'MET3'):
        wide = reg[metal].sized(-half).sized(half) & reg[metal]
        reg[metal+'UP10'], reg[metal+'UN10'] = wide, reg[metal]-wide
    # Deck `ARRAY_VIA1 = SIZE (SIZE VIA1 BY 0.8) BY 2.4 UNDEROVER`, `ARRAY1 = VIA1 AND ARRAY_VIA1`.
    # A grown block exactly 4.8 um wide vanishes (C1b 3x3-s0.40-degenerate: Calibre clean).
    for cut in ('VIA1', 'VIA2'):
        block = reg[cut].sized(scale(.8)).sized(-scale(2.4)).sized(scale(2.4))
        reg[cut+'_ARRAY'] = reg[cut] & block
    # Deck `PITCHPAD = SIZE PAD BY 19.99 OVERUNDER`, `A = PITCHPAD NOT PAD`; 13.PAD.P is `PAD INTERACT A`.
    reg['PAD_PITCH_FILL'] = reg['PAD'].sized(scale(19.99)).sized(-scale(19.99))-reg['PAD']
    # Batch 4 (SPEC 0023): POLY2 resistor layers of the deck (lines 348-353) and the 14.PL2PR outputs.
    # PPRES = POLY2 AND (LVSD AND RES); POLY2_RES = POLY2 INTERACT PPRES; PRES_DEF = LVSD INSIDE RES;
    # PHRES_DEF = (LVSD AND NHRI) INSIDE RES.
    reg['PPRES'] = reg['POLY2'] & reg['LVSD'] & reg['RES']
    reg['POLY2_RES'] = reg['POLY2'].interacting(reg['PPRES'])
    pres_def = reg['LVSD'].inside(reg['RES'])
    res_def = pres_def | (reg['LVSD'] & reg['NHRI']).inside(reg['RES'])  # PRES_DEF OR PHRES_DEF
    # 14.PL2PR.W: WITH WIDTH PPRES < 2, the parts narrower than 2 um (opening, as MET*UN10 above).
    narrow = scale(2/2)-1
    reg['PPRES_UN2'] = reg['PPRES']-(reg['PPRES'].sized(-narrow).sized(narrow) & reg['PPRES'])
    # 14.PL2PR.L: B = PPRES edges not on LVSD (PPRES lies inside LVSD, so COIN INSIDE EDGE is COIN EDGE);
    # E = WITH EDGE (PPRES INTERACT (POLY2 AND RES)) B; F = COIN EDGE E LVSD, the body ends; INT F < 4.0.
    # An LVSD exactly as wide as the POLY2 leaves no B edge and so no E (C1c 0009: Calibre 0).
    lvsd_edges = reg['LVSD'].edges()
    body = pya.Region()
    for polygon in reg['PPRES'].interacting(reg['POLY2'] & reg['RES']).each():
        if not (pya.Edges(polygon)-lvsd_edges).is_empty():
            body.insert(polygon)
    reg['PPRES_LVSD_EDGES'] = body.edges() & lvsd_edges
    # 14.PL2PR.S1: B = POLY2_ON_CONT AND (RES INTERACT PRES_DEF).
    reg['PL2PR_CONT'] = reg['POLY2_ON_CONT'] & reg['RES'].interacting(pres_def)
    # 14.PL2PR.S2: A = LVSD INTERACT PRES_DEF. A resistor contact (POLY2_ON_CONT_RES = POLY2_ON_CONT INTERACT
    # RES) overlapping A, or without an edge on an A edge (NOT WITH EDGE ... COIN EDGE), is an error.
    lvsd_of_res = reg['LVSD'].interacting(pres_def)
    lvsd_of_res_edges = lvsd_of_res.edges()
    res_cont = reg['POLY2_ON_CONT'].interacting(reg['RES'])
    reg['PL2PR_CONT_IN_LVSD'] = res_cont & lvsd_of_res
    reg['PL2PR_CONT_OFF_LVSD'] = pya.Region()
    for polygon in res_cont.each():
        if not any(edge.length() for edge in (pya.Edges(polygon) & lvsd_of_res_edges).each()):
            reg['PL2PR_CONT_OFF_LVSD'].insert(polygon)
    # 14.PL2PR.E1: AA = (POLY2 AND RES) AND PHRI. 14.PL2PR.E2: A = POLY2_RES INTERACT (PRES_DEF OR PHRES_DEF).
    reg['PL2PR_HRI'] = reg['POLY2'] & reg['RES'] & reg['PHRI']
    reg['POLY2_RES_DEF'] = reg['POLY2_RES'].interacting(res_def)
    # 14.PL2PR.bad1: A = RES INTERACT POLY2_RES; (POLY2 INTERACT A) NOT RES; (POLY2 INTERACT (A AND PHRI)) NOT PHRI.
    res_of_resistor = reg['RES'].interacting(reg['POLY2_RES'])
    reg['PL2PR_OUT_RES'] = reg['POLY2'].interacting(res_of_resistor)-reg['RES']
    reg['PL2PR_OUT_HRI'] = reg['POLY2'].interacting(res_of_resistor & reg['PHRI'])-reg['PHRI']
    # 14.PL2PR.bad2/bad3: POLY1 / ACT AND (RES INTERACT (PRES_DEF OR PHRES_DEF)). bad4: (PSD OR NSD) AND RES.
    reg['RES_DEVICE'] = reg['RES'].interacting(res_def)
    reg['NSD_OR_PSD'] = reg['NSD'] | reg['PSD']
    # Batch 3 (SPEC 0021): the deck's gate, contact and implant layers for the front-end edge rules.
    reg['GATE'] = reg['ACT'] & reg['POLY1']
    reg['NGATE'] = (reg['NACT'] & reg['POLY1'])-reg['NWELL']
    reg['PGATE'] = reg['PACT'] & reg['POLY1'] & reg['NWELL']
    reg['PNACT'] = reg['NACT'] | reg['PACT']
    # `PN_TR = (NACT OR PACT) INTERACT ALLGATE`, `PN_ACT = PN_TR AND (NACT OR PACT)`; 2.ACT.W2 measures the
    # edges of `PN_ACT NOT GATE`.
    reg['PN_ACT_NOT_GATE'] = (reg['PNACT'].interacting(reg['ALLGATE']) & reg['PNACT'])-reg['GATE']
    # `NGATE_W = NGATE COINCIDENT EDGE POLY1` (PGATE_W the same): the gate edges on a POLY1 edge, the two
    # sides that face source and drain. KLayout's edge AND keeps collinear overlaps of either direction,
    # as COINCIDENT EDGE does. These two are edge layers.
    poly1_edges = reg['POLY1'].edges()
    reg['NGATE_W'], reg['PGATE_W'] = reg['NGATE'].edges() & poly1_edges, reg['PGATE'].edges() & poly1_edges
    reg['POLY1_FIELD'] = reg['POLY1']-reg['ALLGATE']
    # The INTERACT selections of this batch leave out vertex-only contact (interacting_strict).
    reg['POLY1_TR'] = interacting_strict(reg['POLY1'], reg['ACT'])
    reg['TR_POLY1'] = interacting_strict(reg['ACT'], reg['POLY1_TR'])
    reg['ACT_ON_CONT'] = interacting_strict(reg['CONT'], reg['ACT'])
    # PPRES and POLY2_RES are batch 4's (above); PPRES lies inside POLY2, so INTERACT there is overlap.
    pl2_only = reg['POLY2']-interacting_strict(reg['POLY2'], reg['POLY1'])
    reg['CONT_ON_PL2_ONLY'] = interacting_strict(reg['CONT'], pl2_only)
    reg['CONT_NOT_PL1_PL2'] = reg['CONT']-interacting_strict(reg['CONT'], reg['POLY2'] & reg['POLY1'])
    reg['POLY2_NOT_RES'] = reg['POLY2']-reg['RES']
    # 5.NSD.bad1 / 6.PSD.bad1: what an implant must interact, `(A OR B) OR ACT`.
    for imp in ('NSD', 'PSD'):
        reg[imp+'_HOLDER'] = ((reg['POLY1'] & reg['POLY2'] & reg[imp] & reg['CAP'])
                              | (reg['POLY2'] & reg[imp] & reg['RES']) | reg['ACT'])
    # Batch 2 (SPEC 0021, batch 2): well, tap and poly-antenna rules. NOT INTERACT and INTERACT follow
    # interacting_strict (C10: a vertex-only contact is apart). The NMOS/PTAP/NTAP of the deck are rebuilt that
    # way here; the verified rules keep their own layers (NMOS, PTAP, NTAP above).
    def bare(layer):
        return reg[layer]-interacting_strict(reg[layer], reg['POLY1'])  # `layer NOT INTERACT POLY1`
    # 1.NWL.bad2: `AND NWELL (((PACT NOT INTERACT POLY1) NOT BJT) NOT DIODE)`
    reg['PACT_BARE_NO_DEVICE'] = (bare('PACT')-reg['BJT'])-reg['DIODE']
    # 1.PWL.bad2: `A = (PWELL NOT BJT) NOT DIODE`, `AND A (NACT NOT INTERACT POLY1)`
    reg['PWELL_NO_DEVICE'] = (reg['PWELL']-reg['BJT'])-reg['DIODE']
    reg['NACT_BARE'] = bare('NACT')
    nact_in_nwell, pact_out_nwell = reg['NACT'] & reg['NWELL'], reg['PACT']-reg['NWELL']
    reg['NTAP_DECK'] = nact_in_nwell-interacting_strict(nact_in_nwell, reg['POLY1'])
    reg['PTAP_DECK'] = pact_out_nwell-interacting_strict(pact_out_nwell, reg['POLY1'])
    reg['NMOS_DECK'] = interacting_strict(reg['NACT'], reg['POLY1'])
    # 1.PWL.bad1: `A = (PWELL NOT (BJT NOT INTERACT PNP_E)) NOT DIODE`, `B = PTAP INTERACT CONT`,
    # `NOT INTERACT A B`. PNP_E = (BJT AND NWELL) AND ((ACT AND BJT) AND PSD).
    pnp_e = reg['BJT'] & reg['NWELL'] & reg['ACT'] & reg['PSD']
    reg['PWELL_TAP_AREA'] = (reg['PWELL']-(reg['BJT']-interacting_strict(reg['BJT'], pnp_e)))-reg['DIODE']
    reg['PTAP_CONTACTED'] = interacting_strict(reg['PTAP_DECK'], reg['CONT'])
    # 2.ACT.T1: NTAP_A = (NACT NOT PWELL) NOT INTERACT PWELL, SD_ACT = (PACT INTERACT PGATE) AND NWELL.
    # 2.ACT.T2: PTAP_A = (PACT NOT NWELL) NOT INTERACT NWELL, SD_ACT = (NACT INTERACT ALLGATE) AND PWELL.
    n_out, p_out = reg['NACT']-reg['PWELL'], reg['PACT']-reg['NWELL']
    reg['NTAP_A'] = n_out-interacting_strict(n_out, reg['PWELL'])
    reg['PTAP_A'] = p_out-interacting_strict(p_out, reg['NWELL'])
    reg['SD_PMOS'] = interacting_strict(reg['PACT'], reg['PGATE']) & reg['NWELL']
    reg['SD_NMOS'] = interacting_strict(reg['NACT'], reg['ALLGATE']) & reg['PWELL']
    # PAREA = POLY1 INTERACT PGATE, NAREA = POLY1 INTERACT NGATE (a gate lies inside its poly)
    reg['PAREA'], reg['NAREA'] = reg['POLY1'].overlapping(reg['PGATE']), reg['POLY1'].overlapping(reg['NGATE'])
    lazy = {}

    def polygons_of(region):
        """region's polygons, kept apart where they meet at a vertex only: Calibre treats them as two polygons
        (C10 0116; C15 0015-0017: two NWELLs, or two PWELL pieces, meeting at a vertex are two, and the space
        between them is 0). Minimum coherence, no re-merge."""
        polygons = region.merged(True, 0)
        polygons.min_coherence = True
        polygons.merged_semantics = False
        return polygons

    def region_of(polygons):
        result = pya.Region()
        for polygon in polygons:
            result.insert(polygon)
        result.min_coherence = True
        result.merged_semantics = False
        return result

    def nets():
        """The deck's CONNECT network (lines 425-437) as KLayout nets, joined like drc_antenna.py joins the ANT
        deck's (SPEC 0020): an overlap joins; a CONT that only touches a MET1 does not (C10 0109-0112, and
        here 0047-0049); any other touch of a `BY` pair, or a vertex-only touch of `CONNECT a b`, is an
        input error. `CONNECT ESD_GATE ESD_ACT` joins only those two layers to each other, never to a net
        with metal or a tap, so it is left out."""
        if 'nets' not in lazy:
            pieces = {}
            for imp, gate in (('NACT', 'NGATE'), ('PACT', 'PGATE')):
                sd = reg[imp]-reg[gate]
                # NISD = (NACT NOT NGATE) TOUCH NGATE: no Calibre result for a piece meeting a gate at a vertex.
                if not (sd.interacting(reg[gate])-interacting_strict(sd, reg[gate])).is_empty():
                    raise ValueError(f'{imp} NOT {gate} meets {gate} at a vertex only: TOUCH not fixed by Calibre')
                pieces[imp[0]+'ISD'] = interacting_strict(sd, reg[gate])
            poly1 = reg['POLY1'].merged(True, 0)
            # PAREA keeps a gate-less poly apart from a poly it meets at a vertex; a gate lies inside its poly, so
            # INTERACT is overlap here
            poly1.merged_semantics = False
            layers = dict(MET1=reg['MET1'], MET2=reg['MET2'], MET3=reg['MET3'], VIA1=reg['VIA1'],
                          VIA2=reg['VIA2'], CONT=reg['CONT'], NTAP=reg['NTAP_DECK'], PTAP=reg['PTAP_DECK'],
                          PGATE=reg['PGATE'], NGATE=reg['NGATE'], PAREA=poly1.overlapping(reg['PGATE']),
                          NAREA=poly1.overlapping(reg['NGATE']), **pieces)
            layers = {name: region.merged(True, 0) for name, region in layers.items()}
            # CONT-NTAP: a CONT sharing an edge with an N+ tap does not join it (C15 0019); no Calibre result
            # for a CONT meeting a tap at a vertex only
            for one, other in (('NTAP', 'CONT'), ('CONT', 'NTAP')):
                found = drc_antenna.vertex_touch(layers[one], layers[other])
                if not found.is_empty():
                    box = found.bbox()
                    raise ValueError(f'{other} meets {one} at a vertex only near dbu '
                                     f'{[box.left, box.bottom, box.right, box.top]}: no Calibre result fixes '
                                     'whether the contact joins there')
            linked = drc_antenna.touch_links(layers, DECK_CONNECT, layout.dbu,
                                             drc_antenna.CALIBRE_TOUCH | {('CONT', 'NTAP')})
            lazy['nets'] = drc_antenna._Nets(layers, DECK_CONNECT, layout.dbu, linked, {})
        return lazy['nets']

    def nwell_potentials():
        """NWELL polygons by potential. `SCONNECT NTAP NWELL BY CONT` gives an NWELL polygon the net of an NTAP
        it holds through a CONT over that NTAP; NWELL passes nothing on, so two NWELLs share a potential only
        through their taps' nets. An NWELL without such a tap is a net of its own (C1a 0005, 0012: Calibre
        treats two untapped NWELLs as different). Polygons meeting at a vertex only are two (polygons_of).

        An NWELL holding contacted taps of two or more nets: C15 0018 (taps of nets X and Y, X's lower and
        further left, a neighbour on X) is clean, which two readings explain: the NWELL takes the net of its
        lowest, then leftmost tap (the same as leftmost, then lowest, there), or it is on all of its taps'
        nets. A pair with such an NWELL is judged only where those readings agree; elsewhere, and when two
        such NWELLs are within 4 um of each other, it is an input error.

        Returns None when no two NWELL polygons are closer than 4 um (no pair to sort), else a dict: groups
        (one region per net, NWELLs on one net only), others (for each group, the single-net and untapped
        NWELLs not in it), untapped, and pairs: (A, B, connected) for the pairs with a many-net NWELL A."""
        if 'nwell' not in lazy:
            nwell = polygons_of(reg['NWELL'])
            check_args = (False, pya.Region.Euclidian, None, None, None, False)
            if nwell.isolated_check(scale(4), *check_args).is_empty():
                lazy['nwell'] = None
                return None
            extraction, owners, count = nets(), {}, 0
            for net in extraction.nets:
                joint = extraction.shapes(net, 'NTAP') & reg['CONT']
                if joint.is_empty():
                    continue
                for polygon in nwell.overlapping(joint).each():
                    boxes = [piece.bbox() for piece in (joint & region_of([polygon])).each()]
                    owners.setdefault(polygon.to_s(), (polygon, {}))[1][count] = (
                        min((box.bottom, box.left) for box in boxes), min((box.left, box.bottom) for box in boxes))
                count += 1
            groups = [[] for _ in range(count)]
            nets_of, many = {}, []
            for key, (polygon, found) in owners.items():
                nets_of[key] = set(found)
                if len(found) == 1:
                    groups[next(iter(found))].append(polygon)
                    continue
                low = min(found, key=lambda net: found[net][0])
                left = min(found, key=lambda net: found[net][1])
                if low != left:
                    box = polygon.bbox()
                    raise ValueError('an NWELL holds contacted taps of two nets and its lowest and leftmost taps are '
                                     f'on different nets near dbu {[box.left, box.bottom, box.right, box.top]}: '
                                     'no Calibre result fixes which net SCONNECT gives it')
                many.append((polygon, set(found), low))
            untapped = [polygon for polygon in nwell.each() if polygon.to_s() not in owners]
            single = [(polygon, index) for index, members in enumerate(groups) for polygon in members]
            pairs, many_keys = [], {polygon.to_s() for polygon, _, _ in many}
            for polygon, found, pick in many:
                one = region_of([polygon])
                for other in nwell.interacting(one.sized(scale(4))).each():
                    key = other.to_s()
                    if key == polygon.to_s():
                        continue
                    box = polygon.bbox()
                    where = [box.left, box.bottom, box.right, box.top]
                    if key in many_keys:
                        raise ValueError('two NWELLs that each hold contacted taps of two nets are within 4 um near '
                                         f'dbu {where}: no Calibre result fixes their nets')
                    theirs = nets_of.get(key, set())
                    by_pick, by_all = pick in theirs, bool(found & theirs)
                    if by_pick != by_all:
                        raise ValueError(f'an NWELL holds contacted taps of two nets near dbu {where} and a '
                                         'neighbour shares one of them other than its lowest tap\'s: no Calibre '
                                         'result fixes whether they are connected')
                    pairs.append((one, region_of([other]), by_pick))
            lazy['nwell'] = dict(
                groups=[region_of(members) for members in groups if members],
                others=[region_of([p for p, i in single if i != index]+untapped)
                        for index, members in enumerate(groups) if members],
                untapped=region_of(untapped), pairs=pairs)
        return lazy['nwell']
    names = sorted(PORTS if selected is None else selected)
    rules = {}
    for name in names:
        spec = PORTS[name]
        regions = [reg[layer] for layer in spec['layers']]
        kind, value = spec['kind'], spec['value']
        errors = []
        if kind in ['width', 'space']:
            errors = [getattr(layer, kind+'_check')(scale(value)) for layer in regions]
        elif kind == 'grid':
            errors = [regions[0].grid_check(scale(value), scale(value))]
        elif kind in ['separation', 'separation_no_stack']:
            errors = [regions[0].separation_check(regions[1], scale(value))]
            if kind == 'separation_no_stack':
                errors.append(regions[0] & regions[1])
        elif kind == 'separation_unshielded':
            # Deck `EXT MET1UP10 MET1 < v`: the wide part against its own metal. Every UP10 edge has a
            # coincident MET1 edge, and KLayout's default shielding then hides the facing edge across the
            # gap (C1b S2 fixtures: 0 markers). Calibre EXT measures without shielding unless the deck says
            # EXCLUDE SHIELDED, so measure unshielded. Coincident edges face the same way and are not pairs.
            # Two-layer EXT without INSIDE ALSO does not measure a wide-part edge that lies inside the metal:
            # the WITH WIDTH cut between a plate and its narrow tail (C10 0021: hole 0.9 from the cut, Calibre
            # 0). A pair whose wide-part edge lies wholly on such an inside edge is dropped.
            pairs = regions[0].separation_check(regions[1], scale(value), False, pya.Region.Euclidian,
                                                None, None, None, False)
            inside = regions[0].edges().inside_part(regions[1])
            kept = pya.EdgePairs()
            for pair in pairs.each():
                if not (pya.Edges(pair.first)-inside).is_empty():
                    kept.insert(pair)
            errors = [kept]
        elif kind == 'separation_outside':
            # Deck `EXT a b < v ABUT < 90 SINGULAR REGION` (TwoSpace_check), each first layer against the last
            # one apart (7.CONT.S3: `TwoSpace_check NGATE ACT_ON_CONT` and `PGATE ACT_ON_CONT`, so an NGATE
            # abutting a PGATE keeps its own edge). Unshielded as separation_unshielded, but an edge lying
            # inside the other layer is not measured: without INSIDE ALSO, Calibre EXT leaves it out (C10 0063:
            # a poly end inside ACT A 0.4 from ACT B, 0064: a field poly ending inside the contact; both clean).
            last = regions[-1]
            for first in regions[:-1]:
                kept = pya.EdgePairs()
                for pair in first.separation_check(last, scale(value), False, pya.Region.Euclidian,
                                                   None, None, None, False).each():
                    if not (inside_wholly(pair.first, last) or inside_wholly(pair.second, first)):
                        kept.insert(pair)
                errors.append(kept)
        elif kind == 'enclosure':
            # Deck: ENC inner outer < v ABUT < 90 SINGULAR OVERLAP REGION. ENC compares
            # interacting layers only: contacts solely on ACT must not fail the separate
            # POLY1 enclosure check, and vice versa. OVERLAP also flags an inner shape
            # whose boundary crosses the outer boundary: part of its edges inside the
            # outer layer and part outside. An outer shape (or hole) lying wholly inside
            # the inner shape crosses no inner edge and does not fire (Calibre C9).
            inner = regions[0]
            edges = inner.edges()
            for outer in regions[1:]:
                crossing = inner.interacting(edges.inside_part(outer)).interacting(edges.outside_part(outer))
                errors += [outer.enclosing_check(inner, scale(value)), crossing]
        elif kind == 'enclosure_overlapping':
            # 2.ACT.E4/E5 (deck `Enc_check NMOS PWELL`, `Enc_check PTAP PWELL`): enclosure as above, but only
            # inner shapes that overlap the outer layer are measured. Calibre ENC does not measure an inner
            # shape lying wholly outside the outer layer. KLayout's enclosing_check still pairs its edge with
            # an outer edge beyond it: an NMOS wholly inside an NWELL that reaches the EXTENT faces the outer
            # edge of the 0.01 um substrate band around that NWELL (mutation 0054-CLKBUFX4-v3 of
            # drc-mutations-20261128: 0.52 < 1.4 in KLayout, Calibre 0). The plain enclosure kind is kept
            # unchanged for the rules verified with it.
            outer = regions[1]
            inner = regions[0].overlapping(outer)
            edges = inner.edges()
            crossing = inner.interacting(edges.inside_part(outer)).interacting(edges.outside_part(outer))
            errors = [outer.enclosing_check(inner, scale(value)), crossing]
        elif kind == 'not_interacting':
            errors = [regions[0].not_interacting(regions[1])]
        elif kind == 'interacting':
            errors = [regions[0].interacting(regions[1])]
        elif kind == 'not_interacting_strict':
            # Deck NOT INTERACT with Calibre's vertex rule (interacting_strict; C10 0066, 0098).
            errors = [regions[0]-interacting_strict(regions[0], regions[1])]
        elif kind == 'overlap':
            errors = [regions[0] & regions[1]]
        elif kind == 'overlap_except':
            errors = [(regions[0] & regions[1])-regions[2]]
        elif kind == 'uncovered':
            errors = [regions[0]-regions[1]]
        elif kind == 'derived':
            # The deck's output layers computed above (several outputs, WITH WIDTH or edge selections).
            errors = list(regions)
        elif kind == 'edge_width':
            # INT on an edge layer: facing edges with the inside between them closer than value.
            errors = [regions[0].width_check(scale(value))]
        elif kind == 'skew':
            # DRAWN SKEW: drawn edges (each shape as drawn, before merging and NODRC) that are neither
            # orthogonal nor at 45 degrees.
            for layer in spec['layers']:
                index = layout.find_layer(LAYERS[layer], 0)
                if index is not None:
                    drawn = pya.Region(top.begin_shapes_rec(index))
                    drawn.merged_semantics = False
                    errors.append(drawn.edges().with_angle(pya.Edges.OrthoDiagonalEdges, True))
        elif kind == 'cut_size':
            bad = pya.Region()
            allowed = {tuple(sorted(scale(x) for x in pair)) for pair in value}
            for poly in regions[0].each():
                box = poly.bbox()
                if not poly.is_box() or tuple(sorted([box.width(), box.height()])) not in allowed:
                    bad.insert(poly)
            errors = [bad]
        elif kind == 'edge_length_over':
            # Deck `LENGTH layer > v`: polygon edges longer than v.
            errors = [regions[0].edges().with_length(scale(value)+1, None, False)]
        elif kind == 'edge_enclosure':
            # Deck `ENC NGATE_W ACT < v`: edge layers (all but the last) inside the last layer by v. ENC does
            # not measure an edge lying on the outer edge (a gate whose poly ends flush with the ACT edge:
            # C1a 3.PL1.O endcap-0, Calibre 2.ACT.E1 clean), so those parts are left out.
            # A pair that touches (distance 0: the measured edge meets the ACT edge, at an angle or end to end
            # on one line) is not measured either; ENC without ABUT leaves abutting edges alone (C10 0089: the
            # rest of a gate edge meeting the collinear ACT edge, 0094: a 45-degree gate edge meeting the ACT
            # edge; both clean).
            outer = regions[-1].edges()
            for edges in regions[:-1]:
                kept = pya.EdgePairs()
                for pair in (edges-outer).inside_check(outer, scale(value)).each():
                    if pair.distance() > 0:
                        kept.insert(pair)
                errors.append(kept)
        elif kind == 'gate_length_over':
            # Deck `A = POLY1 INSIDE EDGE ACT`, `B = INT A <= v REGION`, `NOT ALLGATE B`: the gate area that
            # no pair of facing A edges spans at <= v. B is taken as the union of two kinds of pair region,
            # the reading that matches every Calibre verdict so far (no single simple reading does):
            # - every pair of A edges, by projection: where the two edges project onto each other. A gate end
            #   that only one edge reaches stays out (mutation 0525-POB4-v3: Calibre 4), and a pair with an
            #   edge of another finger can cover a strip of a notched gate (mutation 0008-AND2X2-v2: Calibre 0)
            # - pairs inside one polygon of POLY1 AND ACT (Euclidean, shielded), cut to their A parts, as the
            #   quadrilateral of those parts: this covers the corner of a bent gate and the ends of a 45-degree
            #   gate (C10 0058, 0092, 0095: Calibre 0; 0060, 45-degree length 100.0132: Calibre fires)
            poly, act, gate = regions
            a = poly.edges().inside_part(act)
            on_a = collinear_parts(a)
            spans = a.width_check(scale(value)+1, False, pya.Edges.Projection).polygons()
            for pair in (poly & act).width_check(scale(value)+1).each():
                for first in on_a(pair.first):
                    for second in on_a(pair.second):
                        spans.insert(pya.EdgePair(first, second).polygon(0))
            errors = [gate-spans]
        elif kind == 'space_region_not_interacting':
            # Deck `A = EXT POLY1 < v ABUT < 90 SINGULAR REGION`, `NOT INTERACT A ACT`. A SINGULAR pair
            # (two polygons touching at one vertex) spans no area, and EdgePairs.polygons() drops zero-area
            # polygons; such a pair stays a violation unless its edges touch the second layer (C1b
            # corner-touch-singular: Calibre fires on the same EXT ... SINGULAR).
            # NOT INTERACT follows interacting_strict: a region meeting ACT at one vertex stays (C10 0065).
            spaced, other = regions
            areas, singular = pya.Region(), pya.Edges()
            for pair in spaced.space_check(scale(value)).each():
                region = pair.polygon(0)
                if region.area() > 0:
                    areas.insert(region)
                    continue
                line = pya.Edges([pair.first, pair.second])
                if line.inside_part(other).is_empty() and \
                        (line & other.edges()).with_length(1, None, False).is_empty():
                    singular.insert(pair.first)
            errors = [areas-interacting_strict(areas, other), singular]
        elif kind == 'endcap':
            # Deck `INT (POLY1_ON_ACT NOT ACT) < v ABUT < 90` and `COIN EDGE POLY1_ON_ACT ACT`.
            poly, act = regions
            errors = [(poly-act).width_check(scale(value)), poly.edges() & act.edges()]
        elif kind == 'edge_band_overlap':
            # Deck `A = EXPAND EDGE NSD INSIDE BY v`, `B = ACT INTERACT NSD`, `B AND A`. One rectangle per
            # edge of the merged implant, on its inside (the right side of a KLayout hull edge), so a
            # concave corner gets no corner square, as EXPAND EDGE gives none.
            implant, act = regions
            errors = [act.interacting(implant) & implant.edges().extended_in(scale(value))]
        elif kind == 'not_interacting_apart':
            # Deck NOT INTERACT (interacting_strict), polygon by polygon; polygons meeting at a vertex only are
            # two (polygons_of; C15 0017). 1.PWL.bad1: every PWELL piece needs a tap.
            pieces = polygons_of(regions[0])
            errors = [pieces-interacting_strict(pieces, regions[1])]
        elif kind in ('nwell_space_same_net', 'nwell_space_other_net'):
            # 1.NWL.S.1 `EXT NWELL < 1.25 REGION SINGULAR CONNECTED`; 1.NWL.S.2 `EXT NWELL < 4 REGION NOT CONNECTED
            # SINGULAR ABUT>0<90` and `OneSpace_check RESNW 4`. Unshielded, as the two-layer EXT ports. A notch
            # of one polygon is on one net. Two NWELLs meeting at a vertex only are two polygons 0 apart, and
            # both rules fire there (C15 0015, 0016: ABUT>0<90 does not spare it).
            potentials, d = nwell_potentials(), scale(value)
            check_args = (False, pya.Region.Euclidian, None, None, None, False)
            if kind == 'nwell_space_same_net':
                errors = [polygons_of(regions[0]).notch_check(d, *check_args)]
                if potentials is not None:
                    errors += [group.isolated_check(d, *check_args) for group in potentials['groups']]
                    errors += [a.separation_check(b, d, *check_args) for a, b, joined in potentials['pairs'] if joined]
            else:
                errors = []
                if potentials is not None:
                    errors += [group.separation_check(others, d, *check_args)
                               for group, others in zip(potentials['groups'], potentials['others'])]
                    errors.append(potentials['untapped'].isolated_check(d, *check_args))
                    errors += [a.separation_check(b, d, *check_args) for a, b, joined in potentials['pairs']
                               if not joined]
                errors.append(regions[1].space_check(d))
        elif kind == 'net_area_ratio':
            # 3.PL1.ANT `NET AREA RATIO PAREA PGATE > 200` and the same for NAREA/NGATE, on the nets of the deck's
            # CONNECTs (DECK_CONNECT). A gate lies in one poly polygon and joins only it, so a net's ratio
            # (sum of poly / sum of gate over its polys) is at most the largest single-polygon ratio: when no
            # polygon comes near the limit, no net can pass it, and the nets are not built.
            for area_name, gate_name in (('PAREA', 'PGATE'), ('NAREA', 'NGATE')):
                gate = reg[gate_name]
                poly = reg['POLY1'].merged(True, 0)
                poly.merged_semantics = False
                near = False
                # A poly polygon holds at least one whole gate piece (pieces apart at a vertex counted apart), so
                # only one larger than (value-1) times the smallest gate piece can come near the limit.
                smallest = min((piece.area() for piece in gate.merged(True, 0).each()), default=0)
                for polygon in poly.overlapping(gate).with_area(int((value-1)*smallest), None, False).each():
                    inside = (pya.Region(polygon) & gate).area()
                    if polygon.area() > (value-1)*inside:
                        near = True
                        break
                fired = pya.Region()
                if near:
                    extraction = nets()
                    for net in extraction.nets:
                        gate_area = extraction.shapes(net, gate_name).area()
                        if gate_area:
                            area = extraction.shapes(net, area_name)
                            # as drc_antenna.user_units: dbu^2 / precision^2, the ratio in double precision
                            units = round(1/layout.dbu)**2
                            if (area.area()/units)/(gate_area/units) > value:
                                fired += area
                errors.append(fired)
        elif kind == 'tap_distance':
            # 2.ACT.T1/T2: `SIZE TAP BY 2.0 / 29.0 / 29.0 INSIDE OF WELL STEP 0.3 TRUNCATE 0.3 BEVEL 4`, then
            # `SD_ACT NOT A_3` (tap_reach()).
            errors = [tap_reach(*regions, scale)]
        else:
            raise ValueError('unimplemented geometry operator: '+kind)
        boxes = []
        for collection in errors:
            for marker in collection.each():
                if len(boxes) == 30:
                    break
                box = marker.bbox()
                boxes.append([round(v*layout.dbu, 6) for v in [box.left, box.bottom, box.right, box.top]])
        rules[name] = {'errors': sum(c.count() for c in errors), 'first_boxes_um': boxes,
                       'input_polygons': sum(r.count() for r in regions), 'operator': kind}
    return {'top': top.name, 'profile': 'expanded-geometry', 'qualified_process_drc': False,
            'scope': 'named geometry ports; no Calibre/Assura golden comparison',
            'selected_rules': names, 'rules': rules, 'errors': sum(x['errors'] for x in rules.values()),
            'input_flags': input_flags,
            'original_nodrc_area_um2': round(raw['NODRC'].area()*layout.dbu**2, 6),
            'masked_area_um2': {name: round((raw[name].area()-reg[name].area())*layout.dbu**2, 6)
                                for name in sorted(MASKED) if raw[name].area() != reg[name].area()},
            'source_semantics_notes': ['NODRC subtraction follows the pinned source; no new waiver inserted',
                'OFFGRID_FVTN checks FVTP as written; source naming disagreement remains',
                'PWELL substrate is the polygon extent of the read layers (DRAWN_LAYERS) + 0.01 um, or the 1 um box '
                'at the origin when those layers are empty (Calibre fixtures C10 0032-0036, 0168); text labels are '
                'left out without Calibre evidence',
                'FLAG NONSIMPLE (self-crossing), ACUTE and OFFGRID (a vertex no OFFGRID_* port reports) are input errors',
                'marker counts can duplicate a physical problem; not unique defect counts']}

def main():
    layout = pya.Layout()
    layout.read(os.environ['SSC_GDS'])
    result = check(layout, layout.cell(os.environ['SSC_TOP']))
    catalog = json.loads((Path(__file__).resolve().parents[2]/'verification/asic/drc-rules.json').read_text())
    result['source_deck_sha256'] = catalog['sources']['calibre']['sha256']
    result['unimplemented_rules'] = [r['id'] for r in catalog['rules'] if r['id'] not in PORTS]
    result['subset_status'] = 'fail' if result['errors'] else 'pass'
    Path(os.environ['SSC_DRC_OUT']).write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ['rules', 'selected_rules', 'unimplemented_rules']}))
    for name, item in result['rules'].items():
        if item['errors']:
            print(name, item['errors'], item['first_boxes_um'][:3])
    if result['errors']:
        raise ValueError('expanded NSPL geometry violations: '+str(result['errors']))
