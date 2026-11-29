"""OpenRCX extraction rules from the kit process stack (SPEC 0026). Offline tool: needs numpy and scipy.

The kit MIPT file (Calibre/PEX/MIPT/<corner>.mipt) gives conductor thickness, dielectric thickness and permittivity
and sheet resistance. A 2-D finite-volume Laplace solve of each OpenRCX bench cross-section gives the per-unit-length
capacitance matrix; this script writes it as the reference SPEF that OpenRCX `bench_read_spef` + `write_rules` turn
into a rules file (the OpenRCX calibration flow with this solver as the reference extractor). No Calibre value is used.

  python rcx_rules.py bench-spef --mipt typical.mipt --lef bench.lef --def bench.def --out typical.spef
  python rcx_rules.py layer-rc --mipt typical.mipt          # values for verification/asic/rcx/layer_rc.tcl

Solver: substrate (z=0) grounded, Neumann on the other walls, every conductor and dielectric edge is a grid line,
spacing hmin at edges growing by `ratio`. Checked against Sakurai-Tamaru (kit typical stack, MET1 width 1.0: -0.9 %;
tests/asic/test_pex.py allows 2 % on a uniform-dielectric stack) and grid refinement (hmin 0.04 -> 0.01 um: 0.3 %;
the test requires < 0.5 % between 0.02 and 0.01). Bench context lines (cntxM*, perpendicular lines standing for a lower or upper
metal) are replaced by a solid grounded plane over the same extent; write_rules adds their coupling to ground anyway.
"""
import argparse
import json
import re
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sl

EPS0_FF_PER_UM = 8.8541878128e-3


def parse_mipt(text):
    """Blocks `kind = NAME { key = value ... }` in file order, plus top-level keys."""
    blocks, top = [], {}
    body = re.sub(r'#.*', '', text)
    for m in re.finditer(r'(\w+)\s*=\s*(\w+)\s*\{([^}]*)\}', body):
        kind, name, inner = m.groups()
        props = {}
        for k, v in re.findall(r'(\w+)\s*=\s*([^\s]+)', inner):
            try:
                props[k] = float(v)
            except ValueError:
                props[k] = v
        blocks.append({'kind': kind, 'name': name, **props})
    for k, v in re.findall(r'^\s*(\w+)\s*=\s*([^\s{]+)\s*$', body, re.M):
        top[k] = v
    return blocks, top


class Stack:
    """Vertical structure from the MIPT: conductor z ranges, planar eps bands and conformal shells."""

    def __init__(self, text):
        self.blocks, self.top = parse_mipt(text)
        self.cond = {}       # name -> (z0, z1, r_sheet)
        self.vias = {}       # name -> resistance
        self.bands = []      # (z0, z1, eps) planar dielectric
        self.conformal = []  # (name, ref, swthk, topthk, eps, z0band, z1band)
        tops = {}
        cursor = None
        for b in self.blocks:
            if b['kind'] == 'base':
                z0 = b.get('zbottom', 0.0)
                cursor = z0 + b['thickness']
                tops[b['name']] = cursor
            elif b['kind'] == 'dielectric':
                eps = b['eps']
                if b.get('diel_type') == 'conformal':
                    z0, z1 = cursor, cursor + b['thickness']
                    self.conformal.append((b['name'], b['ref_layer'], b.get('swthk', 0.0), b.get('topthk', 0.0), eps, z0, z1))
                    self.bands.append((z0, z1, eps))
                    cursor = z1
                elif 'measured_from' in b:
                    z1 = tops[b['measured_from']] + b['thickness']
                    self.bands.append((cursor, z1, eps))
                    cursor = z1
                else:
                    z1 = cursor + b['thickness']
                    self.bands.append((cursor, z1, eps))
                    cursor = z1
                tops[b['name']] = cursor
            elif b['kind'] == 'conductor':
                self.cond[b['name']] = (cursor, cursor + b['thickness'], b.get('r_sheet'))
                tops[b['name']] = cursor + b['thickness']
            elif b['kind'] == 'via':
                self.vias[b['name']] = b.get('resistance')
        self.ztop = cursor

    def eps_at(self, z):
        for z0, z1, e in self.bands:
            if z0 <= z < z1:
                return e
        return self.bands[-1][2]


