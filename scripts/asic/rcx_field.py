"""2-D field solver for per-unit-length wire capacitance in the NSPL stack read from a Calibre MIPT file.

Finite-volume Laplace solve on a graded rectilinear grid (all conductor and dielectric edges are grid lines),
substrate z=0 grounded, Neumann on the other walls. Returns the Maxwell matrix in fF/um.
"""
import math
import re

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


def solve(stack, wires, planes=(), margin=15.0, hmin=0.02, hmax=0.5, ratio=1.25, max_nodes=1000000):
    """wires: list of (layer, x0, x1) floating/driven conductors; planes: list of (layer, x0, x1) grounded.

    Returns Maxwell matrix C (fF/um), C[i][i] self, C[i][j] = -coupling (i,j over wires only);
    ground (incl. substrate and planes) = row sum.
    """
    if not wires or not all(not isinstance(x,bool) and math.isfinite(x) and x>0 for x in (margin,hmin,hmax)) or hmax<hmin or isinstance(ratio,bool) or not math.isfinite(ratio) or ratio<=1:
        raise ValueError('invalid field-solver mesh or empty conductor set')
    if isinstance(max_nodes,bool) or not isinstance(max_nodes,int) or max_nodes<=0:
        raise ValueError('positive mesh node budget required')
    if not math.isfinite(stack.ztop) or stack.ztop<=0 or not stack.bands:
        raise ValueError('positive stack height and dielectric bands required')
    cursor=0.
    for z0,z1,eps in stack.bands:
        if not all(math.isfinite(v) for v in (z0,z1,eps)) or z1<=z0 or eps<=0 or not math.isclose(z0,cursor,abs_tol=1e-9,rel_tol=0):
            raise ValueError('invalid, overlapping or incomplete dielectric bands')
        cursor=z1
    if not math.isclose(cursor,stack.ztop,abs_tol=1e-9,rel_tol=0):
        raise ValueError('dielectric bands do not cover the stack')
    rects = []
    for i, (layer, x0, x1) in enumerate(wires):
        if layer not in stack.cond or not all(math.isfinite(v) for v in (x0,x1)) or x1<=x0:
            raise ValueError('unknown conductor or invalid section width')
        z0, z1, _ = stack.cond[layer]
        if not all(math.isfinite(v) for v in (z0,z1)) or not 0<z0<z1<=stack.ztop:
            raise ValueError('conductor must be above substrate and within stack')
        rects.append((x0, x1, z0, z1, i))
    for layer, x0, x1 in planes:
        if layer not in stack.cond or not all(math.isfinite(v) for v in (x0,x1)) or x1<=x0:
            raise ValueError('unknown plane or invalid section width')
        z0, z1, _ = stack.cond[layer]
        if not all(math.isfinite(v) for v in (z0,z1)) or not 0<z0<z1<=stack.ztop:
            raise ValueError('plane must be above substrate and within stack')
        rects.append((x0, x1, z0, z1, -1))
    for i,a in enumerate(rects):
        for b in rects[i+1:]:
            if max(a[0],b[0])<=min(a[1],b[1]) and max(a[2],b[2])<=min(a[3],b[3]):
                raise ValueError('touching or overlapping conductors are unsupported')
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
    if nx*nz>max_nodes:
        raise ValueError('field-solver mesh exceeds node budget')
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
    charge = np.zeros((nw, nw))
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
