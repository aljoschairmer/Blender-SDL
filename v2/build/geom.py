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
# The photo profile is noisy at the 1 cm level; light smoothing left 10-20 small waves in keel and plan lines that
# show as dents in the hull bottom and chine. Stronger smoothing: residual to the photo profile rms 1 cm, max 5-6 cm
# (single noisy samples); only 2-6 inflections left per curve.
keel_fore = smooth(_fx, _fk, 3e-2)
_kx = np.r_[[3.85, 4.0, X_STEP + 0.02], _ax[_ax < 8.30], [8.36]]; _kz = np.r_[[0.118, 0.12, 0.122], _ak[_ax < 8.30], [0.97]]
keel_aft = smooth(_kx, _kz, 3e-1)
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
half_beam = smooth(_hb[:, 0], _hb[:, 1], 3e-3)
# chine height: forebody from N1402C chine landmarks; afterbody from deadrise
# (was a pchip through the N1402C landmarks 0/0.56, 0.2/0.50, 0.86/0.37, 1.51/0.27, 2.17/0.25: it had an S-wiggle at
# x 0.84-1.02 and curvature jumps at every landmark, which showed as wavy chine lines on the bow. Now one fair
# curve with no inflection, within 0.013 m of every landmark.)
def chine_fore(x):
    t = np.clip(1 - np.asarray(x, float) / 2.3, 0, 1); return 0.245 + 0.315 * t ** 2.2
DEADRISE_AFT = np.radians(24.0)        # NOT VERIFIED (typical, consistent with photos)
# The chine runs on through the step; only the bottom steps up (N1402C in flight, gear up: the afterbody chine starts
# at the forebody chine height and rises aft). Afterbody deadrise therefore grows from ~12 deg at the step to 24 deg.
deadrise_aft = pchip([[X_STEP, np.radians(11.9)], [4.7, np.radians(19.5)], [5.3, np.radians(24.0)], [8.4, np.radians(24.0)]])
# sheer: where the rounded deck/cabin crown begins
_sh = np.array([[0.0, 0.58], [0.6, 0.68], [1.2, 0.76], [1.6, 0.78], [3.2, 0.78], [3.8, 0.95], [4.6, 1.02],
                [5.5, 1.10], [6.5, 1.16], [7.5, 1.07], [8.36, 1.00]])    # aft: no hump under the fin (it dented the side)
sheer = smooth(_sh[:, 0], _sh[:, 1], 2e-3)                               # C2 (a pchip kinked the crown at 3.2 / 3.8)
crown_n = pchip([[0.0, 2.2], [1.2, 2.3], [1.7, 3.8], [3.1, 3.8], [3.8, 2.6], [8.4, 2.4]])
# chine spray strip: a clear riveted lip in the N8421B and N1404Y photos; 0.03 m = 0.42 mm at 1:72 (width NOT VERIFIED)
def _ss(t): t = np.clip(t, 0, 1); return t ** 3 * (10 - 15 * t + 6 * t * t)       # C2 smooth step
# At the bow the chine stays a crisp edge right up to the black nose cap (owner's LA-250 photos: the chine line and
# its riveted strip run clearly into the cap on both sides): the lip rises to 0.012 within the first 0.07 m (inside
# and just behind the cap), then to the full 0.03 by x 0.6. Without it the crease faded out towards the stem.
def lip(x):     # 0 at the stem -> 0.012 at x 0.07 -> 0.03 from x 0.6 to 3.6 -> 0.015 at the step -> 0 at the stern (C2)
    x = np.asarray(x, float)
    return (0.012 * _ss((x - 0.01) / 0.06) + 0.018 * _ss((x - 0.15) / 0.45)
            - 0.015 * _ss((x - 3.6) / 0.6) - 0.015 * _ss((x - 4.2) / 4.2))

