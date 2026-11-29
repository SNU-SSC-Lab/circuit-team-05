"""Rewrite both LVS netlists the same way the kit Calibre LVS deck compares them.

Netgen alone does not do three things the kit deck turns on. This module does
them on each netlist before Netgen reads it, with the same rules on both sides:

1. ``LVS REDUCE PARALLEL MOS YES``: ``m=n`` is n parallel devices, and parallel
   MOS of one model with the same gate, bulk, source/drain pair and L become one
   device whose W is the sum. Devices with different L are left apart.
2. ``LVS RECOGNIZE GATES ALL``: Calibre turns a series MOS chain into one gate
   object whose inputs are swappable (the report shows ``_smn2v``, ``_sup2v``
   ...). Netgen cannot swap them, so a chain is written as a star: a link device
   ``<model>_chain`` between the two chain ends whose gate is a new private
   node, and one ``<model>_chain_gate`` device per original transistor on that
   node, carrying that transistor's gate net, W and L. Order inside the chain is
   lost; everything else (ends, bulk, which gate has which W/L) is kept.
3. ``LVS REDUCE SPLIT GATES YES``: identical chains between the same two ends
   are one chain with each W multiplied by their count.

A chain is a path of two or more transistors of one model and bulk, joined by
nets that touch nothing else: exactly two source/drain pins, no gate, no bulk,
not a subcircuit port, not a global net, not used by any other line. Only
chains of the shape the kit's Calibre results show as order-free are
rewritten: one end is the deck's power or ground net (``LVS POWER NAME "VDD"``,
``LVS GROUND NAME "VSS"``, deck lines 92-93) and no gate is tied to a chain
end. Every series object Calibre formed in the 34 kit cells has that shape.
A pass chain between two signal nets, or a diode-connected member moved along
the chain, can be electrically different and has no Calibre evidence, so those
stay transistor by transistor (stricter). Chains whose gates repeat, whose two
ends are the same net, or that close a loop are left untouched too.

Stricter than the deck on purpose: ``LVS REDUCE SERIES MOS YES`` (deck line 77,
series MOS sharing one gate merged into one longer device) is not done, and
parallel MOS are merged only when L is equal. Both can only turn a Calibre
match into a mismatch, never the other way.

Resistors and diodes (kit deck devices R(P2RES), D(PDIODE), D(NDIODE), lines 315-318
and 341-355) are read from both the CDL form ``RR1 a b $[p2res] m=1 w=4u l=24u`` and the
extractor's ``R$1 a b p2res W=4u L=24u`` and written as ``<name> a b <model> W=.. L=..``:

4. ``m=n`` multiplies W, as for MOS. Calibre matched the kit PANA source
   ``D... pdiode m=12 w=10u l=10u`` with one layout diode of W=120u L=10u (C4c,
   golden/gpio-lvs-20261128).
5. ``LVS REDUCE PARALLEL RESISTORS YES`` (line 80): resistors of one model between
   the same two nets with the same L become one with the W summed (C4c PANA: ten
   layout resistors W=2u L=10u matched the source W=20u L=10u). Different L stay apart.
6. ``LVS REDUCE PARALLEL DIODES NO`` (line 78): diodes are never merged.
   ``LVS REDUCE SERIES RESISTORS YES`` (line 81) is not done here. Netgen itself
   merges series resistors whose W and L are equal (12u+12u matches one 24u), the
   same direction as the deck; series resistors with different W or L stay apart
   (stricter than the deck).

CDL details of the Virtuoso auCdl netlists are read as Calibre reads them: a bare
``.PARAM`` line is skipped, ``/`` in a subcircuit call is a space (``LVS SPICE SLASH IS
SPACE YES`` in the Calibre report). Elements other than M, R, D and X stop with an error.

``flatten_top`` expands every subcircuit call below that top into one flat
subcircuit before reducing, so the hierarchical source and the flat layout reduce
the same parallel groups. Inner nets and devices get the instance path (``XI1/net3``,
``MNM0/XI1``); a name that already holds ``/`` stops with an error.

Names are compared without case, like Netgen. Two spellings of one name that
differ only in case in one subcircuit (net, instance, or .GLOBAL name) or two
spellings of one model name stop with an error instead of being guessed. Only
W and L are traced (deck ``TRACE PROPERTY ... W``/``L``); AS/AD/PS/PD are
dropped. Any other device parameter is an error.
"""
import argparse
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

