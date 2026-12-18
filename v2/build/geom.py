"""Lake LA-250 Renegade N8421B, V2 geometry, built from scratch.

All dimensions are full size in metres, from v2/reference/measurements.md:
x aft from the nose tip, y to starboard (right-handed, as Blender and slicers read the STL), z up from the forebody keel at the step;
canopy base level. Each component is a closed triangle mesh (trimesh). Booleans
use manifold3d, so the results are watertight.
"""
import numpy as np, trimesh, manifold3d as mf
from scipy.interpolate import PchipInterpolator as P
import csv, os

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, '..', 'reference')

# ---------------------------------------------------------------- helpers
def pchip(pts):
    a = np.array(pts, float); f = P(a[:, 0], a[:, 1], extrapolate=True)
    return lambda x: f(np.asarray(x, float))

def to_mf(m):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices, np.float32),
                               tri_verts=np.asarray(m.faces, np.uint32)))

def from_mf(M):
    g = M.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=True)

def union(ms): return from_mf(mf.Manifold.batch_boolean([to_mf(m) for m in ms], mf.OpType.Add))
def diff(a, bs): return from_mf(mf.Manifold.batch_boolean([to_mf(a)] + [to_mf(b) for b in bs], mf.OpType.Subtract))

def loft(sections, cap0=True, cap1=True):
    """sections: list of (N,3) closed loops with equal N and consistent winding."""
    S = np.array(sections); n, N, _ = S.shape
    V = S.reshape(-1, 3); F = []
    for i in range(n - 1):
        for j in range(N):
            a, b = i * N + j, i * N + (j + 1) % N; c, d = a + N, b + N
            F += [[a, b, d], [a, d, c]]
    V = list(V)
    for cap, i, flip in ((cap0, 0, True), (cap1, n - 1, False)):
        if not cap: continue
        c = len(V); V.append(S[i].mean(0))
        for j in range(N):
            a, b = i * N + j, i * N + (j + 1) % N
            F.append([c, b, a] if flip else [c, a, b])
    m = trimesh.Trimesh(np.array(V), np.array(F), process=True)
    trimesh.repair.fix_normals(m)
    if m.volume < 0: m.invert()
    return m

def naca4(code, n=40, closed_te=True, te=0.0):
    """upper surface TE->LE then lower LE->TE; unit chord; returns (2n-1,2) x,z."""
    m, p, t = int(code[0]) / 100, int(code[1]) / 10, int(code[2:]) / 100
    b = np.linspace(0, np.pi, n); x = (1 - np.cos(b)) / 2
    a4 = -0.1036 if closed_te else -0.1015
    yt = 5 * t * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x**2 + 0.2843 * x**3 + a4 * x**4) + te / 2 * x
    if m == 0: yc = np.zeros_like(x); dy = np.zeros_like(x)
    else:
        yc = np.where(x < p, m / p**2 * (2 * p * x - x**2), m / (1 - p)**2 * ((1 - 2 * p) + 2 * p * x - x**2))
        dy = np.where(x < p, 2 * m / p**2 * (p - x), 2 * m / (1 - p)**2 * (p - x))
    th = np.arctan(dy)
    xu, zu = x - yt * np.sin(th), yc + yt * np.cos(th)
    xl, zl = x + yt * np.sin(th), yc - yt * np.cos(th)
    up = np.c_[xu, zu][::-1]; lo = np.c_[xl, zl][1:]
    return np.vstack([up, lo[:-1]])  # drop duplicate TE point -> closed loop

TE_MIN = 0.30e-3 * 72     # printable trailing edge: 0.30 mm at 1:72

# ---------------------------------------------------------------- hull data
def load_profile():
    rows = [r for r in csv.reader(open(os.path.join(REF, 'side_profile.csv'))) if r and not r[0].startswith('#')][1:]
    x = np.array([float(r[0]) for r in rows]); k = np.array([float(r[1]) for r in rows])
    t = np.array([float(r[2]) if r[2] else np.nan for r in rows])
    return x, k, t

