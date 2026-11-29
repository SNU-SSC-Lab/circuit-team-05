"""KLayout port of the kit's separate Calibre ANT deck: all 12 RULECHECKs, per net, as the deck states them.

Deck: Calibre/ANT/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_ANT.cal of NSPL_05CMOS_PDK_260820, unmodified,
sha256 ANT_SOURCE_SHA. Line numbers below are that file's. Calibre agreement: verification/reliability
(golden/ant-fixtures-20261128, `reliability.py check`).

How one RULECHECK is evaluated (`DRC INCREMENTAL CONNECT YES`, deck line 69):
1. Derived layers as deck lines 61-67 (POLY = POLY1 OR POLY2, GATE, ALL_SD, CONT_ANTENNA).
2. The protection diode layer `ACTIVE_DIODE* = NET AREA ALL_SD >= 0.202` uses only the CONNECTs written
   above it in the RULECHECK's block (`diode_connect`): ALL_SD polygons whose net has >= 0.202 um2 of
   ALL_SD in total.
3. Every CONNECT of the block (`connect`) then defines the net of the ratio. `*_WO_DIODE` / `*_WITH_DIODE`
   (`NET AREA RATIO layer ACTIVE_DIODE* ==0` / `>0`) keep the measured layer on nets without / with
   diode area.
4. The bracketed expression is computed per net in double precision in the deck's operand order, with
   AREA = dbu^2 / precision^2 and PERIMETER = dbu / precision (precision = 1/dbu, the deck's
   PRECISION 1000 for 0.001 um GDS), and the net fires when it is > the constraint. `!!AREA(GATE)`
   short-circuits: a net without gate area gives 0. Equality does not fire, except where the double
   arithmetic itself lands above the limit (ANT_06 with the inexact coefficient 83.33, as Calibre did).

What joins a net. Calibre evidence (C10, golden/ant-fixtures-20261128b) and what this port does:
- Polygons of one layer are one conductor where they overlap or share an edge. Two polygons that touch at
  one vertex only stay apart (C10 0116: two MET1 pieces meeting at a corner).
- `CONNECT MET1 x BY CONT`: a CONT that only touches the MET1 (edge or vertex) does not join (C10 0109/0112
  edge, 0111 vertex). This is the only `BY` pair with Calibre evidence (CALIBRE_TOUCH).
- `CONNECT a b` (no BY: GATE-POLY, VIA1-MET1, VIA2-MET2) joins where a and b overlap and also where they only
  share an edge (C10 0114: VIA1 abutting MET1).
KLayout's extractor joins every touch, so where a CONT only touches a MET1, CONT and MET1 are joined through
link shapes (the overlap, shrunk by one dbu) instead of directly, and a layer with polygons that meet at a
vertex only is joined within itself through its core (the layer shrunk by one dbu). Everything else is
connected directly, as before C10 (`_Nets`).

Fail closed where KLayout and the deck could differ (the check raises AntennaInputError, the report gets
`error` and the RULECHECKs are not judged):
- A touch without overlap (edge or vertex) between the layers of any other `BY` pair (VIA1-MET1/MET2,
  VIA2-MET2/MET3, CONT-POLY/ALL_SD/CONT_ANTENNA): no Calibre result fixes whether that joins.
- `CONNECT a b` with a and b touching at a vertex only: no Calibre result either.
- A CONT-MET1 overlap narrower than two dbu where CONT-MET1 is linked, and, on a layer with polygons that
  meet at a vertex only, a polygon part narrower than two dbu that cuts or removes its core (the one-dbu
  shrink would lose the join).
- The deck's `LAYER MET1 32` reads every datatype; this port reads datatype 0. A shape of a deck layer on
  another datatype is reported instead of being left out silently.
- The deck has `PRECISION 1000`; Calibre refuses a GDS of another dbu (golden 0169/0170), so this does too.

KLayout's `antenna_check` is not used: it has no per-RULECHECK connectivity (diode area is summed
before poly joins the net in ANT_02/03_1/05), no `!AREA(diode)` factor, no way to measure only the top
layer's perimeter of a multi-layer net, and its own ratio arithmetic would decide the equality cases.

`evaluate()` and RULES need no KLayout (unit tests run it with plain Python); `check()` needs pya.
"""
import json
import os
from pathlib import Path

