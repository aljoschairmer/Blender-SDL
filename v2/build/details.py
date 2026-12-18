"""V2 surface details: engraved panel lines and recesses (full size, metres).

Engraving at 1:72: groove 0.25 mm wide, 0.15 mm deep -> 0.018 m x 0.011 m full size.
Outlines come from v2/reference/measurements.md (hatch, side windows and cargo
door read from the N1402C and N218L photos); control-surface splits are
typical values, NOT VERIFIED for N8421B.
"""
import numpy as np, trimesh
import geom as G

GW, GD = 0.25e-3 * 72, 0.15e-3 * 72          # groove width / depth, full size

def rrect(x0, x1, z0, z1, r, n=6):
    pts = []
    for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        for a in np.radians(np.linspace(a0, a0 + 90, n)): pts.append((cx + r * np.cos(a), cz + r * np.sin(a)))
    return np.array(pts + [pts[0]])

def resample(poly, step=0.01):
    poly = np.asarray(poly, float); seg = np.linalg.norm(np.diff(poly, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]; t = np.arange(0, s[-1] + 1e-9, step)
    return np.c_[[np.interp(t, s, poly[:, i]) for i in range(poly.shape[1])]].T

def on_hull_side(xz, side=1, aft=False):
    """surface point on the hull section at (x, z), starboard (side=+1, +y) or port (side=-1)."""
    out = []
    for x, z in xz:
        sec = G.section(x, aft=aft and x > G.X_STEP)[:, 1:]
        half = sec[: (len(sec) + 2) // 2]                     # +y half: keel -> top centre, z monotone
        zs, ys = half[:, 1], half[:, 0]
        i = np.where((zs[:-1] - z) * (zs[1:] - z) <= 0)[0]
        i = i[0] if len(i) else len(zs) - 2
        f = (z - zs[i]) / (zs[i + 1] - zs[i] + 1e-12); y = ys[i] + f * (ys[i + 1] - ys[i])
        out.append((x, side * max(y, 0.0), z))
    return np.array(out)

def groove(mesh, pts, w=GW, d=GD, closed=False):
    """cutter tube along surface polyline pts (N,3) of `mesh`."""
    pts = np.asarray(pts, float)
    _, _, tri = trimesh.proximity.closest_point(mesh, pts)
    nrm = mesh.face_normals[tri]
    tan = np.gradient(pts, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None] + 1e-12
    secs = []
    for p, n, t in zip(pts, nrm, tan):
        b = np.cross(n, t); b /= np.linalg.norm(b) + 1e-12
        o, i = p + n * 0.02, p - n * d
        secs.append(np.array([o + b * w / 2, o - b * w / 2, i - b * w / 2, i + b * w / 2]))
    if closed: secs = secs[:-1] + [secs[0]]
    return G.loft(secs)

def hull_cutters(hull):
    C = []
    hatch = [(1.518, 1.029), (1.597, 0.942), (1.703, 0.847), (1.809, 0.800), (2.076, 0.781), (2.330, 0.776),
             (2.344, 0.80), (2.346, 1.069), (2.348, 1.269), (2.340, 1.40)]
    win = rrect(2.38, 3.095, 0.945, 1.295, 0.07)
    door = rrect(2.375, 3.18, 0.775, 1.31, 0.06)
    aftwin = rrect(3.175, 3.35, 0.97, 1.27, 0.04)    # small aft window: N8421B photo (1995) and V1; not on other LA-250s seen
    for side in (1, -1):
        C.append(groove(hull, on_hull_side(resample(hatch), side)))
        C.append(groove(hull, on_hull_side(resample(win), side), closed=True))
        C.append(groove(hull, on_hull_side(resample(aftwin), side), closed=True))
    C.append(groove(hull, on_hull_side(resample(door), 1), closed=True))        # cargo door: starboard (+y) only
    # centre post / hatch split along the top centreline
    xs = np.arange(1.54, 2.34, 0.01); C.append(groove(hull, np.c_[xs, np.zeros_like(xs), G.top_c(xs)]))
    return C

def wing_cutters(panel, side=1, y_in=0.70, y_split=3.90, y_end=5.62):
    """hinge line at 75 % chord plus spanwise ends, engraved on upper and lower skins."""
    C = []
    def chord_pt(y, f):
        le, ch, zle, t = G.wing_station(y); return le + f * ch
    for surf in (1, -1):
        def proj(pxy):
            o = np.c_[pxy[:, 0], side * pxy[:, 1], np.full(len(pxy), 4.0 * surf)]
            loc, ir, _ = panel.ray.intersects_location(o, np.tile([0, 0, -surf], (len(o), 1)), multiple_hits=False)
            res = np.full((len(o), 3), np.nan); res[ir] = loc; return res[~np.isnan(res[:, 0])]
        for a, b in ((y_in, y_split), (y_split, y_end)):
            ys = np.arange(a + 0.02, b - 0.02, 0.02)
            C.append(groove(panel, proj(np.c_[[chord_pt(y, 0.75) for y in ys], ys])))
        for y in (y_in + 0.02, y_split, y_end):
            le, ch, _, _ = G.wing_station(y); xs = np.arange(le + 0.75 * ch, le + 0.995 * ch, 0.01)
            p = proj(np.c_[xs, np.full(len(xs), y)])
            if len(p) > 2: C.append(groove(panel, p))
    return C

def stab_cutters(stab):
    C = []; S = G.STAB; xh = S['le'] + 0.65 * S['chord']
    for surf in (1, -1):
        def proj(pxy):
            o = np.c_[pxy, np.full(len(pxy), 4.0 * surf)]
            loc, ir, _ = stab.ray.intersects_location(o, np.tile([0, 0, -surf], (len(o), 1)), multiple_hits=False)
            res = np.full((len(o), 3), np.nan); res[ir] = loc; return res[~np.isnan(res[:, 0])]
        for s in (1, -1):
            ys = np.arange(0.14, S['half_span'] - 0.02, 0.02)
            C.append(groove(stab, proj(np.c_[np.full(len(ys), xh), s * ys])))
        # port trim tab (single, AOPA 1986): inboard 0.25-0.75 m, 0.10 m chord; port = -y
        xt = S['le'] + S['chord'] - 0.10
        for y in (-0.25, -0.75):
            xs = np.arange(xt, S['le'] + S['chord'] - 0.005, 0.01); C.append(groove(stab, proj(np.c_[xs, np.full(len(xs), y)])))
        ys = -np.arange(0.25, 0.75, 0.02); C.append(groove(stab, proj(np.c_[np.full(len(ys), xt), ys])))
    return C

def fin_cutters(fin):
    C = []
    for side in (1, -1):
        zs = np.arange(0.98, 2.27, 0.02); xs = 7.98 + (8.12 - 7.98) * (zs - 0.95) / (2.28 - 0.95)
        o = np.c_[xs, np.full(len(xs), 2.0 * side), zs]
        loc, ir, _ = fin.ray.intersects_location(o, np.tile([0, -side, 0], (len(o), 1)), multiple_hits=False)
        C.append(groove(fin, loc[np.argsort(ir)]))
    return C

def nacelle_cutters():
    # front: upper rectangular intake and a lower inlet (N8421B photo); rear: two round outlets underneath (AOPA)
    up = trimesh.creation.box(extents=[0.30, 0.50, 0.13]); up.apply_translation([3.11, 0, 2.565])
    lo = trimesh.creation.box(extents=[0.30, 0.26, 0.07]); lo.apply_translation([3.17, 0, 2.235])
    outs = []
    for y in (0.20, -0.20):
        c = trimesh.creation.cylinder(radius=0.06, height=0.20, sections=24); c.apply_translation([4.42, y, 2.08 - 0.05]); outs.append(c)
    return [up, lo] + outs
