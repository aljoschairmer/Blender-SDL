"""V2 livery (N8421B).

* Hull, fin and nacelle stripes, "RENEGADE" and "Lake 250" positions: traced from the original N8421B photo by
  back-projection onto the V2 surface (photo_livery.py). Where the photo is hidden the gaps are bridged as noted
  there (NOT VERIFIED parts listed in photo_livery.py and reference/measurements.md).
* RENEGADE and the registration: heavy oblique sans (FreeSansBoldOblique + shear). RENEGADE on its photo position;
  registration on the rear fuselage below fin and stab as on N8407W (same scheme), NOT VERIFIED for N8421B.
* Floats: stripe pair with a kick as on N8407W (N8421B's floats are not on its photo).
* "Lake 250": medium-weight serif italic (photo).

python3 livery.py <v1_fuselage.stl> <v1_wing_left.stl (unused, kept for the call)> <v2_stl_dir> <out_dir>
"""
import sys, os, json, numpy as np, trimesh, cv2
from shapely.geometry import shape, mapping, Polygon, MultiPolygon
from shapely.ops import unary_union
from scipy.interpolate import RBFInterpolator
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REF = os.path.join(HERE, '..', 'reference')
sys.path.insert(0, HERE)
import photo_livery as PL
RES = 0.05
NAVY, BLUE, WHITE = (8, 32, 56), (48, 96, 120), (240, 240, 232)
WINC = (39, 63, 75)                            # window sticker colour (#273F4B)
PXMM = 30.0; TEX_W, TEX_H = 4000, 1600        # u = 0.0075 x + 0.025, v = 0.01875 z + 0.0375 (as V1)
SU, CU, SV, CV = 0.0075, 0.025, 0.01875, 0.0375

def side_mask(m, sel=None):
    W, H = int(130 / RES), int(60 / RES); mk = np.zeros((H, W), np.uint8)
    v = m.vertices; p = np.c_[(v[:, 0] + 3) / RES, H - (v[:, 2] + 5) / RES]
    F = m.faces if sel is None else m.faces[sel(m)]
    for t in F: cv2.fillConvexPoly(mk, np.round(p[t] * 4).astype(np.int32), 1, shift=2)
    return mk

class Prof:
    def __init__(self, mk): self.mk = mk; self.H = mk.shape[0]
    def col(self, x):
        c = np.nonzero(self.mk[:, int(round((x + 3) / RES))])[0]
        return (self.H - c.max()) * RES - 5, (self.H - c.min()) * RES - 5
    def row(self, z):
        r = np.nonzero(self.mk[int(round(self.H - (z + 5) / RES)), :])[0]
        return r.min() * RES - 3, r.max() * RES - 3
    def keel(self, x): return self.col(x)[0]
    def top(self, x): return self.col(x)[1]

def step_x(P, lo=40, hi=70):
    xs = np.arange(lo, hi, 0.1); k = np.array([P.keel(x) for x in xs]); return xs[np.argmax(np.diff(k))]

def chine_z(m, x):
    """lowest point of the flat hull side (|ny| > 0.6) near station x: the chine / spray-rail line,
    which the lower cheatline follows on the real aircraft."""
    c, n = m.triangles_center, m.face_normals
    s = (np.abs(c[:, 0] - x) < 0.6) & (c[:, 1] < 0) & (c[:, 2] < 20) & (np.abs(n[:, 1]) > 0.6)
    return float(c[s, 2].min())

