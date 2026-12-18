"""Local wall thickness by inward ray casting from random surface samples (mm)."""
import sys, glob, os, numpy as np, trimesh
for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.stl'))):
    m = trimesh.load(f); n = 20000
    p, fi = trimesh.sample.sample_surface(m, n, seed=1); nr = m.face_normals[fi]
    o = p - nr * 1e-3; loc, ir, _ = m.ray.intersects_location(o, -nr, multiple_hits=False)
    t = np.full(n, np.nan); t[ir] = np.linalg.norm(loc - o[ir], axis=1)
    t = t[~np.isnan(t)]
    print('%-34s median %.2f  p1 %.2f  <0.5mm %.2f%%  <0.8mm %.2f%%' % (os.path.basename(f), np.median(t), np.percentile(t, 1),
          100 * (t < 0.5).mean(), 100 * (t < 0.8).mean()))