PX, PK, PT = load_profile()
X_STEP = 4.15
# keel: forebody = profile up to the step; afterbody = profile behind it
_fk = PK[PX < X_STEP]; _fx = PX[PX < X_STEP]
_ak = PK[PX > X_STEP + 0.04]; _ax = PX[PX > X_STEP + 0.04]
# smooth the photo noise a little (3-point mean) but keep the ends
def _sm(v): w = v.copy(); w[1:-1] = (v[:-2] + v[1:-1] + v[2:]) / 3; return w
from scipy.interpolate import make_smoothing_spline as _mss
def smooth(x, y, lam):
    f = _mss(np.asarray(x, float), np.asarray(y, float), lam=lam); return lambda q: f(np.asarray(q, float))
keel_fore = smooth(_fx, _fk, 2e-4)
_kx = np.r_[[3.85, 4.0, X_STEP + 0.02], _ax[_ax < 8.30], [8.36]]; _kz = np.r_[[0.118, 0.12, 0.122], _ak[_ax < 8.30], [0.97]]
keel_aft = smooth(_kx, _kz, 3e-3)
# deck / top centreline: photo where visible, else bridged (wing root, pylon)
_tx = PX[~np.isnan(PT)]; _tt = PT[~np.isnan(PT)]
_keep = (_tx <= 3.05)
_bx = np.r_[_tx[_keep], [3.30, 3.60, 4.00, 4.50, 4.95, 5.50, 5.80, 6.10, 6.45, 6.70, 7.20, 7.80, 8.20, 8.36]]
_bz = np.r_[_tt[_keep], [1.42, 1.37, 1.31, 1.27, 1.26, 1.31, 1.365, 1.425, 1.485, 1.50, 1.42, 1.30, 1.18, 1.12]]
_o = np.argsort(_bx); top_c = smooth(_bx[_o], _bz[_o], 1e-4)
# half-beam at the sheer (all-aero plan view; cabin 1.16 m wide outside)
_hb = np.array([[0.0, 0.05], [0.08, 0.15], [0.16, 0.20], [0.33, 0.28], [0.50, 0.33], [0.67, 0.38], [0.85, 0.42],
                   [1.02, 0.46], [1.19, 0.50], [1.36, 0.53], [1.53, 0.555], [1.9, 0.575], [2.4, 0.58], [3.5, 0.58],
                   [4.0, 0.56], [4.5, 0.50], [4.97, 0.42], [5.31, 0.37], [5.65, 0.32], [6.00, 0.28], [6.34, 0.235],
                   [6.68, 0.195], [7.03, 0.155], [7.37, 0.13], [7.8, 0.105], [8.2, 0.075], [8.36, 0.05]])
half_beam = smooth(_hb[:, 0], _hb[:, 1], 3e-4)
# chine height: forebody from N1402C chine landmarks; afterbody from deadrise
chine_fore = pchip([[0.0, 0.56], [0.2, 0.50], [0.86, 0.37], [1.51, 0.27], [2.17, 0.25], [3.2, 0.245], [4.2, 0.245]])
DEADRISE_AFT = np.radians(24.0)        # NOT VERIFIED (typical, consistent with photos)
# sheer: where the rounded deck/cabin crown begins
sheer = pchip([[0.0, 0.58], [0.6, 0.68], [1.2, 0.76], [1.6, 0.78], [3.2, 0.78], [3.8, 0.95], [4.6, 1.02],
               [5.5, 1.10], [6.5, 1.22], [7.5, 1.05], [8.36, 1.00]])
crown_n = pchip([[0.0, 2.2], [1.2, 2.3], [1.7, 3.8], [3.1, 3.8], [3.8, 2.6], [8.4, 2.4]])
# chine spray strip: a clear riveted lip in the N8421B and N1404Y photos; 0.03 m = 0.42 mm at 1:72 (width NOT VERIFIED)
lip = pchip([[0.0, 0.0], [0.15, 0.0], [0.6, 0.03], [3.6, 0.03], [4.2, 0.015], [6.0, 0.008], [8.4, 0.0]])