NB, NL, NS, NC = 10, 3, 8, 18      # points: vee bottom, chine lip, side, crown
# Rounded nose: the bow ends in a rounded dome (the black nose cap) on the owner's LA-250 photos (front three-quarter
# and side) and N1404Y, not a flat face with sharp edges. Over the first few cm the sections are pulled in about the
# dome centre (y 0, z NOSE_ZC) by sqrt(1 - (1 - x / r)^2) (vertical tangent at the tip, C1 into the hull at r), with
# r = NOSE_RY across (round in plan), NOSE_RT above and NOSE_R below the centre, blended smoothly over
# +-NOSE_BL around it (a hard switch left a crease across the nose). Small radius on top because the N8421B photo
# through the solved camera shows the deck line at full height to the tip (z 0.67 at x 0, as top_c); below, the chin
# under the cap rounds back into the forefoot (owner's LA-250 photos), while staying within the N8421B outline
# (front at x -0.02..0.01 down to z 0.38, camera error about 0.01). Radii NOT VERIFIED.
NOSE_R, NOSE_RY, NOSE_RT, NOSE_ZC, NOSE_BL = 0.15, 0.06, 0.02, 0.55, 0.06
NOSE_L = max(NOSE_R, NOSE_RY, NOSE_RT)
def _nose_g(x, r): return np.sqrt(np.clip(1 - (1 - np.minimum(x / r, 1.0)) ** 2, 0.0, 1.0))

def section(x, aft=False):
    zk = float(keel_aft(x) if aft else keel_fore(x)); hb = float(half_beam(x)); zt = float(top_c(x))
    if aft:
        zc = zk + hb * np.tan(float(deadrise_aft(x)))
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
    if not aft and x < NOSE_L:                                   # rounded nose
        dz = full[:, 1] - NOSE_ZC
        rz = NOSE_R + (NOSE_RT - NOSE_R) * _ss((dz + NOSE_BL) / (2 * NOSE_BL))
        full = np.c_[full[:, 0] * _nose_g(x, NOSE_RY), NOSE_ZC + dz * _nose_g(x, rz)]
    return np.c_[np.full(len(full), x), full[:, 0], full[:, 1]]

def hull():
    """one continuous loft: sides, chine and crown run through the step; only the bottom steps up at X_STEP.
    (V2 had two overlapping lofts; the afterbody chine lip stuck out of the forebody side ahead of the step.)"""
    xt = NOSE_L * (1 - np.cos(np.linspace(0.06, np.pi / 2, 14)))   # dense at the rounded tip
    xf = np.r_[xt, np.linspace(NOSE_L + 0.02, 0.3, 8), np.arange(0.35, X_STEP, 0.05), [X_STEP]]
    xa = np.r_[[X_STEP + 0.004], np.arange(4.20, 8.30, 0.05), [8.33, 8.36]]
    return loft([section(x) for x in xf] + [section(x, aft=True) for x in xa])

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

# ---------------------------------------------------------------- floats
# Wing-tip floats, boxy as on N8407W (same Renegade scheme), N218L and N1402C (the N8421B photo does not show
# them): flat top against the wing, upper front edge near vertical running into a large radius at the bottom
# front, near-flat bottom falling slightly aft, straight vertical rear edge. Side view on N8407W against the
# wing chord at the float station (1.23 m): length ~0.88 m, visible depth below the wing ~0.70 m. Plan width
# 0.30 m (three-view front, ~0.33). Flat sides, rounded bottom edges, rounded nose in plan view.
FLOAT = dict(y=3.62, L=0.88, H=0.76, W=0.30, a=0.30, b=0.55, drop=0.03, nose=0.12, rb=0.09)

def float_box():
    le, ch, zle, t = wing_station(FLOAT['y'])
    # Fore-aft position: the float must stay clear of the flaps (owner), so its rear edge sits 0.02 m ahead of the
    # flap/aileron hinge line (75 % chord, engraved) across the whole float width; the front then lands ~0.02 m behind
    # the wing leading edge, as on the calibrated N1402C side photo (float top meets the wing 0-0.10 m behind the LE,
    # ends ~0.3 m ahead of the TE; N8407W and N218L agree). The flat top is buried in the wing (lower surface
    # zle - 0.04 .. - 0.06 there, higher outboard); the bottom stays where it was (zle + 0.03 - H).
    hinge = min(wing_station(FLOAT['y'] + d)[0] + 0.75 * wing_station(FLOAT['y'] + d)[1] for d in (-FLOAT['W'] / 2, 0.0, FLOAT['W'] / 2))
    x0 = hinge - 0.02 - FLOAT['L']; zt = zle - 0.02
    return x0, zt, zle + 0.03 - FLOAT['H']

