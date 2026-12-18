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

def rcorner_poly(x0, x1, z0, z1, r, n=7):
    """rounded rectangle with per-corner radii r = (top-aft, top-front, bottom-front, bottom-aft)."""
    pts = []
    for (cx, cz, a0), rr in zip(((x1, z1, 0), (x0, z1, 90), (x0, z0, 180), (x1, z0, 270)), r):
        sx, sz = (-1 if cx == x1 else 1), (-1 if cz == z1 else 1)
        for a in np.radians(np.linspace(a0, a0 + 90, n)):
            pts.append((cx + sx * rr + rr * np.cos(a), cz + sz * rr + rr * np.sin(a)))
    return np.array(pts + [pts[0]])

def SIDEWIN(inset=0.0):
    """main cabin side window, traced on the N8421B photo back-projected onto the hull side: aft edge x 3.08,
    sill z 0.94, top z 1.272 at the front falling to 1.252 at the aft edge (parallel to the roof), corner radius
    ~0.055. Front edge hidden on the photo (person): x 2.38 from N1402C / N218L."""
    x0, x1, z0, z1 = 2.38 + inset, 3.08 - inset, 0.94 + inset, 1.272 - inset
    p = rcorner_poly(x0, x1, z0, z1, (0.055 - inset / 2,) * 4)
    zm = (z0 + z1) / 2
    p[:, 1] -= np.where(p[:, 1] > zm, (p[:, 0] - 2.38) / 0.70 * 0.020, 0.0)
    return p

# small aft cabin window, ahead of the wing root, D-shaped: long straight front edge, vertical and so parallel to the
# aft edge of the side window (both x = const); top edge with the side window's top slope (-0.020 per 0.70 m);
# rounded corners (0.034 m), vertical aft edge, straight bottom edge rising aft from the low front corner. Size and place from the
# N8421B photo (outline back-projected onto the hull, then compared with a render through the same camera: front
# edge x 3.229, 0.149 m behind the side window); x 3.229-3.412, z 1.019-1.238; no bevel at the top aft corner (photo). Right side assumed symmetric
# (NOT VERIFIED).
def _aftwin_pts():
    from shapely.geometry import Polygon
    k = -0.020 / 0.70                                            # side-window top slope
    xf, xr, zt = 3.229, 3.412, 1.238
    core = Polygon([(xf, 1.019), (xf, zt), (xr, zt + k * (xr - xf)), (xr, 1.108), (3.282, 1.019)])
    g = core.buffer(-0.034, join_style=1).buffer(0.034, join_style=1)            # 0.034 m corner radius
    return [tuple(np.round(q, 4)) for q in np.array(g.exterior.coords)[:-1]]
AFTWIN_PTS = _aftwin_pts()

def AFTWIN(inset=0.0):
    p = np.array(AFTWIN_PTS + AFTWIN_PTS[:1])
    if inset:
        from shapely.geometry import Polygon
        p = np.array(Polygon(p).buffer(-inset).exterior.coords)
    return p

def hull_cutters(hull):
    C = []
    hatch = [(1.518, 1.029), (1.597, 0.942), (1.703, 0.847), (1.809, 0.800), (2.076, 0.781), (2.330, 0.776),
             (2.344, 0.80), (2.346, 1.069), (2.348, 1.269), (2.340, 1.40)]
    door = rrect(2.375, 3.18, 0.775, 1.31, 0.06)
    # windshield / hatch glazing, side and aft windows: flush with the skin, no engraved outline and no raised
    # frame around the glass (owner's request; the photo shows none). `hatch` is kept for reference only.
    C.append(groove(hull, on_hull_side(resample(door), 1), closed=True))        # cargo door: starboard (+y) only
    # nose gear door (closed, flight pose): outline on the vee bottom. The door is the large plate seen under the
    # bow with the gear down (N8421B, N1404Y photos); plan size 1.15 x 0.40 m NOT VERIFIED
    C.append(groove(hull, proj_up(hull, resample(rrect(0.35, 1.50, -0.20, 0.20, 0.10), 0.01)), closed=True))
    # cowl parting lines on the nacelle are cut in nacelle_grooves()
    return C

# ---------------------------------------------------------------- raised details (frames, strips)
RW, RH = 0.024, 0.010          # canopy frame rib: 0.33 mm wide, 0.14 mm proud at 1:72

def rib(mesh, pts, w=RW, h=RH, sink=0.02, normals=None):
    """raised band along surface polyline pts; its inside half is buried `sink` below the skin."""
    pts = np.asarray(pts, float)
    q, _, tri = trimesh.proximity.closest_point(mesh, pts)
    pts = q; nrm = mesh.face_normals[tri] if normals is None else np.asarray(normals, float)
    if normals is None:                                   # smooth the facet normals along the path
        k = np.ones(5) / 5; nrm = np.c_[[np.convolve(np.pad(nrm[:, i], 2, mode='edge'), k, 'valid') for i in range(3)]].T
        nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    tan = np.gradient(pts, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None] + 1e-12
    secs = []
    for p, n, t in zip(pts, nrm, tan):
        b = np.cross(n, t); b /= np.linalg.norm(b) + 1e-12
        o, i = p + n * h, p - n * sink
        secs.append(np.array([o + b * w / 2, o - b * w / 2, i - b * w / 2, i + b * w / 2]))
    return G.loft(secs)

