"""Build exact-fit flat sticker patterns from the projected livery textures.
For each sticker: colour coverage -> sub-pixel contours (model x,z mm) -> surface triangles under it
-> LSCM flattening (scaled to true 3D area) -> barycentric transfer of contours -> polygons in mm (outside view).
"""
import json, sys, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
from PIL import Image
from scipy import ndimage as ndi
from skimage import measure
from shapely.geometry import Polygon, MultiPolygon, mapping
from shapely.ops import unary_union
from shapely import affinity
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from livery import REG_BOX

S = sys.argv[1]; OUT = sys.argv[2] if len(sys.argv) > 2 else None
PXMM = 30.0
COL = {'white': np.array([240, 240, 232.]), 'navy': np.array([8, 32, 56.]), 'blue': np.array([48, 96, 120.])}

def coverage(img):
    a = img.reshape(-1, 3).astype(float)
    W, N, B = COL['white'], COL['navy'], COL['blue']
    # solve a = W + cn*(N-W) + cb*(B-W) in least squares, clamp
    M = np.stack([N - W, B - W], 1)
    c, *_ = np.linalg.lstsq(M, (a - W).T, rcond=None)
    c = np.clip(c.T, 0, 1).reshape(img.shape[0], img.shape[1], 2)
    return c[..., 0], c[..., 1]

def contours_to_poly(cov, to_xz):
    cs = measure.find_contours(np.pad(cov, 1), 0.5)
    polys = []
    for c in cs:
        if len(c) < 4: continue
        rc = c - 1  # undo pad
        p = Polygon(to_xz(rc))
        if p.is_valid and p.area > 1e-4: polys.append(p)
        elif not p.is_valid:
            p = p.buffer(0)
            if p.area > 1e-4: polys.append(p)
    polys.sort(key=lambda p: -p.area)
    res = Polygon()
    for p in polys: res = res.symmetric_difference(p)
    return res

def lscm(P, T):
    nv, nt = len(P), len(T)
    p0, p1, p2 = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    e1 = p1 - p0; e2 = p2 - p0
    n = np.cross(e1, e2); A2 = np.linalg.norm(n, axis=1); n /= A2[:, None]
    ex = e1 / np.linalg.norm(e1, axis=1)[:, None]; ey = np.cross(n, ex)
    z = np.stack([np.zeros(nt) + 0j, np.linalg.norm(e1, axis=1) + 0j, (e2 * ex).sum(1) + 1j * (e2 * ey).sum(1)], 1)
    W = np.stack([z[:, 2] - z[:, 1], z[:, 0] - z[:, 2], z[:, 1] - z[:, 0]], 1) / np.sqrt(A2)[:, None]
    rows = np.repeat(np.arange(nt), 3); cols = T.ravel(); vals = W.ravel()
    M = sp.csr_matrix((vals, (rows, cols)), shape=(nt, nv))
    # pin two far-apart vertices
    i0 = 0; i1 = np.argmax(np.linalg.norm(P - P[i0], axis=1)); i0 = np.argmax(np.linalg.norm(P - P[i1], axis=1))
    d = np.linalg.norm(P[i1] - P[i0])
    free = np.setdiff1d(np.arange(nv), [i0, i1])
    pinned = np.array([0 + 0j, d + 0j])
    Mf = M[:, free]; Mp = M[:, [i0, i1]]
    b = -(Mp @ pinned)
    Ar, Ai = Mf.real, Mf.imag
    Areal = sp.vstack([sp.hstack([Ar, -Ai]), sp.hstack([Ai, Ar])]).tocsr()
    breal = np.r_[b.real, b.imag]
    AtA = (Areal.T @ Areal).tocsc(); x = spl.spsolve(AtA, Areal.T @ breal)
    U = np.zeros(nv, complex); U[free] = x[:len(free)] + 1j * x[len(free):]; U[[i0, i1]] = pinned
    F = np.c_[U.real, U.imag]
    # scale to true area
    a3 = 0.5 * A2.sum()
    f0, f1, f2 = F[T[:, 0]], F[T[:, 1]], F[T[:, 2]]
    c2 = lambda a, b: a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    a2 = 0.5 * np.abs(c2(f1 - f0, f2 - f0)).sum()
    F *= np.sqrt(a3 / a2)
    # edge strain
    E = np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]
    l3 = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); l2 = np.linalg.norm(F[E[:, 0]] - F[E[:, 1]], axis=1)
    strain = l2 / l3 - 1
    return F, strain