SCALE = {'f': Decimal('1e-15'), 'p': Decimal('1e-12'), 'n': Decimal('1e-9'), 'u': Decimal('1e-6'),
         'm': Decimal('1e-3'), 'k': Decimal('1e3'), 'meg': Decimal('1e6'), 'g': Decimal('1e9'),
         't': Decimal('1e12')}
MICRON = Decimal('1e-6')
SUPPLIES = {'vdd', 'vss'}  # deck lines 92-93: LVS POWER NAME "VDD", LVS GROUND NAME "VSS"
DROPPED = {'AS', 'AD', 'PS', 'PD'}
SUFFIXES = ('_chain', '_chain_gate')
# The ordinary 5 V core MOS that extract.py and the kit CDL use. netgen_setup.tcl sets W/L
# tolerance 0 on exactly these classes; any other model would keep Netgen's 1 %, so stop.
MODELS = {'nmos4', 'pmos4'}
# Kit deck resistor and diode models the extractor writes and the GPIO CDL uses (netgen_setup.tcl
# sets the same W/L tolerance 0 on them).
PASSIVE = {'r': {'p2res'}, 'd': {'pdiode', 'ndiode'}}


def number(text):
    match = re.fullmatch(r'([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)(meg|[fpnumkgt])?', text, re.I)
    if not match:
        raise ValueError('unsupported SPICE number: '+text)
    try:
        value = Decimal(match[1])
    except InvalidOperation as error:
        raise ValueError('unsupported SPICE number: '+text) from error
    return value * SCALE[match[2].lower()] if match[2] else value


def micron(value):
    text = format((value / MICRON).normalize(), 'f')
    return text+'u'


def logical_lines(path, seen=None):
    """Statements with '+' continuations joined and .include files inlined.

    As in SPICE (and Netgen), comment and blank lines between a statement and
    its '+' continuation are skipped: the continuation belongs to the last
    statement. A '+' with no statement before it in the same file, or after
    .include/.end, is an error rather than a guess.
    """
    path = Path(path).resolve()
    seen = set() if seen is None else seen
    if path in seen:
        raise ValueError('recursive .include: '+str(path))
    seen = seen | {path}
    lines = []
    for raw in path.read_text(encoding='utf-8', errors='strict').splitlines():
        line = raw.strip()
        if not line or line.startswith('*'):
            continue
        if line.startswith('+'):
            if not lines or lines[-1].split()[0].lower() in ('.include', '.end'):
                raise ValueError('continuation line without a statement to continue: '+line)
            lines[-1] += ' '+line[1:].strip()
            continue
        lines.append(line)
    result = []
    for line in lines:
        include = re.fullmatch(r'\.include\s+["\']?([^"\']+)["\']?', line, re.I)
        if include:
            result += logical_lines(path.parent/include[1], seen)
        else:
            result.append(line)
    return result


class Subckt:
    def __init__(self, header):
        self.header = header
        self.ports = set(header.split()[2:])
        self.mos = []
        self.passive = []
        self.other = []
        self.fixed = set()


def check_spelling(cell, global_nets):
    """Netgen reads names without case. One spelling per name, or stop."""
    nets = list(cell.ports) + [d[r] for d in cell.mos for r in ('d', 'g', 's', 'b')]
    nets += [d[r] for d in cell.passive for r in ('a', 'b')]
    nets += list(cell.fixed) + list(global_nets)
    instances = [d['name'] for d in cell.mos + cell.passive] + [line.split()[0] for line in cell.other]
    for kind, names in (('net', nets), ('instance', instances)):
        spellings = {}
        for name in names:
            spellings.setdefault(name.casefold(), set()).add(name)
        mixed = sorted(sorted(s) for s in spellings.values() if len(s) > 1)
        if mixed:
            raise ValueError(f'{kind} names differ only in case in {cell.header.split()[1]}: {mixed}')
    if len({name.casefold() for name in instances}) != len(instances):
        raise ValueError('duplicate instance name in '+cell.header.split()[1])


