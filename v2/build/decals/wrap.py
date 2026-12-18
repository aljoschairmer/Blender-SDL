"""Map the flat sticker shapes (as cut) back onto the 3D surface -> decal meshes per material."""
import sys, numpy as np, shapely
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sticker_set import build
from shapely import affinity
OUT = sys.argv[1]
LIFT = {'film': 0.02, 'navy': 0.035, 'blue': 0.035, 'win': 0.035, 'black': 0.035}
acc = {k: ([], []) for k in LIFT}; report = []
for o in build():
    s = o['src']; fo = np.array(s['fo']); p3 = np.array(s['p3']); tri = np.array(s['tri'])
    tp = shapely.polygons(fo[tri]); A3 = p3[tri]
    nrm = np.cross(A3[:, 1] - A3[:, 0], A3[:, 2] - A3[:, 0]); nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-15
    sh = lambda g: affinity.translate(g, o['off'][0], o['off'][1])
    ink = sh(o['ink']); layers = {k: sh(v) for k, v in o['layers'].items()}
    layers['film'] = sh(o['cut']).difference(ink)
    tree = shapely.STRtree(tp)
    for k, g in layers.items():
        if g.is_empty: continue
        cand = tree.query(g, predicate='intersects')
        inter = shapely.intersection(tp[cand], g)
        mapped = 0.0
        V, F = acc[k]
        for ti, geom in zip(cand, inter):
            for part in shapely.get_parts(geom):
                if part.geom_type != 'Polygon' or part.area < 1e-10: continue
                for t in shapely.get_parts(shapely.constrained_delaunay_triangles(part)):
                    q = np.array(t.exterior.coords)[:3]
                    a, b, c = fo[tri[ti]]
                    M = np.array([[b[0] - a[0], c[0] - a[0]], [b[1] - a[1], c[1] - a[1]]])
                    l = np.linalg.solve(M, (q - a).T).T; bc = np.c_[1 - l.sum(1), l]
                    P = bc @ A3[ti] + nrm[ti] * LIFT[k]
                    n0 = sum(len(v) for v in V)
                    V.append(P); F.append(np.arange(3) + n0)
                    mapped += t.area
        if k != 'film': report.append((o['id'], k, g.area, mapped))
for k, (V, F) in acc.items():
    np.savez(f'{OUT}/decal_{k}.npz', V=np.concatenate(V), F=np.array(F))
    print(k, len(F), 'tris')
tot = sum(r[2] for r in report); mp = sum(r[3] for r in report)
print(f'ink area {tot:.1f} mm2, mapped onto 3D {mp:.1f} mm2 ({100*mp/tot:.2f} %)')
for r in report:
    if r[3] < 0.995 * r[2]: print('  partly unmapped', r[0], r[1], f'{r[3]:.2f}/{r[2]:.2f}')