NB, NL, NS, NC = 10, 3, 8, 18      # points: vee bottom, chine lip, side, crown

def section(x, aft=False):
    zk = float(keel_aft(x) if aft else keel_fore(x)); hb = float(half_beam(x)); zt = float(top_c(x))
    if aft:
        zc = zk + hb * np.tan(DEADRISE_AFT)
    else:
        zc = float(chine_fore(x))
    zc = min(zc, zt - 0.10); zs = max(float(sheer(x)), zc + 0.06); zs = min(zs, zt - 0.05)
    lp = float(lip(x)); n = float(crown_n(x)); hc = zt - zs
    pts = []
    for s in np.linspace(0, 1, NB, endpoint=False):           # keel -> chine
        pts.append((s * hb, zk + s * (zc - zk)))
    pts.append((hb + lp, zc)); pts.append((hb + lp * 0.6, zc + 0.03))      # chine lip
    for s in np.linspace(0, 1, NS, endpoint=False):           # side
        z0 = zc + 0.06; pts.append((hb, z0 + s * (zs - z0)))
    for t in np.linspace(0, np.pi / 2, NC):                   # crown
        c, s_ = np.cos(t), np.sin(t)
        pts.append((hb * np.sign(c) * abs(c) ** (2 / n), zs + hc * abs(s_) ** (2 / n)))
    half = np.array(pts)
    full = np.r_[half, (half[-2:0:-1] * [-1, 1])]               # starboard back down (skip duplicates)
    return np.c_[np.full(len(full), x), full[:, 0], full[:, 1]]

def hull():
    xf = np.r_[np.linspace(0.004, 0.3, 12), np.arange(0.35, X_STEP, 0.05), [X_STEP]]
    fore = loft([section(x) for x in xf])
    xa = np.r_[np.arange(3.85, 8.30, 0.05), [8.33, 8.36]]
    aft = loft([section(x, aft=True) for x in xa])
    return union([fore, aft])

# ---------------------------------------------------------------- wing
WING = dict(root_y=0.0, side_y=0.58, tip_y=5.791, le_root=3.40, chord_root=1.60, le_tip=3.68, chord_tip=0.97,
            z_le_root=0.98, incidence=np.radians(3.0), dihedral=np.radians(4.5))   # incidence NOT VERIFIED

def wing_station(y):
    W = WING; f = np.clip((y - W['side_y']) / (W['tip_y'] - W['side_y']), 0, 1)
    le = W['le_root'] + f * (W['le_tip'] - W['le_root']); ch = W['chord_root'] + f * (W['chord_tip'] - W['chord_root'])
    zle = W['z_le_root'] + max(0.0, y - W['side_y']) * np.tan(W['dihedral'])
    t = 18 - 6 * f; return le, ch, zle, t

def wing_panel(y0, y1, side=1, n=14, tip_cap=True):
    secs = []
    y_end = y1 - 0.05 if tip_cap else y1          # the rounded cap ends exactly at y1 (span 11.582 m tip to tip)
    for y in np.linspace(y0, y_end, n):
        le, ch, zle, t = wing_station(abs(y))
        af = naca4('44%02d' % round(t), 48, te=TE_MIN / ch)
        xr = af[:, 0] * ch; zr = af[:, 1] * ch
        a = WING['incidence']; x = le + xr * np.cos(a) + zr * np.sin(a); z = zle - xr * np.sin(a) + zr * np.cos(a)
        secs.append(np.c_[x, np.full(len(x), side * y), z])
    if tip_cap:  # rounded tip: two shrinking sections
        for k, (dy, sc) in enumerate([(0.03, 0.75), (0.05, 0.35)]):
            s = secs[-1].copy(); c = s.mean(0); s = c + (s - c) * [1, 0, sc]; s[:, 1] = side * (y_end + dy); secs.append(s)
    if side < 0: secs = [s[::-1] for s in secs]
    return loft(secs)