def parse(lines):
    """Return (statements outside subcircuits, subcircuits in order)."""
    outside, cells, current, global_nets = [], [], None, set()
    for line in lines:
        if not line or line.startswith('*'):
            continue
        words = line.split()
        key = words[0].lower()
        if key == '.subckt':
            if current is not None or len(words) < 2:
                raise ValueError('bad .SUBCKT: '+line)
            if any('=' in word for word in words):
                raise ValueError('.SUBCKT parameters are not supported: '+line)
            current = Subckt(line)
        elif key == '.ends':
            if current is None:
                raise ValueError('.ENDS without .SUBCKT')
            cells.append(current)
            current = None
        elif key == '.global':
            global_nets |= set(words[1:])
            outside.append(line)
        elif key == '.end':
            continue
        elif key == '.param' and len(words) == 1:
            continue  # auCdl writes an empty .PARAM line; anything after it would be a parameter
        elif key.startswith('.'):
            raise ValueError('unsupported SPICE statement: '+line)
        elif current is None:
            raise ValueError('device outside a subcircuit: '+line)
        elif key[0] == 'm':
            current.mos.append(mos(words))
        elif key[0] in PASSIVE:
            device = passive(words)
            current.passive.append(device)
            current.fixed |= {device['a'], device['b']}
        elif key[0] == 'x':
            # Subcircuit calls are kept (with CDL's '/' read as a space) and every
            # net they name is fixed (never a chain-internal net).
            words = [w for w in words if w != '/']
            current.other.append(' '.join(words))
            current.fixed |= {w for w in words[1:] if '=' not in w}
        else:
            raise ValueError('unsupported element (only M, R, D and X): '+line)
    if current is not None:
        raise ValueError('missing .ENDS')
    models = {}
    for cell in cells:
        check_spelling(cell, global_nets)
        cell.fixed |= global_nets
        for device in cell.mos + cell.passive:
            models.setdefault(device['model'].casefold(), set()).add(device['model'])
    mixed = sorted(sorted(s) for s in models.values() if len(s) > 1)
    if mixed:
        raise ValueError(f'model names differ only in case: {mixed}')
    return outside, cells


def mos(words):
    if len(words) < 6:
        raise ValueError('short MOS line: '+' '.join(words))
    name, d, g, s, b, model = words[:6]
    if model.lower().endswith(SUFFIXES):
        raise ValueError('model name reserved for reduced chains: '+model)
    if model.casefold() not in MODELS:
        raise ValueError('only nmos4/pmos4 core MOS are qualified: '+model)
    values = {}
    for word in words[6:]:
        if '=' not in word:
            raise ValueError('unsupported MOS parameter: '+word)
        key, value = word.split('=', 1)
        key = key.upper()
        if key in values:
            raise ValueError('duplicate MOS parameter: '+word)
        values[key] = value
    unknown = set(values) - {'W', 'L', 'M'} - DROPPED
    if unknown or 'W' not in values or 'L' not in values:
        raise ValueError('MOS needs W and L and only M/AS/AD/PS/PD besides: '+' '.join(words))
    m = number(values.get('M', '1'))
    if m != m.to_integral_value() or m < 1:
        raise ValueError('m must be a positive integer: '+' '.join(words))
    w, length = number(values['W']), number(values['L'])
    if w <= 0 or length <= 0:
        raise ValueError('W and L must be positive: '+' '.join(words))
    return {'name': name, 'd': d, 'g': g, 's': s, 'b': b, 'model': model, 'w': w * m, 'l': length}


def passive(words):
    """R(P2RES) or D(PDIODE/NDIODE): name, two nets, model (or CDL $[model]), W/L/M only."""
    if len(words) < 4:
        raise ValueError('short resistor/diode line: '+' '.join(words))
    name, a, b, model = words[:4]
    bracket = re.fullmatch(r'\$\[([^\]]+)\]', model)
    model = bracket[1] if bracket else model
    kind = name[0].lower()
    if '=' in model or model.casefold() not in PASSIVE[kind]:
        raise ValueError(f'only {sorted(PASSIVE[kind])} are qualified for {kind.upper()} lines: '+' '.join(words))
    values = {}
    for word in words[4:]:
        if '=' not in word:
            raise ValueError('unsupported resistor/diode parameter: '+word)
        key, value = word.split('=', 1)
        key = key.upper()
        if key in values or key not in ('W', 'L', 'M'):
            raise ValueError('resistor/diode takes W, L and M once each: '+' '.join(words))
        values[key] = value
    if 'W' not in values or 'L' not in values:
        raise ValueError('resistor/diode needs W and L: '+' '.join(words))
    m = number(values.get('M', '1'))
    if m != m.to_integral_value() or m < 1:
        raise ValueError('m must be a positive integer: '+' '.join(words))
    w, length = number(values['W']), number(values['L'])
    if w <= 0 or length <= 0:
        raise ValueError('W and L must be positive: '+' '.join(words))
    return {'name': name, 'kind': kind, 'a': a, 'b': b, 'model': model, 'w': w * m, 'l': length}


