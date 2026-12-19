"""N8421B livery traced from the original photo (airport-data.com, (c) James A Van Dyke; used for measurement only,
not included in this repository).

Method: the photo camera was solved from 9 landmarks (fin top corners, starboard stab tip, side-window corners,
pylon leading edge, nose; mean error 5.7 px, 1 px ~ 6 mm on the hull side). Every texel (x, z) of the V2 port side
was then ray-cast onto the V2 surface, tested for visibility from the camera (wings, people and gear masked) and
coloured from the photo. The stripe edges below are read from that back-projected image at 0.05 m steps
(accuracy about +-0.01 m). All values: metres, model frame (x aft from the nose, z up).

Hidden on the photo and therefore NOT VERIFIED:
* hull stripes x 3.3-4.9 (wing shadow): interpolated, the stripes are straight either side;
* rising part of the upper pair z 0.85-1.6 (behind the near wing): the straight fin line meets the kick seen under
  the wing within 0.01 m, so the pair is drawn as one straight band from the kick to the fin top;
* "REN" of RENEGADE (behind the people): letter pitch taken from the V1 lettering;
* the starboard side: mirror of the port side (the Lake scheme is symmetric on all sister ships checked).
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

# --- hull edges (x, z) -------------------------------------------------------------------------------------------
UNt = [(0.08, .638), (0.2, .655), (0.4, .665), (0.6, .675), (1.0, .685), (1.5, .705), (1.75, .713), (2.75, .735),
       (3.1, .745), (3.4, .755), (6.0, .800), (7.2, .812)]                                     # upper navy, top
UNb = [(0.37, .600), (0.4, .614), (0.6, .625), (1.0, .635), (1.5, .655), (1.75, .664), (2.75, .695), (3.1, .705),
       (6.0, .755), (7.2, .765)]                                                               # upper navy, bottom
UBt = [(0.48, .592), (0.55, .596), (0.6, .604), (1.0, .615), (1.5, .635), (1.75, .644), (2.8, .665), (3.1, .675),
       (5.6, .725), (6.0, .735), (7.2, .742)]                                                  # upper blue, top
UBb = [(0.83, .540), (0.85, .553), (1.0, .565), (1.5, .585), (1.75, .594), (2.8, .615), (3.1, .625), (5.6, .675),
       (6.0, .685), (7.2, .692)]                                                               # upper blue, bottom
LBt = [(0.83, .540), (0.9, .515), (1.0, .485), (1.1, .457), (1.2, .437), (1.3, .422), (1.4, .413), (1.6, .411),
       (1.75, .413), (2.8, .435), (3.1, .445), (5.0, .485), (8.2, .54)]                         # lower blue, top
LBb = [(0.48, .592), (0.55, .556), (0.6, .545), (0.7, .507), (0.8, .484), (0.9, .455), (1.0, .427), (1.1, .406),
       (1.2, .388), (1.3, .375), (1.4, .365), (1.5, .357), (1.75, .356), (2.8, .385), (3.1, .393), (5.0, .435),
       (8.2, .49)]                                                                             # lower blue, bottom
LNt = [(0.37, .600), (0.4, .576), (0.5, .546), (0.6, .516), (0.7, .487), (0.8, .458), (0.9, .434), (1.0, .406),
       (1.1, .385), (1.2, .365), (1.3, .347), (1.4, .337), (1.75, .335), (2.7, .355), (3.1, .372), (5.0, .415),
       (8.2, .47)]                                                                             # lower navy, top
LNb = [(0.08, .638), (0.15, .606), (0.2, .594), (0.3, .556), (0.4, .526), (0.5, .496), (0.6, .465), (0.7, .435),
       (0.8, .405), (0.9, .377), (1.0, .355), (1.1, .335), (1.2, .315), (1.3, .303), (1.4, .296), (1.75, .295),
       (2.7, .315), (3.1, .325), (5.0, .365), (8.2, .42)]                                       # lower navy, bottom

# --- clean bow chevrons -------------------------------------------------------------------------------------------
# The photo shows nested, sharp chevrons whose edges curve gently into long points (tips: see TIP_X). The traced points scatter by ~0.01 m
# near the tips, and the piecewise-cubic curve through them made the edges wobble and the blue tips blunt and uneven.
# Ahead of x 2.6 every edge is therefore a smoothing spline of its own trace, pinned to its tip point (shared by the
# two edges of a chevron), and blended back into the trace over x 2.0-2.6. Edges aft of 2.6 are unchanged.
# Tip x re-measured directly in the photo (the thin points only register on the 0.01 m back-projection grid once
# they are a few texels wide, so the trace put the three forward tips too far aft): the visible apex pixel of each
# tip, ray-cast through the solved camera onto the V2 hull (1 px ~ 0.004 m there): navy outer 0.043, navy inner
# 0.333, blue outer 0.444, blue inner 0.824 (trace 0.08 / 0.37 / 0.48 / 0.83). A render through the same camera
# then puts all four tips on the photo's within 1-3 px.
TIP_X = {('UNt', 'LNb'): 0.045, ('UNb', 'LNt'): 0.335, ('UBt', 'LBb'): 0.445, ('UBb', 'LBt'): 0.825}
SMOOTH_LAM = 3e-3
def _clean_bow():
    from scipy.interpolate import make_smoothing_spline
    g = globals(); xa, xb = 2.0, 2.6
    for pair, xt in TIP_X.items():
        for nm in pair:
            (x0, z0), rest = g[nm][0], g[nm][1:]; assert rest[0][0] > xt
            g[nm] = [(xt, z0)] + rest
    def ss(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
    for nm in ('UNt', 'LNb', 'UNb', 'LNt', 'UBt', 'LBb', 'UBb', 'LBt'):
        tr = g[nm]; p = np.array([q for q in tr if q[0] <= 3.4]); w = np.ones(len(p)); w[0] = 1e3
        f = make_smoothing_spline(p[:, 0], p[:, 1], w=w, lam=SMOOTH_LAM)
        xx = np.r_[p[0, 0], np.arange(np.floor(p[0, 0] / 0.02) * 0.02 + 0.02, xb, 0.02)]
        zz = f(xx); zz[0] = p[0, 1]; wb = ss((xx - xa) / (xb - xa)); zz = (1 - wb) * zz + wb * curve(tr, xx)
        g[nm] = [(float(x), float(z)) for x, z in zip(xx, zz)] + [q for q in tr if q[0] > xb]

# --- rising part (kick under the wing -> fin top, rear corner) -------------------------------------------------
def F1(z): return 8.015 + 0.73 * (z - 2.65)                         # navy, forward edge (fin: 7.29 @1.65 .. 8.38 @3.15)
def F2(z): return F1(z) + np.maximum(0.055, 0.07 + 0.032 * (z - 1.75))   # navy, aft edge (half-max widths 0.07 @1.75, 0.11 @3.0)
def B1(z): return F2(z) + 0.025                                     # blue, forward edge (white gap 0.025)
def B2(z):                                                            # blue, aft edge (kick 6.83 @0.79; meets the TE at ~2.75)
    # above z 2.70 pushed aft past the trailing edge, so the blue fills the fin's aft corner above the elevator
    # cut-out (TE corner 8.555 / 2.825, geom.NOTCH_X) as on the photo
    return 7.595 + 0.84 * (z - 1.70) + 0.6 * np.maximum(0.0, z - 2.70)
KICK_R = 0.06                                                       # corner radius at the kick (photo: rounded)

# --- lettering -----------------------------------------------------------------------------------------------
GADE_BOX = (2.625, 0.468, 3.17, 0.595)      # visible "GADE" of RENEGADE (x0, z0, x1, z1), italic: z0/z1 = base/cap
LAKE_BOX = (3.29, 2.385, 4.06, 2.54)        # "Lake 250" on the nacelle side: L at 3.29, "0" ends at 4.06, base 2.385 (on the blue line)

# --- nacelle stripe (navy under a thin blue line; horizontal, then up at ~40-45 deg to the top) -------------------
NAC = dict(nav_t=2.350, nav_b=2.308, blu_t=2.383, blu_b=2.362,
           nav_l=((4.29, 2.40), (4.54, 2.60)), nav_r=((4.35, 2.40), (4.595, 2.60)),
           blu_l=((4.215, 2.40), (4.42, 2.60)), blu_r=((4.275, 2.40), (4.525, 2.60)))

def curve(pts, x):
    p = np.array(pts); f = PchipInterpolator(p[:, 0], p[:, 1], extrapolate=True); return f(x)

def path(pts, x0, x1, step=0.005):
    x = np.arange(x0, x1 + 1e-9, step); return np.c_[x, curve(pts, x)]

def meet(pts, fn, lo=5.5, hi=8.0):
    """x where the hull edge z = curve(pts, x) meets the rising line x = fn(z)."""
    from scipy.optimize import brentq
    x = brentq(lambda x: x - fn(float(curve(pts, x))), lo, hi); return np.array([x, float(curve(pts, x))])

def turn(edge, fn, z1, r):
    """hull edge (x, z points, forward -> aft) turning up the line x = fn(z) up to z1; the corner is rounded
    by a quadratic Bezier that starts and ends r from it (a fillet of radius ~r)."""
    c = meet(edge, fn); x0 = edge[0][0]
    a = path(edge, x0, c[0] - r)
    zz = np.linspace(c[1], z1, 200); up = np.c_[fn(zz), zz]
    up = up[np.linalg.norm(up - c, axis=1) >= r]
    p0, p2 = a[-1], up[0]; t = np.linspace(0, 1, 20)[1:-1, None]
    bez = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t ** 2 * p2
    return np.r_[a, bez, up]

def ring_poly(*parts):
    return Polygon(np.vstack(parts)).buffer(0)

_clean_bow()

def hull_bands():
    """(navy, blue) on one hull side + fin, metres. Each colour is one closed outline: chevron tip at the bow,
    upper band turning up into the fin, lower band running aft until the hull bottom ends it."""
    Z1 = 3.4
    outer = turn(UNt, F1, Z1, 0.10)                                  # bow tip -> kick -> fin top (forward edge)
    inner = turn([p for p in UNb], F2, Z1, 0.05)[::-1]               # fin top (aft edge) -> kick -> inner tip
    navy = ring_poly(outer, inner, path(LNt, LNt[0][0], 8.2), path(LNb, LNb[0][0], 8.2)[::-1])
    outer = turn(UBt, B1, Z1, 0.10)
    inner = turn(UBb, B2, Z1, 0.06)[::-1]
    blue = ring_poly(outer, inner, path(LBt, LBt[0][0], 8.2), path(LBb, LBb[0][0], 8.2)[::-1])
    return navy, blue.difference(navy)

def nacelle_bands():
    """(navy, blue) nacelle stripe: horizontal from the nacelle nose, rounded turn, straight up over the top."""
    def line(p, q): (x0, z0), (x1, z1) = p, q; return lambda z: x0 + (x1 - x0) * (z - z0) / (z1 - z0)
    n = NAC; out = []
    for (t, b, l, r) in (('nav_t', 'nav_b', 'nav_l', 'nav_r'), ('blu_t', 'blu_b', 'blu_l', 'blu_r')):
        top = [(2.9, n[t]), (4.6, n[t])]; bot = [(2.9, n[b]), (4.6, n[b])]
        fl, fr = line(*n[l]), line(*n[r])
        def tn(edge, fn, rr):
            from scipy.optimize import brentq
            zc = edge[0][1]; c = np.array([fn(zc), zc])
            a = np.c_[np.arange(2.9, c[0] - rr, 0.005), np.full(len(np.arange(2.9, c[0] - rr, 0.005)), zc)]
            zz = np.linspace(zc, 2.9, 120); up = np.c_[fn(zz), zz]; up = up[np.linalg.norm(up - c, axis=1) >= rr]
            p0, p2 = a[-1], up[0]; tt = np.linspace(0, 1, 16)[1:-1, None]
            return np.r_[a, (1 - tt) ** 2 * p0 + 2 * (1 - tt) * tt * c + tt ** 2 * p2, up]
        out.append(ring_poly(tn(top, fl, 0.05), tn(bot, fr, 0.03)[::-1]))
    return out[0], out[1].difference(out[0])