HATCH = [(1.518, 1.029), (1.597, 0.942), (1.703, 0.847), (1.809, 0.800), (2.076, 0.781), (2.330, 0.776),
         (2.344, 0.80), (2.346, 1.069), (2.348, 1.269), (2.340, 1.40)]
BAR_W = 0.043                  # centre bar between the two gull-wing hatches: 0.6 mm wide at 1:72

def glass_outline():
    """hatch glazing in side view (x, z), identical to livery.glazing(): 0.03 m inside the hatch outline
    and above a frame line at z 0.86."""
    from shapely.geometry import Polygon, box
    return Polygon(HATCH + [(2.34, 2.0), (1.40, 2.0)]).buffer(-0.03, join_style=2).intersection(box(0, 0.86, 9, 9))

def canopy_ribs(hull, frame=False):
    """centre bar on the top between the two hatches; with frame=True also the raised frame around the hatch
    glazing (both sides) -- off: the glass sits flush, no line around it (owner's request)."""
    C = []
    if not frame:
        xs = np.arange(1.525, 2.345, 0.008)
        top = np.c_[xs, np.zeros_like(xs), G.top_c(xs)]
        return [rib(hull, top, w=BAR_W, h=0.013, normals=np.tile([0, 0, 1.0], (len(xs), 1)))]
    ring = np.array(glass_outline().buffer(RW / 2 + 0.002, join_style=2).exterior.coords)
    ring = resample(ring, 0.008)
    keep = ring[:, 1] < G.top_c(ring[:, 0]) - 0.006
    i0 = np.argmin(keep);  ring, keep = np.roll(ring, -i0, 0), np.roll(keep, -i0)   # start inside the dropped top part
    run = ring[keep]
    for side in (1, -1):
        P = on_hull_side(run, side)
        a = P[0] * [1, 0, 0] + [0, 0, float(G.top_c(P[0, 0]))]; b = P[-1] * [1, 0, 0] + [0, 0, float(G.top_c(P[-1, 0]))]
        a[1] = side * BAR_W / 2; b[1] = side * BAR_W / 2                           # close onto the centre bar
        ea = np.linspace(a, P[0], 12)[:-1]; eb = np.linspace(P[-1], b, 12)[1:]
        C.append(rib(hull, np.r_[ea, P, eb]))
    xs = np.arange(1.525, 2.345, 0.008)
    top = np.c_[xs, np.zeros_like(xs), G.top_c(xs)]
    C.append(rib(hull, top, w=BAR_W, h=0.013, normals=np.tile([0, 0, 1.0], (len(xs), 1))))
    return C

def keel_strip():
    """forebody keel strip, bow to step: 0.5 mm wide, 0.14 mm proud (typical; NOT VERIFIED for N8421B)."""
    xs = np.arange(0.20, G.X_STEP - 0.03, 0.01); zk = G.keel_fore(xs); dz = np.gradient(zk, xs)
    n = np.c_[dz, np.zeros_like(xs), -np.ones_like(xs)]; n /= np.linalg.norm(n, axis=1)[:, None]
    P = np.c_[xs, np.zeros_like(xs), zk]
    tan = np.gradient(P, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]
    secs = []
    for p, nn, t in zip(P, n, tan):
        b = np.cross(nn, t); b /= np.linalg.norm(b)
        o, i = p + nn * 0.010, p - nn * 0.03
        secs.append(np.array([o + b * 0.0175, o - b * 0.0175, i - b * 0.0175, i + b * 0.0175]))
    return G.loft(secs)

def proj_up(mesh, pxy):
    o = np.c_[pxy, np.full(len(pxy), -2.0)]
    loc, ir, _ = mesh.ray.intersects_location(o, np.tile([0, 0, 1.0], (len(o), 1)), multiple_hits=False)
    res = np.full((len(o), 3), np.nan); res[ir] = loc; return res[~np.isnan(res[:, 0])]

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
        zs = np.arange(0.93, 2.27, 0.02); xs = G.hinge_x(zs)          # rudder hinge line, see geom.hinge_x
        o = np.c_[xs, np.full(len(xs), 2.0 * side), zs]
        loc, ir, _ = fin.ray.intersects_location(o, np.tile([0, -side, 0], (len(o), 1)), multiple_hits=False)
        C.append(groove(fin, loc[np.argsort(ir)]))
    return C