def correspondences(P1, P2, win1, win2, m1, m2):
    s1, s2 = step_x(P1), step_x(P2)
    e1 = P1.row(P1.keel(110) + 1.0)[1]; e2 = P2.row(P2.keel(110) + 1.0)[1]   # aft end near the keel
    A, B = [], []
    A.append((0.04 * s1, P1.keel(0.04 * s1))); B.append((0.04 * s2, P2.keel(0.04 * s2)))   # forefoot
    for f in np.linspace(0.25, 0.95, 9):                        # forebody chine
        x1, x2 = f * s1, f * s2; A.append((x1, chine_z(m1, x1))); B.append((x2, chine_z(m2, x2)))
    for f in np.linspace(0.10, 0.70, 7):                        # afterbody chine
        x1, x2 = s1 + 2 + f * (e1 - s1 - 2), s2 + 2 + f * (e2 - s2 - 2); A.append((x1, chine_z(m1, x1))); B.append((x2, chine_z(m2, x2)))
    for f in (0.8, 0.95):                                       # aft keel
        x1, x2 = s1 + f * (e1 - s1), s2 + f * (e2 - s2); A.append((x1, P1.keel(x1))); B.append((x2, P2.keel(x2)))
    for f in (0.05, 0.25, 0.5):                                  # nose deck
        x1, x2 = f * win1['ws'][0], f * win2['ws'][0]; A.append((x1, P1.top(x1))); B.append((x2, P2.top(x2)))
    for f in (0.25, 0.45, 0.6):                                  # aft deck (between pylon and fin)
        x1, x2 = s1 + f * (e1 - s1), s2 + f * (e2 - s2); A.append((x1, P1.top(x1))); B.append((x2, P2.top(x2)))
    for k in ('side',):                                          # window corners (V1's small aft window was a guess: not used)
        a, b = win1[k], win2[k]
        for (i, j) in ((0, 2), (1, 2), (0, 3), (1, 3)):
            A.append((a[i], a[j])); B.append((b[i], b[j]))
    t1, t2 = P1.top(e1 - 2), P2.top(e2 - 2)                     # fin
    for f in (0.35, 0.55, 0.75, 0.95):
        z1, z2 = f * t1, f * t2; A.append((P1.row(z1)[0], z1)); B.append((P2.row(z2)[0], z2))
        A.append((P1.row(z1)[1], z1)); B.append((P2.row(z2)[1], z2))
    return np.array(A), np.array(B)

def photo_body(v1L, S, side):
    """hull + fin livery of one side: stripes traced from the N8421B photo (photo_livery.py); RENEGADE re-set on
    the photo position of its visible "GADE" (heavy oblique sans, as on the photo); registration large on the
    rear fuselage below fin and stab, across the rising stripes, as on N8407W and N1402C (hidden on the N8421B photo),
    with the stripes interrupted over the letter height (level cuts 0.035 m below and above, as on N8407W). Starboard = port mirrored (text mirrored per word)."""
    from shapely import affinity
    navy, blue = (warp_geom(g, lambda a: a * S) for g in PL.hull_bands())
    txt = renegade(S)
    rg = registration(S)
    if side == 'R':
        txt, rg = [affinity.scale(g, -1, 1, origin=g.centroid) for g in (txt, rg)]
    # N8407W: the rising stripes stop with a level cut 0.035 m below the letters and resume 0.035 m above them
    from shapely.geometry import box as _box
    b = rg.bounds; g = 0.035 * S
    gap = _box(b[0] - 0.5 * S, b[1] - g, b[2] + 0.5 * S, b[3] + g)
    return dict(navy=unary_union([navy.difference(gap), txt, rg]), blue=blue.difference(txt.buffer(0.15)).difference(gap))

def warp_geom(g, fn):
    def ring(r): a = np.array(r.coords); return fn(a)
    out = []
    for p in getattr(g, 'geoms', [g]):
        if p.is_empty: continue
        out.append(Polygon(ring(p.exterior), [ring(h) for h in p.interiors]).buffer(0))
    return unary_union(out)

def affine_from_boxes(b1, b2):
    sx, sz = (b2[2] - b2[0]) / (b1[2] - b1[0]), (b2[3] - b2[1]) / (b1[3] - b1[1])
    return lambda a: np.c_[b2[0] + (a[:, 0] - b1[0]) * sx, b2[1] + (a[:, 1] - b1[1]) * sz]

