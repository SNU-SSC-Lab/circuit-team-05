"""KLayout geometry ports of named NSPL checks, not qualified full-process DRC."""
import json
import os
from pathlib import Path
import pya

from drc_ports import PORTS, DRAWN_LAYERS

LAYERS = dict(CHIPBOUNDARY=0, KEY=1, NWELL=2, PWELL=3, HNWELL=4, HPWELL=5,
              DWELL=6, DNWELL=7, DPWELL=8, ACT=11, POLY1=12, POLY2=13, NSD=14,
              PSD=15, FVTN=16, FVTP=17, VTN=18, VTP=19, NHRI=20, PHRI=21,
              NPI=22, PPI=23, NDRIFT=24, PDRIFT=25, ESDI=26, TGOX=27, JISO=28,
              TISO=29, CONT=31, MET1=32, VIA1=33, MET2=34, VIA2=35, MET3=36,
              PAD=37, RES=51, ESD=52, CAP=53, HVMS=54, HVMA=55, BJT=56,
              DIODE=57, NODRC=58, ESDD=59, LVSD=60)
MASKED = set('NWELL HNWELL HPWELL DWELL DNWELL DPWELL ACT POLY1 POLY2 NSD PSD FVTN FVTP VTN VTP NHRI PHRI NPI PPI NDRIFT PDRIFT TGOX JISO TISO CONT MET1 VIA1 MET2 VIA2 MET3 PAD'.split())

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
    bulk = pya.Region(top.bbox()).sized(scale(.01))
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
        elif kind == 'not_interacting':
            errors = [regions[0].not_interacting(regions[1])]
        elif kind == 'interacting':
            errors = [regions[0].interacting(regions[1])]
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
                'PWELL substrate extent uses top bbox + 0.01 um; golden EXTENT comparison pending',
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