def tri_local(P, T):
    p0, p1, p2 = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    e1 = p1 - p0; e2 = p2 - p0
    n = np.cross(e1, e2); n /= np.linalg.norm(n, axis=1)[:, None]
    ex = e1 / np.linalg.norm(e1, axis=1)[:, None]; ey = np.cross(n, ex)
    L = np.zeros((len(T), 3, 2)); L[:, 1, 0] = np.linalg.norm(e1, axis=1); L[:, 2, 0] = (e2 * ex).sum(1); L[:, 2, 1] = (e2 * ey).sum(1)
    return L

def distortion(P, T, F):
    L = tri_local(P, T); f = F[T]
    A = np.stack([L[:, 1] - L[:, 0], L[:, 2] - L[:, 0]], 2)       # 2x2 local
    B = np.stack([f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]], 2)
    area = 0.5 * np.abs(np.linalg.det(A))
    ok = area > 1e-10
    J = B[ok] @ np.linalg.inv(A[ok])
    s = np.linalg.svd(J, compute_uv=False)
    st = np.maximum(np.abs(s[:, 0] - 1), np.abs(s[:, 1] - 1)); w = area[ok]
    o = np.argsort(st); cw = np.cumsum(w[o]) / w.sum()
    return dict(med=float(st[o][np.searchsorted(cw, 0.5)]), p95=float(st[o][np.searchsorted(cw, 0.95)]), max=float(st.max()),
                flip=int((np.linalg.det(J) < 0).sum()))

def arap(P, T, F, iters=40):
    L = tri_local(P, T); nv = len(P); nt = len(T)
    def cot(a, b, c):
        u = a - c; v = b - c
        return (u * v).sum(1) / (np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]) + 1e-12)
    E = [(0, 1, 2), (1, 2, 0), (2, 0, 1)]
    W = np.stack([np.clip(cot(L[:, i], L[:, j], L[:, k]), 1e-3, 1e3) / 2 for i, j, k in E], 1)
    rows = []; cols = []; vals = []
    for e, (i, j, k) in enumerate(E):
        a = T[:, i]; b = T[:, j]; w = W[:, e]
        rows += [a, b, a, b]; cols += [a, b, b, a]; vals += [w, w, -w, -w]
    Lap = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(nv, nv)).tolil()
    Lap[0, :] = 0; Lap[0, 0] = 1
    solve = spl.factorized(Lap.tocsc())
    U = F.copy()
    for _ in range(iters):
        f = U[T]
        C = np.zeros((nt, 2, 2))
        for e, (i, j, k) in enumerate(E):
            du = f[:, i] - f[:, j]; dx = L[:, i] - L[:, j]
            C += W[:, e][:, None, None] * du[:, :, None] * dx[:, None, :]
        Us, _, Vt = np.linalg.svd(C); R = Us @ Vt
        bad = np.linalg.det(R) < 0
        Us[bad, :, 1] *= -1; R = Us @ Vt
        b = np.zeros((nv, 2))
        for e, (i, j, k) in enumerate(E):
            dx = L[:, i] - L[:, j]; r = W[:, e][:, None] * np.einsum('tab,tb->ta', R, dx)
            np.add.at(b, T[:, i], r); np.add.at(b, T[:, j], -r)
        b[0] = U[0]
        U = np.c_[solve(b[:, 0]), solve(b[:, 1])]
    return U

