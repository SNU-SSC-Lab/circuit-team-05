"""Compare OpenRCX parasitics with the Calibre xRC reference (SPEC 0026). Offline tool: needs numpy.

  python pex_compare.py patterns MANIFEST DSPF SPEF OUT.json   # C5 patterns, net by net (+ L200-L50 per-unit values)
  python pex_compare.py core REF.spef TEST.spef OUT.json       # core SPEF, net by net (total C, max pin-to-pin R)
  python pex_compare.py slack REF_DIR TEST_DIR OUT.json        # OpenSTA setup/hold_paths.csv, endpoint by endpoint

Units: fF and ohm. Net names are compared in upper case (Calibre writes upper case).
"""
import csv
import json
import re
import statistics
import sys
from collections import defaultdict

import numpy as np

UNIT = {'F': 1e15, 'PF': 1e3, 'FF': 1.0, 'NF': 1e6, 'OHM': 1.0, 'KOHM': 1e3}
SUFFIX = {'f': 1e-15, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, 'k': 1e3, 'a': 1e-18}


def num(tok):
    m = re.fullmatch(r'([-+0-9.eE]+)([a-zA-Z]*)', tok)
    v = float(m[1])
    s = m[2].lower()
    if s:
        v *= SUFFIX[s[0]]
    return v


class Net:
    def __init__(self, name):
        self.name = name
        self.total = 0.0      # header total (fF)
        self.gnd = 0.0        # fF to ground (incl. supply nets in DSPF)
        self.cc = defaultdict(float)   # other net -> fF
        self.res = []         # (n1, n2, ohm)
        self.ports = []       # terminal node names
        self.inst = []        # instance pin nodes

    @property
    def ctot(self):
        return self.gnd + sum(self.cc.values())

    def r_between(self, a, b):
        nodes = {}
        for n1, n2, _ in self.res:
            nodes.setdefault(n1, len(nodes))
            nodes.setdefault(n2, len(nodes))
        if a not in nodes or b not in nodes:
            return None
        n = len(nodes)
        G = np.zeros((n, n))
        for n1, n2, r in self.res:
            i, j = nodes[n1], nodes[n2]
            g = 1.0 / max(r, 1e-9)
            G[i, i] += g; G[j, j] += g; G[i, j] -= g; G[j, i] -= g
        ia, ib = nodes[a], nodes[b]
        keep = [k for k in range(n) if k != ib]
        Gr = G[np.ix_(keep, keep)]
        rhs = np.zeros(n - 1)
        rhs[keep.index(ia)] = 1.0
        try:
            v = np.linalg.solve(Gr, rhs)
        except np.linalg.LinAlgError:
            return None
        return float(v[keep.index(ia)])

    def r_pairs(self, terms):
        """Two-terminal resistance for every pair of `terms` (one pseudo-inverse per net)."""
        nodes = {}
        for n1, n2, _ in self.res:
            nodes.setdefault(n1, len(nodes))
            nodes.setdefault(n2, len(nodes))
        terms = [t for t in terms if t in nodes]
        if len(terms) < 2:
            return {}
        n = len(nodes)
        G = np.zeros((n, n))
        for n1, n2, r in self.res:
            i, j = nodes[n1], nodes[n2]
            g = 1.0 / max(r, 1e-9)
            G[i, i] += g; G[j, j] += g; G[i, j] -= g; G[j, i] -= g
        P = np.linalg.pinv(G, hermitian=True)
        out = {}
        for x, a in enumerate(terms):
            for b in terms[x + 1:]:
                i, j = nodes[a], nodes[b]
                out[(a, b)] = float(P[i, i] + P[j, j] - 2 * P[i, j])
        return out

    def total_res(self):
        return sum(r for _, _, r in self.res)


