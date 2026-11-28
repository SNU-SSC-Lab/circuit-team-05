"""KLayout geometry ports of named NSPL checks, not qualified full-process DRC."""
import json
import math
import os
from pathlib import Path
import pya

from drc_ports import PORTS

LAYERS = dict(CHIPBOUNDARY=0, KEY=1, NWELL=2, PWELL=3, HNWELL=4, HPWELL=5,
              DWELL=6, DNWELL=7, DPWELL=8, ACT=11, POLY1=12, POLY2=13, NSD=14,
              PSD=15, FVTN=16, FVTP=17, VTN=18, VTP=19, NHRI=20, PHRI=21,
              NPI=22, PPI=23, NDRIFT=24, PDRIFT=25, ESDI=26, TGOX=27, JISO=28,
              TISO=29, CONT=31, MET1=32, VIA1=33, MET2=34, VIA2=35, MET3=36,
              PAD=37, RES=51, ESD=52, CAP=53, HVMS=54, HVMA=55, BJT=56,
              DIODE=57, NODRC=58, ESDD=59, LVSD=60)
MASKED = set('NWELL HNWELL HPWELL DWELL DNWELL DPWELL ACT POLY1 POLY2 NSD PSD FVTN FVTP VTN VTP NHRI PHRI NPI PPI NDRIFT PDRIFT TGOX JISO TISO CONT MET1 VIA1 MET2 VIA2 MET3 PAD'.split())

def collinear_cover(edges):
    """A test: does one edge lie wholly on the edges of `edges` (collinear, either direction)?"""
    lines = {}
    def line(edge):
        dx, dy = edge.dx(), edge.dy()
        step = math.gcd(abs(dx), abs(dy)) or 1
        ux, uy = dx//step, dy//step
        if ux < 0 or ux == 0 and uy < 0:
            ux, uy = -ux, -uy
        ends = sorted([ux*edge.p1.x+uy*edge.p1.y, ux*edge.p2.x+uy*edge.p2.y])
        return (ux, uy, uy*edge.p1.x-ux*edge.p1.y), ends
    for edge in edges.each():
        key, ends = line(edge)
        lines.setdefault(key, []).append(ends)
    for key, spans in lines.items():
        spans.sort()
        merged = [spans[0]]
        for lo, hi in spans[1:]:
            if lo <= merged[-1][1]:
                merged[-1] = [merged[-1][0], max(merged[-1][1], hi)]
            else:
                merged.append([lo, hi])
        lines[key] = merged
    def covered(edge):
        key, (lo, hi) = line(edge)
        return any(a <= lo and hi <= b for a, b in lines.get(key, []))
    return covered

def check(layout, top, selected=None):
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
    reg['POLY1_TR'] = reg['POLY1'].interacting(reg['ACT'])
    reg['TR_POLY1'] = reg['ACT'].interacting(reg['POLY1_TR'])
    reg['ACT_ON_CONT'] = reg['CONT'].interacting(reg['ACT'])
    reg['PPRES'] = reg['POLY2'] & reg['LVSD'] & reg['RES']
    reg['POLY2_RES'] = reg['POLY2'].interacting(reg['PPRES'])
    reg['CONT_ON_PL2_ONLY'] = reg['CONT'].interacting(reg['POLY2'].not_interacting(reg['POLY1']))
    reg['CONT_NOT_PL1_PL2'] = reg['CONT'].not_interacting(reg['POLY2'] & reg['POLY1'])
    reg['POLY2_NOT_RES'] = reg['POLY2']-reg['RES']
    # 5.NSD.bad1 / 6.PSD.bad1: what an implant must interact, `(A OR B) OR ACT`.
    for imp in ('NSD', 'PSD'):
        reg[imp+'_HOLDER'] = ((reg['POLY1'] & reg['POLY2'] & reg[imp] & reg['CAP'])
                              | (reg['POLY2'] & reg[imp] & reg['RES']) | reg['ACT'])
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
            errors = [regions[0].separation_check(regions[1], scale(value), False, pya.Region.Euclidian,
                                                  None, None, None, False)]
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
            outer = regions[-1].edges()
            errors = [(edges-outer).inside_check(outer, scale(value)) for edges in regions[:-1]]
        elif kind == 'gate_length_over':
            # Deck `A = POLY1 INSIDE EDGE ACT`, `B = INT A <= v REGION`, `NOT ALLGATE B`: the gate area that
            # no pair of facing POLY1 edges inside ACT spans at <= v. The region of a pair is where the two
            # edges project onto each other: a gate end that only one edge reaches is not covered (mutation
            # 0525-POB4-v3, ACT grown 0.2 past a finger's poly edge on one side: Calibre 4 markers).
            # Merging every span is slow where many parallel fingers sit within 100 um of each other (the kit
            # GPIO: about 11,000 overlapping spans across fingers, 70 s). So first each gate is covered by
            # the spans between its own two A edges (a width pair of the gate polygon whose edges both lie
            # on A: a subset of B). Only what that leaves is checked against every span of the A edges
            # within reach; the result is the same `gate NOT B`.
            poly, act, gate = regions
            a = poly.edges().inside_part(act)
            on_a = collinear_cover(a)
            own = pya.Region()
            for pair in gate.width_check(scale(value)+1, False, pya.Region.Projection).each():
                if on_a(pair.first) and on_a(pair.second):
                    own.insert(pair.polygon(0))
            rest = gate-own
            if not rest.is_empty():
                near = a.interacting(rest.sized(scale(value)+2))
                rest -= near.width_check(scale(value)+1, False, pya.Edges.Projection).polygons()
            errors = [rest]
        elif kind == 'space_region_not_interacting':
            # Deck `A = EXT POLY1 < v ... REGION`, `NOT INTERACT A ACT`.
            errors = [regions[0].space_check(scale(value)).polygons().not_interacting(regions[1])]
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
            'original_nodrc_area_um2': round(raw['NODRC'].area()*layout.dbu**2, 6),
            'masked_area_um2': {name: round((raw[name].area()-reg[name].area())*layout.dbu**2, 6)
                                for name in sorted(MASKED) if raw[name].area() != reg[name].area()},
            'source_semantics_notes': ['NODRC subtraction follows the pinned source; no new waiver inserted',
                'OFFGRID_FVTN checks FVTP as written; source naming disagreement remains',
                'PWELL substrate extent uses top bbox + 0.01 um; golden EXTENT comparison pending',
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