def locate(Q, X2, T):
    """barycentric location of query pts Q in 2D triangles (X2 coords). returns tri idx (-1) and bary."""
    tri = X2[T]  # nt,3,2
    lo = tri.min(1); hi = tri.max(1)
    cell = 0.5
    from collections import defaultdict
    grid = defaultdict(list)
    for t in range(len(T)):
        for gx in range(int(np.floor(lo[t, 0] / cell)), int(np.floor(hi[t, 0] / cell)) + 1):
            for gz in range(int(np.floor(lo[t, 1] / cell)), int(np.floor(hi[t, 1] / cell)) + 1):
                grid[(gx, gz)].append(t)
    out_t = np.full(len(Q), -1); out_b = np.zeros((len(Q), 3))
    for k, q in enumerate(Q):
        best = None; bestv = -1e9
        for t in grid.get((int(np.floor(q[0] / cell)), int(np.floor(q[1] / cell))), []):
            a, b, c = tri[t]
            v0, v1, v2 = b - a, c - a, q - a
            den = v0[0] * v1[1] - v1[0] * v0[1]
            if abs(den) < 1e-14: continue
            l1 = (v2[0] * v1[1] - v1[0] * v2[1]) / den; l2 = (v0[0] * v2[1] - v2[0] * v0[1]) / den; l0 = 1 - l1 - l2
            m = min(l0, l1, l2)
            if m > bestv: bestv = m; best = (t, (l0, l1, l2))
        if best is not None and bestv > -0.05:
            out_t[k] = best[0]; out_b[k] = best[1]
    return out_t, out_b