def merge_resistors(devices):
    """REDUCE PARALLEL RESISTORS: same model, same two nets and L -> W summed. Diodes never merge."""
    merged, order = {}, []
    for index, device in enumerate(devices):
        if device['kind'] == 'r':
            key = ('r', device['model'], device['l'], frozenset((device['a'], device['b'])))
        else:
            key = ('d', index)
        if key in merged:
            merged[key]['w'] += device['w']
        else:
            merged[key] = dict(device)
            order.append(key)
    return [merged[key] for key in order]


def merge_parallel(devices):
    """REDUCE PARALLEL MOS: same model, gate, bulk, S/D pair and L -> W summed."""
    merged, order = {}, []
    for device in devices:
        key = (device['model'], device['g'], device['b'], device['l'], frozenset((device['d'], device['s'])))
        if key in merged:
            merged[key]['w'] += device['w']
        else:
            merged[key] = dict(device)
            order.append(key)
    return [merged[key] for key in order]


def chains(cell, devices):
    """Series chains as lists of (device index) with their two end nets."""
    uses = {}
    for index, device in enumerate(devices):
        for role in ('d', 's'):
            uses.setdefault(device[role], []).append(index)
    blocked = set(cell.ports) | cell.fixed
    blocked |= {device[role] for device in devices for role in ('g', 'b')}
    internal = {}
    for net, users in uses.items():
        if net in blocked or len(users) != 2 or users[0] == users[1]:
            continue
        first, second = devices[users[0]], devices[users[1]]
        if (first['model'], first['b']) != (second['model'], second['b']):
            continue
        internal[net] = users
    links = {}
    for net, (first, second) in internal.items():
        links.setdefault(first, []).append((net, second))
        links.setdefault(second, []).append((net, first))
    found, done = [], set()
    for start in sorted(links):
        if start in done or len(links[start]) != 1:
            continue
        path, nets, previous, current = [start], set(), None, start
        while True:
            done.add(current)
            step = [(net, other) for net, other in links[current] if net not in nets]
            if not step:
                break
            net, other = step[0]
            nets.add(net)
            path.append(other)
            current = other
        ends = [end_net(devices[path[0]], nets), end_net(devices[path[-1]], nets)]
        gates = [devices[i]['g'] for i in path]
        if len(set(gates)) != len(gates) or ends[0] == ends[1]:
            continue
        # Only the shape the kit's Calibre results show as order-free: one end
        # on the deck's power/ground net, no gate tied to a chain end.
        if not any(end.casefold() in SUPPLIES for end in ends) or set(gates) & set(ends):
            continue
        found.append((path, ends))
    # Devices only in loops (no end device) are never visited and stay as-is.
    return found


def end_net(device, internal):
    outer = [net for net in (device['d'], device['s']) if net not in internal]
    if len(outer) != 1:
        raise ValueError('chain end is not a single net')
    return outer[0]


def reduce_cell(cell):
    devices = merge_parallel(cell.mos)
    found = chains(cell, devices)
    in_chain = {i for path, _ends in found for i in path}
    plain = [d for i, d in enumerate(devices) if i not in in_chain]
    groups, order = {}, []
    for path, ends in found:
        first = devices[path[0]]
        members = tuple(sorted((devices[i]['g'], devices[i]['l'], devices[i]['w']) for i in path))
        key = (first['model'], first['b'], frozenset(ends), members)
        if key in groups:
            groups[key]['count'] += 1
        else:
            groups[key] = {'model': first['model'], 'b': first['b'], 'ends': ends,
                           'members': members, 'name': first['name'], 'count': 1}
            order.append(key)
    names = {d['name'].casefold() for d in cell.mos + cell.passive}
    names |= {line.split()[0].casefold() for line in cell.other}
    nets = {net.casefold() for net in set(cell.ports) | cell.fixed
            | {d[r] for d in cell.mos for r in ('d', 'g', 's', 'b')}}
    lines = [cell.header]
    for device in plain:
        lines.append(f"{device['name']} {device['d']} {device['g']} {device['s']} {device['b']} "
                     f"{device['model']} W={micron(device['w'])} L={micron(device['l'])}")
    for number_, key in enumerate(order, 1):
        chain = groups[key]
        node = fresh(f'chain{number_}', nets)
        link = fresh(f'Mchain{number_}', names)
        lines.append(f"{link} {chain['ends'][0]} {node} {chain['ends'][1]} {chain['b']} {chain['model']}_chain")
        for index, (gate, length, width) in enumerate(chain['members'], 1):
            element = fresh(f'{link}_{index}', names)
            lines.append(f"{element} {node} {gate} {node} {chain['b']} {chain['model']}_chain_gate "
                         f"W={micron(width * chain['count'])} L={micron(length)}")
    passives = merge_resistors(cell.passive)
    for device in passives:
        lines.append(f"{device['name']} {device['a']} {device['b']} {device['model']} "
                     f"W={micron(device['w'])} L={micron(device['l'])}")
    lines += cell.other
    lines.append('.ENDS')
    return lines, {'mos_in': len(cell.mos), 'mos_after_parallel': len(devices),
                   'chains': sum(g['count'] for g in groups.values()), 'chain_groups': len(order),
                   'passive_in': len(cell.passive), 'passive_after_parallel': len(passives)}