ANT_SOURCE = 'Calibre/ANT/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_ANT.cal'
ANT_SOURCE_SHA = '80dc257e6778121ab9a61a444d0e82c79999dc785d8e6aa5a6a2a5318c7b94b5'
# Deck lines 20-58: GDS layer numbers (datatype 0, as drc_geometry.py reads the DRC deck layers).
LAYERS = dict(ACT=11, POLY1=12, POLY2=13, NSD=14, PSD=15, CONT=31, MET1=32, VIA1=33, MET2=34, VIA2=35,
              MET3=36, CAP=53, BJT=56, DIODE=57)
DIODE_MIN_AREA = 0.202  # `ACTIVE_DIODE* = NET AREA ALL_SD >= 0.202`, um2
DECK_PRECISION = 1000  # deck line 6


class AntennaInputError(ValueError):
    """The input is outside what this port can judge like the deck; the antenna check must fail."""

# `CONNECT a b BY c` -> (a, b, c); `CONNECT a b` -> (a, b, None). 'DIODE' is the block's ACTIVE_DIODE*.
GATE_POLY = ('GATE', 'POLY', None)
M1_SD = ('MET1', 'ALL_SD', 'CONT')
M1_DIODE = ('MET1', 'DIODE', 'CONT')
M1_POLY = ('MET1', 'POLY', 'CONT')
M2_M1 = ('MET2', 'MET1', 'VIA1')
M3_M2 = ('MET3', 'MET2', 'VIA2')
V1_M1 = ('VIA1', 'MET1', None)
V2_M2 = ('VIA2', 'MET2', None)
CA_POLY = ('CONT_ANTENNA', 'POLY', 'CONT')


def _rule(line, expression_line, connect, layer, measure, kind, limit, diode_connect=None, select=None,
          factor=None, k=None, c=None):
    return dict(line=line, expression_line=expression_line, connect=connect, layer=layer, measure=measure,
                kind=kind, limit=limit, diode_connect=diode_connect, select=select, factor=factor, k=k, c=c)


