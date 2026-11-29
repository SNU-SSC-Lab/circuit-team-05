"""KLayout batch LVS extraction with the kit Calibre LVS deck's device and connection rules.

Environment: SSC_GDS, SSC_TOP, SSC_SPICE (or SSC_TOPS with SSC_SPICE_DIR for several tops).
SSC_JOIN_NETS (optional, e.g. "VDD,VSS") joins same-named top-level nets: the header line
VIRTUAL CONNECT NAME "VDD" "VSS" that Calibre needed for a lone GPIO cell, whose two VDD and two
VSS rails are joined only by the pad ring of a chip (golden/lvs-20261128/README.md). Chips, the
core and standard cells run without it, as in their Calibre runs.

Deck: Calibre/LVS/NSPL_0p5um_Analog_CMOS_2P3M_5V_V1.1_LVS.cal of the public kit (sha256
4cebfddc...6e0). Line numbers below are that file's.

- MOS (305-313): NGATE = (ACT AND NSD NOT EXTLAYER) AND POLY1 outside NWELL, PGATE inside NWELL;
  source/drain = diffusion pieces touching a gate (194-195); W and L from the gate (292-297).
- P2RES (200-201, 315-318): POLY2 under LVSD AND RES, terminals = the rest of that POLY2 not
  under LVSD; W = shared edge length / 2, L = area / W.
- PDIODE (243-252, 341-347): seed = DIODE AND NWELL around a P+ anode under LVSD; POS = anode,
  NEG = N+ inside the seed; W = area(anode AND LVSD) / 0.2 um, L = area(anode) / W.
- NDIODE (243-247, 253-257, 349-355): the same with N+ in the substrate (POS = P+, NEG = N+).
- EXTLAYER (173) = CAP OR BJT OR DIODE: no MOS, tap or source/drain inside it (182-183).
- Taps (185-186) reach their well only by a soft connection (SCONNECT, 289-290): a well takes the
  net of its taps without joining two tap nets. Calibre picked the ground net VSS for the substrate
  where taps of other nets sat on it ("Stamping conflict in SCONNECT ... Net VSS is selected" in the
  chip runs C7/C11). Here an n-well with taps of two nets, or a substrate with taps of several nets
  none of which is VSS, stops the run (fail closed). Other taps stay on their own net.
- Connections (264-288) and text (159-168): labels on POLY1/MET1/MET2/MET3/PAD text layers of the
  top cell only (TEXT DEPTH PRIMARY).

Not qualified, so their layers stop the run: PIPCAP, PNPBJT/NPNBJT, P2HRES (PHRI) and the special
wells (PWELLi, HNWELL, HPWELL, DWELL, DNWELL, DPWELL). ESDI/ESD/ESDD are not used by any deck device
or connection, so MOS under them are ordinary nmos4/pmos4.

The deck has no LAYER MAP, so Calibre reads every datatype of a declared layer number. This extractor
reads datatype 0 only; a shape (texts aside) on a deck layer number with another datatype stops the run.
"""
from decimal import Decimal
import json
import os
from pathlib import Path

import pya

LAYERS = {'nwell': 2, 'act': 11, 'poly1': 12, 'poly2': 13, 'nsd': 14, 'psd': 15, 'cont': 31, 'm1': 32,
          'v1': 33, 'm2': 34, 'v2': 35, 'm3': 36, 'pad': 37, 'res': 51, 'diode': 57, 'lvsd': 60}
UNSUPPORTED = {3: 'PWELLi', 4: 'HNWELL', 5: 'HPWELL', 6: 'DWELL', 7: 'DNWELL', 8: 'DPWELL',
               21: 'PHRI (P2HRES)', 53: 'CAP (PIPCAP)', 56: 'BJT (PNPBJT/NPNBJT)'}