def fresh(base, used):
    """A name not in ``used`` (casefolded), compared without case like Netgen."""
    name, n = base, 1
    while name.casefold() in used:
        n += 1
        name = f'{base}_{n}'
    used.add(name.casefold())
    return name


def flatten(cells, top, global_nets):
    """One subcircuit holding every device below ``top``; unknown or recursive calls stop."""
    table = {}
    for cell in cells:
        name = cell.header.split()[1]
        if name.casefold() in table:
            # Same rule as without flattening: never pick one of two definitions silently.
            raise ValueError('duplicate .SUBCKT: '+name)
        table[name.casefold()] = cell
    if top.casefold() not in table:
        raise ValueError('flatten: no .SUBCKT '+top)
    globals_ = {name.casefold() for name in global_nets}
    root = table[top.casefold()]
    flat = Subckt(root.header)

    def plain(name):
        if '/' in name:
            raise ValueError('flatten: name already holds "/": '+name)
        return name

    def walk(cell, mapping, path, stack):
        def net(name):
            key = plain(name).casefold()
            if key in globals_:
                return name
            if key in mapping:
                return mapping[key]
            return f'{path}/{name}' if path else name

        def device_name(name):
            return f'{plain(name)}/{path}' if path else plain(name)

        for device in cell.mos:
            flat.mos.append(dict(device, name=device_name(device['name']),
                                 **{r: net(device[r]) for r in ('d', 'g', 's', 'b')}))
        for device in cell.passive:
            flat.passive.append(dict(device, name=device_name(device['name']), a=net(device['a']), b=net(device['b'])))
        for line in cell.other:
            words = line.split()
            if any('=' in w for w in words):
                raise ValueError('flatten: subcircuit parameters are not supported: '+line)
            name, nets, child_name = plain(words[0]), words[1:-1], words[-1]
            child = table.get(child_name.casefold())
            if child is None:
                raise ValueError('flatten: unknown subcircuit '+child_name)
            if child_name.casefold() in stack:
                raise ValueError('flatten: recursive subcircuit '+child_name)
            ports = child.header.split()[2:]
            if len(ports) != len(nets):
                raise ValueError(f'flatten: {name} gives {len(nets)} nets to {child_name} with {len(ports)} ports')
            inner = f'{path}/{name}' if path else name
            walk(child, {p.casefold(): net(n) for p, n in zip(ports, nets)}, inner, stack | {child_name.casefold()})

    walk(root, {p.casefold(): p for p in root.header.split()[2:]}, '', {top.casefold()})
    flat.fixed = {d[r] for d in flat.passive for r in ('a', 'b')} | set(global_nets)
    check_spelling(flat, global_nets)
    return flat


def reduce_netlist(source, target, flatten_top=None):
    outside, cells = parse(logical_lines(source))
    if flatten_top:
        global_nets = {w for line in outside if line.split()[0].lower() == '.global' for w in line.split()[1:]}
        cells = [flatten(cells, flatten_top, global_nets)]
    lines = ['* Reduced for Netgen LVS by scripts/asic/lvs_reduce.py (kit Calibre deck semantics)']
    lines += outside
    summary = {}
    for cell in cells:
        name = cell.header.split()[1]
        if name.casefold() in {known.casefold() for known in summary}:
            raise ValueError('duplicate .SUBCKT: '+name)
        cell_lines, summary[name] = reduce_cell(cell)
        lines += cell_lines + ['']
    Path(target).write_text('\n'.join(lines)+'\n', encoding='utf-8', newline='\n')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('--flatten', metavar='TOP', help='expand every call below TOP into one subcircuit')
    args = parser.parse_args()
    for name, counts in reduce_netlist(args.source, args.target, args.flatten).items():
        print(name, counts)


if __name__ == '__main__':
    main()