def graded(breaks, hmin, hmax, ratio):
    """Grid through every break point; spacing hmin at each break, growing by `ratio` up to hmax."""
    breaks = sorted(set(round(b, 6) for b in breaks))
    pts = [breaks[0]]
    for a, b in zip(breaks, breaks[1:]):
        L = b - a
        # symmetric growth from both ends
        left, h, s = [], hmin, 0.0
        while s + h < L / 2:
            s += h
            left.append(s)
            h = min(h * ratio, hmax)
        inner = sorted(set([a + x for x in left] + [b - x for x in left]))
        inner = [x for x in inner if a + hmin * 0.5 < x < b - hmin * 0.5]
        # merge points closer than hmin/2 around the middle
        merged = []
        for x in inner:
            if merged and x - merged[-1] < hmin * 0.5:
                merged[-1] = (merged[-1] + x) / 2
            else:
                merged.append(x)
        pts.extend(merged)
        pts.append(b)
    return np.array(pts)


def solve(stack, wires, planes=(), margin=15.0, hmin=0.02, hmax=0.5, ratio=1.25):
    """wires: list of (layer, x0, x1) floating/driven conductors; planes: list of (layer, x0, x1) grounded.

    Returns Maxwell matrix C (fF/um), C[i][i] self, C[i][j] = -coupling (i,j over wires only);
    ground (incl. substrate and planes) = row sum.
    """
    rects = []
    for i, (layer, x0, x1) in enumerate(wires):
        z0, z1, _ = stack.cond[layer]
        rects.append((x0, x1, z0, z1, i))
    for layer, x0, x1 in planes:
        z0, z1, _ = stack.cond[layer]
        rects.append((x0, x1, z0, z1, -1))
    xs = [r[0] for r in rects] + [r[1] for r in rects]
    xlo, xhi = min(xs) - margin, max(xs) + margin
    # conformal shells (all of them are built around conductors or around other conformal shells)
    shells = {}
    for name, ref, sw, tp, eps, zb0, zb1 in stack.conformal:
        if ref in stack.cond:
            base = [(r[0], r[1], r[2], r[3]) for r in rects if stack.cond.get(ref) and (r[2], r[3]) == stack.cond[ref][:2]]
        else:
            base = shells.get(ref, [])
        exp = [(a - sw, b + sw, c, d + tp) for a, b, c, d in base]
        exp.append((xlo, xhi, zb0, zb1))
        shells[name] = exp
    xb = [xlo, xhi] + xs
    zb = [0.0, stack.ztop] + [r[2] for r in rects] + [r[3] for r in rects]
    for z0, z1, e in stack.bands:
        if z1 <= stack.ztop + 1e-9:
            zb += [z0, z1]
    for name, rr in shells.items():
        for a, b, c, d in rr:
            if a > xlo and b < xhi:
                xb += [a, b]
            zb += [c, d]
    zb = [z for z in zb if 0 <= z <= stack.ztop]
    X = graded(xb, hmin, hmax, ratio)
    Z = graded(zb, hmin, hmax, ratio)
    nx, nz = len(X), len(Z)
    hx, hz = np.diff(X), np.diff(Z)
    xc = (X[:-1] + X[1:]) / 2
    zc = (Z[:-1] + Z[1:]) / 2
    # cell eps: planar bands, then conformal shells outer-first, conductors irrelevant
    eps = np.empty((nx - 1, nz - 1))
    for j, z in enumerate(zc):
        eps[:, j] = stack.eps_at(z)
    order = list(stack.conformal)[::-1]
    for name, ref, sw, tp, e, zb0, zb1 in order:
        for a, b, c, d in shells[name]:
            ia = (xc > a) & (xc < b)
            ja = (zc > c) & (zc < d)
            eps[np.ix_(ia, ja)] = e
    # node labels: -2 free, -1 ground, k>=0 conductor k
    lab = np.full((nx, nz), -2, dtype=int)
    lab[:, 0] = -1
    for x0, x1, z0, z1, k in rects:
        ia = (X >= x0 - 1e-9) & (X <= x1 + 1e-9)
        ja = (Z >= z0 - 1e-9) & (Z <= z1 + 1e-9)
        lab[np.ix_(ia, ja)] = k
    # edge coefficients
    # horizontal edges (i,j)-(i+1,j): cells (i,j-1) below and (i,j) above
    epad = np.zeros((nx - 1, nz + 1))
    epad[:, 1:-1] = eps
    hzpad = np.zeros(nz + 1)
    hzpad[1:-1] = hz
    ah = (epad[:, :-1] * hzpad[:-1] / 2 + epad[:, 1:] * hzpad[1:] / 2) / hx[:, None]  # (nx-1, nz)
    epad2 = np.zeros((nx + 1, nz - 1))
    epad2[1:-1, :] = eps
    hxpad = np.zeros(nx + 1)
    hxpad[1:-1] = hx
    av = (epad2[:-1, :] * hxpad[:-1, None] / 2 + epad2[1:, :] * hxpad[1:, None] / 2) / hz[None, :]  # (nx, nz-1)
    idx = -np.ones((nx, nz), dtype=int)
    free = lab == -2
    nfree = int(free.sum())
    idx[free] = np.arange(nfree)
    nw = len(wires)
    rows, cols, vals = [], [], []
    diag = np.zeros(nfree)
    rhs = np.zeros((nfree, nw))
    # edge list
    I, J = np.meshgrid(np.arange(nx - 1), np.arange(nz), indexing='ij')
    edges = [(I.ravel(), J.ravel(), I.ravel() + 1, J.ravel(), ah.ravel())]
    I, J = np.meshgrid(np.arange(nx), np.arange(nz - 1), indexing='ij')
    edges.append((I.ravel(), J.ravel(), I.ravel(), J.ravel() + 1, av.ravel()))
    edge_store = []
    for i1, j1, i2, j2, a in edges:
        l1, l2 = lab[i1, j1], lab[i2, j2]
        p, q = idx[i1, j1], idx[i2, j2]
        ff = (l1 == -2) & (l2 == -2)
        rows += [p[ff], q[ff]]
        cols += [q[ff], p[ff]]
        vals += [-a[ff], -a[ff]]
        np.add.at(diag, p[l1 == -2], a[l1 == -2])
        np.add.at(diag, q[l2 == -2], a[l2 == -2])
        for k in range(nw):
            m = (l1 == -2) & (l2 == k)
            np.add.at(rhs[:, k], p[m], a[m])
            m = (l2 == -2) & (l1 == k)
            np.add.at(rhs[:, k], q[m], a[m])
        edge_store.append((l1, l2, p, q, a))
    A = sp.csc_matrix((np.concatenate(vals + [diag]), (np.concatenate(rows + [np.arange(nfree)]),
                                                     np.concatenate(cols + [np.arange(nfree)]))), shape=(nfree, nfree))
    lu = sl.splu(A)
    V = lu.solve(rhs)  # potentials with conductor k at 1 V
    C = np.zeros((nw, nw))
    for k in range(nw):
        vk = V[:, k]
        for l1, l2, p, q, a in edge_store:
            # potential of each node for excitation k
            v1 = np.where(l1 == -2, vk[np.maximum(p, 0)], np.where(l1 == k, 1.0, 0.0))
            v2 = np.where(l2 == -2, vk[np.maximum(q, 0)], np.where(l2 == k, 1.0, 0.0))
            for m in range(nw):
                s1 = (l1 == m) & (l2 != m)
                s2 = (l2 == m) & (l1 != m)
                C[m, k] += np.sum(a[s1] * (v1[s1] - v2[s1])) + np.sum(a[s2] * (v2[s2] - v1[s2]))
    C *= EPS0_FF_PER_UM
    return C, {'nodes': nx * nz, 'free': nfree}