# ---------------------------------------------------------------- floats (tall, fin-like, NOT VERIFIED in detail)
def wing_float(side=1):
    y = 3.62; le, ch, zle, t = wing_station(y)
    x0, L, H, Wd = le - 0.02, 0.88, 0.86, 0.30
    zt = zle + 0.03          # top buried inside the wing
    secs = []
    for s in np.linspace(0, 1, 16):
        # side outline: rounded nose low, flat top, bottom rising aft
        x = x0 + s * L
        bot = zt - H * (0.25 + 0.75 * np.sin(np.pi / 2 * min(1, s / 0.35))) if s < 0.55 else zt - H * (1 - 0.6 * (s - 0.55) / 0.45)
        w = Wd / 2 * (0.35 + 0.65 * np.sin(np.pi / 2 * min(1, s / 0.3))) * (1 - 0.6 * max(0, s - 0.7) / 0.3)
        hgt = zt - bot; ring = []
        for th in np.linspace(0, 2 * np.pi, 24, endpoint=False):
            c, sn = np.cos(th), np.sin(th)
            ring.append((x, side * y + w * np.sign(c) * abs(c) ** 0.7, bot + hgt / 2 + hgt / 2 * np.sign(sn) * abs(sn) ** 0.5))
        secs.append(np.array(ring))
    return loft(secs)

# ---------------------------------------------------------------- pylon
def pylon():
    # LE vertical at x 3.53; TE from (4.29,1.35) to (4.595,2.05); constant thickness 0.22
    secs = []
    for z in np.linspace(1.05, 2.25, 10):
        le = 3.53; te = 4.29 + (4.595 - 4.29) * (z - 1.35) / 0.70; ch = te - le
        af = naca4('0020', 30)
        secs.append(np.c_[le + af[:, 0] * ch, af[:, 1] / 0.20 * 0.22, np.full(len(af), z)])
    return loft(secs)

# ---------------------------------------------------------------- nacelle + spinner
# N8421B (photo, ~1990s): the nacelle stays box-like to a blunt aft face with a small spinner; N1402C (2015)
# tapers into a large pointed spinner. Front and mid sections: N1402C silhouette; aft end: N8421B ratios
# (aft face ~0.72 of the max. height, NOT VERIFIED beyond that one oblique photo).
NAC_TOP = pchip([[3.10, 2.45], [3.15, 2.585], [3.25, 2.664], [3.35, 2.697], [3.45, 2.716], [3.6, 2.72], [3.95, 2.719],
                 [4.05, 2.711], [4.15, 2.697], [4.35, 2.682], [4.55, 2.668], [4.65, 2.655], [4.755, 2.62]])
NAC_BOT = pchip([[3.10, 2.38], [3.15, 2.30], [3.25, 2.17], [3.35, 2.12], [3.45, 2.09], [3.6, 2.08], [4.35, 2.08],
                 [4.55, 2.09], [4.65, 2.11], [4.755, 2.15]])
NAC_W = pchip([[3.10, 0.10], [3.15, 0.60], [3.25, 0.85], [3.35, 0.95], [3.45, 1.00], [4.30, 1.00], [4.50, 0.96],
               [4.65, 0.88], [4.755, 0.74]])
THRUST_Z, HUB_X = 2.32, 4.79
SPIN_BASE, SPIN_LEN, SPIN_R = 4.765, 0.21, 0.115    # small pointed spinner, N8421B photo (~0.2 m long, ~0.2 m dia.)
SPIN_TIP = SPIN_BASE + SPIN_LEN

def nacelle():
    secs = []
    xs = np.r_[3.10, 3.12, np.linspace(3.15, 4.70, 23)]
    rows = [(x, 1.0) for x in xs] + [(4.735, 0.93), (4.755, 0.78)]     # rounded blunt aft face
    for x, k in rows:
        xq = min(x, 4.755)
        zt, zb, w = float(NAC_TOP(xq)), float(NAC_BOT(xq)), float(NAC_W(xq)) / 2
        zm, h = (zt + zb) / 2, (zt - zb) / 2; w *= k; h *= k; ring = []
        for th in np.linspace(0, 2 * np.pi, 32, endpoint=False):
            c, s = np.cos(th), np.sin(th)
            ring.append((x, w * np.sign(c) * abs(c) ** 0.45, zm + h * np.sign(s) * abs(s) ** 0.45))
        secs.append(np.array(ring))
    return loft(secs)

