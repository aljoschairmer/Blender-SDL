"""V2 livery: carry the V1 N8421B scheme over to the new V2 shape, then apply the V2 corrections.

* Source: V1 livery regions (navy / blue) as vector polygons in V1 model mm (x, z), taken from the V1
  textures (v2/reference/v1_livery_xz.json).
* Hull + fin: thin-plate-spline warp from V1 to V2 through matching geometric landmarks: keel, deck,
  side and aft windows, fin leading edge and corners. Stripes therefore keep their position relative
  to the windows, the keel and the fin, not relative to the old outline.
* Nacelle and floats: affine map between the V1 and V2 component bounding boxes.
* Correction (photo of N8421B): "Lake 250" in a bold italic serif typeface instead of the thin italic sans.

python3 livery.py <v1_fuselage.stl> <v1_wing_left.stl (unused, kept for the call)> <v2_stl_dir> <out_dir>
"""
import sys, os, json, numpy as np, trimesh, cv2
from shapely.geometry import shape, mapping, Polygon, MultiPolygon
from shapely.ops import unary_union
from scipy.interpolate import RBFInterpolator
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REF = os.path.join(HERE, '..', 'reference')
sys.path.insert(0, HERE)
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
    for k in ('side', 'aft'):                                    # window corners
        a, b = win1[k], win2[k]
        for (i, j) in ((0, 2), (1, 2), (0, 3), (1, 3)):
            A.append((a[i], a[j])); B.append((b[i], b[j]))
    t1, t2 = P1.top(e1 - 2), P2.top(e2 - 2)                     # fin
    for f in (0.35, 0.55, 0.75, 0.95):
        z1, z2 = f * t1, f * t2; A.append((P1.row(z1)[0], z1)); B.append((P2.row(z2)[0], z2))
        A.append((P1.row(z1)[1], z1)); B.append((P2.row(z2)[1], z2))
    return np.array(A), np.array(B)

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

def lake250(box_xz, font=os.path.join('/usr/share/fonts/truetype/freefont', 'FreeSerifBoldItalic.ttf')):
    """'Lake 250' as polygons fitted into the V1 lettering box (mm)."""
    px = 60; f = ImageFont.truetype(font, 200)
    im = Image.new('L', (1400, 300), 0); d = ImageDraw.Draw(im); d.text((20, 20), 'Lake 250', fill=255, font=f)
    a = np.asarray(im) > 127; ys, xs = np.nonzero(a)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    cnts, hier = cv2.findContours(a.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    h_, w_ = a.shape; x0, z0, x1, z1 = box_xz
    sc = min((x1 - x0) / w_, (z1 - z0) / h_)
    polys = {}
    for i, (c, h) in enumerate(zip(cnts, hier[0])):
        p = c[:, 0, :].astype(float); pts = np.c_[x0 + p[:, 0] * sc, z1 - p[:, 1] * sc]
        if len(pts) < 3: continue
        if h[3] < 0: polys[i] = [pts, []]
        else: polys.setdefault(h[3], [None, []])[1].append(pts)
    return unary_union([Polygon(o, holes).buffer(0) for o, holes in polys.values() if o is not None])

def glazing(S):
    """Glazed areas in model mm (x, z), same both sides: hatch (windshield + hatch window) above a frame
    line 0.08 m over the sill and 0.03 m inside the engraved outline; side and aft windows inside their outlines."""
    from shapely.geometry import box
    hatch = [(1.518, 1.029), (1.597, 0.942), (1.703, 0.847), (1.809, 0.800), (2.076, 0.781), (2.330, 0.776),
             (2.344, 0.80), (2.346, 1.069), (2.348, 1.269), (2.340, 1.40), (2.34, 2.0), (1.40, 2.0)]
    h = Polygon(hatch).buffer(-0.03, join_style=2).intersection(box(0, 0.86, 9, 9))
    w1 = box(2.38, 0.945, 3.095, 1.295).buffer(-0.07).buffer(0.05)      # rounded, 0.02 inside the outline
    w2 = box(3.175, 0.97, 3.35, 1.27).buffer(-0.04).buffer(0.025)
    g = unary_union([h, w1, w2])
    return warp_geom(g, lambda a: a * S)

def keepout(S, side):
    """hatch region (above its engraved outline), main wheel and, on the right, the cargo door."""
    from shapely.geometry import box
    hatch = [(1.518, 1.029), (1.597, 0.942), (1.703, 0.847), (1.809, 0.800), (2.076, 0.781), (2.330, 0.776),
             (2.344, 0.80), (2.346, 1.069), (2.348, 1.269), (2.340, 1.40), (2.34, 2.0), (1.40, 2.0)]
    from shapely.geometry import Point
    k = [Polygon(hatch).buffer(0.012), Point(4.02, 0.36).buffer(0.225 + 0.022)]   # + main wheel (retracted), 0.3 mm clear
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
                aft=(3.175 * S, 3.35 * S, 0.97 * S, 1.27 * S))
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
    for side, tb, te, tf in (('L', 'body0', 'engine0', 'float0'), ('R', 'body1', 'engine1', 'float1')):
        body = {c: fn_geom(shape(L1[tb][c])) for c in ('navy', 'blue')}
        # keep the cheatlines clear of the engraved hatch line (and of the starboard cargo door): the V1 stripe
        # top touches the V2 hatch sill by ~0.3 mm, which would leave slivers beyond the groove
        body = {c: g.difference(keepout(S, side)) for c, g in body.items()}
        # nacelle: bounding boxes of the nacelle region (z > 26 mm, x 40..70)
        def nacbox(m):
            c = m.vertices; s = (c[:, 2] > 27.5) & (c[:, 0] > 38) & (c[:, 0] < 70); v = c[s]
            return (v[:, 0].min(), v[:, 2].min(), v[:, 0].max(), v[:, 2].max())
        fa = affine_from_boxes(nacbox(m1), nacbox(m2))
        eng_navy = shape(L1[te]['navy']); parts = list(getattr(eng_navy, 'geoms', [eng_navy]))
        stripe = max(parts, key=lambda p: p.area); letters = [p for p in parts if p is not stripe]
        lb = unary_union(letters).bounds
        box = tuple(np.r_[fa(np.array([lb[:2]]))[0], fa(np.array([lb[2:]]))[0]])
        txt = lake250(box)
        if side == 'R':      # right side is seen from +y: mirror in x so it reads correctly there
            txt = warp_geom(txt, lambda a: np.c_[box[0] + box[2] - a[:, 0], a[:, 1]])
        eng = dict(navy=unary_union([warp_geom(stripe, fa), txt]),
                   blue=warp_geom(shape(L1[te]['blue']), fa))
        # floats: side box of the painted float side. V1: bounds of the float0 material in FINAL.blend (mm).
        # V2: float from geom.wing_float, top = wing lower surface (~ zle) at the float station.
        import geom as G
        le, ch, zle, t = G.wing_station(3.62); x0 = le - 0.02
        fb1 = (45.9, 3.9, 58.8, 14.9); fb2 = (x0 * S, (zle + 0.03 - 0.86) * S, (x0 + 0.88) * S, zle * S)
        ff = affine_from_boxes(fb1, fb2)
        flo = {c: warp_geom(shape(L1[tf][c]), ff) for c in ('navy', 'blue')}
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