def float_bottom(x):
    F = FLOAT; x0, zt, zb = float_box(); a, b = F['a'] * F['L'], F['b'] * F['H']
    s = np.clip(x - x0, 0, F['L'])
    front = zb + b - b * np.sqrt(np.clip(1 - ((a - s) / a) ** 2, 0, 1))
    return np.where(s < a, front, zb - F['drop'] * (s - a) / (F['L'] - a))

def float_profile(n=60):
    """side outline (x, z) of the float, top at the buried top line."""
    x0, zt, zb = float_box(); xs = x0 + np.linspace(0, FLOAT['L'], n)
    return np.r_[[[x0, zt]], np.c_[xs, float_bottom(xs)], [[x0 + FLOAT['L'], zt]]]

def wing_float(side=1):
    F = FLOAT; x0, zt, zb = float_box(); L = F['L']
    ss = np.r_[0.004, 0.015, 0.035, 0.06, 0.09, 0.12, np.linspace(0.16, 0.95, 16), 0.975, 0.99, 1.0]
    secs = []
    for s in ss:
        x = x0 + s * L; f = min(1.0, s * L / F['nose'])
        w = F['W'] / 2 * np.sqrt(max(0.0, 1 - (1 - f) ** 2))          # rounded nose in plan
        if s > 0.97: w *= 1 - 0.25 * (s - 0.97) / 0.03                  # small rounding of the aft edges
        zbx = float(float_bottom(x)); h = zt - zbx; rb = min(F['rb'], 0.9 * w, h / 2)
        ring = []
        ring += [(w, z) for z in np.linspace(zt, zbx + rb, 8, endpoint=False)]
        ring += [(w - rb + rb * np.cos(t), zbx + rb + rb * np.sin(t)) for t in np.linspace(0, -np.pi / 2, 6, endpoint=False)]
        ring += [(y, zbx) for y in np.linspace(w - rb, -(w - rb), 4, endpoint=False)]
        ring += [(-(w - rb) + rb * np.cos(t), zbx + rb + rb * np.sin(t)) for t in np.linspace(-np.pi / 2, -np.pi, 6, endpoint=False)]
        ring += [(-w, z) for z in np.linspace(zbx + rb, zt, 8, endpoint=False)]
        ring += [(y, zt) for y in np.linspace(-w, w, 4, endpoint=False)]
        secs.append(np.array([(x, side * F['y'] + yy, zz) for yy, zz in ring]))
    if side < 0: secs = [q[::-1] for q in secs]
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
# N8421B (photo, ~1990s): the nacelle stays box-like to a blunt aft face with a pointed spinner; N1402C (2015)
# tapers into its spinner. Front and mid sections: N1402C silhouette; aft end: N8421B ratios
# (aft face ~0.72 of the max. height, NOT VERIFIED beyond that one oblique photo).
NAC_TOP = pchip([[3.10, 2.45], [3.15, 2.585], [3.25, 2.664], [3.35, 2.697], [3.45, 2.716], [3.6, 2.72], [3.95, 2.719],
                 [4.05, 2.711], [4.15, 2.697], [4.35, 2.682], [4.55, 2.668], [4.65, 2.655], [4.755, 2.62]])
NAC_BOT = pchip([[3.10, 2.38], [3.15, 2.30], [3.25, 2.17], [3.35, 2.12], [3.45, 2.09], [3.6, 2.08], [4.35, 2.08],
                 [4.55, 2.09], [4.65, 2.11], [4.755, 2.15]])
NAC_W = pchip([[3.10, 0.10], [3.15, 0.60], [3.25, 0.85], [3.35, 0.95], [3.45, 1.00], [4.30, 1.00], [4.50, 0.96],
               [4.65, 0.88], [4.755, 0.74]])
THRUST_Z, HUB_X = 2.32, 4.79
# Spinner fitted to the N8421B photo through its solved camera (tip x 5.25-5.26, base r 0.16-0.18, upper outline
# within 3 px); N8418B (LA-250) shows the same size (dia ~0.32 m), N1402C's tip is at x 5.28. The first V2 value
# (0.21 m long, r 0.115) was read without the camera and was too small (owner).
SPIN_BASE, SPIN_LEN, SPIN_R = 4.765, 0.495, 0.17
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