TEXTS = {41: 'poly1', 42: 'm1', 44: 'm2', 46: 'm3', 47: 'pad'}  # deck 162-168: ATTACH xTXT x
# Every LAYER number the deck declares (lines 109-157). The deck has no LAYER MAP, so Calibre reads all
# datatypes of these numbers; this extractor reads datatype 0 only and stops on any other datatype shape.
DECK_LAYERS = {0, 1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27,
               28, 29, 31, 32, 33, 34, 35, 36, 37, 41, 42, 44, 46, 47, 51, 52, 53, 54, 55, 56, 57, 59, 60}
VIA = [('cont', 'nisd'), ('cont', 'pisd'), ('cont', 'ntap'), ('cont', 'ptap'), ('cont', 'poly1'),
       ('cont', 'ppl2'), ('cont', 'pdiode_p'), ('cont', 'pdiode_n'), ('cont', 'ndiode_p'),
       ('cont', 'ndiode_n'), ('cont', 'm1'), ('m1', 'v1'), ('v1', 'm2'), ('m2', 'v2'), ('v2', 'm3'),
       ('m3', 'pad')]
CONDUCTORS = ['nisd', 'pisd', 'ntap', 'ptap', 'poly1', 'ppl2', 'pdiode_p', 'pdiode_n', 'ndiode_p',
              'ndiode_n', 'cont', 'm1', 'v1', 'm2', 'v2', 'm3', 'pad']
GROUND = 'VSS'  # deck 93: LVS GROUND NAME "VSS"
UM = Decimal('0.001')  # GDS database unit in um; checked below
LVSD_WIDTH = Decimal('0.2')  # deck 343/351: W = AREA(..._LVSD)/(0.2*1e-06)


def flat_copy(source, name):
    """Flatten shapes, retaining only top-level labels (deck TEXT DEPTH PRIMARY)."""
    original = source.cell(name)
    if original is None or original.is_empty():
        raise ValueError('missing or empty GDS top: '+name)
    layout = pya.Layout()
    layout.dbu = source.dbu
    cell = layout.create_cell(name)
    for li in source.layer_indices():
        lo = layout.layer(source.get_info(li))
        cell.shapes(lo).insert(pya.Region(original.begin_shapes_rec(li)))
        for shape in original.shapes(li).each():
            if shape.is_text():
                cell.shapes(lo).insert(shape.text)
    return layout, cell


def geometry(layout, cell):
    """Deck layer derivations as flat merged regions."""
    def drawn(number):
        index = layout.find_layer(number, 0)
        return pya.Region() if index is None else pya.Region(cell.shapes(index)).merged()
    other = sorted(f'{info.layer}/{info.datatype}' for info, index in
                   ((layout.get_info(i), i) for i in layout.layer_indices())
                   if info.layer in DECK_LAYERS and info.datatype != 0 and pya.Region(cell.shapes(index)).count())
    if other:
        raise ValueError('shapes on deck layer numbers with a non-zero datatype (Calibre reads them, '
                         'this extractor does not): '+', '.join(other))
    found = [f'{name} ({number})' for number, name in UNSUPPORTED.items() if not drawn(number).is_empty()]
    if found:
        raise ValueError('layers of devices this extractor does not qualify: '+', '.join(found))
    r = {name: drawn(number) for name, number in LAYERS.items()}
    nwell, diode, lvsd = r['nwell'], r['diode'], r['lvsd']
    g = {name: r[name] for name in ('nwell', 'poly1', 'cont', 'm1', 'v1', 'm2', 'v2', 'm3', 'pad')}
    nact = (r['act'] & r['nsd']) - diode                        # 182 (EXTLAYER = DIODE here, 173)
    pact = (r['act'] & r['psd']) - diode                        # 183
    g['ntap'] = (nact & nwell).not_interacting(r['poly1'])      # 185
    g['ptap'] = (pact - nwell).not_interacting(r['poly1'])      # 186
    g['ngate'] = (nact & r['poly1']) - nwell                    # 188
    g['pgate'] = (pact & r['poly1']) & nwell                    # 189
    g['nisd'] = (nact - g['ngate']).interacting(g['ngate'])     # 194 TOUCH
    g['pisd'] = (pact - g['pgate']).interacting(g['pgate'])     # 195
    bulk = pya.Region(cell.bbox()).sized(round(0.05/layout.dbu))  # 170-171
    g['psub'] = bulk - nwell                                    # 177, 179 (no other well layers)
    g['ppolyres'] = r['poly2'] & (lvsd & r['res'])              # 200 (no PHRI)
    g['ppl2'] = r['poly2'].interacting(g['ppolyres']) - lvsd    # 201
    dnw, dact = diode & nwell, r['act'] & diode                 # 243, 245
    dpact, dnact = dact & r['psd'], dact & r['nsd']             # 246-247
    g['pdiode_p'] = (dpact & dnw).interacting(lvsd)             # 248
    g['pdio'] = dnw.interacting(g['pdiode_p']) & diode          # 249, 252
    g['pdiode_n'] = (dnw & dnact).inside(g['pdio'])             # 250
    dpw = diode & g['psub']                                     # 244
    g['ndiode_n'] = (dnact.interacting(lvsd) & dpw) - dnw       # 253
    g['ndio'] = dpw.interacting(g['ndiode_n']) & diode          # 254, 257
    g['ndiode_p'] = (dpw & dpact).inside(g['ndio'])             # 255
    g['lvsd'] = lvsd
    return g