def nacelle_cutters():
    """front air intakes as rounded openings cut straight in along x (clean lips on the curved nose):
    a large upper intake and a lower slot (N8421B photo; sizes NOT VERIFIED); rear: two round outlets
    underneath (AOPA)."""
    import manifold3d as mf
    C = []
    for (w, h, r, zc) in ((0.46, 0.20, 0.07, 2.55), (0.30, 0.08, 0.035, 2.235)):
        rr = rrect(-w / 2, w / 2, -h / 2, h / 2, r, n=8)[:-1]             # (y, z), CCW
        M = mf.Manifold.extrude(mf.CrossSection([rr]), 0.30)               # along local z
        m = G.from_mf(M)
        A = np.array([[0, 0, 1.0, 3.0], [1.0, 0, 0, 0], [0, 1.0, 0, zc], [0, 0, 0, 1]])   # local (y,z,x) -> world
        m.apply_transform(A)
        if m.volume < 0: m.invert()
        C.append(m)
    for y in (0.20, -0.20):
        c = trimesh.creation.cylinder(radius=0.06, height=0.20, sections=24); c.apply_translation([4.42, y, 2.08 - 0.05]); C.append(c)
    return C

def nacelle_grooves(nac):
    """cowl parting lines seen on N1402C (and faintly on N8421B): a vertical joint at x 3.75 and the
    upper/lower split at z 2.28 on each side (positions read from one photo each, NOT VERIFIED)."""
    C = []
    for side in (1, -1):
        zs = np.arange(2.10, 2.70, 0.01)
        o = np.c_[np.full(len(zs), 3.75), np.full(len(zs), side * 2.0), zs]
        loc, ir, _ = nac.ray.intersects_location(o, np.tile([0, -side, 0.0], (len(o), 1)), multiple_hits=False)
        C.append(groove(nac, loc[np.argsort(ir)]))
        xs = np.arange(3.22, 4.72, 0.01)
        o = np.c_[xs, np.full(len(xs), side * 2.0), np.full(len(xs), 2.28)]
        loc, ir, _ = nac.ray.intersects_location(o, np.tile([0, -side, 0.0], (len(o), 1)), multiple_hits=False)
        C.append(groove(nac, loc[np.argsort(ir)]))
    # over the top between the two side joints
    ys = np.arange(-0.48, 0.481, 0.01)
    o = np.c_[np.full(len(ys), 3.75), ys, np.full(len(ys), 4.0)]
    loc, ir, _ = nac.ray.intersects_location(o, np.tile([0, 0, -1.0], (len(o), 1)), multiple_hits=False)
    C.append(groove(nac, loc[np.argsort(ir)]))
    return C

# pylon side window / vent: dark rectangular opening high on each side of the pylon (N8421B photo, where its
# white reveal shows a deep opening). Position/size: the photo back-projected onto the V2 pylon side (+-0.01 m).
# Recess 0.5 mm deep at 1:72 with rounded corners; the floor is dark in the renders, the walls stay white.
VENT = dict(x0=3.975, x1=4.205, z0=1.735, z1=1.965, depth=0.035, r=0.022)   # N8421B photo, back-projected

def pylon_cutters(pylon):
    import manifold3d as mf
    C = []; V = VENT; zc = (V['z0'] + V['z1']) / 2; floor = {}
    L, H = V['x1'] - V['x0'], V['z1'] - V['z0']
    rr = rrect(-L / 2, L / 2, -H / 2, H / 2, V['r'], n=8)[:-1]
    for side in (1, -1):
        P = []
        for x in (V['x0'], V['x1']):
            loc, _, _ = pylon.ray.intersects_location([[x, side * 2.0, zc]], [[0, -side, 0.0]], multiple_hits=False)
            P.append(loc[0, :2])
        P = np.array(P); d = P[1] - P[0]; d /= np.linalg.norm(d)
        n = np.array([-d[1], d[0]]); n *= np.sign(n[1] * side)
        T = 0.3; o = P.mean(0) - n * V['depth']                     # floor centre
        ex = np.array([d[0], d[1], 0.0]); ez = np.array([n[0], n[1], 0.0]); ey = np.cross(ez, ex)   # right-handed frame
        cs = mf.CrossSection([rr])              # CCW; the frame is a proper rotation, so it stays positive
        M = mf.Manifold.extrude(cs, T)
        A = np.eye(4); A[:3, 0], A[:3, 1], A[:3, 2] = ex, ey, ez; A[:3, 3] = [o[0], o[1], zc]
        m = G.from_mf(M); m.apply_transform(A)
        if m.volume < 0: m.invert()
        C.append(m)
        floor[side] = (np.abs(P[:, 1]) - V['depth']).tolist()
    return C, floor

def roof_intake():
    """large round intake in the nose of the roof fairing: dark opening dia. 0.084 m (N8421B photo, rays to the centre
    plane: 0.083 m tall, centre z 1.61) inside a thin rounded white lip (N1404Y side photo); 0.25 m (3.5 mm) deep so it reads dark."""
    R = G.ROOF; d = R['intake_d']; c = trimesh.creation.cylinder(radius=R['intake_r'], height=d + 0.05, sections=48)
    c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    c.apply_translation([R['x0'] - 0.05 + (d + 0.05) / 2, 0, R['zc_v'][0]]); return [c]
