"""Research-only, charge-conserving SPEF redistribution from an explicit node-pair plan.

No C is estimated here. Geometry/model accuracy is ALWAYS not_assessed. This is not a CI gate.
"""
from pathlib import Path
import argparse
from collections import defaultdict
import hashlib
import importlib.util
import json
import math
import re
import tempfile
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
UNIT = {'F': 1e15, 'NF': 1e6, 'PF': 1e3, 'FF': 1.0}


def finite(value, positive=False):
    if isinstance(value, bool):
        raise ValueError('boolean is not a capacitance')
    value = float(value)
    if not math.isfinite(value) or (value <= 0 if positive else value < 0):
        raise ValueError('capacitance must be finite and ' + ('positive' if positive else 'nonnegative'))
    return value


def parse(text):
    lines = text.splitlines()
    mapping = {}
    in_map = False
    for line in lines:
        f = line.split()
        if not f:
            continue
        if f[0] == '*NAME_MAP':
            in_map = True
        elif in_map:
            if re.fullmatch(r'\*\d+', f[0]):
                if len(f) != 2 or f[0] in mapping:
                    raise ValueError('unsupported/duplicate name map')
                mapping[f[0]] = f[1]
            else:
                in_map = False
    def resolve(token):
        m = re.match(r'^(\*\d+)(?=:|$)', token)
        if m:
            if m[1] not in mapping:
                raise ValueError('missing name map entry')
            return mapping[m[1]] + token[len(m[1]):]
        return token
    units = re.findall(r'^\*C_UNIT\s+(\S+)\s+(\w+)\s*$', text, re.M)
    if len(units) != 1 or units[0][1].upper() not in UNIT:
        raise ValueError('unsupported or repeated C unit')
    multiplier = finite(units[0][0], positive=True)
    unit = units[0][1].upper()
    scale = multiplier * UNIT[unit]
    nets = {}
    net_keys = set()
    owners = {}
    existing = set()
    current = None
    mode = None
    def own(node, net):
        node = resolve(node)
        if node in owners and owners[node] != net:
            raise ValueError('node belongs to multiple nets')
        owners[node] = net
        return node
    for i, line in enumerate(lines):
        f = line.split()
        if not f:
            continue
        if f[0] == '*D_NET':
            if current is not None:
                raise ValueError('nested D_NET without END')
            name = resolve(f[1])
            finite(f[2])
            if name.upper() in net_keys:
                raise ValueError('duplicate D_NET')
            net_keys.add(name.upper())
            current = nets[name] = dict(name=name, caps=[], ground=defaultdict(list), insert_at=None, sections=set())
            mode = None
        elif f[0] in ('*CONN', '*CAP', '*RES', '*END'):
            if current is None:
                raise ValueError('section outside D_NET')
            if mode == '*CAP':
                current['insert_at'] = i
            mode = f[0]
            if mode in current['sections']:
                raise ValueError('repeated section')
            current['sections'].add(mode)
            if mode == '*END':
                current = None
        elif current is not None:
            name = current['name']
            if mode == '*CONN' and f[0] in ('*P', '*I'):
                own(f[1], name)
            elif mode == '*RES' and f[0].isdigit():
                if len(f) != 4:
                    raise ValueError('unsupported R record')
                own(f[1], name); own(f[2], name); finite(f[3])
            elif mode == '*CAP' and f[0].isdigit():
                if len(f) not in (3, 4):
                    raise ValueError('unsupported C record')
                value = finite(f[-1]) * scale
                if int(f[0]) in {cap['id'] for cap in current['caps']}:
                    raise ValueError('duplicate capacitor index')
                cap = dict(line=i, fields=f, value=value, id=int(f[0]))
                current['caps'].append(cap)
                if len(f) == 3:
                    current['ground'][own(f[1], name)].append(cap)
                else:
                    existing.add(tuple(sorted((resolve(f[1]), resolve(f[2])))))
    if current is not None:
        raise ValueError('unterminated D_NET')
    return lines, nets, owners, existing, scale, dict(multiplier=multiplier, unit=unit)


