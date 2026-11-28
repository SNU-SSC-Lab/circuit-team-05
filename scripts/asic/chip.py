# SPDX-License-Identifier: GPL-3.0-only
# GPIO/frame placement recipe adapted from SNU-SSC-Lab/circuit-team-01,
# commit 4c6542af1a2943dde15cfcaf3e1927151e474f25, chiptop/assemble.py.
# See COPYING.Team01. Pin alignment and core-specific routing are local work.
# Ring layout (slot widths, orientations, NC slots) matches SNU-SSC-Lab/circuit-team-03
# src/physical/chiptop (candidate A); the code here is local work.
"""KLayout batch: proposed SOP28 assembly, never fabrication approval.

SSC_PAD_ROOT, SSC_CORE_GDS, SSC_CORE_TOP, SSC_CHIP_PLAN, SSC_POWER_ANCHORS,
SSC_CHIP_OUT. The core was implemented with the matching proposed pin plan.

Per side, in increasing die coordinate: corner 253 | filler 43 | seven 120 um GPIO slots with 15 um
filler between | filler 43 | corner. A used slot holds its GPIO (whose pad sits on the frame pad
position); an NC slot holds IOFILLER50 x2 + IOFILLER10 x2 and the frame keeps its own PAD80 there,
connected to no net. Orientation: bottom R0, right R90, top R180, left R270 (cell +y to the die centre),
so the MET3 rails of GPIO, filler and corner form one continuous ring. Power pads (left/right only)
strap in MET3 to the core ring's MET2 side.
"""
import hashlib
import json
import os
from pathlib import Path

import pya

RING_IN, RING_OUT = 442, 1458
SLOT = 120