def inside_point(polygon):
    """A point strictly inside a polygon (probe_net needs one): a vertex of the polygon shrunk by 1 dbu."""
    for shrunk in pya.Region(polygon).sized(-1).each():
        return next(shrunk.each_point_hull())
    raise ValueError(f'shape at {polygon.bbox()} is too thin to probe')


class Extraction:
    """One KLayout connectivity pass over the derived layers."""

    def __init__(self, layout, cell, g, join, stamp=None):
        self.layout = layout
        self.l2n = pya.LayoutToNetlist(pya.RecursiveShapeIterator(layout, cell, []))
        self.layers = {}
        for name, region in g.items():
            index = layout.layer()
            cell.shapes(index).insert(region)
            self.layers[name] = self.l2n.make_polygon_layer(index, name)
        for name in join:
            self.l2n.join_net_names(name)
        L = self.layers
        if stamp is not None:
            for name, region in (('ntap_stamp', stamp['ntap']), ('ptap_stamp', stamp['ptap'])):
                index = layout.layer()
                cell.shapes(index).insert(region)
                L[name] = self.l2n.make_polygon_layer(index, name)
            self.l2n.extract_devices(pya.DeviceExtractorMOS4Transistor('pmos4'),
                                     {'SD': L['pisd'], 'G': L['pgate'], 'P': L['poly1'], 'W': L['nwell']})
            self.l2n.extract_devices(pya.DeviceExtractorMOS4Transistor('nmos4'),
                                     {'SD': L['nisd'], 'G': L['ngate'], 'P': L['poly1'], 'W': L['psub']})
        for name in CONDUCTORS:
            self.l2n.connect(L[name])
        for first, second in VIA:
            self.l2n.connect(L[first], L[second])
        if stamp is not None:
            # Soft connections (deck 289-290 SCONNECT): only the selected taps reach their well.
            for well, tap in (('nwell', 'ntap'), ('psub', 'ptap')):
                self.l2n.connect(L[well])
                self.l2n.connect(L[tap+'_stamp'])
                self.l2n.connect(L[tap+'_stamp'], L[tap])
                self.l2n.connect(L[tap+'_stamp'], L[well])
        for number, conductor in TEXTS.items():
            labels = self.l2n.make_text_layer(layout.layer(number, 0), 'labels'+str(number))
            self.l2n.connect(L[conductor], labels)
        self.l2n.extract_netlist()
        self.netlist = self.l2n.netlist()
        self.circuit = self.netlist.circuit_by_name(cell.name)

    def net(self, layer, polygon):
        net = self.l2n.probe_net(self.layers[layer], inside_point(polygon))
        if net is None:
            raise ValueError(f'no net under a {layer} shape at {polygon.bbox()}')
        return net


