"""Fit check: stickers (flat -> back on 3D -> projected to side view) vs original livery texture ink."""
import sys, numpy as np, shapely
import os
S = os.environ['DECAL_BASE']; sys.argv = ['x', S]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stickers import coverage, contours_to_poly
from PIL import Image
from shapely.ops import unary_union
d = np.load(f'{S}/liv/geo/PRES_01_Fuselage.npz'); V, TV, UV, MI, ml = d['V'], d['TV'], d['UV'], d['MI'], list(d['mats'])
ink3 = {k: np.load(f'{S}/wrap/decal_{k}.npz') for k in ('navy', 'blue', 'film')}
def proj(k, side):
    P = ink3[k]['V'][ink3[k]['F']]
    m = (np.sign(P[:, :, 1].mean(1)) == (-1 if side == 'L' else 1)) & (np.abs(P[:, :, 1]).max(1) < 20) & ~((P[:, :, 2].mean(1) > 28) & (P[:, :, 0].mean(1) < 72))
    tr = shapely.polygons(P[m][:, :, [0, 2]])
    tr = tr[shapely.area(tr) > 1e-12]
    return unary_union(shapely.buffer(tr, 1e-4)).buffer(-1e-4)
for tex, mats, side in [('body0', ['hull0', 'fin0'], 'L'), ('body1', ['hull1', 'fin1'], 'R')]:
    sel = np.isin(MI, [ml.index(m) for m in mats])
    Pc = V[TV[sel]].reshape(-1, 3); Uc = UV[sel].reshape(-1, 2)
    X, *_ = np.linalg.lstsq(np.c_[Pc, np.ones(len(Pc))], Uc, rcond=None); su, cu, sv, cv = X[0, 0], X[3, 0], X[2, 1], X[3, 1]
    img = np.array(Image.open(f'{S}/liv/{tex}.png').convert('RGB')); H, W = img.shape[:2]
    to_xz = lambda rc: np.c_[((rc[:, 1] + 0.5) / W - cu) / su, ((1 - (rc[:, 0] + 0.5) / H) - cv) / sv]
    cn, cb = coverage(img)
    orig = unary_union([contours_to_poly(cn, to_xz), contours_to_poly(cb, to_xz)])
    sk = unary_union([proj('navy', side), proj('blue', side)])
    region = unary_union([sk, proj('film', side)]).buffer(0.01)
    o = orig.intersection(region)
    inter = o.intersection(sk).area; uni = o.union(sk).area
    perim = o.length
    print(f'{side}: sticker ink {sk.area:7.2f} mm2, original ink in same area {o.area:7.2f} mm2, IoU {inter/uni*100:.2f} %, '
          f'mean edge offset {(uni-inter)/perim*1000:.1f} um (sym. diff / outline length)')