# line: RULECHECK header; expression_line: the bracketed expression. kind:
#   ratio      [!!AREA(GATE)*(X * factor / AREA(GATE))]                (factor None: X / AREA(GATE))
#   no_diode   [!AREA(DIODE)*(!!AREA(GATE)*(AREA(X) / AREA(GATE)))]
#   diode      [((X * factor) - (AREA(GATE) * ((AREA(DIODE) * k) + c))) * !!AREA(GATE)]  (factor None: X)
RULES = {
    # 70-71 DISCONNECT; CONNECT GATE POLY. 75 NET AREA RATIO POLY GATE >200
    'ANT_01': _rule(73, 76, [GATE_POLY], 'POLY', 'perimeter', 'ratio', 200, factor=0.25),
    # 80-86: diode from M1-ALL_SD only; METAL1_WO_DIODE ==0. 90 NET AREA RATIO METAL1_WO_DIODE GATE >400
    'ANT_02_1': _rule(88, 91, [M1_SD, M1_DIODE, M1_POLY, GATE_POLY], 'MET1', 'perimeter', 'ratio', 400,
                      diode_connect=[M1_SD], select='without', factor=0.525),
    # 95-102: diode through MET2-MET1, before POLY joins. 106 >400
    'ANT_02_2': _rule(104, 107, [M2_M1, M1_SD, M1_DIODE, M1_POLY, GATE_POLY], 'MET2', 'perimeter', 'ratio', 400,
                      diode_connect=[M2_M1, M1_SD], select='without', factor=0.525),
    # 111-119. 123 >400, thickness factor 0.870
    'ANT_02_3': _rule(121, 124, [M3_M2, M2_M1, M1_SD, M1_DIODE, M1_POLY, GATE_POLY], 'MET3', 'perimeter',
                      'ratio', 400, diode_connect=[M3_M2, M2_M1, M1_SD], select='without', factor=0.870),
    # 128-134: METAL1_WITH_DIODE >0. 140-141 >0: diode area * 400 + 2200
    'ANT_03_1': _rule(136, 141, [M1_SD, M1_DIODE, M1_POLY, GATE_POLY], 'MET1', 'perimeter', 'diode', 0,
                      diode_connect=[M1_SD], select='with', factor=0.525, k=400, c=2200),
    # 145-152: POLY joins before the diode area. 158-159
    'ANT_03_2': _rule(154, 159, [M2_M1, M1_POLY, M1_SD, M1_DIODE, GATE_POLY], 'MET2', 'perimeter', 'diode', 0,
                      diode_connect=[M2_M1, M1_POLY, M1_SD], select='with', factor=0.525, k=400, c=2200),
    # 164-172. 178-179: the deck uses diode area * 8000 + 30000 (the comment's M6 formula) for MET3
    'ANT_03_3': _rule(174, 179, [M3_M2, M2_M1, M1_POLY, M1_SD, M1_DIODE, GATE_POLY], 'MET3', 'perimeter', 'diode',
                      0, diode_connect=[M3_M2, M2_M1, M1_POLY, M1_SD], select='with', factor=0.870, k=8000, c=30000),
    # 183-185: CONNECT CONT_ANTENNA POLY BY CONT; GATE-POLY. 189-190 NET AREA RATIO CONT_ANTENNA CONT GATE >10
    'ANT_04': _rule(187, 190, [CA_POLY, GATE_POLY], 'CONT_ANTENNA', 'area', 'ratio', 10),
    # 194-201: CONNECT VIA1 MET1 (no MET2). 205-206 >20
    'ANT_05_1': _rule(203, 206, [V1_M1, M1_SD, M1_DIODE, M1_POLY, GATE_POLY], 'VIA1', 'area', 'no_diode', 20,
                      diode_connect=[V1_M1, M1_SD], select='without'),
    # 210-218. 222-223 >20
    'ANT_05_2': _rule(220, 223, [V2_M2, M2_M1, M1_SD, M1_DIODE, M1_POLY, GATE_POLY], 'VIA2', 'area', 'no_diode', 20,
                      diode_connect=[V2_M2, M2_M1, M1_SD], select='without'),
    # 227-234: POLY joins before the diode area. 246-247 >0: diode area * 83.33 + 75
    'ANT_06_01': _rule(236, 247, [V1_M1, M1_POLY, M1_SD, M1_DIODE, GATE_POLY], 'VIA1', 'area', 'diode', 0,
                       diode_connect=[V1_M1, M1_POLY, M1_SD], select='with', k=83.33, c=75),
    # 251-259. 271-272
    'ANT_06_02': _rule(261, 272, [V2_M2, M2_M1, M1_POLY, M1_SD, M1_DIODE, GATE_POLY], 'VIA2', 'area', 'diode', 0,
                       diode_connect=[V2_M2, M2_M1, M1_POLY, M1_SD], select='with', k=83.33, c=75),
}


def evaluate(rule, measured, gate_area, diode_area):
    """Deck expression of `rule` for one net, in um / um2 (doubles, deck operand order).

    measured: PERIMETER or AREA of the RULECHECK's layer on the net before the WO/WITH diode selection.
    The RULECHECK fires on this net when the result is > RULES[rule]['limit']."""
    spec = RULES[rule]
    if spec['select'] == 'without' and diode_area != 0 or spec['select'] == 'with' and not diode_area > 0:
        measured = 0.0  # *_WO_DIODE / *_WITH_DIODE hold no polygon of this net
    if not gate_area:
        return 0.0  # !!AREA(GATE) = 0
    if spec['kind'] == 'ratio':
        return (measured if spec['factor'] is None else measured * spec['factor']) / gate_area
    if spec['kind'] == 'no_diode':
        return (0.0 if diode_area else 1.0) * (measured / gate_area)
    term = measured if spec['factor'] is None else measured * spec['factor']
    return (term - (gate_area * ((diode_area * spec['k']) + spec['c']))) * 1.0


def fires(rule, measured, gate_area, diode_area):
    return evaluate(rule, measured, gate_area, diode_area) > RULES[rule]['limit']


def user_units(value, scale, measure='area'):
    """Integer dbu (dbu^2 for an area) -> um / um2, divided by the precision as Calibre does: x 1e-6 instead
    would make the ANT_06 equality case 0 and miss Calibre's violation."""
    return value/scale if measure == 'perimeter' else value/scale**2