def stamping(first, g):
    """Taps that may give their well a net (SCONNECT): one tap net per n-well, VSS on the substrate."""
    def key(net):
        return net.cluster_id() if callable(net.cluster_id) else net.cluster_id
    selected = {'ntap': pya.Region(), 'ptap': pya.Region()}
    report = {'nwell_conflicts': 0, 'substrate_net': None, 'substrate_rejected': []}
    for well in g['nwell'].each():
        taps = [(t, first.net('ntap', t)) for t in g['ntap'].interacting(pya.Region(well)).each()]
        nets = {key(n): n for _t, n in taps}
        if len(nets) > 1:
            names = sorted(n.expanded_name() for n in nets.values())
            raise ValueError(f'n-well at {well.bbox()} has taps on {len(nets)} nets {names}; '
                             'Calibre would keep one (SCONNECT), this extractor does not guess')
        for tap, _net in taps:
            selected['ntap'].insert(tap)
    taps = [(t, first.net('ptap', t)) for t in g['ptap'].each()]
    nets = {key(n): n for _t, n in taps}
    if len(nets) > 1:
        ground = [k for k, n in nets.items() if n.name.casefold() == GROUND.casefold()]
        if len(ground) != 1:
            names = sorted(n.expanded_name() for n in nets.values())
            raise ValueError(f'substrate taps on {len(nets)} nets {names[:8]} without exactly one {GROUND}')
        chosen = ground[0]
        report['substrate_rejected'] = sorted(n.expanded_name() for k, n in nets.items() if k != chosen)
    else:
        chosen = next(iter(nets), None)
    if chosen is not None:
        report['substrate_net'] = nets[chosen].expanded_name()
    for tap, net in taps:
        if key(net) == chosen:
            selected['ptap'].insert(tap)
    return selected, report


def micron(value):
    value = value.quantize(Decimal('1e-6'))
    return format(value.normalize(), 'f')+'u'


def device_class(netlist, name, terminals):
    found = netlist.device_class_by_name(name)
    if found is not None:
        return found
    cls = pya.DeviceClass()
    cls.name = name
    for terminal in terminals:
        cls.add_terminal(pya.DeviceTerminalDefinition(terminal, terminal))
    for parameter in ('W', 'L'):
        cls.add_parameter(pya.DeviceParameterDefinition(parameter, parameter, 0.0, True, 1.0))
    netlist.add(cls)
    return cls


def add_devices(second, g, dbu):
    """P2RES and diodes from their seeds; every terminal must sit on one net."""
    netlist, circuit = second.netlist, second.circuit
    devices = []

    def one_net(layer, polygons, what):
        nets = {}
        for polygon in polygons:
            net = second.net(layer, polygon)
            nets[net.expanded_name()] = net
        if len(nets) != 1:
            raise ValueError(f'{what}: terminal shapes on {len(nets)} nets {sorted(nets)}')
        return next(iter(nets.values()))

    resistor = None
    for seed in g['ppolyres'].each():
        body = pya.Region(seed)
        heads = list(g['ppl2'].interacting(body).each())
        where = f'p2res at {seed.bbox()}'
        if len(heads) != 2:
            raise ValueError(f'{where}: {len(heads)} terminal shapes, expected 2')
        shared = (body.edges() & g['ppl2'].edges()).length()       # PERIMETER_COINCIDE, 294
        if shared <= 0:
            raise ValueError(f'{where}: no shared edge with its terminals')
        w = Decimal(shared) * UM / 2
        length = Decimal(seed.area()) * UM * UM / w
        resistor = resistor or device_class(netlist, 'p2res', ('A', 'B'))
        devices.append((resistor, [one_net('ppl2', [heads[0]], where), one_net('ppl2', [heads[1]], where)],
                        w, length))
    for model, seeds, pos, neg, lengthlayer in (('pdiode', 'pdio', 'pdiode_p', 'pdiode_n', 'pdiode_p'),
                                                ('ndiode', 'ndio', 'ndiode_p', 'ndiode_n', 'ndiode_n')):
        cls = None
        for seed in g[seeds].each():
            body = pya.Region(seed)
            where = f'{model} at {seed.bbox()}'
            anodes, cathodes = g[pos].interacting(body), g[neg].interacting(body)
            if anodes.is_empty() or cathodes.is_empty():
                raise ValueError(f'{where}: missing POS or NEG shape')
            marked = (g['pdiode_p'] if model == 'pdiode' else g['ndiode_n']).interacting(body) & g['lvsd']
            if marked.is_empty():
                raise ValueError(f'{where}: no LVSD over the junction')
            w = Decimal(marked.area()) * UM * UM / LVSD_WIDTH
            length = Decimal(g[lengthlayer].interacting(body).area()) * UM * UM / w
            cls = cls or device_class(netlist, model, ('POS', 'NEG'))
            devices.append((cls, [one_net(pos, anodes.each(), where), one_net(neg, cathodes.each(), where)],
                            w, length))
    for cls, nets, w, length in devices:
        device = circuit.create_device(cls)
        for index, net in enumerate(nets):
            device.connect_terminal(index, net)
        device.set_parameter('W', float(w))
        device.set_parameter('L', float(length))
        device.set_property('W', micron(w))
        device.set_property('L', micron(length))
    return len(devices)