def summarize(C):
    nw = len(C)
    Cs = (C + C.T) / 2
    ground = Cs.sum(axis=1)
    cc = {(i, j): -Cs[i, j] for i in range(nw) for j in range(nw) if i < j}
    return ground, cc


DEF_WIDTH = {'MET1': 1.0, 'MET2': 1.0, 'MET3': 1.2}


def read_def(path):
    nets = {}
    text = Path(path).read_text()
    body = text[text.index('\nNETS '):]
    for m in re.finditer(r'^\s+- (\S+) .*?\n\s+\+ ROUTED (\w+)(?: TAPERRULE \S+)?\s+\( (-?\d+) (-?\d+) [^)]*\) \( (\S+) (\S+) [^)]*\) ;', body, re.M):
        name, layer, x0, y0, x1, y1 = m.groups()
        x0, y0 = int(x0), int(y0)
        x1 = x0 if x1 == '*' else int(x1)
        y1 = y0 if y1 == '*' else int(y1)
        nets[name] = (layer, x0 / 1000, y0 / 1000, x1 / 1000, y1 / 1000)
    return nets


def width_of(name, layer):
    m = re.search(r'_W(\d+)W\d+_', name)
    if m and 'cntx' not in name:
        return int(m[1]) / 1000
    return DEF_WIDTH[layer]


