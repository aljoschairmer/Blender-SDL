"""Prepare the V2 decal work dir for the sticker pipeline (stickers.py, sticker_set.py, wrap.py, sticker_sheet.py).

* liv/geo/PRES_0x_*.npz : V2 print meshes (mm) with V, TV, UV (livery projection), MI, mats. Materials follow
  render_livery.py: hull/fin sides (|ny| > 0.5, outer faces only), nacelle sides, float sides; port = -y = "0".
* liv/*.png             : V2 livery textures (copied).
* liv/windows.json      : glazing patches and the black bow strip (one patch per side, up to the centreline). Each glazed area per side is cut from the 3D surface (the windshield runs
  over the roof up to the centreline, so a side projection is not enough), flattened (LSCM + ARAP), and its outline
  (livery.glazing, as 3D points on the hull sections) is transferred into the flat patch.

python3 geo_v2.py <v2_stl_dir> <v2_livery_dir> <work_dir>
"""
import sys, os, json, shutil, numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
sys.argv += [''] * (4 - len(sys.argv))
from stickers import lscm, arap, distortion
import geom as G, livery as LV
from shapely.geometry import Polygon, mapping

S = 1000 / 72; SU, CU, SV, CV = LV.SU, LV.CU, LV.SV, LV.CV
NAMES = {'01_Fuselage': 'PRES_01_Fuselage', '02_Wing_Left': 'PRES_02_Wing_Left', '03_Wing_Right': 'PRES_03_Wing_Right'}

def outer_faces(m):
    """faces from which a ray leaves the part (excludes the hull cavity walls). Tried along the normal and, if that
    is blocked, along the normal levelled and tilted up: just above the tailplane the fin sides face slightly down,
    so their normal ray hit the tailplane and those faces were dropped (ragged, short upper fin sticker).
    Only for the solid fin/tailplane region, so hull cavity walls can never pass."""
    c, n = m.triangles_center, m.face_normals
    out = ~m.ray.intersects_any(c + n * 0.02, n)
    for dz in (0.0, 0.35):
        k = np.nonzero(~out & (c[:, 0] > 85) & (c[:, 2] > 26))[0]      # fin / tailplane only (solid; no cavity there)
        if not len(k): break
        d = n[k].copy(); d[:, 2] = dz; L = np.linalg.norm(d, axis=1); ok = L > 0.3
        k, d = k[ok], d[ok] / L[ok, None]
        out[k] = ~m.ray.intersects_any(c[k] + d * 0.02, d)
    return out

def classify(m, part):
    c, n = m.triangles_center, m.face_normals; out = outer_faces(m)
    side = np.where(n[:, 1] < 0, '0', '1')
    mats = ['Paint_White', 'hull0', 'fin0', 'engine0', 'hull1', 'fin1', 'engine1', 'float0', 'float1']
    lab = np.array(['Paint_White'] * len(c), dtype=object)
    if part == 'fus':
        eng = (c[:, 2] > 27.5) & (c[:, 0] > 38) & (c[:, 0] < 70) & (np.abs(n[:, 1]) > 0.2)
        stab = (c[:, 0] > 85) & (c[:, 2] > 26) & (np.abs(c[:, 1]) > 2.5)
        hullside = (np.abs(n[:, 1]) > 0.5) & ~eng & ~stab & ~((c[:, 2] > 27.5) & (c[:, 0] > 38) & (c[:, 0] < 70))
        fin = c[:, 0] > 75
        for s in '01':
            k = out & (side == s)
            lab[k & eng] = 'engine' + s; lab[k & hullside & ~fin] = 'hull' + s; lab[k & hullside & fin] = 'fin' + s
    else:
        for s in '01':
            near = np.abs(np.abs(c[:, 1]) - 3.62 * S) < 4.0                     # float station only
            lab[out & near & (side == s) & (np.abs(n[:, 1]) > 0.2) & (c[:, 2] < 16.5)] = 'float' + s
    return np.array([mats.index(x) for x in lab]), mats