def blade_chord(r, R=0.965):
    """Paddle blade as on the N8421B photo (black, N8418B alike): narrow root (~0.08 m), widening to ~0.21 m at
    ~70 % radius, then a round tip; no bent Q-tip visible on N8421B. Chord read on the photo, NOT VERIFIED (+-0.03 m)."""
    rt = 0.80
    base = 0.08 + 0.13 * np.sin(0.5 * np.pi * np.clip((r - 0.10) / (0.68 - 0.10), 0, 1)) ** 1.3
    if r > rt: base = 0.21 * np.sqrt(max(0.0, 1 - ((r - rt) / (R - rt)) ** 2))
    return float(base)

def propeller():
    """3 blades, D 76 in (1.930 m), paddle blades with a round tip (N8421B photo)."""
    blades = []
    R = 0.965; xp = HUB_X + 0.045
    rs = np.r_[np.linspace(0.06, 0.80, 12), 0.84, 0.88, 0.91, 0.935, 0.952, 0.961]
    for k in range(3):
        ang = np.radians(90 + 120 * k); secs = []
        for r in rs:                                        # root inside the spinner
            ch = max(0.03, blade_chord(r, R))
            twist = np.radians(45 - 30 * max(0.0, r - 0.12) / (R - 0.2))
            th = min(max(0.052, 0.075 * (1 - r / R)), 0.9 * ch)  # >= 0.72 mm at 1:72 (overscale for strength), thins at the round tip
            af = np.array([[0.5 * np.cos(a) * ch, 0.5 * th * np.sin(a)] for a in np.linspace(0, 2 * np.pi, 16, endpoint=False)])
            # af: (chordwise, thickness); rotate by pitch angle in the (tangential, axial) plane
            tang = af[:, 0] * np.cos(twist) - af[:, 1] * np.sin(twist); axial = af[:, 0] * np.sin(twist) + af[:, 1] * np.cos(twist)
            # Lycoming IO-540-C4B5 is standard rotation (no 'L'): clockwise seen from the accessory end, which faces
            # forward in this pusher, so counter-clockwise seen from behind. Blade pitch set for that sense.
            secs.append(np.c_[xp + axial, r * np.cos(ang) + tang * np.sin(ang), THRUST_Z + r * np.sin(ang) - tang * np.cos(ang)])
        blades.append(loft(secs))
    return union(blades)

# ---------------------------------------------------------------- tail
# Rudder trailing edge below the stab: near vertical at x ~8.48-8.49 (N1402C landmarks, N8407W tail photo), large
# rounded lower aft corner (N8407W: corner ~(8.41, 0.95), meeting the hull bottom at ~(8.15, 0.90)). On the N8421B
# photo the rudder is deflected ~7 deg to starboard (apparent TE x 8.40 on the centre plane), so its TE is not used.
FIN_TE = pchip([[0.90, 8.20], [0.915, 8.30], [0.94, 8.38], [0.97, 8.43], [1.01, 8.46], [1.08, 8.475], [1.30, 8.483],
                [1.95, 8.49], [2.25, 8.49]])
# Rudder hinge line (on the centre plane, so the deflection does not move it): N8421B photo (8.034, 2.062) and
# (7.945, 1.75), N8407W lower end (7.80, 0.87).
def hinge_x(z): return 8.034 + 0.213 * (z - 2.062)
def fin_le(z): return 6.57 + 0.76 * (z - 1.51)
# Triangular trailing-edge cut-out the elevator runs in (N8421B, N8407W, N218L side photos): above the stab the TE
# runs straight down to a corner at (8.555, 2.825), then one diagonal edge (dx/dz ~1.6) forward and down onto the
# stab top at x 8.03 (N218L: apex 8.13 / 2.55; N8421B: line from 8.59 / 2.87, occluded by the stab below 2.61,
# extends to 7.98; N8407W corner 8.59 / 2.77). Below the stab the rudder top runs just under it at z ~2.37-2.39
# (N218L 8.11 / 2.37 -> 8.44 / 2.39), rounding into the TE at ~2.28.
NOTCH_Z = [2.25, 2.31, 2.345, 2.37, 2.385, 2.50, 2.825, 3.19]
NOTCH_X = [8.49, 8.485, 8.46, 8.42, 8.03, 8.03, 8.555, 8.585]
def fin_te(z):
    if z <= 2.25: return float(FIN_TE(z))
    return float(np.interp(z, NOTCH_Z, NOTCH_X))