def bench_spef(a):
    global DEF_WIDTH
    DEF_WIDTH = lef_widths(a.lef)
    stack = Stack(Path(a.mipt).read_text())
    nets = read_def(a.bench_def)
    groups = defaultdict(list)
    for name in nets:
        key = re.sub(r'(_cntxM\d+)?_\d+$', '', name)
        groups[key].append(name)
    stats = {'groups': 0, 'solved': 0, 'nets': 0}
    t0 = time.time()
    caps = {}   # net -> (ground_fF, {other: cc_fF}, R_ohm)
    for key, names in sorted(groups.items()):
        main_nets = [n for n in names if 'cntx' not in n]
        ctx = [n for n in names if 'cntx' in n]
        stats['groups'] += 1
        geo = {}
        longest = max(main_nets, key=lambda n: abs(nets[n][3] - nets[n][1]) + abs(nets[n][4] - nets[n][2]))
        ref_horiz = nets[longest][2] == nets[longest][4]
        for n in main_nets:
            layer, x0, y0, x1, y1 = nets[n]
            w = width_of(n, layer)
            length = abs(x1 - x0) + abs(y1 - y0)
            horiz = y0 == y1 and x0 != x1
            if length < 5 and n != longest:
                # OpenRCX bench_wires -w_list writes the DU target of a non-default width as a stub across the
                # pattern (26Q2-1164). Solve it as the intended wire parallel to the other one, centred on the
                # stub, and scale by the stub length that write_rules divides by.
                cross = (y0 + y1) / 2 if ref_horiz else (x0 + x1) / 2
                stats.setdefault('degenerate_targets', []).append(n)
            elif horiz != ref_horiz:
                raise ValueError(f'{n}: wires of one pattern run in different directions')
            else:
                cross = y0 if horiz else x0
            geo[n] = (layer, cross, w, length)
        for n, (layer, cross, w, length) in geo.items():
            r = stack.cond[layer][2] * length / w
            caps[n] = [0.0, {}, r, length]
        if key.startswith('R'):
            continue
        # main wires all run the same way; cross axis decided by first net
        wires = [(geo[n][0], geo[n][1] - geo[n][2] / 2, geo[n][1] + geo[n][2] / 2) for n in main_nets]
        horiz = ref_horiz
        planes = {}
        for n in ctx:
            layer, x0, y0, x1, y1 = nets[n]
            w = DEF_WIDTH[layer]
            if horiz:   # cross axis y: context extent in y
                lo, hi = min(y0, y1) - w / 2, max(y0, y1) + w / 2
            else:
                lo, hi = min(x0, x1) - w / 2, max(x0, x1) + w / 2
            p = planes.setdefault(layer, [lo, hi])
            p[0], p[1] = min(p[0], lo), max(p[1], hi)
        C, info = solve(stack, wires, [(l, lo, hi) for l, (lo, hi) in planes.items()], hmin=a.hmin, ratio=a.ratio)
        stats['solved'] += 1
        ground, cc = summarize(C)
        for i, n in enumerate(main_nets):
            caps[n][0] = ground[i] * geo[n][3]
        for (i, j), v in cc.items():
            # each net carries coupling scaled by its own database length (what write_rules divides by)
            caps[main_nets[i]][1][main_nets[j]] = v * geo[main_nets[i]][3]
            caps[main_nets[j]][1][main_nets[i]] = v * geo[main_nets[j]][3]
    lines = ['*SPEF "ieee 1481-1999"', '*DESIGN "blk"', '*DATE "rcx_rules"', '*VENDOR "rcx_rules"', '*PROGRAM "rcx_rules"',
             '*VERSION "1.0"', '*DESIGN_FLOW "NAME_SCOPE LOCAL" "PIN_CAP NONE"', '*DIVIDER /', '*DELIMITER :',
             '*BUS_DELIMITER []', '*T_UNIT 1 NS', '*C_UNIT 1 PF', '*R_UNIT 1 OHM', '*L_UNIT 1 HENRY', '']
    for n in sorted(caps):
        g, cc, r, L = caps[n]
        tot = (g + sum(cc.values())) / 1000
        lines += [f'*D_NET {n} {tot:.6g}', '*CONN', f'*P {n} O', f'*P {n}_BL I', '*CAP',
                  f'1 {n} {g / 2000:.6g}', f'2 {n}_BL {g / 2000:.6g}']
        k = 3
        for o, v in sorted(cc.items()):
            lines.append(f'{k} {n} {o} {v / 1000:.6g}')
            k += 1
        lines += ['*RES', f'1 {n}_BL {n} {r:.6g}', '*END', '']
        stats['nets'] += 1
    Path(a.out).write_text('\n'.join(lines))
    stats['seconds'] = round(time.time() - t0, 1)
    stats['mipt_process'] = stack.top.get('process')
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in stats.items()}))
    Path(a.out + '.json').write_text(json.dumps({n: {'gnd_fF': v[0], 'cc_fF': v[1], 'r_ohm': v[2], 'len_um': v[3]} for n, v in caps.items()}))