def independent(auditor_path, source, temporary, pairs):
    spec = importlib.util.spec_from_file_location('independent_spef_auditor', auditor_path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    before = module.read_spef(source); after = module.read_spef(temporary)
    if set(before) != set(after):
        raise ValueError('independent net coverage changed')
    expected = defaultdict(lambda: defaultdict(float))
    for pair in pairs:
        a, b, c = pair['net_a'].upper(), pair['net_b'].upper(), pair['capacitance_fF']
        expected[a][b] += c; expected[b][a] += c
    def same(a, b):
        return math.isclose(a, b, rel_tol=1e-11, abs_tol=1e-9)
    for name, old in before.items():
        new = after[name]
        if old.ports != new.ports or old.inst != new.inst or old.res != new.res:
            raise ValueError('independent ports/R topology changed: ' + name)
        if not same(old.total, new.total) or not same(old.ctot, new.ctot):
            raise ValueError('independent total C changed: ' + name)
        if not same(new.gnd, old.gnd - sum(expected[name].values())):
            raise ValueError('independent ground C mismatch: ' + name)
        for other in set(old.cc) | set(new.cc) | set(expected[name]):
            if not same(new.cc.get(other, 0), old.cc.get(other, 0) + expected[name].get(other, 0)):
                raise ValueError('independent coupling mismatch: ' + name)
    return dict(net_count=len(before), all_ports_preserved=True, all_resistors_preserved=True,
                all_existing_coupling_preserved=True, all_net_total_capacitances_preserved=True,
                explicit_ground_and_coupling_changes_verified=True)


def redistribute(source, plan_path, target, auditor_path=None):
    source, plan_path, target = map(lambda p: Path(p).resolve(), (source, plan_path, target))
    audit_path = Path(str(target) + '.audit.json')
    if len({source, plan_path, target, audit_path}) != 4 or target.exists() or audit_path.exists():
        raise ValueError('input/output alias or existing output')
    original = source.read_bytes(); sha = hashlib.sha256(original).hexdigest()
    plan_bytes = plan_path.read_bytes()
    plan = json.loads(plan_bytes.decode('utf-8'))
    if plan.get('schema') != 'rcx-explicit-crossing/v1' or plan.get('source_spef_sha256') != sha:
        raise ValueError('schema or source SHA mismatch')
    lines, nets, owners, existing, scale, cunit = parse(original.decode('utf-8'))
    if plan.get('c_unit') != cunit:
        raise ValueError('declared C unit does not match source')
    pairs = plan.get('pairs')
    if not isinstance(pairs, list) or not pairs:
        raise ValueError('at least one explicit pair is required')
    debit = defaultdict(float); additions = defaultdict(list); seen = set(); normalized = []
    for p in pairs:
        a, b, na, nb = (p[k] for k in ('net_a', 'net_b', 'node_a', 'node_b'))
        c = finite(p['capacitance_fF'], positive=True)
        if a == b or a not in nets or b not in nets or owners.get(na) != a or owners.get(nb) != b:
            raise ValueError('unknown/same net or node ownership mismatch')
        key = tuple(sorted((na, nb)))
        if key in seen or key in existing:
            raise ValueError('duplicate or existing node-pair coupling')
        seen.add(key); debit[na] += c; debit[nb] += c
        additions[a].append((na, nb, c)); additions[b].append((nb, na, c))
        normalized.append(dict(net_a=a, net_b=b, node_a=na, node_b=nb, capacitance_fF=c))
    for node, needed in debit.items():
        records = nets[owners[node]]['ground'].get(node, [])
        available = sum(c['value'] for c in records)
        if needed > available or not records:
            raise ValueError('insufficient local ground capacitance at ' + node)
        remaining = needed
        for cap in records:
            take = min(remaining, cap['value']); remaining -= take
            f = list(cap['fields']); f[-1] = format(max(0, cap['value']-take)/scale, '.17g')
            lines[cap['line']] = ' '.join(f)
    inserts = {}
    for name, rows in additions.items():
        section = nets[name]
        if section['insert_at'] is None:
            raise ValueError('missing CAP section')
        index = max((c['id'] for c in section['caps']), default=0)
        inserts[section['insert_at']] = [f'{index+i} {a} {b} {c/scale:.17g}' for i,(a,b,c) in enumerate(rows,1)]
    result = '\n'.join(line for i,line in enumerate(lines) for line in inserts.get(i,[])+[line]) + '\n'
    auditor_path = Path(auditor_path) if auditor_path else ROOT/'scripts/asic/pex_compare.py'
    with tempfile.TemporaryDirectory(prefix='rcx-redistribute-audit-', dir=target.parent) as temp:
        trial = Path(temp)/'candidate.spef';trial.write_text(result,encoding='utf-8',newline='\n')
        audit = independent(auditor_path, source, trial, normalized)
    if hashlib.sha256(source.read_bytes()).hexdigest() != sha:
        raise ValueError('source changed during audit')
    if plan_path.read_bytes() != plan_bytes:
        raise ValueError('plan changed during audit')
    output = result.encode('utf-8')
    audit.update(source_spef_sha256=sha, output_spef_sha256=hashlib.sha256(output).hexdigest(),
                 plan_sha256=hashlib.sha256(plan_bytes).hexdigest(), c_unit=cunit,
                 pairs=normalized, physics_accuracy='not_assessed', runtime_promoted=False)
    with target.open('xb') as stream:stream.write(output)
    with audit_path.open('x',encoding='utf-8') as stream:json.dump(audit,stream,indent=2);stream.write('\n')
    return audit


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('source');parser.add_argument('plan');parser.add_argument('target');parser.add_argument('--auditor')
    args=parser.parse_args()
    print(json.dumps(redistribute(args.source,args.plan,args.target,args.auditor),indent=2))