def fin():
    secs = []
    for z in np.r_[0.90, 0.915, 0.94, 0.97, 1.01, 1.08, np.linspace(1.20, 2.25, 8), 2.31, 2.345, 2.37, 2.385, 2.45, 2.50, 2.61, 2.72, 2.825, np.linspace(2.95, 3.19, 3)]:
        le, te = fin_le(z), fin_te(z); ch = te - le
        # below the deck the fin only has to carry the rudder's lower end: keep it thin so it stays inside the
        # narrow aft hull (a 12-15 % section stuck out of the hull side under the registration)
        tc = float(np.interp(z, [0.90, 1.20, 1.65], [6.0, 6.5, 12.0]))      # % thickness, smooth ramp
        af = naca4('0012', 30, te=TE_MIN / ch)
        xa = le + af[:, 0] * ch                     # the rudder's lower end behind the hull keeps the full 12 %
        w = np.clip((xa - 7.85) / 0.35, 0, 1); w = w * w * (3 - 2 * w)                  # (printable thickness)
        af[:, 1] *= tc / 12.0 + (1 - tc / 12.0) * w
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

# Main gear: retracted into the wing root (N1402C in flight, gear up: hull side clean, gear under the wing root;
# N8421B photo: hull stripes run on unbroken where V2.0 had placed an exposed wheel). Not modelled: flush.

# ---------------------------------------------------------------- black bow strip (paint, not geometry)
# Matte black non-skid strip on the top centreline of the bow, from the windshield forward to the stem, ending in a
# black cap on the rounded nose face (N1404Y photos 00/01; the owner confirms it for N8421B, where the original
# photo does not show it clearly). Half-width 0.12 m at the stem -> 0.20 m at the windshield: read on N1404Y against
# the deck width, NOT VERIFIED. Towards the tip it narrows to the width of the nose top and runs into the cap
# (N1404Y photo 00, the owner's LA-250 photos; N8421B photo through the solved camera: the strip edge behind the tip
# lies at |y| 0.01-0.06, where a constant 0.12 put it 0.04 m too low on the rounded nose sides): half-width
# 0.04 + 0.16 (1 - (1 - x / 1.5)^2.2), i.e. 0.04 at the tip, 0.07 at x 0.15, 0.12 at 0.4, 0.20 at the windshield
# (concave, sampled as straight segments so sticker and render are cut on the same planes).
# Nose cap: enlarged to the owner's photos of LA-250s in the same style (front three-quarter and side) at the
# owner's request: a black dome over most of the nose front (down to z 0.43, ~70 % of the nose height, leaving a
# small white chin), wider than the strip where the two meet on top. In side view its rear seam (polyline cap_sx /
# cap_sz) lies ~0.03 m behind the tip on the deck, furthest aft (0.035) at mid-height, just ahead of the navy chevron
# tip (x 0.045, z 0.638), and curves forward towards the bottom edge (plane z > cap_z0 - cap_k x). The N8421B photo
# does not show the cap (the nose front faces away from its camera). Proportions NOT VERIFIED beyond +-0.02 m.
# The deck strip's lower edge matches the N8421B photo within 0.02 m (x 0.1-0.4).
# Behind the cap the deck strip's lower edge is the plane z = deck_z0 + deck_k (x - cap_x) (the rounded nose top
# would otherwise give a ragged edge there); further aft the side planes govern.
# All edges are plane cuts (bow_strip_planes) so print sticker and render follow the same exact outline.
BOW_STRIP = dict(x=[0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.55, 0.7, 0.9, 1.1, 1.3, 1.5],
                 hw=[0.04, 0.0515, 0.0625, 0.0731, 0.0832, 0.1021, 0.1191, 0.1414, 0.1599, 0.1787, 0.1913, 0.1981, 0.2], x_end=1.50, cap_x=0.024, deck_z0=0.66, deck_k=0.2,
                 cap_sz=[0.43, 0.44, 0.46, 0.50, 0.56, 0.60, 0.64, 0.70, 0.80], cap_sx=[0.038, 0.044, 0.042, 0.036, 0.035, 0.035, 0.03, 0.024, 0.024], cap_z0=0.43, cap_k=0.0)