def lef_widths(path):
    """Default WIDTH of the routing layers MET1-3 in a LEF."""
    out, layer = {}, None
    for line in Path(path).read_text().splitlines():
        t = line.split()
        if t[:1] == ['LAYER']:
            layer = t[1]
        elif t[:1] == ['WIDTH'] and layer and layer.startswith('MET') and layer not in out:
            out[layer] = float(t[1])
        elif t[:1] == ['END']:
            layer = None
    return out


def layer_rc(a):
    """Per-layer R and C for set_layer_rc: default-width wire, same-layer neighbours at the routing pitch."""
    stack = Stack(Path(a.mipt).read_text())
    rows = {}
    for layer, w, pitch in (('MET1', 1.0, 3.0), ('MET2', 1.0, 3.2), ('MET3', 1.2, 3.0)):
        C, _ = solve(stack, [(layer, -pitch - w / 2, -pitch + w / 2), (layer, -w / 2, w / 2), (layer, pitch - w / 2, pitch + w / 2)],
                     hmin=a.hmin, ratio=a.ratio)
        rows[layer] = {'width_um': w, 'pitch_um': pitch, 'r_sheet': stack.cond[layer][2], 'c_ff_per_um': round(float(C[1, 1]), 5)}
    print(json.dumps({'process': stack.top.get('process'), 'layers': rows, 'vias_ohm': stack.vias}, indent=1))


def cli():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('bench-spef')
    b.add_argument('--mipt', required=True)
    b.add_argument('--lef', required=True)
    b.add_argument('--def', dest='bench_def', required=True)
    b.add_argument('--out', required=True)
    l = sub.add_parser('layer-rc')
    l.add_argument('--mipt', required=True)
    for p in (b, l):
        p.add_argument('--hmin', type=float, default=0.01)
        p.add_argument('--ratio', type=float, default=1.2)
    a = ap.parse_args()
    (bench_spef if a.cmd == 'bench-spef' else layer_rc)(a)


if __name__ == '__main__':
    cli()