def spinner():
    secs = []
    for s in np.linspace(0, 1, 16):
        x = SPIN_BASE + s * SPIN_LEN; r = SPIN_R * max(0.0, 1 - s ** 1.4) ** 0.65 if s < 1 else 0.004
        r = max(r, 0.004); th = np.linspace(0, 2 * np.pi, 28, endpoint=False)
        secs.append(np.c_[np.full(28, x), r * np.cos(th), THRUST_Z + r * np.sin(th)])
    return loft(secs)

def propeller():
    """3 blades, D 76 in (1.930 m), Hartzell Q-tip (outer ~0.09 m bent aft)."""
    blades = []
    R = 0.965; xp = HUB_X + 0.045
    for k in range(3):
        ang = np.radians(90 + 120 * k); secs = []
        for r in np.linspace(0.06, R - 0.08, 11):           # root inside the small spinner
            ch = 0.11 + 0.09 * np.sin(np.pi * min(1, (r - 0.06) / 0.66)) * (1 - 0.3 * (r / R))
            twist = np.radians(45 - 30 * max(0.0, r - 0.12) / (R - 0.2)); th = max(0.052, 0.075 * (1 - r / R))   # >= 0.72 mm at 1:72 (overscale for strength)
            af = np.array([[0.5 * np.cos(a) * ch, 0.5 * th * np.sin(a)] for a in np.linspace(0, 2 * np.pi, 16, endpoint=False)])
            # af: (chordwise, thickness); rotate by pitch angle in the (tangential, axial) plane
            tang = af[:, 0] * np.cos(twist) - af[:, 1] * np.sin(twist); axial = af[:, 0] * np.sin(twist) + af[:, 1] * np.cos(twist)
            # Lycoming IO-540-C4B5 is standard rotation (no 'L'): clockwise seen from the accessory end, which faces
            # forward in this pusher, so counter-clockwise seen from behind. Blade pitch set for that sense.
            secs.append(np.c_[xp + axial, r * np.cos(ang) + tang * np.sin(ang), THRUST_Z + r * np.sin(ang) - tang * np.cos(ang)])
        # Q-tip: two sections bending aft
        last = secs[-1]; c = last.mean(0); rad = np.array([0, np.cos(ang), np.sin(ang)])
        for (dr, dx, sc) in [(0.04, 0.015, 0.9), (0.065, 0.05, 0.75), (0.075, 0.09, 0.6)]:
            secs.append(c + (last - c) * sc + rad * dr + [dx, 0, 0])
        blades.append(loft(secs))
    return union(blades)

# ---------------------------------------------------------------- tail
FIN_TE = pchip([[0.90, 8.27], [0.97, 8.30], [1.95, 8.49], [2.25, 8.49]])
def fin_le(z): return 6.57 + 0.76 * (z - 1.51)
def fin_te(z):
    if z <= 2.25: return float(FIN_TE(z))
    if z <= 2.29: return 8.49 - (8.49 - 8.42) * (z - 2.25) / 0.04
    if z <= 2.52: return 8.42
    return 8.50 + (8.585 - 8.50) * (z - 2.55) / (3.19 - 2.55) if z > 2.55 else 8.42 + (8.50 - 8.42) * (z - 2.52) / 0.03

def fin():
    secs = []
    for z in np.r_[np.linspace(0.90, 2.25, 10), 2.27, 2.29, 2.40, 2.52, 2.55, np.linspace(2.7, 3.19, 5)]:
        le, te = fin_le(z), fin_te(z); ch = te - le
        af = naca4('0012' if z > 1.0 else '0015', 30, te=TE_MIN / ch)
        secs.append(np.c_[le + af[:, 0] * ch, af[:, 1] * ch, np.full(len(af), z)])
    # flat top: tiny inset cap section
    s = secs[-1].copy(); c = s.mean(0); s = c + (s - c) * [0.97, 0.3, 1]; s[:, 2] = 3.195; secs.append(s)
    return loft(secs)