def precision(dbu):
    """Database units per um; the deck's AREA/PERIMETER are dbu^2 / precision^2 and dbu / precision."""
    grid = .01/dbu
    if abs(grid-round(grid)) > 1e-7 or grid < 1:
        raise AntennaInputError('GDS dbu cannot represent the 0.01 um process grid exactly')
    if round(1/dbu) != DECK_PRECISION:
        raise AntennaInputError(f'GDS dbu {dbu} differs from the ANT deck PRECISION {DECK_PRECISION} '
                                '(Calibre refuses such input)')
    return DECK_PRECISION


def connected_pairs(connections, direct=None):
    """Layer pairs the CONNECTs join: (a, b) for `CONNECT a b`, (a, by) and (by, b) for `BY by`.
    direct=True: only the `CONNECT a b` pairs; False: only the BY pairs. ACTIVE_DIODE ('DIODE') is part of
    ALL_SD, so its pairs are covered by ALL_SD's."""
    pairs = set()
    for a, b, by in connections:
        if direct is not None and direct == bool(by):
            continue
        for pair in ([(a, by), (by, b)] if by else [(a, b)]):
            if 'DIODE' not in pair:
                pairs.add(tuple(sorted(pair)))
    return pairs


def touch_only(a, b, shared_edges=True):
    """Places where a shape of b touches a polygon of a (edge or vertex) without overlapping that polygon.

    - The part of b within 1 dbu outside a: a piece of it that does not touch an a-b overlap (a b shape that
      overlaps a and also touches it elsewhere is reported too).
    - Edges a and b share with a on one side and b on the other (not an edge of their overlap), which the
      first test misses next to an overlap with another polygon of a. The same for (a, b) and (b, a), so a
      caller testing both directions passes shared_edges=False once.
    - Where polygons of a meet at a vertex only: a b shape that meets k of them but overlaps fewer than k
      (the first test misses a vertex touch next to an overlap with the other polygon)."""
    near = (a.sized(1) & b) - a
    found = near.not_interacting(a & b)
    if shared_edges:
        edges = (a.edges() & b.edges()) - (a & b).edges()
        if not edges.is_empty():
            found = found + b.interacting(edges)
    groups = a.merged(False, 0)  # polygons that meet at a vertex only form one group here
    if groups.count() == a.count():
        return found
    kissing = a.interacting(groups.interacting(a, 2))
    near_kissing, count = b.interacting(kissing), 1
    while True:
        many = near_kissing.interacting(kissing, count)
        if many.is_empty():
            return found
        found = found + many.not_overlapping(kissing, count)
        count += 1


# `BY` pairs where Calibre fixed what a touch-only contact does: it does not join (C10 0109, 0111, 0112).
CALIBRE_TOUCH = {('CONT', 'MET1')}


def vertex_touch(a, b):
    """Where a shape of b touches a shape of a at a vertex only (not along a shared edge, no overlap next to
    it). For `CONNECT a b` no Calibre result fixes whether that joins, so check() fails closed on it."""
    shared = (a.edges() & b.edges()).with_length(3, None, False).extended(-1, -1, 1, 1, False)
    return touch_only(a, b, shared_edges=False).not_interacting(shared)


def overlap_links(a, b):
    """Link shapes where a and b overlap: the overlap shrunk by one dbu, so a link lies inside both parents and
    touches no other polygon (a CONT that only touches a MET1 stays apart from it). An overlap the shrink would
    lose (narrower than two dbu) cannot be judged like the deck."""
    overlap = a & b
    links = overlap.sized(-1)
    lost = overlap.not_overlapping(links)
    if not lost.is_empty():
        box = lost.bbox()
        raise AntennaInputError(f'{lost.count()} overlaps narrower than two dbu (first near dbu '
                                f'{[box.left, box.bottom, box.right, box.top]}): too thin to link like the deck')
    return links


def report_problems(report, expected=None):
    """Why an antenna report (drc_antenna.main JSON) cannot count as a pass in the flow; [] if it can."""
    expected = set(RULES) if expected is None else set(expected)
    problems = []
    if report.get('error'):
        problems.append('antenna check could not judge the input: '+str(report['error']))
        return problems
    if report.get('deck_sha256') != ANT_SOURCE_SHA:
        problems.append('report is not for the reviewed ANT deck')
    rules = report.get('rules') or {}
    if set(rules) != expected:
        problems.append(f'{len(rules)} RULECHECKs ran, expected {len(expected)}')
    if not any((item or {}).get('nets_with_gate') for item in rules.values()):
        problems.append('no net with gate area: the GDS has no transistor on the deck layers')
    if report.get('errors'):
        problems.append(f'{report["errors"]} antenna violations')
    return problems