def run():
    geo = {o: np.load(f"{S}/liv/geo/{o}.npz") for o in ['PRES_01_Fuselage', 'PRES_02_Wing_Left', 'PRES_03_Wing_Right']}
    jobs = [  # texture, object, materials, side
        ('body0', 'PRES_01_Fuselage', ['hull0', 'fin0'], 'L'), ('body1', 'PRES_01_Fuselage', ['hull1', 'fin1'], 'R'),
        ('engine0', 'PRES_01_Fuselage', ['engine0'], 'L'), ('engine1', 'PRES_01_Fuselage', ['engine1'], 'R'),
        ('float0', 'PRES_02_Wing_Left', ['float0'], 'L'), ('float1', 'PRES_03_Wing_Right', ['float1'], 'R')]
    stickers = []
    for tex, on, mats, side in jobs:
        d = geo[on]; V, TV, UV, MI, ml = d['V'], d['TV'], d['UV'], d['MI'], list(d['mats'])
        sel = np.isin(MI, [ml.index(m) for m in mats])
        Pc = V[TV[sel]].reshape(-1, 3); Uc = UV[sel].reshape(-1, 2)
        X, *_ = np.linalg.lstsq(np.c_[Pc, np.ones(len(Pc))], Uc, rcond=None)
        su, cu = X[0, 0], X[3, 0]; sv, cv = X[2, 1], X[3, 1]
        img = np.array(Image.open(f"{S}/liv/{tex}.png").convert('RGB'))
        H, Wd = img.shape[:2]
        def to_xz(rc, H=H, Wd=Wd, su=su, cu=cu, sv=sv, cv=cv):
            u = (rc[:, 1] + 0.5) / Wd; v = 1 - (rc[:, 0] + 0.5) / H
            return np.c_[(u - cu) / su, (v - cv) / sv]
        cn, cb = coverage(img)
        ink = (cn + cb) > 0.5
        lab, n = ndi.label(ndi.binary_dilation(ink, iterations=6))
        objs = ndi.find_objects(lab)
        # group: small components (letters) merged together; everything else separate
        sizes = [((s[1].stop - s[1].start) / PXMM, (s[0].stop - s[0].start) / PXMM) for s in objs]
        # V2: every ink island inside the registration box (livery.REG_BOX) is one group -> one registration sticker
        rb = np.array(REG_BOX) * 1000.0 / 72.0
        groups = {}
        for i, (w, h) in enumerate(sizes):
            o = objs[i]; cx, cz = to_xz(np.array([[(o[0].start + o[0].stop) / 2, (o[1].start + o[1].stop) / 2]]))[0]
            in_reg = tex.startswith('body') and rb[0] < cx < rb[2] and rb[1] < cz < rb[3] and h < 6
            key = 'letters' if (in_reg or (w < 10 and h < 6 and tex.startswith('body'))) else f'c{i}'
            groups.setdefault(key, []).append(i + 1)
        if tex.startswith('engine') or tex.startswith('float'):
            groups = {'all': list(range(1, n + 1))}
        # triangles of this side facing outward
        T3 = TV[sel]; P3 = V[T3]
        nrm = np.cross(P3[:, 1] - P3[:, 0], P3[:, 2] - P3[:, 0]); nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-15
        ysign = np.sign(np.median(P3[:, :, 1]))
        area3 = 0.5 * np.linalg.norm(np.cross(P3[:, 1] - P3[:, 0], P3[:, 2] - P3[:, 0]), axis=1)
        face = (nrm[:, 1] * ysign > 0.25) & (area3 > 1e-6)
        import trimesh
        parts = [trimesh.Trimesh(g['V'], g['TV'], process=False) for g in geo.values()]
        full = trimesh.util.concatenate(parts)
        cen = P3.mean(1); org = cen + nrm * 0.02
        idx = np.nonzero(face)[0]
        dirs = np.zeros((len(idx), 3)); dirs[:, 1] = ysign
        # V2: only nearby geometry blocks a sticker (wing root, wheel); the far wing float 40 mm out does not
        loc, ri, _ = full.ray.intersects_location(org[idx], dirs, multiple_hits=False)
        hit = np.zeros(len(idx), bool); hit[ri[np.linalg.norm(loc - org[idx][ri], axis=1) < 6.0]] = True
        face[idx[hit]] = False
        print(tex, 'facing', len(idx), 'occluded', int(hit.sum()))
        for gname, ids in groups.items():
            m = np.isin(lab, ids) & ink
            rr, cc = np.nonzero(m)
            xz = to_xz(np.c_[rr, cc]); lo = xz.min(0) - 1.0; hi = xz.max(0) + 1.0
            # select facing triangles whose xz bbox overlaps
            txz = P3[:, :, [0, 2]]
            inb = face & (txz.max(1)[:, 0] > lo[0]) & (txz.min(1)[:, 0] < hi[0]) & (txz.max(1)[:, 1] > lo[1]) & (txz.min(1)[:, 1] < hi[1])
            Tsel = T3[inb]
            uv_ids, Tloc = np.unique(Tsel, return_inverse=True); Tloc = Tloc.reshape(-1, 3)
            P = V[uv_ids]
            # keep largest connected component(s) containing ink: use all components, flatten each separately
            Ed = np.sort(np.r_[Tloc[:, [0, 1]], Tloc[:, [1, 2]], Tloc[:, [2, 0]]], 1)
            ue, einv = np.unique(Ed, axis=0, return_inverse=True); einv = einv.ravel()
            tid = np.tile(np.arange(len(Tloc)), 3)
            A = sp.coo_matrix((np.ones(len(tid)), (tid, einv)), shape=(len(Tloc), len(ue))).tocsr()
            ncomp, tcomp = sp.csgraph.connected_components((A @ A.T).tocsr())
            cov_n = np.where(np.isin(lab, ids), cn, 0); cov_b = np.where(np.isin(lab, ids), cb, 0)
            pn = contours_to_poly(cov_n, to_xz); pb = contours_to_poly(cov_b, to_xz)
            pieces = []
            for ci in range(ncomp):
                tmask = tcomp == ci
                if tmask.sum() < 20: continue
                Tc = Tloc[tmask]; vid, Tcl = np.unique(Tc, return_inverse=True); Tcl = Tcl.reshape(-1, 3)
                Pc_ = P[vid]
                region = unary_union([Polygon(Pc_[t][:, [0, 2]]).buffer(0) for t in Tcl])
                if region.intersection(unary_union([pn, pb])).area < 0.05: continue
                F, _ = lscm(Pc_, Tcl)
                if not np.isfinite(F).all(): print('  skip comp (lscm nan)', len(Tcl)); continue
                F = arap(Pc_, Tcl, F); strain = distortion(Pc_, Tcl, F)
                X2 = Pc_[:, [0, 2]]
                # orient: rotation-only fit of F to outside view coords
                view = np.c_[X2[:, 0] * (1 if side == 'L' else -1), X2[:, 1]]
                Fc = F - F.mean(0); Vc = view - view.mean(0)
                Hm = Fc.T @ Vc; Uu, _, Vt = np.linalg.svd(Hm); R = (Uu @ Vt)
                if np.linalg.det(R) < 0: Uu[:, -1] *= -1; R = Uu @ Vt
                Fo = Fc @ R + view.mean(0)
                def xfer(poly):
                    if poly.is_empty: return poly, 0
                    geoms = list(poly.geoms) if isinstance(poly, MultiPolygon) else [poly]
                    outp = []; miss = 0
                    clipped = []
                    for g in geoms:
                        g2 = g.intersection(region)
                        clipped += list(g2.geoms) if hasattr(g2, 'geoms') else [g2]
                    for g in clipped:
                        if g.is_empty or g.geom_type != 'Polygon': continue
                        rings = [np.array(g.exterior.coords)] + [np.array(r.coords) for r in g.interiors]
                        new = []
                        for r in rings:
                            ti, bc = locate(r, X2, Tcl)
                            miss += (ti < 0).sum(); ok = ti >= 0
                            q = (Fo[Tcl[ti[ok]]] * bc[ok][:, :, None]).sum(1)
                            new.append(q)
                        if len(new[0]) >= 3:
                            pg = Polygon(new[0], [h for h in new[1:] if len(h) >= 3]).buffer(0)
                            outp.append(pg)
                    return unary_union(outp), miss
                fn, mn = xfer(pn); fb, mb = xfer(pb)
                ink_flat = unary_union([fn, fb])
                if ink_flat.area < 0.05: continue
                pieces.append(dict(navy=fn, blue=fb, strain=strain, miss=int(mn + mb), ntri=len(Tcl),
                                   anchor3d=Pc_.mean(0).tolist(), fo=Fo.round(5).tolist(), p3=Pc_.round(5).tolist(), tri=Tcl.tolist()))
            for k, pc in enumerate(pieces):
                s = pc['strain']
                stickers.append(dict(tex=tex, side=side, group=gname, piece=k, ntri=pc['ntri'], miss=pc['miss'],
                                     strain_med=s['med'], strain_p95=s['p95'], strain_max=s['max'], flips=s['flip'],
                                     navy=mapping(pc['navy']), blue=mapping(pc['blue']), anchor3d=pc['anchor3d'], fo=pc['fo'], p3=pc['p3'], tri=pc['tri']))
                b = unary_union([pc['navy'], pc['blue']]).bounds
                print(f"{tex:8s} {side} {gname:8s} p{k} tris {pc['ntri']:5d} size {b[2]-b[0]:6.2f} x {b[3]-b[1]:5.2f} mm  "
                      f"stretch med {s['med']*100:.2f}% p95 {s['p95']*100:.2f}% max {s['max']*100:.1f}% flips {s['flip']} unmapped {pc['miss']}")
    json.dump(stickers, open(OUT, 'w'))

if __name__ == "__main__": run()