def read_dspf(path, supplies=('VSS', 'VDD', '0')):
    nets, node_net, cc_lines = {}, {}, []
    cur = None
    with open(path, errors='replace') as stream:
        lines = stream.read().replace('\n+', ' ').splitlines()
    for line in lines:
        if line.startswith('*|NET '):
            _, name, tot = line.split()[:3]
            if name.upper() in nets:
                raise ValueError(f'{path}: net names collide in upper case: {name}')
            cur = nets[name.upper()] = Net(name.upper())
            cur.total = num(tot) * 1e15
            node_net[name.upper()] = cur.name
            continue
        if cur is None:
            continue
        if line.startswith('*|P ') or line.startswith('*|I ') or line.startswith('*|S '):
            node = line[line.index('(') + 1:].split()[0].rstrip(')')
            node_net[node.upper()] = cur.name
            if line.startswith('*|P '):
                cur.ports.append(node.upper())
            elif line.startswith('*|I '):
                cur.inst.append(node.upper())
            continue
        if line.startswith('*') or not line.strip() or line.startswith('.'):
            if line.startswith('.ends') or line.startswith('M'):
                cur = None
            continue
        tok = line.split()
        if tok[0].startswith('cc_'):
            cc_lines.append((tok[1].upper(), tok[2].upper(), num(tok[3]) * 1e15))
        elif tok[0][0] in 'cC' and len(tok) >= 4:
            a, b = tok[1].upper(), tok[2].upper()
            v = num(tok[3]) * 1e15
            if b in supplies or b == '0':
                cur.gnd += v
            else:
                cc_lines.append((a, b, v))
        elif tok[0][0] in 'rR' and len(tok) >= 4:
            cur.res.append((tok[1].upper(), tok[2].upper(), num(tok[3])))
        elif tok[0][0] == 'M':
            cur = None
    for a, b, v in cc_lines:
        na, nb = node_net.get(a), node_net.get(b)
        if na is None or nb is None:
            # coupling to a node we did not see in any net block (supply or unnamed): ground
            for n in (na, nb):
                if n:
                    nets[n].gnd += v
            continue
        if na == nb:
            nets[na].gnd += 0  # self coupling cannot happen; ignore
            continue
        if nb in supplies:
            nets[na].gnd += v
        elif na in supplies:
            nets[nb].gnd += v
        else:
            nets[na].cc[nb] += v
            nets[nb].cc[na] += v
    return nets


def read_spef(path, upper=True):
    with open(path, errors='replace') as stream:
        text = stream.read()
    cunit = UNIT[re.search(r'\*C_UNIT\s+\S+\s+(\w+)', text)[1].upper()] * float(re.search(r'\*C_UNIT\s+(\S+)', text)[1])
    runit = UNIT[re.search(r'\*R_UNIT\s+\S+\s+(\w+)', text)[1].upper()] * float(re.search(r'\*R_UNIT\s+(\S+)', text)[1])
    names = {}
    m = re.search(r'\*NAME_MAP\s*\n(.*?)\n\s*\n', text, re.S)
    if m:
        for line in m[1].splitlines():
            t = line.split()
            if len(t) >= 2:
                names[t[0]] = t[1]

    def nm(tok):
        base, sep, rest = tok.partition(':')
        base = names.get(base, base)
        base = base.replace('\\', '')
        out = base + (sep + rest if sep else '')
        return out.upper() if upper else out

    # pass 1: which net owns each connection node (ports and instance pins)
    owner = {}
    cur = None
    for m in re.finditer(r'^\*D_NET\s+(\S+)|^\*([PI])\s+(\S+)', text, re.M):
        if m[1]:
            cur = nm(m[1])
        elif cur:
            owner[nm(m[3])] = cur

    def net_of(node):
        if node in owner:
            return owner[node]
        return node.split(':')[0] if ':' in node else node

    nets = {}
    cur, sec = None, None
    for line in text.splitlines():
        t = line.split()
        if not t:
            continue
        if t[0] == '*D_NET':
            if nm(t[1]) in nets:
                raise ValueError(f'{path}: net names collide after upper case / unescaping: {t[1]}')
            cur = nets[nm(t[1])] = Net(nm(t[1]))
            cur.total = float(t[2]) * cunit
            sec = None
            continue
        if cur is None:
            continue
        if t[0] in ('*CONN', '*CAP', '*RES'):
            sec = t[0]
            continue
        if t[0] == '*END':
            cur, sec = None, None
            continue
        if sec == '*CONN' and t[0] in ('*P', '*I'):
            (cur.ports if t[0] == '*P' else cur.inst).append(nm(t[1]))
        elif sec == '*CAP':
            if len(t) == 3:
                cur.gnd += float(t[2]) * cunit
            elif len(t) >= 4:
                a, b = net_of(nm(t[1])), net_of(nm(t[2]))
                v = float(t[3]) * cunit
                other = b if a == cur.name else a
                cur.cc[other] += v
        elif sec == '*RES' and len(t) >= 4:
            cur.res.append((nm(t[1]), nm(t[2]), float(t[3]) * runit))
    return nets