def main():
    root = Path(os.environ['SSC_PAD_ROOT'])
    files = {'MPW_PAD_28pin.gds': '608111891a2969323abe94b74733781cde5319955638092b3c79a2f28d7eedf7',
             'ETRI_NSPL_GPIO_250610.gds': '7d54a4948e775fc3a99faf157f91a3510a82c22cc134d677de83dd2214b6e971'}
    plan = json.loads(Path(os.environ['SSC_CHIP_PLAN']).read_text())
    output = Path(os.environ['SSC_CHIP_OUT'])
    layout = pya.Layout()
    for name, digest in files.items():
        if hashlib.sha256((root/name).read_bytes()).hexdigest() != digest:
            raise ValueError('unreviewed pad source: '+name)
        layout.read(str(root/name))
    layout.read(os.environ['SSC_CORE_GDS'])
    if layout.dbu != 0.001:
        raise ValueError('chip GDS requires 0.001 um database units')
    frame = layout.cell('MPW_PAD_28pin')
    pads = [i for i in frame.each_inst() if i.cell.name == 'PAD80']
    if len(pads) != 28:
        raise ValueError('expected exactly 28 template pad positions')
    used_centers = {tuple(row['pad']) for row in plan['pads']}
    nc_centers = {tuple(row['pad']) for row in plan['nc_pads']}
    if len(used_centers)+len(nc_centers) != 28 or used_centers & nc_centers:
        raise ValueError('plan must assign each of the 28 frame positions once')
    kept, removed = [], []
    for item in pads:
        center = item.dbbox().center()
        key = (round(center.x, 3), round(center.y, 3))
        if key in used_centers:
            removed.append(item)
        elif key in nc_centers:
            kept.append(key)
        else:
            raise ValueError('frame PAD80 at an unplanned position: '+str(key))
    if sorted(kept) != sorted(nc_centers) or len(removed) != len(used_centers):
        raise ValueError('frame PAD80 positions do not match the plan')
    # Used positions: the GPIO's own pad replaces the frame PAD80 (stacking both overlaps two via arrays).
    # NC positions: the frame's official PAD80 stays at its own coordinates.
    for item in removed:
        item.delete()
    top = layout.create_cell('ternary8_sop28')
    top.insert(pya.DCellInstArray(frame.cell_index(), pya.DTrans()))
    core = layout.cell(os.environ['SSC_CORE_TOP'])
    ox, oy = plan['core_origin']
    top.insert(pya.DCellInstArray(core.cell_index(), pya.DTrans(ox, oy)))
    placed, routes, probes = [], [], []
    spans = {side: [] for side in ['bottom', 'top', 'left', 'right']}

    def place(name, master, side, start, width):
        cell = layout.cell(master)
        if cell is None:
            raise ValueError('missing GPIO master: '+master)
        angle, x, y = {'bottom': (0, start, 189), 'top': (180, start+width, 1711),
                       'right': (90, 1711, start), 'left': (270, 189, start+width)}[side]
        trans = pya.DCplxTrans(1, angle, False, x, y)
        top.insert(pya.DCellInstArray(cell.cell_index(), trans))
        placed.append({'name': name, 'master': master, 'angle': angle, 'mirror': False, 'x': x, 'y': y})
        spans[side].append((start, start+width))
        return trans

    def fill(side, start, widths, prefix):
        first = None
        for width in widths:
            trans = place(f'{prefix}_{side}_{start}', f'IOFILLER{width}', side, start, width)
            if first is None:
                first = trans
            start += width
        return first

    def along(side, pad):
        return pad[0] if side in ['bottom', 'top'] else pad[1]

    def point(trans, x, y):
        p = trans*pya.DPoint(x, y)
        return [round(p.x, 3), round(p.y, 3)]

    def probe(net, layer, xy, role):
        probes.append({'net': net, 'layer': layer, 'xy': xy, 'role': role})

    def rails(trans, number, role):
        for power, ys in [('VDD', [150, 219]), ('VSS', [35, 240])]:
            for y in ys:
                probe(power, 36, point(trans, 1, y), f'{role}_{number:02}')

    def box(net, layer, x0, y0, x1, y1):
        top.shapes(layout.layer(layer, 0)).insert(pya.DBox(x0, y0, x1, y1))
        routes.append({'net': net, 'layer': layer, 'box': [round(v, 3) for v in [x0, y0, x1, y1]]})

    def trace(net, layer, width, start, end):
        x, y = start
        xx, yy = end
        if x != xx and y != yy:
            raise ValueError('only orthogonal boundary routing is implemented')
        if start == end:
            return
        half = width/2
        top.shapes(layout.layer(layer, 0)).insert(
            pya.DBox(min(x, xx)-half, min(y, yy)-half, max(x, xx)+half, max(y, yy)+half))
        routes.append({'net': net, 'layer': layer, 'width': width, 'from': start, 'to': end})

    def via(net, x, y):
        for number, half in [(34, 1), (35, 0.4), (36, 1)]:
            top.shapes(layout.layer(number, 0)).insert(pya.DBox(x-half, y-half, x+half, y+half))
        routes.append({'net': net, 'via': 'V23', 'xy': [x, y]})

    def vias(net, x0, y0, x1, y1):
        # VIA2 0.8 um cuts, 0.8 um apart, 0.6 um inside the MET2/MET3 overlap box.
        count, x = 0, x0+0.6
        while x+0.8 <= x1-0.6+1e-6:
            y = y0+0.6
            while y+0.8 <= y1-0.6+1e-6:
                top.shapes(layout.layer(35, 0)).insert(pya.DBox(x, y, x+0.8, y+0.8))
                count += 1
                y += 1.6
            x += 1.6
        if not count:
            raise ValueError('power strap overlap too small for a VIA2')
        routes.append({'net': net, 'via': 'V23', 'box': [round(v, 3) for v in [x0, y0, x1, y1]], 'cuts': count})

    for side in spans:
        for start, end in [(RING_IN, 485), *[(605+135*k, 620+135*k) for k in range(6)], (1415, RING_OUT)]:
            fill(side, start, [10]*((end-start)//10)+[1]*((end-start) % 10), 'fill')
    for row in plan['nc_pads']:
        side, number = row['side'], row['number']
        trans = fill(side, along(side, row['pad'])-SLOT/2, [50, 50, 10, 10], f'nc{number:02}')
        rails(trans, number, 'nc_rail')
        probe(f'NC_{number:02}', 36, row['pad'], f'nc_pad_{number:02}')
    for index, (angle, x, y) in enumerate([(0, 189, 189), (90, 1711, 189), (180, 1711, 1711), (270, 189, 1711)]):
        top.insert(pya.DCellInstArray(layout.cell('PCORNER').cell_index(), pya.DCplxTrans(1, angle, False, x, y)))
        placed.append({'name': 'corner_'+str(index), 'master': 'PCORNER', 'angle': angle, 'mirror': False, 'x': x, 'y': y})
    anchors = {'VDD': [], 'VSS': []}
    for line in Path(os.environ['SSC_POWER_ANCHORS']).read_text().splitlines():
        net, layer, *values = line.split()
        anchors[net].append((layer, list(map(float, values))))
    for row in plan['pads']:
        number, side, net, master = row['number'], row['side'], row['net'], row['master']
        px, py = row['pad']
        trans = place(f'pad_{number:02}', master, side, along(side, row['pad'])-SLOT/2, SLOT)
        if point(trans, 60, -49) != [px, py]:
            raise ValueError('package pad position mismatch')
        top.shapes(layout.layer(47, 0)).insert(pya.DText(net, px, py))
        probe(net if net in ['VDD', 'VSS'] else 'PAD_'+net, 36, [px, py], f'pad_{number:02}')
        rails(trans, number, 'rail')
        gx, gy = row['gpio']
        probe(net, 34, [gx, gy], f'gpio_{number:02}')
        if master in ['PVDD', 'PVSS']:
            # Core ring side of the same net nearest this pad (MET2, 2 um); strap MET3 6 um onto it.
            sides = [b for layer, b in anchors[net] if layer == 'MET2']
            if side not in ['left', 'right'] or not sides:
                raise ValueError('power pad needs a core ring side on the left or right')
            ring = min(sides, key=lambda b: b[0]) if side == 'left' else max(sides, key=lambda b: b[2])
            rx = round(ox+(ring[0]+ring[2])/2, 3)
            if not oy+ring[1]+3 <= gy <= oy+ring[3]-3:
                raise ValueError('core power landing outside the ring')
            if side == 'left':
                box(net, 34, 440.6, gy-3, 452, gy+3)
                vias(net, 443, gy-3, 452, gy+3)
                box(net, 36, 443, gy-3, rx+1, gy+3)
            else:
                box(net, 34, 1448, gy-3, 1459.4, gy+3)
                vias(net, 1448, gy-3, 1457, gy+3)
                box(net, 36, rx-1, gy-3, 1457, gy+3)
            vias(net, rx-1, gy-3, rx+1, gy+3)
            probe(net, 34, [rx, gy], f'core_ring_{number:02}')
            continue
        cx, cy = row['core']
        if side in ['left', 'right']:
            vx = gx+8 if side == 'left' else gx-8
            trace(net, 34, 2, [gx, gy], [vx, gy])
            via(net, vx, gy)
            trace(net, 36, 1.2, [vx, gy], [cx, cy])
            probe(net, 36, [cx, cy], 'core_signal')
        else:
            trace(net, 34, 1.0, [gx, gy], [cx, cy])
            probe(net, 34, [cx, cy], 'core_signal')
    # GPIO, filler and NC slots must tile 442..1458 on every side without gap or overlap.
    for side, spots in spans.items():
        spots.sort()
        edge = RING_IN
        for start, end in spots:
            if abs(start-edge) > 1e-6:
                raise ValueError(f'pad ring {side} side is not continuous at {edge}')
            edge = end
        if abs(edge-RING_OUT) > 1e-6:
            raise ValueError(f'pad ring {side} side does not reach the corner')
    options = pya.SaveLayoutOptions()
    options.gds2_write_timestamps = False
    top.write(str(output), options)
    checked = pya.Layout()
    checked.read(str(output))
    saved = checked.cell(top.name)
    openings = pya.Region(saved.begin_shapes_rec(checked.layer(37, 0))).merged()
    centers = sorted([round(p.bbox().center().x*checked.dbu, 3),
                      round(p.bbox().center().y*checked.dbu, 3)] for p in openings.each())
    if centers != sorted(row['pad'] for row in plan['pads']+plan['nc_pads']):
        raise ValueError('saved chip does not preserve all 28 pad opening positions')
    for name, sources in [('ETRI_NSPL_GPIO_250610.gds', {item['master'] for item in placed}),
                          ('MPW_PAD_28pin.gds', {'PAD80'})]:
        original = pya.Layout()
        original.read(str(root/name))
        for cell in sources:
            a, b = original.cell(cell), checked.cell(cell)
            for li in original.layer_indices():
                info = original.get_info(li)
                before = pya.Region(a.begin_shapes_rec(li))
                after = pya.Region(b.begin_shapes_rec(checked.layer(info)))
                if not (before ^ after).is_empty():
                    raise ValueError('changed official cell geometry: '+cell)
    result = {'top': top.name, 'status': 'experimental-unqualified', 'proposed_pinmap': True,
              'used_pins': plan['used_pins'], 'guide_pin_budget': plan['guide_used_pin_limit'],
              'nc_pads': [row['number'] for row in plan['nc_pads']],
              'core_origin': plan['core_origin'], 'original_gpio_geometry_retained': True,
              'pad_openings': len(centers), 'instances': placed, 'routes': routes, 'probes': probes}
    output.with_suffix('.json').write_text(json.dumps(result, indent=2)+'\n')
    view = pya.LayoutView()
    view.show_layout(checked, False)
    view.add_missing_layers()
    view.select_cell(saved.cell_index(), 0)
    view.max_hier()
    view.zoom_fit()
    view.save_image(str(output.with_suffix('.png')), 1200, 1200)
    print(f'Proposed SOP28 GDS saved ({plan["used_pins"]} used pads, {len(plan["nc_pads"])} NC); '
          'GPIO LVS/timing and pin map approval remain unqualified.')


main()
