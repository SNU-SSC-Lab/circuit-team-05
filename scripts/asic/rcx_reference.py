"""Translate pure-metal Calibre calibration DSPF to bench SPEF without fitting (SPEC 0026).

python scripts/asic/rcx_reference.py MANIFEST.json REFERENCE.spf OUTPUT.spef
The manifest contains nets with the two original bench ports NAME and NAME_BL.
This tool is for calibration, not an accuracy verdict. It never reads a holdout by itself.
"""
import argparse
import hashlib
import json
import math
import re
from collections import defaultdict
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(token):
    match = re.fullmatch(r'([-+0-9.eE]+)([a-zA-Z]*)', token)
    require(match is not None, f'Invalid numeric token: {token}')
    suffix = match[2].lower()
    scales = {'': 1., 'f': 1e-15, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, 'k': 1e3, 'a': 1e-18}
    require(suffix in scales, f'Unsupported numeric suffix: {token}')
    value = float(match[1]) * scales[suffix]
    require(math.isfinite(value) and value >= 0, f'Negative or non-finite element: {token}')
    return value


def convert(manifest_path, dspf_path, out_path):
    manifest_path, dspf_path, out_path = map(Path, (manifest_path, dspf_path, out_path))
    report_path = out_path.with_suffix(out_path.suffix + '.json')
    require(not out_path.exists() and not report_path.exists(), 'Output already exists; use a new output path')
    manifest_bytes, dspf_bytes = manifest_path.read_bytes(), dspf_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    expected = {}
    for item in manifest['nets']:
        name, ports = item['net'], item['ports']
        require(re.fullmatch(r'[A-Za-z0-9_]+', name) is not None, f'Not an unescaped bench name: {name}')
        require(name not in expected, f'Duplicate manifest net: {name}')
        require(len(ports) == 2 and set(ports) == {name, name + '_BL'}, f'Invalid bench ports: {name}')
        expected[name] = ports
    require(bool(expected), 'Empty manifest')
    port_names = {p.upper(): p for ports in expected.values() for p in ports}
    require(len(port_names) == 2 * len(expected), 'Ports collide in upper case')
    port_owner = {p.upper(): net for net, ports in expected.items() for p in ports}
    supplies = {'VSS', 'VDD', '0'}
    blocks, nodes, caps, ids = {}, {}, [], set()
    cur = None
    text = re.sub(r'\r?\n\+\s*', ' ', dspf_bytes.decode('utf-8'))
    for line in text.splitlines():
        tokens = line.split()
        if not tokens:
            continue
        if tokens[0] == '*|NET':
            alias = tokens[1].upper()
            require(alias not in supplies and alias in port_owner, f'Unknown or supply net: {alias}')
            cur = port_owner[alias]
            require(cur not in blocks, f'Duplicate or split net: {cur}')
            blocks[cur] = {'ports': [], 'res': [], 'gnd': [], 'total': number(tokens[2])}
            nodes[alias] = cur
        elif tokens[0] in {'*|P', '*|I', '*|S'}:
            require(cur is not None and tokens[0] != '*|I', 'Unexpected pin/device annotation')
            annotation = re.fullmatch(r'\*\|[PS]\s+\(([^()\s]+)(?:\s+[^()]*)?\)', line.strip())
            require(annotation is not None, 'Malformed node annotation')
            node = annotation[1].upper()
            require(node not in nodes or nodes[node] == cur, f'Node owner collision: {node}')
            nodes[node] = cur
            if tokens[0] == '*|P':
                require(port_owner.get(node) == cur, f'Unknown or foreign port: {node}')
                blocks[cur]['ports'].append(node)
        elif tokens[0].startswith(('*', '.')):
            continue
        else:
            require(cur is not None and len(tokens) == 4, 'Unexpected element format')
            name = tokens[0].upper()
            require(name not in ids, f'Duplicate element: {name}')
            ids.add(name)
            require(name[0] in {'R', 'C'}, 'Only pure-metal R/C elements are supported')
            a, b, value = tokens[1].upper(), tokens[2].upper(), number(tokens[3])
            if name[0] == 'R':
                blocks[cur]['res'].append((a, b, value))
            else:
                caps.append((a, b, value))
    require(set(blocks) == set(expected), 'Missing manifest nets')
    connected = {}
    for net, data in blocks.items():
        require(len(data['ports']) == 2 and set(data['ports']) == {p.upper() for p in expected[net]},
                f'Missing or duplicate ports: {net}')
        graph = defaultdict(set)
        for a, b, _ in data['res']:
            require(nodes.get(a) == nodes.get(b) == net, f'Unmapped or foreign resistor: {a}, {b}')
            graph[a].add(b)
            graph[b].add(a)
        seen, todo = set(), [data['ports'][0]]
        while todo:
            node = todo.pop()
            if node not in seen:
                seen.add(node)
                todo.extend(graph[node] - seen)
        require(set(data['ports']) <= seen and set(graph) <= seen, f'Disconnected resistor network: {net}')
        connected[net] = seen
    coupling = defaultdict(list)
    for a, b, value in caps:
        na, nb = nodes.get(a), nodes.get(b)
        if a in supplies or b in supplies:
            node = b if a in supplies else a
            owner = nodes.get(node)
            require(owner in blocks and node in connected[owner], f'Unmapped or isolated ground cap: {node}')
            blocks[owner]['gnd'].append((node, value))
        else:
            require(na in blocks and nb in blocks and na != nb, f'Unmapped or same-net coupling: {a}, {b}')
            require(a in connected[na] and b in connected[nb], f'Isolated coupling node: {a}, {b}')
            coupling[na].append((a, b, value))
            coupling[nb].append((a, b, value))
    internal = defaultdict(list)
    for node, owner in nodes.items():
        if node not in port_names:
            internal[owner].append(node)
    node_names = dict(port_names)
    for net in blocks:
        node_names.update({node: f'{net}:{i}' for i, node in enumerate(sorted(internal[net]), 1)})
    lines = ['*SPEF "IEEE 1481-1999"', '*DESIGN "blk"', '*DATE "Calibre reference conversion"',
             '*VENDOR "Calibre xRC reference; format conversion only"', '*PROGRAM "rcx_reference"', '*VERSION "1"',
             '*DESIGN_FLOW "NAME_SCOPE LOCAL" "PIN_CAP NONE"', '*DIVIDER /', '*DELIMITER :', '*BUS_DELIMITER []',
             '*T_UNIT 1 NS', '*C_UNIT 1 PF', '*R_UNIT 1 OHM', '*L_UNIT 1 HENRY', '']
    max_rounding = 0.
    for net, data in sorted(blocks.items()):
        total = sum(v for _, v in data['gnd']) + sum(v for _, _, v in coupling[net])
        relative = abs(total - data['total']) / max(abs(data['total']), 1e-30)
        # Calibre prints rounded header totals. This tolerance checks serialization, not physical accuracy.
        require(relative < 2e-5, f'Header capacitance mismatch: {net}')
        max_rounding = max(max_rounding, relative)
        lines += [f'*D_NET {net} {total * 1e12:.15g}', '*CONN', f'*P {net} O', f'*P {net}_BL I', '*CAP']
        index = 1
        for node, value in data['gnd']:
            lines.append(f'{index} {node_names[node]} {value * 1e12:.15g}')
            index += 1
        for a, b, value in coupling[net]:
            lines.append(f'{index} {node_names[a]} {node_names[b]} {value * 1e12:.15g}')
            index += 1
        lines.append('*RES')
        for index, (a, b, value) in enumerate(data['res'], 1):
            lines.append(f'{index} {node_names[a]} {node_names[b]} {value:.15g}')
        lines += ['*END', '']
    spef_bytes = '\n'.join(lines).encode('utf-8')
    report = {'nets': len(blocks), 'ports': sum(len(d['ports']) for d in blocks.values()),
              'resistors': sum(len(d['res']) for d in blocks.values()), 'physical_capacitors': len(caps),
              'max_header_cap_relative_rounding': max_rounding,
              'source_dspf_sha256': hashlib.sha256(dspf_bytes).hexdigest(),
              'source_manifest_sha256': hashlib.sha256(manifest_bytes).hexdigest(),
              'spef_sha256': hashlib.sha256(spef_bytes).hexdigest(),
              'numeric_scaling': 'units only: F to pF; ohm unchanged', 'accuracy_verdict': 'not_assessed'}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(spef_bytes)
    report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8', newline='\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('dspf', type=Path)
    parser.add_argument('spef', type=Path)
    args = parser.parse_args()
    print(json.dumps(convert(args.manifest, args.dspf, args.spef)))