def _cap_seam(z, s=1.0):
    B = BOW_STRIP; return np.interp(z, np.array(B['cap_sz']) * s, np.array(B['cap_sx']) * s)

def bow_strip_mask(c, n, s=1.0):
    """faces (centres c, normals n; lengths in m * s) that carry the black bow strip: the deck strip (inside the
    side planes, upward-facing) and the nose cap (ahead of its side-view seam, above its lowest point)."""
    B = BOW_STRIP; hw = np.interp(c[:, 0], np.array(B['x']) * s, np.array(B['hw']) * s)
    deck = ((c[:, 0] < B['x_end'] * s) & (np.abs(c[:, 1]) < hw) & (n[:, 2] > 0.35)
            & (c[:, 2] > (B['deck_z0'] + B['deck_k'] * (c[:, 0] / s - B['cap_x'])) * s))
    cap = (c[:, 0] < _cap_seam(c[:, 2], s)) & (c[:, 2] > (B['cap_z0'] - B['cap_k'] * c[:, 0] / s) * s)
    return deck | cap

def bow_strip_planes(s=1.0):
    """(point, normal) of every plane the strip outline lies on, lengths in m * s. The outline is not convex, so
    the mesh is cut along each plane keeping both sides; bow_strip_mask then picks the faces."""
    B = BOW_STRIP; out = []
    for sg in (-1, 1):
        for x0, x1, h0, h1 in zip(B['x'][:-1], B['x'][1:], B['hw'][:-1], B['hw'][1:]):     # side edge segments
            d = np.array([x1 - x0, sg * (h1 - h0), 0.0]); nrm = np.array([d[1], -d[0], 0.0])
            out.append((np.array([x0, sg * h0, 0.0]) * s, nrm / np.linalg.norm(nrm)))
    for (xa, za), (xb, zb) in zip(zip(B['cap_sx'][:-1], B['cap_sz'][:-1]), zip(B['cap_sx'][1:], B['cap_sz'][1:])):
        nrm = np.array([zb - za, 0.0, -(xb - xa)])                                # plane through the cap seam segment
        out.append((np.array([xa, 0.0, za]) * s, nrm / np.linalg.norm(nrm)))
    out += [(np.array([B['x_end'], 0, 0]) * s, np.array([1.0, 0, 0])), (np.array([0, 0, B['cap_z0']]) * s, np.array([B['cap_k'], 0, 1.0]) / np.hypot(B['cap_k'], 1.0)),
            (np.array([B['cap_x'], 0, B['deck_z0']]) * s, np.array([-B['deck_k'], 0, 1.0]) / np.hypot(B['deck_k'], 1.0))]
    return out

# ---------------------------------------------------------------- roof fairing (pylon forward fairing)
# Round fairing on the cabin roof from behind the hatches into the pylon leading edge, with a dark round
# intake at its nose: N8421B photo (c. 1995) and N1404Y (LA-270T). N1402C (2015) does not have it.
# Measured on the N8421B photo with the solved camera (rays to the centre plane): nose x 2.70, axis z 1.615,
# top z 1.73 (1.70 where it meets the pylon), dia. 0.23 m, intake dia. ~0.07 m. Its far side is not seen.
# Re-measured (silhouette rays, corrected by the same rays through the model render): slim at the nose and growing
# aft: dia. 0.16 at x 2.83 -> 0.22 at x 3.29, top 1.705 -> 1.75, bottom ~1.54 -> 1.53; blunt nose (0.06 long) with a
# large forward intake (dia. ~0.09, white lip around it), centre z ~1.62.
# Intake re-measured on the dark opening, compared pixel by pixel with a render through the same camera: mouth centre
# x 2.75 / z 1.61 (nose 0.045 aft of the earlier 2.70), mouth dia. ~0.10. N1404Y side photo: open round mouth filling
# most of the nose, thin rounded lip, tube flaring aft. Model: lip front 0.86 x the tube radius (lip ~0.019 m =
# 0.26 mm), 0.25 m deep.
# Top line re-measured (photo edge gradient vs the same edge in a render through the solved camera): top z 1.711 at
# x 2.85, highest 1.739 at 3.05, then sloping down to the pylon: 1.731 @3.20, 1.716 @3.35, 1.694 @3.50.
ROOF = dict(x0=2.745, x1=3.80, zc=1.615, r=0.115, nose=0.07, intake_r=0.050, intake_d=0.25, lip=0.86, fil_x0=0.05, fil_len=0.22, fil_w=1.15,
            r_x=[2.745, 2.85, 3.05, 3.29, 3.50], r_v=[0.080, 0.080, 0.095, 0.100, 0.100],
            zc_x=[2.745, 2.85, 3.05, 3.29, 3.50, 3.80], zc_v=[1.613, 1.631, 1.644, 1.625, 1.594, 1.594])