class _Nets:
    """One netlist extraction over flat regions with the given CONNECTs (KLayout LayoutToNetlist).

    The extractor joins shapes that only touch and splits large polygons into pieces. Layers are connected
    directly (as the deck joins overlaps and, for `CONNECT a b`, shared edges; check() has refused the touches
    no Calibre result covers), except:
    - a pair in `linked` (CONT-MET1 where a CONT only touches a MET1 somewhere) joins only through
      overlap_links, so such a CONT stays apart from the MET1;
    - a layer with polygons that meet at a vertex only is not connected to itself. Its core (the layer
      shrunk by one dbu, where such polygons do not touch) is, and the layer is connected to its core, which
      also joins the pieces the extractor cuts a polygon into. A polygon whose core falls apart or vanishes
      (a part narrower than two dbu) could lose a join, so it is an input error.
    Polygons are merged with minimum coherence (polygons meeting at a vertex only stay separate shapes).
    `prepared` caches cores and links between the extractions of one check."""

    def __init__(self, regions, connections, dbu, linked, prepared):
        import pya
        names = sorted({name for connection in connections for name in connection if name})
        self.layout = pya.Layout()  # kept alive: the extractor reads it
        self.layout.dbu = dbu
        cell = self.layout.create_cell('ANTENNA')
        sources, seen = [], set()

        def source(shapes):
            sources.append(self.layout.layer(len(sources)+1, 0))
            cell.shapes(sources[-1]).insert(shapes)
            return sources[-1]

        def cached(key, make):
            if key not in prepared:
                prepared[key] = make()
            return prepared[key]

        def core_of(name):
            """The core, or None when no two polygons of the layer meet at a vertex only."""
            region = regions[name]
            # merged(False, 0) joins polygons that meet at a vertex; the regions keep them apart
            if region.merged(False, 0).count() == region.count():
                return None
            core = region.sized(-1)
            broken = region.not_interacting(core)
            if broken.is_empty() and core.count() != region.count():
                broken = region.interacting(core, 2)  # a polygon whose core fell into pieces
            if not broken.is_empty():
                box = broken.bbox()
                raise AntennaInputError(f'{name} has polygons that meet at a vertex only and a part narrower than '
                                        f'two dbu (near dbu {[box.left, box.bottom, box.right, box.top]}): its '
                                        'joins cannot be kept like the deck')
            return core
        cores = {name: cached(('core', name, id(regions[name])), lambda name=name: core_of(name)) for name in names}
        self.layers = {}
        index = {name: source(regions[name]) for name in names}
        core_index = {name: source(core) for name, core in cores.items() if core is not None}
        links = []
        for a, b, by in connections:
            for one, other in ([(a, by), (by, b)] if by else [(a, b)]):
                pair = tuple(sorted((one, other)))
                if (one, other) in seen:
                    continue
                seen.add((one, other))
                if by and pair in linked:
                    key = ('link', one, other, id(regions[one]), id(regions[other]))
                    shapes = cached(key, lambda one=one, other=other: overlap_links(regions[one], regions[other]))
                    links.append((source(shapes), one, other))
                else:
                    links.append((None, one, other))
        self.l2n = pya.LayoutToNetlist(pya.RecursiveShapeIterator(self.layout, cell, []))
        core_layers = {}
        for name in names:
            self.layers[name] = self.l2n.make_layer(index[name], name)
            if name in core_index:
                core_layers[name] = self.l2n.make_layer(core_index[name], name+'.core')
                self.l2n.connect(core_layers[name])
                self.l2n.connect(self.layers[name], core_layers[name])
            else:
                self.l2n.connect(self.layers[name])  # same-layer shapes that touch are one conductor
        for number, (layer, one, other) in enumerate(links):
            if layer is None:
                self.l2n.connect(self.layers[one], self.layers[other])
            else:
                link = self.l2n.make_layer(layer, f'link{number}')
                self.l2n.connect(self.layers[one], link)
                self.l2n.connect(link, self.layers[other])
        self.l2n.extract_netlist()
        circuit = self.l2n.netlist().circuit_by_name('ANTENNA')
        self.nets = [] if circuit is None else list(circuit.each_net())
        for net in self.nets:
            for name in core_layers:
                # A piece the extractor cut off that does not reach the core is not joined to its polygon.
                if self.l2n.shapes_of_net(net, core_layers[name], True).is_empty() and \
                        not self.shapes(net, name).is_empty():
                    box = self.shapes(net, name).bbox()
                    raise AntennaInputError(f'{name} shape narrower than two dbu (near dbu '
                                            f'{[box.left, box.bottom, box.right, box.top]}): '
                                            'cannot be joined like the deck')

    def shapes(self, net, name):
        return self.l2n.shapes_of_net(net, self.layers[name], True).merged()