def text_polys(text, font, shear=0.0):
    """glyph outlines of text in pixel units (x right, y up, baseline-ish bottom at 0), one Polygon per glyph
    (holes kept), sorted left to right; shear adds slant (dx = shear * height)."""
    f = ImageFont.truetype(font, 200)
    im = Image.new('L', (2600, 320), 0); d = ImageDraw.Draw(im); d.text((40, 40), text, fill=255, font=f)
    a = np.asarray(im) > 127; ys, xs = np.nonzero(a); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h_ = a.shape[0]
    cnts, hier = cv2.findContours(a.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    polys = {}
    for i, (c, h) in enumerate(zip(cnts, hier[0])):
        p = c[:, 0, :].astype(float); y = h_ - p[:, 1]; pts = np.c_[p[:, 0] + shear * y, y]
        if len(pts) < 3: continue
        if h[3] < 0: polys[i] = [pts, []]
        else: polys.setdefault(h[3], [None, []])[1].append(pts)
    g = [Polygon(o, holes).buffer(0) for o, holes in polys.values() if o is not None]
    return sorted(g, key=lambda p: p.bounds[0])

def lake250(box_xz, font=os.path.join('/usr/share/fonts/truetype/freefont', 'FreeSerifItalic.ttf'), bold=0.0025 * 1000 / 72):
    """'Lake 250' as polygons fitted into box (x0, z0, x1, z1), left/top aligned. Photo: a medium-weight italic,
    between the regular and bold serif italics -> regular italic thickened by 2.5 mm (full size) per side."""
    from shapely import affinity
    t = unary_union(text_polys('Lake  250', font)); b = t.bounds; x0, z0, x1, z1 = box_xz
    sc = min((x1 - x0) / (b[2] - b[0]), (z1 - z0) / (b[3] - b[1]))
    t = affinity.translate(affinity.scale(t, sc, sc, origin=(b[0], b[3])), x0 - b[0], z1 - b[3])
    return t.buffer(bold, join_style=2)

def renegade(S, font=os.path.join('/usr/share/fonts/truetype/freefont', 'FreeSansBoldOblique.ttf')):
    """RENEGADE in a heavy oblique sans (photo: ~18 deg slant, tight spacing), scaled and placed so that its
    "GADE" fills the photo box of the visible letters (photo_livery.GADE_BOX)."""
    from shapely import affinity
    g = text_polys('RENEGADE', font, shear=0.11)                 # FreeSans oblique is 12 deg; +0.11 -> ~18 deg
    gb = unary_union(g[4:]).bounds; x0, z0, x1, z1 = np.array(PL.GADE_BOX) * S
    k = (x1 - x0) / (gb[2] - gb[0]); kz = (z1 - z0) / (gb[3] - gb[1])
    t = affinity.translate(affinity.scale(unary_union(g), k, kz, origin=(gb[0], gb[1])), x0 - gb[0], z0 - gb[1])
    return t.buffer(0.003 * S, join_style=2)                     # photo strokes ~0.022 m: one weight heavier

def float_bands(S):
    """stripe pair on the float side as on N8407W (same scheme; N8421B's floats are not on its photo): navy over
    blue, horizontal ~0.27 m below the wing, kinked up at 74 % of the float length and rising at ~60 deg to the
    wing. Bands 0.035 m, gap 0.02 m (NOT VERIFIED beyond that photo)."""
    from shapely.geometry import LineString
    import geom as G
    x0, zt, zb = G.float_box(); L = G.FLOAT['L']; zv = zt - 0.06          # visible top: wing lower surface
    zn = zv - 0.27 - 0.0175; xk = x0 + 0.74 * L; k = 1.75
    cl = LineString([(x0 - 0.2, zn), (xk, zn), (xk + (zt + 0.2 - zn) / k, zt + 0.2)])
    side = Polygon(G.float_profile())
    navy = cl.buffer(0.0175, cap_style=2, join_style=1).intersection(side)
    blue = cl.offset_curve(-0.055, join_style=1).buffer(0.0175, cap_style=2, join_style=1).intersection(side)
    return dict(navy=warp_geom(navy, lambda a: a * S), blue=warp_geom(blue, lambda a: a * S))

REG_BOX = (6.80, 1.24, 8.10, 1.53)   # m; N8407W photo (same scheme), letters mapped by a homography on 7 landmarks

def registration(S, font=os.path.join('/usr/share/fonts/truetype/freefont', 'FreeSansBoldOblique.ttf')):
    """N8421B in the same heavy oblique sans as RENEGADE, fitted into REG_BOX. N8421B's own photo does not show
    this area (wing in the way); position and size from N8407W (letters 0.29 m tall, 1.32 m long), NOT VERIFIED
    for N8421B."""
    from shapely import affinity
    t = unary_union(text_polys('N8421B', font, shear=0.11)); b = t.bounds
    x0, z0, x1, z1 = np.array(REG_BOX) * S; w = 0.0025 * S
    t = affinity.scale(t, (x1 - x0 - 2 * w) / (b[2] - b[0]), (z1 - z0 - 2 * w) / (b[3] - b[1]), origin=(b[0], b[1]))
    t = affinity.translate(t, x0 + w - b[0], z0 + w - b[1])
    return t.buffer(w, join_style=2)

def glazing(S):
    """Glazed areas in model mm (x, z), same both sides: hatch (windshield + hatch window) above a frame
    line 0.08 m over the sill and 0.03 m inside the engraved outline; side and aft windows fill their photo
    outlines (no white frame, no engraved line)."""
    from shapely.geometry import box
    hatch = [(1.518, 1.029), (1.597, 0.942), (1.703, 0.847), (1.809, 0.800), (2.076, 0.781), (2.330, 0.776),
             (2.344, 0.80), (2.346, 1.069), (2.348, 1.269), (2.340, 1.40), (2.34, 2.0), (1.40, 2.0)]
    h = Polygon(hatch).buffer(-0.03, join_style=2).intersection(box(0, 0.86, 9, 9))
    import details as D
    w1 = Polygon(D.SIDEWIN())          # glass fills the photo outline (no frame, no engraving)
    w2 = Polygon(D.AFTWIN())
    g = unary_union([h, w1, w2])
    return warp_geom(g, lambda a: a * S)

def keepout(S, side):
    """hatch region (above its engraved outline) and, on the right, the cargo door."""
    from shapely.geometry import box
    hatch = [(1.518, 1.029), (1.597, 0.942), (1.703, 0.847), (1.809, 0.800), (2.076, 0.781), (2.330, 0.776),
             (2.344, 0.80), (2.346, 1.069), (2.348, 1.269), (2.340, 1.40), (2.34, 2.0), (1.40, 2.0)]
    k = [Polygon(hatch).buffer(0.012)]
    if side == 'R': k.append(box(2.375, 0.775, 3.18, 1.31).buffer(0.012))
    return warp_geom(unary_union(k), lambda a: a * S)

def rasterize(layers, path):
    """layers: list of (geom in mm, rgb). Antialiased via 4x supersampling."""
    ss = 2; W, H = TEX_W * ss, TEX_H * ss
    img = Image.new('RGB', (W, H), WHITE); d = ImageDraw.Draw(img)
    def uv(a): return [((SU * x + CU) * W, (1 - (SV * z + CV)) * H) for x, z in a]
    for g, col in layers:
        for p in getattr(g, 'geoms', [g]):
            if p.is_empty: continue
            d.polygon(uv(p.exterior.coords), fill=col)
            for h in p.interiors: d.polygon(uv(h.coords), fill=WHITE)
    img.resize((TEX_W, TEX_H), Image.LANCZOS).save(path)

def main(v1_fus, v1_wing, v2dir, out):
    os.makedirs(out, exist_ok=True)
    L1 = json.load(open(os.path.join(REF, 'v1_livery_xz.json')))
    m1 = trimesh.load(v1_fus); m2 = trimesh.load(os.path.join(v2dir, 'N8421B_V2_01_Fuselage.stl'))
    hullsel = lambda m: m.triangles_center[:, 2] < 26   # hull + fin only (drop pylon/nacelle above)
    def finsel(m): c = m.triangles_center; return (c[:, 2] < 26) | (c[:, 0] > 75)
    P1 = Prof(side_mask(m1, finsel)); P2 = Prof(side_mask(m2, finsel))
    S = 1000 / 72
    win1 = dict(ws=(18.88, 27.25, 11.29, 19.45), side=(28.16, 40.63, 11.81, 17.85), aft=(41.97, 45.09, 12.37, 17.43))
    win2 = dict(ws=(1.555 * S, 2.34 * S, 0.78 * S, 1.42 * S), side=(2.38 * S, 3.095 * S, 0.945 * S, 1.295 * S),
                aft=(3.245 * S, 3.405 * S, 1.01 * S, 1.22 * S))
    A, B = correspondences(P1, P2, win1, win2, m1, m2)
    nf = 8                                                   # last 8 pairs are on the fin
    def basis(a):
        x, z = a[:, 0] / 100, a[:, 1] / 50
        return np.c_[np.ones_like(x), x, x**2, x**3, z, x * z, z**2]
    Ah, Bh = A[:-nf], B[:-nf]
    coef, *_ = np.linalg.lstsq(basis(Ah), Bh, rcond=None)
    # Low-order (cubic in x) least-squares map. Deliberately NOT interpolating: an exact warp (thin-plate
    # spline) copies the V1/V2 keel-curvature differences into the cheatlines and makes them wavy; the real
    # stripes are straight in side view. Cost: up to ~2 mm local misfit at the step and the V1 window corners.
    hull_fn = lambda a: basis(np.asarray(a, float)) @ coef
    tps = RBFInterpolator(A[-nf - 6:], B[-nf - 6:] - A[-nf - 6:], kernel='thin_plate_spline', smoothing=0.5)
    fin_fn = lambda a: a + tps(a)
    rh = np.linalg.norm(hull_fn(Ah) - Bh, axis=1); rf = np.linalg.norm(fin_fn(A[-nf:]) - B[-nf:], axis=1)
    info = dict(n_corr=len(A), hull_resid_mm_max=float(rh.max()), hull_resid_mm_mean=float(rh.mean()),
                fin_resid_mm_max=float(rf.max()), v1_step=float(step_x(P1)), v2_step=float(step_x(P2)))
    def fn_geom(g):
        out = []
        for p in getattr(g, 'geoms', [g]):
            c = np.array(p.centroid.coords)[0]; b = p.bounds
            if c[1] > 18 and c[0] > 85:                          # fin stripes
                out.append(warp_geom(p, fin_fn))
            elif (b[2] - b[0]) < 4 and (b[3] - b[1]) < 4.5:      # a letter: move rigidly, keep its shape
                d = hull_fn(c[None])[0] - c; out.append(warp_geom(p, lambda a, d=d: a + d))
            else:
                out.append(warp_geom(p, hull_fn))
        return unary_union(out)
    res = {}
    v1L = {c: fn_geom(shape(L1['body0'][c])) for c in ('navy', 'blue')}     # V1 lettering (port), warped to V2
    for side, tb, te, tf in (('L', 'body0', 'engine0', 'float0'), ('R', 'body1', 'engine1', 'float1')):
        body = photo_body(v1L, S, side)
        # keep the livery clear of the engraved hatch line and (right) the cargo door
        body = {c: g.difference(keepout(S, side)) for c, g in body.items()}
        box = tuple(np.array(PL.LAKE_BOX) * S)                # position and size from the N8421B photo
        txt = lake250(box)
        if side == 'R':      # right side is seen from +y: mirror in x so it reads correctly there
            txt = warp_geom(txt, lambda a: np.c_[box[0] + box[2] - a[:, 0], a[:, 1]])
        nn, nb = PL.nacelle_bands()                       # stripe traced from the N8421B photo
        eng = dict(navy=unary_union([warp_geom(nn, lambda a: a * S), txt]), blue=warp_geom(nb, lambda a: a * S))
        flo = float_bands(S)                              # same on both sides (no lettering)
        res[side] = dict(body=body, engine=eng, float=flo)
        for nm, grp in (('body', body), ('engine', eng), ('float', flo)):
            rasterize([(grp['navy'], NAVY), (grp['blue'], BLUE)], os.path.join(out, '%s%d.png' % (nm, 0 if side == 'L' else 1)))
    glass = glazing(S)
    rasterize([(glass, (0, 0, 0))], os.path.join(out, 'glass.png'))    # black = glazing (render mask)
    res['glass'] = {'xz': {'glass': glass}}
    # flat variants with the glazing painted in (window sticker colour) for glTF, which has no mix shader
    m = np.asarray(Image.open(os.path.join(out, 'glass.png')).convert('L'), float)[..., None] / 255.0
    wc = np.array(WINC, float)
    for src, dst in (('body0', 'body0g'), ('body1', 'body1g'), (None, 'whiteg')):
        base = np.asarray(Image.open(os.path.join(out, src + '.png')).convert('RGB'), float) if src else np.full(m.shape[:2] + (3,), WHITE, float)
        Image.fromarray((base * m + wc * (1 - m)).round().astype(np.uint8)).save(os.path.join(out, dst + '.png'))
    json.dump({s: {k: {c: mapping(g) for c, g in v.items()} for k, v in d.items()} for s, d in res.items()},
              open(os.path.join(out, 'v2_livery_xz.json'), 'w'))
    json.dump(info, open(os.path.join(out, 'livery_info.json'), 'w'), indent=1); print(info)

if __name__ == '__main__':
    main(*sys.argv[1:5])