def roof_fairing():
    """round tube on the cabin roof, blunt nose with a large intake, growing aft into the pylon (N8421B photo: slim
    cylinder; N8407W / N218L the same). The nose hangs free (round underside, roof seen under it); from 0.05 m behind
    the lip the tube's full width drops down into the roof (sides flaring to 1.15 r), the underside sloping down aft."""
    R = ROOF; secs = []
    xn = R['x0'] + R['nose']
    xs = np.r_[R['x0'] + R['nose'] * (1 - np.cos(np.linspace(0.0, np.pi / 2, 8))), np.linspace(xn + 0.03, R['x1'], 18)]
    th = np.linspace(0.0, np.pi, 17)                                  # upper half, +y over the top to -y
    nl = 15; tl = np.linspace(0, 1, nl + 2)[1:-1]                     # lower half samples (path parameter)
    for x in xs:
        r0 = float(np.interp(x, R['r_x'], R['r_v'])); zc = float(np.interp(x, R['zc_x'], R['zc_v']))
        if x < xn: k = R['lip'] + (1 - R['lip']) * np.sqrt(max(0.0, 1 - ((xn - x) / R['nose']) ** 2))   # open mouth, rounded lip
        else: k = 1.0 - 0.28 * np.clip((x - 3.55) / 0.25, 0, 1)    # tapers into the pylon (LE 3.53)
        r = r0 * k; zb = float(top_c(x)) - 0.04                     # foot buried in the roof
        ring = [(x, r * np.cos(t), zc + r * np.sin(t)) for t in th]
        # lower half: a round underside at the free nose (roof seen under it); behind it the tube's full width drops
        # straight down into the roof with a small flare, so the underside slopes down aft at full width
        # (N8421B photo, contrast-enhanced; N1404Y side photo)
        f = float(np.clip((x - R['x0'] - R['fil_x0']) / R['fil_len'], 0, 1)); f = f * f * (3 - 2 * f)
        D = max(r, zc - zb); fw = R['fil_w']
        L1 = D; L2 = 2 * r * fw                                       # box path: down the -y side, across, up the +y side
        for t in tl:
            a = np.pi + t * np.pi; cy, cz = r * np.cos(a), zc + r * np.sin(a)        # semicircle
            u = t * (2 * L1 + L2)
            if u < L1: q = u / L1; by, bz = -r * (1 + (fw - 1) * q ** 3), zc - D * q
            elif u < L1 + L2: by, bz = -r * fw + (u - L1), zc - D
            else: q = 1 - (u - L1 - L2) / L1; by, bz = r * (1 + (fw - 1) * q ** 3), zc - D * q
            ring.append((x, (1 - f) * cy + f * by, (1 - f) * cz + f * bz))
        secs.append(np.array(ring)[::-1])
    return loft(secs)

def assemble():
    parts = dict(hull=hull(), fin=fin(), stab=stab(), pylon=pylon(), nacelle=nacelle(), spinner=spinner(),
                 wing_center=wing_panel(-0.70, 0.70, 1, n=6, tip_cap=False),
                 wing_L=wing_panel(0.70, WING['tip_y'], -1), wing_R=wing_panel(0.70, WING['tip_y'], 1),
                 float_L=wing_float(-1), float_R=wing_float(1), prop=propeller(), roof=roof_fairing())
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