def _regions(layout, top):
    import pya
    raw = {}
    numbers = set(LAYERS.values())
    for index in layout.layer_indexes():
        info = layout.get_info(index)
        # count(), not is_empty(): a Region built from text labels only is "not empty" but has no polygon
        if info.layer in numbers and info.datatype != 0 and pya.Region(top.begin_shapes_rec(index)).count():
            raise AntennaInputError(f'shapes on {info.layer}/{info.datatype}: the deck reads every datatype of '
                                    f'layer {info.layer}, this port only datatype 0')
    for name, number in LAYERS.items():
        index = layout.find_layer(number, 0)
        raw[name] = pya.Region() if index is None else pya.Region(top.begin_shapes_rec(index)).merged()
    reg = dict(raw)
    reg['EXTLAYER'] = (raw['CAP'] | raw['BJT']) | raw['DIODE']                            # line 61
    active = (raw['ACT'] & raw['NSD']) | (raw['ACT'] & raw['PSD'])                         # line 62
    reg['ACTIVE_ALL'] = active - reg['EXTLAYER']                                           # line 63
    reg['POLY'] = raw['POLY1'] | raw['POLY2']                                              # line 67
    reg['GATE'] = reg['ACTIVE_ALL'] & reg['POLY']                                          # line 64
    reg['ALL_SD'] = reg['ACTIVE_ALL'] - reg['POLY']                                        # line 65
    reg['CONT_ANTENNA'] = raw['CONT'] & reg['POLY']                                        # line 66
    reg.pop('DIODE')  # the DIODE marker is only an EXTLAYER input; 'DIODE' below means ACTIVE_DIODE*
    # Minimum coherence: polygons that meet at a vertex only are separate shapes (C10 0116).
    return {name: region.merged(True, 0) for name, region in reg.items()}


def touch_links(reg, connections, dbu, evidence=CALIBRE_TOUCH):
    """Check the touches of `connections` against the Calibre evidence above and return the `linked` pairs
    for _Nets (CONT-MET1 where a CONT only touches a MET1). Raises AntennaInputError where no Calibre result
    fixes whether a touch joins. reg: regions merged with minimum coherence. The DRC deck's net rules
    (drc_geometry.py, 1.NWL.S.* and 3.PL1.ANT) use this too, with their own evidence (CONT-NTAP, C15 0019)."""
    direct = connected_pairs(connections, direct=True)
    by = connected_pairs(connections, direct=False)
    linked = set()  # CONT-MET1 with a touch-only contact: Calibre does not join it (C10)
    for a, b in sorted(direct | by):
        for one, other in ((a, b), (b, a)):
            if (a, b) in by:
                found = touch_only(reg[one], reg[other], shared_edges=one == a)
                if (a, b) in evidence and (a, b) not in direct:
                    if not found.is_empty():
                        linked.add((a, b))
                    continue
                why = 'without overlapping', '`CONNECT ... BY` of this pair'
            else:
                found = vertex_touch(reg[one], reg[other])
                why = 'at a vertex only', '`CONNECT`'
            if not found.is_empty():
                box = found.bbox()
                where = [round(v*dbu, 6) for v in [box.left, box.bottom, box.right, box.top]]
                raise AntennaInputError(f'{other} touches {one} {why[0]} ({found.count()} places, first near '
                                        f'{where} um): no Calibre result fixes whether {why[1]} joins there')
    return linked