STAB = dict(le=7.48, chord=1.10, z=2.45, half_span=1.565)
def stab():
    secs = []
    for y in np.r_[-STAB['half_span'] - 0.03, np.linspace(-STAB['half_span'], STAB['half_span'], 9), STAB['half_span'] + 0.03]:
        af = naca4('0012', 30, te=TE_MIN / STAB['chord']); sc = 1.0 if abs(y) <= STAB['half_span'] else 0.35
        x = STAB['le'] + af[:, 0] * STAB['chord']; z = STAB['z'] + af[:, 1] * STAB['chord'] * sc
        secs.append(np.c_[x, np.full(len(x), y), z])
    return loft(secs[::-1])

# ---------------------------------------------------------------- retracted main gear (tyre half exposed)
def main_wheel(side=1):
    """retracted main wheel, partly exposed at the hull side (N1402C in flight). 6.00-6 tyre, 0.44 m."""
    w = trimesh.creation.cylinder(radius=0.22, height=0.15, sections=40)
    w.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    w.apply_translation([4.02, side * (float(half_beam(4.02)) - 0.07), 0.36]); return w

def assemble():
    parts = dict(hull=hull(), fin=fin(), stab=stab(), pylon=pylon(), nacelle=nacelle(), spinner=spinner(),
                 wing_center=wing_panel(-0.70, 0.70, 1, n=6, tip_cap=False),
                 wing_L=wing_panel(0.70, WING['tip_y'], -1), wing_R=wing_panel(0.70, WING['tip_y'], 1),
                 float_L=wing_float(-1), float_R=wing_float(1), prop=propeller(),
                 wheel_L=main_wheel(1), wheel_R=main_wheel(-1))
    return parts

if __name__ == '__main__':
    import sys
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for k, m in assemble().items():
        print('%-12s wt=%s vol=%.4f m3 tris=%d' % (k, m.is_watertight, m.volume, len(m.faces)))
        m.export(os.path.join(out, k + '.ply'))

# ---------------------------------------------------------------- hollowing (print)
def hull_cavity(x0, x1, wall, step=0.05, n=64, z_max=None):
    """closed inner volume of the hull between x0 and x1, offset `wall` (m) inside the skin.
    Ends are rounded off over ~2 walls so the cavity is not knife-edged."""
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient
    xs = np.arange(x0, x1 + 1e-9, step); secs = []
    for x in xs:
        aft = x > X_STEP
        loop = section(x, aft=aft)[:, 1:]
        e = min(x - x0, x1 - x); shrink = wall + max(0.0, 2 * wall - e) * 0.6
        def big(g):
            return max(getattr(g, 'geoms', [g]), key=lambda q: q.area)
        poly = big(Polygon(loop).buffer(0)).buffer(-shrink, join_style=1)
        if z_max is not None:
            from shapely.geometry import box as sbox
            poly = poly.intersection(sbox(-5, -5, 5, z_max))
        if poly.is_empty or big(poly).area < 1e-4:
            from shapely.geometry import Point
            poly = Point(Polygon(loop).buffer(-wall).centroid if not Polygon(loop).buffer(-wall).is_empty else Polygon(loop).centroid).buffer(0.01)
        poly = orient(big(poly), 1.0)
        c = np.array(poly.exterior.coords)[:-1]
        i0 = np.argmin(c[:, 1] + 0.01 * np.abs(c[:, 0])); c = np.roll(c, -i0, axis=0)
        seg = np.linalg.norm(np.diff(np.r_[c, c[:1]], axis=0), axis=1); s = np.r_[0, np.cumsum(seg)]
        t = np.linspace(0, s[-1], n, endpoint=False); cc = np.r_[c, c[:1]]
        r = np.c_[np.interp(t, s, cc[:, 0]), np.interp(t, s, cc[:, 1])]
        secs.append(np.c_[np.full(n, x), r])
    return loft(secs)