class Writer(pya.NetlistSpiceWriterDelegate):
    """MOS as KLayout writes them; P2RES and diodes as CDL-like lines with exact W/L."""

    def write_device(self, device):
        name = device.device_class().name
        if name not in ('p2res', 'pdiode', 'ndiode'):
            super().write_device(device)
            return
        nets = ' '.join(self.net_to_string(device.net_for_terminal(i)) for i in range(2))
        letter = 'R' if name == 'p2res' else 'D'
        self.emit_line(f"{letter}{device.expanded_name()} {nets} {name} "
                       f"W={device.property('W')} L={device.property('L')}")


def main():
    source = pya.Layout()
    source.read(os.environ['SSC_GDS'])
    if abs(source.dbu-0.001) > 1e-12:
        raise ValueError('extraction requires 0.001 um database units')
    name = os.environ['SSC_TOP']
    join = [n for n in os.environ.get('SSC_JOIN_NETS', '').split(',') if n]
    layout, cell = flat_copy(source, name)
    g = geometry(layout, cell)
    first = Extraction(layout, cell, g, join)
    selected, stamps = stamping(first, g)
    second = Extraction(layout, cell, g, join, stamp=selected)
    netlist, circuit = second.netlist, second.circuit
    others = add_devices(second, g, layout.dbu)
    netlist.make_top_level_pins()
    netlist.combine_devices()
    netlist.purge()
    circuit = netlist.circuit_by_name(name)
    if circuit is None or not list(circuit.each_device()):
        raise ValueError('no extracted devices')
    output = Path(os.environ['SSC_SPICE'])
    writer = pya.NetlistSpiceWriter(Writer())
    writer.use_net_names = True
    netlist.write(str(output), writer)
    counts = {}
    for device in circuit.each_device():
        counts[device.device_class().name] = counts.get(device.device_class().name, 0)+1
    summary = {'top': name, 'devices': len(list(circuit.each_device())), 'device_classes': counts,
               'pins': [p.name() for p in circuit.each_pin()], 'joined_names': join,
               'resistors_and_diodes_before_merge': others, 'soft_connections': stamps,
               'scope': 'kit LVS deck devices nmos4/pmos4/p2res/pdiode/ndiode; PIPCAP/BJT/P2HRES not qualified'}
    output.with_suffix('.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


if os.environ.get('SSC_TOPS'):
    folder = Path(os.environ['SSC_SPICE_DIR'])
    folder.mkdir(parents=True, exist_ok=True)
    for item in os.environ['SSC_TOPS'].split(','):
        os.environ['SSC_TOP'] = item
        os.environ['SSC_SPICE'] = str(folder/(item+'.spice'))
        main()
else:
    main()