def _net_of_node(node):
    return node.split(':')[0] if ':' in node else node


def _on_net(node, net):
    return node == net or node.startswith(net + ':')


def rel(a, b):
    return None if a is None or b is None or b == 0 else (a - b) / b


def stats(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    ab = sorted(abs(x) for x in xs)
    worst = max(xs, key=abs)
    return {'n': len(xs), 'median_abs': statistics.median(ab), 'p90_abs': ab[int(0.9 * (len(ab) - 1))],
            'max_abs': abs(worst), 'worst_signed': worst, 'median_signed': statistics.median(xs)}


def patterns(man, dspf, spef, out):
    m = json.load(open(man))
    cal = read_dspf(dspf)
    orx = read_spef(spef)
    rows = []
    for p in m['patterns']:
        for n in p['nets']:
            name = n['name'].upper()
            c = cal.get(name)
            o = orx.get(name) if p['in_def'] else None
            info = n.get('info', {})
            row = {'net': name, 'pattern': p['label'], 'kind': p['kind'], 'role': n['role'],
                   'layer': info.get('layer') or p['params'].get('layer') or p['params'].get('cut'),
                   'in_def': p['in_def'], 'params': p['params']}
            if c:
                row['cal_ctot'] = c.ctot
                row['cal_gnd'] = c.gnd
                row['cal_cc'] = dict(c.cc)
                row['cal_r'] = c.r_between(*c.inst[:2]) if len(c.inst) == 2 else None
            if o:
                row['orx_ctot'] = o.ctot
                row['orx_gnd'] = o.gnd
                row['orx_cc'] = dict(o.cc)
                ports = [q for q in o.ports]
                row['orx_r'] = o.r_between(*ports[:2]) if len(ports) == 2 else None
                row['err_ctot'] = rel(o.ctot, c.ctot if c else None)
                row['err_r'] = rel(row.get('orx_r'), row.get('cal_r'))
                # coupling to the other nets of the same pattern
                others = [q['name'].upper() for q in p['nets'] if q['name'].upper() != name]
                cco = sum(o.cc.get(x, 0) for x in others)
                ccc = sum(c.cc.get(x, 0) for x in others) if c else None
                row['cal_cc_pattern'], row['orx_cc_pattern'] = ccc, cco
                row['err_cc_pattern'] = rel(cco, ccc) if ccc and ccc > 0.05 else None
            rows.append(row)
    by = {r['net']: r for r in rows}
    # end-cancelled per-unit values: same pattern at L200 and L50
    unit = []
    for r in rows:
        if 'L200' in r['pattern'] and r.get('orx_ctot') is not None:
            twin = by.get(r['net'].replace('_L200', '_L50'))
            if twin and twin.get('orx_ctot') is not None:
                u = {'net': r['net'], 'kind': r['kind'], 'layer': r['layer']}
                for k in ('ctot', 'r'):
                    a = (r.get('cal_' + k), twin.get('cal_' + k))
                    b = (r.get('orx_' + k), twin.get('orx_' + k))
                    if None in a or None in b:
                        continue
                    u['cal_' + k] = (a[0] - a[1]) / 150
                    u['orx_' + k] = (b[0] - b[1]) / 150
                    u['err_' + k] = rel(u['orx_' + k], u['cal_' + k])
                a = (r.get('cal_cc_pattern'), twin.get('cal_cc_pattern'))
                b = (r.get('orx_cc_pattern'), twin.get('orx_cc_pattern'))
                if None not in a and None not in b and a[0] - a[1] > 0.05 * 150 / 150:
                    u['cal_cc'] = (a[0] - a[1]) / 150
                    u['orx_cc'] = (b[0] - b[1]) / 150
                    u['err_cc'] = rel(u['orx_cc'], u['cal_cc'])
                unit.append(u)
    # crossing: coupling per crossing (N10 - N1)/9 on the victim; via chain: (N50-N10)/40 resistance
    special = []
    for r in rows:
        if r['kind'] == 'crossing' and r['role'] == 'victim' and '_N10_' in r['net']:
            t = by.get(r['net'].replace('_N10_', '_N1_'))
            if t and r.get('orx_cc_pattern') is not None:
                cal = (r['cal_cc_pattern'] - t['cal_cc_pattern']) / 9
                orx = (r['orx_cc_pattern'] - t['orx_cc_pattern']) / 9
                special.append({'what': 'cc per crossing', 'net': r['net'], 'cal': cal, 'orx': orx, 'err': rel(orx, cal)})
        if r['kind'] == 'via_chain' and r['net'].endswith('_N50'):
            t = by.get(r['net'].replace('_N50', '_N10'))
            if t and r.get('orx_r') is not None:
                cal = (r['cal_r'] - t['cal_r']) / 40
                orx = (r['orx_r'] - t['orx_r']) / 40
                special.append({'what': 'R per via + link', 'net': r['net'], 'cal': cal, 'orx': orx, 'err': rel(orx, cal)})
    summary = {'nets_total': len(rows), 'nets_in_def': sum(r['in_def'] for r in rows),
               'calibre_nets': sum('cal_ctot' in r for r in rows), 'compared': sum(r.get('err_ctot') is not None for r in rows)}
    summary['ctot'] = stats([r.get('err_ctot') for r in rows])
    summary['r'] = stats([r.get('err_r') for r in rows])
    summary['cc_pattern'] = stats([r.get('err_cc_pattern') for r in rows])
    for key in ('kind', 'layer'):
        g = defaultdict(list)
        for r in rows:
            if r.get('err_ctot') is not None:
                g[r[key]].append(r)
        summary['by_' + key] = {k: {'ctot': stats([x['err_ctot'] for x in v]), 'r': stats([x.get('err_r') for x in v]),
                                    'cc': stats([x.get('err_cc_pattern') for x in v])} for k, v in sorted(g.items())}
    summary['unit'] = {'ctot': stats([u.get('err_ctot') for u in unit]), 'r': stats([u.get('err_r') for u in unit]),
                       'cc': stats([u.get('err_cc') for u in unit])}
    g = defaultdict(list)
    for u in unit:
        g[(u['kind'], u['layer'])].append(u)
    summary['unit_by_kind_layer'] = {f'{k[0]}/{k[1]}': {'ctot': stats([x.get('err_ctot') for x in v]),
                                                       'r': stats([x.get('err_r') for x in v]),
                                                       'cc': stats([x.get('err_cc') for x in v])} for k, v in sorted(g.items())}
    summary['special'] = special
    worst = sorted([r for r in rows if r.get('err_ctot') is not None], key=lambda r: -abs(r['err_ctot']))[:10]
    summary['worst_ctot'] = [(r['net'], round(r['cal_ctot'], 3), round(r['orx_ctot'], 3), round(r['err_ctot'], 4)) for r in worst]
    poly = [r for r in rows if not r['in_def']]
    summary['gds_only'] = [(r['net'], round(r.get('cal_ctot', 0), 3), r.get('cal_r')) for r in poly]
    json.dump({'summary': summary, 'rows': rows, 'unit': unit}, open(out, 'w'), indent=1, default=float)
    print(json.dumps(summary, indent=1, default=float)[:6000])


def norm_nets(nets):
    return {k.replace('\\', '').upper(): v for k, v in nets.items()}


def core(ref_p, test_p, out):
    ref = norm_nets(read_spef(ref_p))
    test = norm_nets(read_spef(test_p))
    rows = []
    for name, r in ref.items():
        t = test.get(name)
        row = {'net': name, 'ref_ctot': r.ctot, 'ref_cc': sum(r.cc.values())}
        if t is None:
            row['missing'] = True
            rows.append(row)
            continue
        row.update(test_ctot=t.ctot, test_cc=sum(t.cc.values()), err_ctot=rel(t.ctot, r.ctot))
        terms = sorted(set(r.ports + r.inst) & set(t.ports + t.inst))
        best = None
        pr, pt = r.r_pairs(terms), t.r_pairs(terms)
        for k, x in pr.items():
            y = pt.get(k)
            if y is not None and (best is None or x > best[0]):
                best = (x, y, k[0], k[1])
        if best:
            row.update(ref_r=best[0], test_r=best[1], r_pins=best[2:], terminals=len(terms))
            row['err_r'] = rel(best[1], best[0]) if best[0] > 0.5 else None
        rows.append(row)
    ok = [x for x in rows if not x.get('missing')]
    big = [x for x in ok if x['ref_ctot'] >= 10]
    s = {'ref_nets': len(ref), 'test_nets': len(test), 'matched': len(ok), 'missing_in_test': [x['net'] for x in rows if x.get('missing')][:20],
         'ctot': stats([x['err_ctot'] for x in ok]), 'ctot_ref_ge_10fF': stats([x['err_ctot'] for x in big]),
         'r_max_pin_pair': stats([x.get('err_r') for x in ok]),
         'sum_ctot_ref_fF': sum(x['ref_ctot'] for x in ok), 'sum_ctot_test_fF': sum(x['test_ctot'] for x in ok),
         'sum_cc_ref_fF': sum(x['ref_cc'] for x in ok), 'sum_cc_test_fF': sum(x['test_cc'] for x in ok),
         'worst_ctot': [(x['net'], round(x['ref_ctot'], 2), round(x['test_ctot'], 2), round(x['err_ctot'], 3))
                        for x in sorted(ok, key=lambda x: -abs(x['err_ctot']))[:10]]}
    s['sum_ctot_err'] = rel(s['sum_ctot_test_fF'], s['sum_ctot_ref_fF'])
    json.dump({'summary': s, 'rows': rows}, open(out, 'w'), indent=1)
    print(json.dumps(s, indent=1))

def slack(ref_dir, test_dir, out):
    res = {}
    for kind in ('setup', 'hold'):
        load = lambda d: {r['endpoint']: float(r['slack_ns']) for r in csv.DictReader(open(f'{d}/{kind}_paths.csv'))}
        a, b = load(ref_dir), load(test_dir)
        common = sorted(set(a) & set(b))
        diffs = {e: b[e] - a[e] for e in common}
        worst = max(common, key=lambda e: abs(diffs[e])) if common else None
        res[kind] = {'endpoints_ref': len(a), 'endpoints_test': len(b), 'common': len(common),
                     'ref_worst_ns': min(a.values()), 'test_worst_ns': min(b.values()),
                     'ref_worst_endpoint': min(a, key=a.get), 'test_worst_endpoint': min(b, key=b.get),
                     'max_abs_diff_ns': round(abs(diffs[worst]), 4) if worst else None, 'max_diff_endpoint': worst,
                     'mean_abs_diff_ns': round(sum(abs(v) for v in diffs.values()) / len(diffs), 4) if diffs else None}
    json.dump(res, open(out, 'w'), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    {'patterns': patterns, 'core': core, 'slack': slack}[cmd](*args)