def check(layout, top, selected=None):
    """{'rules': {RULECHECK: {'errors': violating nets, 'first_boxes_um', 'first_values', ...}}, 'errors': n}."""
    import pya
    if top is None or top.is_empty():
        raise ValueError('missing or empty DRC top')
    scale = precision(layout.dbu)
    reg = _regions(layout, top)
    names = sorted(RULES if selected is None else selected)
    linked = touch_links(reg, [connection for name in names for connection in RULES[name]['connect']], layout.dbu)
    cache, prepared = {}, {}

    def nets(connections, regions):
        key = (tuple(connections), id(regions.get('DIODE')))
        if key not in cache:
            cache[key] = _Nets(regions, connections, layout.dbu, linked, prepared)
        return cache[key]
    diodes = {}

    def diode_region(connections):
        """ACTIVE_DIODE*: ALL_SD of nets (these CONNECTs only) with >= 0.202 um2 of ALL_SD."""
        key = tuple(connections)
        if key not in diodes:
            found = pya.Region()
            extraction = nets(connections, reg)
            for net in extraction.nets:
                shapes = extraction.shapes(net, 'ALL_SD')
                if not shapes.is_empty() and user_units(shapes.area(), scale) >= DIODE_MIN_AREA:
                    found += shapes
            diodes[key] = found.merged(True, 0)
        return diodes[key]
    rules = {}
    for name in names:
        spec = RULES[name]
        regions = dict(reg)
        if spec['diode_connect']:
            regions['DIODE'] = diode_region(spec['diode_connect'])
        extraction = nets(spec['connect'], regions)
        errors, boxes, values, checked, highest = 0, [], [], 0, None
        for net in extraction.nets:
            gate = extraction.shapes(net, 'GATE')
            if gate.is_empty():
                continue  # !!AREA(GATE) = 0: the expression is 0
            checked += 1
            layer = extraction.shapes(net, spec['layer'])
            raw = layer.perimeter() if spec['measure'] == 'perimeter' else layer.area()
            measured = user_units(raw, scale, spec['measure'])
            gate_area = user_units(gate.area(), scale)
            diode_area = user_units(extraction.shapes(net, 'DIODE').area(), scale) if spec['diode_connect'] else 0.0
            value = evaluate(name, measured, gate_area, diode_area)
            highest = value if highest is None else max(highest, value)
            if value > spec['limit']:
                errors += 1
                if len(boxes) < 30:
                    box = (layer if not layer.is_empty() else gate).bbox()
                    boxes.append([round(v*layout.dbu, 6) for v in [box.left, box.bottom, box.right, box.top]])
                    values.append({'value': value, 'limit': spec['limit'], spec['measure']: measured,
                                   'gate_area_um2': gate_area, 'diode_area_um2': diode_area})
        # max_value: the largest expression value over nets with gate area (None: no such net), vs limit.
        rules[name] = {'errors': errors, 'first_boxes_um': boxes, 'first_values': values, 'nets_with_gate': checked,
                       'max_value': highest, 'limit': spec['limit'], 'operator': 'antenna_'+spec['kind'],
                       'deck_line': spec['line']}
    return {'top': top.name, 'profile': 'antenna', 'deck': ANT_SOURCE, 'deck_sha256': ANT_SOURCE_SHA,
            'selected_rules': names, 'rules': rules, 'errors': sum(x['errors'] for x in rules.values())}


def main():
    import pya
    layout = pya.Layout()
    layout.read(os.environ['SSC_GDS'])
    try:
        result = check(layout, layout.cell(os.environ['SSC_TOP']))
    except AntennaInputError as error:
        # The report says why nothing was judged; the flow fails the check on `error`.
        Path(os.environ['SSC_DRC_OUT']).write_text(json.dumps({
            'top': os.environ['SSC_TOP'], 'profile': 'antenna', 'deck_sha256': ANT_SOURCE_SHA, 'status': 'error',
            'error': str(error), 'rules': {}, 'errors': None}, indent=2)+'\n')
        raise
    result['status'] = 'fail' if result['errors'] else 'pass'
    Path(os.environ['SSC_DRC_OUT']).write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ['rules', 'selected_rules']}))
    for name, item in result['rules'].items():
        print(name, item['errors'], item['nets_with_gate'], item['first_boxes_um'][:3])
    if result['errors']:
        raise ValueError('NSPL antenna violations: '+str(result['errors']))