def surf_pt(x, z, side):
    """point on the V2 hull section (metres) at (x, z); above the section top -> top centreline."""
    sec = G.section(x, aft=x > G.X_STEP)[:, 1:]; half = sec[: (len(sec) + 2) // 2]
    zs, ys = half[:, 1], half[:, 0]; ztop = zs.max()
    if z >= ztop: return np.array([x, 0.0, ztop])
    i = np.where((zs[:-1] - z) * (zs[1:] - z) <= 0)[0]; i = i[-1] if len(i) else len(zs) - 2   # upper crossing (side, not bottom)
    f = (z - zs[i]) / (zs[i + 1] - zs[i] + 1e-12); y = ys[i] + f * (ys[i + 1] - ys[i])
    return np.array([x, side * max(y, 0.0), z])

def windows(m, out_path):
    glass = LV.glazing(1.0)                                    # metres, xz
    c, n = m.triangles_center, m.face_normals; vis = outer_faces(m)
    res = []
    for poly in glass.geoms:
        b = poly.bounds; kind = 'windshield' if b[0] < 2.36 else ('side window' if b[0] < 3.15 else 'aft window')
        ring = np.array(poly.exterior.coords)
        seg = np.linalg.norm(np.diff(ring, axis=0), axis=1); t = np.arange(0, seg.sum(), 0.004)
        ring = np.c_[np.interp(t, np.r_[0, np.cumsum(seg)], ring[:, 0]), np.interp(t, np.r_[0, np.cumsum(seg)], ring[:, 1])]
        for side, sg in (('L', -1), ('R', 1)):
            P3 = np.array([surf_pt(x, z, sg) for x, z in ring]) * S
            if kind == 'windshield':                           # keep 0.45 mm off the centreline: the raised centre bar is 0.6 mm wide
                top = np.abs(P3[:, 1]) < 0.45; P3[top, 1] = sg * 0.45
            lo, hi = P3.min(0) - 1.0, P3.max(0) + 1.0
            sel = vis & (c[:, 1] * sg > 0.05) & np.all((c > lo) & (c < hi), axis=1) & (n[:, 1] * sg > -0.2)
            sub = m.submesh([np.nonzero(sel)[0]], append=True)
            # the engraved outline groove separates inside from outside (its walls are not 'outer' faces):
            # keep the component the glazing outline lies on
            comps = sub.split(only_watertight=False)
            sub = min(comps, key=lambda q: trimesh.proximity.closest_point(q, P3)[1].mean())
            Pk, Tl = sub.vertices, sub.faces
            F, _ = lscm(Pk, Tl); F = arap(Pk, Tl, F); st = distortion(Pk, Tl, F)
            mn = sub.area_faces @ sub.face_normals; mn /= np.linalg.norm(mn)
            up = np.array([0, 0, 1.]) - mn * mn[2]; up /= np.linalg.norm(up); right = np.cross(up, mn)
            view = np.c_[Pk @ right, Pk @ up]
            Fc = F - F.mean(0); Vc = view - view.mean(0); U_, _, Vt = np.linalg.svd(Fc.T @ Vc); R = U_ @ Vt
            if np.linalg.det(R) < 0: U_[:, -1] *= -1; R = U_ @ Vt
            Fo = Fc @ R + view.mean(0)
            q, _, ti = trimesh.proximity.closest_point(sub, P3)
            bc = trimesh.triangles.points_to_barycentric(sub.triangles[ti], q)
            flat = (Fo[Tl[ti]] * bc[:, :, None]).sum(1)
            win = Polygon(flat).buffer(0).buffer(-0.1, join_style=2).buffer(0.1, join_style=2)   # drop slivers < 0.2 mm (centreline collapse)
            win = max(getattr(win, 'geoms', [win]), key=lambda g: g.area)
            bb = win.bounds; a3 = sub.area
            print(f"{kind:12s} {side} tris {len(Tl):5d} size {bb[2]-bb[0]:5.2f} x {bb[3]-bb[1]:5.2f} mm  sticker {win.area:6.2f} mm2 "
                  f"patch 3D {a3:6.2f}  stretch med {st['med']*100:.2f}% p95 {st['p95']*100:.2f}% max {st['max']*100:.1f}% flips {st['flip']}")
            res.append(dict(kind=kind, side=side, win=mapping(win), strain_med=st['med'], strain_p95=st['p95'], strain_max=st['max'],
                            flips=st['flip'], anchor3d=Pk.mean(0).tolist(), fo=Fo.round(5).tolist(), p3=Pk.round(5).tolist(), tri=Tl.tolist()))
    res += bow_strip(m)
    json.dump(res, open(out_path, 'w'))

def bow_strip(m):
    """black bow strip (geom.bow_strip_mask): one sticker per side, up to the centreline; the whole flattened patch is ink."""
    from shapely.ops import unary_union
    c, n = m.triangles_center, m.face_normals; vis = outer_faces(m); res = []
    B = G.BOW_STRIP; hw = np.interp(c[:, 0], np.array(B['x']) * S, np.array(B['hw']) * S)
    near = vis & (c[:, 0] < (B['x_end'] + 0.05) * S) & (np.abs(c[:, 1]) < hw + 0.05 * S) & (c[:, 2] > (B['cap_z'][0] - 0.05) * S)
    for side, sg in (('L', -1), ('R', 1)):
        sub = m.submesh([np.nonzero(near)[0]], append=True)
        sub = trimesh.intersections.slice_mesh_plane(sub, np.array([0, sg, 0.0]), np.zeros(3), cap=False)   # centreline
        for o, nr in G.bow_strip_planes(S):              # exact outline: cut along each plane, keep both sides
            parts = [trimesh.intersections.slice_mesh_plane(sub, k * nr, o, cap=False) for k in (1, -1)]
            sub = trimesh.util.concatenate([q for q in parts if len(q.faces)])
            sub.merge_vertices(digits_vertex=5)
        sub.update_faces(sub.nondegenerate_faces(height=1e-5))
        sub = sub.submesh([np.nonzero(G.bow_strip_mask(sub.triangles_center, sub.face_normals, S))[0]], append=True)
        sub = max(sub.split(only_watertight=False), key=lambda q: q.area)
        Pk, Tl = sub.vertices, sub.faces
        F, _ = lscm(Pk, Tl); F = arap(Pk, Tl, F); st = distortion(Pk, Tl, F)
        view = np.c_[Pk[:, 0], -Pk[:, 1] * sg]                                # top view, x along the strip
        Fc = F - F.mean(0); Vc = view - view.mean(0); U_, _, Vt = np.linalg.svd(Fc.T @ Vc); R = U_ @ Vt
        if np.linalg.det(R) < 0: U_[:, -1] *= -1; R = U_ @ Vt
        Fo = Fc @ R + view.mean(0)
        ink = unary_union([Polygon(Fo[t]) for t in Tl]).buffer(0.01).buffer(-0.01)
        ink = max(getattr(ink, 'geoms', [ink]), key=lambda g: g.area).simplify(0.01)
        bb = ink.bounds
        print(f"bow strip    {side} tris {len(Tl):5d} size {bb[2]-bb[0]:5.2f} x {bb[3]-bb[1]:5.2f} mm  sticker {ink.area:6.2f} mm2 "
              f"stretch med {st['med']*100:.2f}% p95 {st['p95']*100:.2f}% max {st['max']*100:.1f}% flips {st['flip']}")
        res.append(dict(kind='bow strip', side=side, win=mapping(ink), strain_med=st['med'], strain_p95=st['p95'], strain_max=st['max'],
                        flips=st['flip'], anchor3d=Pk.mean(0).tolist(), fo=Fo.round(5).tolist(), p3=Pk.round(5).tolist(), tri=Tl.tolist()))
    return res

def main(stl, liv, work):
    os.makedirs(os.path.join(work, 'liv', 'geo'), exist_ok=True)
    for f in os.listdir(liv):
        if f.endswith('.png'): shutil.copy(os.path.join(liv, f), os.path.join(work, 'liv', f))
    for k, nm in NAMES.items():
        m = trimesh.load(os.path.join(stl, 'N8421B_V2_%s.stl' % k))
        MI, mats = classify(m, 'fus' if k == '01_Fuselage' else 'wing')
        V, TV = m.vertices, m.faces; P = V[TV]
        UV = np.stack([SU * P[..., 0] + CU, SV * P[..., 2] + CV], -1)
        np.savez(os.path.join(work, 'liv', 'geo', nm + '.npz'), V=V, TV=TV, UV=UV, MI=MI, mats=np.array(mats))
        print(nm, {mm: int((MI == i).sum()) for i, mm in enumerate(mats)})
        if k == '01_Fuselage': windows(m, os.path.join(work, 'liv', 'windows.json'))

if __name__ == '__main__':
    main(*sys.argv[1:4])
