"""Build the V2 print parts at 1:72 in millimetres.

python3 build_v2.py <out_dir>
Writes STL parts, an assembled preview PLY per part (same frame), and checks.json.
"""
import sys, os, json, numpy as np, trimesh, manifold3d as mf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom as G, details as D
from PIL import Image, ImageDraw, ImageFont
import cv2

S = 1000.0 / 72.0           # metres full size -> millimetres at 1:72
CL = 0.20                   # fit clearance per side (mm)

def mm(m):
    m = m.copy(); m.apply_scale(S); return m

def box(c, e, rot_y=0.0):
    b = trimesh.creation.box(extents=e)
    if rot_y: b.apply_transform(trimesh.transformations.rotation_matrix(rot_y, [0, 1, 0]))
    b.apply_translation(c); return b

def cyl(r, h, p0, axis, n=40):
    c = trimesh.creation.cylinder(radius=r, height=h, sections=n)
    if axis == 'x': c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
    if axis == 'y': c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    c.apply_translation(p0); return c

def d_shape(r, flat, h, p0, n=48):
    """vertical D-shaped prism (flat side facing +x = aft), bottom at p0[2]."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); pts = np.c_[r * np.cos(a), r * np.sin(a)]
    pts[:, 0] = np.minimum(pts[:, 0], r - flat)
    cs = mf.CrossSection([pts]); M = mf.Manifold.extrude(cs, h).translate([p0[0], p0[1], p0[2]])
    return G.from_mf(M)

STAND = dict(a=33.0, b=20.0, rim=3.2, spine=2.6, cap=16.0, t=1.8, ch=0.4, txt=0.5, foot_dx=9.0)

def text_polys(lines, heights, widths):
    """2D text outlines (DejaVu Sans Bold) per line, each scaled to fit its max width; local u right, v up,
    lines stacked downward from v=0, block centred on u=0. Returns a shapely geometry in mm."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    px = 60; out = []; v0 = 0.0
    for t, h, wmax in zip(lines, heights, widths):
        f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(h * px * 1.37))
        l, tp, r, b = f.getbbox(t); W, H = r - l + 20, b - tp + 20
        im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).text((10 - l, 10 - tp), t, fill=255, font=f)
        a = (np.asarray(im) > 127).astype(np.uint8)
        cnts, hier = cv2.findContours(a, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        polys = []
        for i, (c, hh) in enumerate(zip(cnts, hier[0])):
            if len(c) < 3 or hh[3] >= 0: continue
            holes = [cnts[k][:, 0, :] for k in range(len(cnts)) if hier[0][k][3] == i and len(cnts[k]) >= 3]
            polys.append(Polygon(c[:, 0, :], holes))
        g = unary_union(polys); bx = g.bounds; sc = min(h / ((bx[3] - bx[1]) / px), wmax / ((bx[2] - bx[0]) / px)) / px
        from shapely import affinity
        g = affinity.translate(g, -(bx[0] + bx[2]) / 2, -bx[1])       # u centred, top of glyphs at v=0 (image y down)
        g = affinity.scale(g, sc, -sc, origin=(0, 0))                     # mm, v up; glyph top at 0, baseline at -cap
        hh_ = (bx[3] - bx[1]) * sc
        out.append(affinity.translate(g, 0, v0)); v0 -= hh_ * 1.55
    return unary_union(out)

def make_stand(xs, zb, zk):
    """oval frame base + swept blade post (foot aft, top at the socket). Frame x along the model, mm."""
    from shapely.geometry import Point, box as sbox
    from shapely import affinity
    from shapely.ops import unary_union
    T = STAND; a, b = T['a'], T['b']
    ell = lambda cx, A, B: affinity.scale(Point(cx, 0).buffer(1.0, 128), A, B)
    outer = ell(xs, a, b)
    xf = xs + T['foot_dx']; x_cap = xs - a + T['cap']
    inner = ell(xs, a - T['rim'], b - T['rim'])
    solid_in = unary_union([sbox(xs - a - 1, -T['spine'], xs + a + 1, T['spine']),           # centre spine
                            sbox(xs - a - 1, -b - 1, x_cap, b + 1),                          # front cap / name plate
                            ell(xf, 9.5, 6.0)])                                              # post foot pad
    holes = inner.difference(solid_in).buffer(-1.2).buffer(1.2)                              # 1.2 mm fillets
    plate = outer.difference(holes)
    def ext(g, h, z0):
        from shapely.geometry.polygon import orient                                    # outer CCW, holes CW (Positive rule)
        polys = [orient(p, 1.0) for p in (g.geoms if hasattr(g, 'geoms') else [g])]
        ms = [G.from_mf(mf.Manifold.extrude(mf.CrossSection([np.array(p.exterior.coords)[:-1]] +
              [np.array(r.coords)[:-1] for r in p.interiors]), h).translate([0, 0, z0])) for p in polys]
        return G.union(ms) if len(ms) > 1 else ms[0]
    base = G.union([ext(plate, T['t'], zb), ext(plate.buffer(-T['ch'], join_style=2), T['ch'] + 0.01, zb + T['t'] - 0.005)])
    zt = zb + T['t'] + T['ch']                                                               # plate top
    # raised name plate text, reading from the front (u -> -y, v -> +x)
    xc = x_cap - 1.6; half = lambda x: b * np.sqrt(max(0.0, 1 - ((x - xs) / a) ** 2)) - T['rim'] - 0.6
    txt = text_polys(['N8421B', 'LAKE LA-250'], [4.2, 2.0], [2 * half(xc - 4.2), 2 * half(xc - 9.2)])
    txt = affinity.affine_transform(txt, [0, 1, -1, 0, xc, 0])     # (u, v) -> (x = xc + v, y = -u)
    letters = ext(txt, T['txt'] + 0.2, zt - 0.2)
    # swept blade post: elliptical sections, foot aft and flared, vertical at the top
    secs = []; z0, z1 = zb + 1.0, zk - 0.4; n = 64; ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    for t in np.r_[0.0, np.linspace(0.04, 1.0, 26)]:
        z = z0 + t * (z1 - z0); h = max(0.0, z - zt)
        cx = xs + T['foot_dx'] * (1 - t) ** 1.7
        ax = 6.0 - 3.4 * t + 2.2 * np.exp(-h / 1.3); ay = 3.0 - 0.8 * t + 2.0 * np.exp(-h / 1.3)
        secs.append(np.c_[cx + ax * np.cos(ang), ay * np.sin(ang), np.full(n, z)])
    post = G.loft(secs)
    info = dict(z_plate_top=round(zt, 3), x_cap=round(x_cap, 3), base_mm=[2 * a, 2 * b])
    return G.union([base, letters, post]), info

def build(out):
    os.makedirs(out, exist_ok=True)
    P = G.assemble()
    # V2_NO_GROOVES=1: same parts without the engraved panel lines; the decal pipeline flattens this surface,
    # because a sticker film bridges a 0.25 mm groove instead of following it
    grooves = os.environ.get('V2_NO_GROOVES') != '1'
    if grooves:
        # raised canopy frames, centre bar and keel strip first, then the engraved lines cut through them
        P['hull'] = G.union([P['hull'], D.keel_strip()] + D.canopy_ribs(P['hull']))
        P['hull'] = G.diff(P['hull'], D.hull_cutters(P['hull']))
        P['fin'] = G.diff(P['fin'], D.fin_cutters(P['fin']))
        P['stab'] = G.diff(P['stab'], D.stab_cutters(P['stab']))
        for s, k in ((-1, 'wing_L'), (1, 'wing_R')):
            P[k] = G.diff(P[k], D.wing_cutters(P[k], s))
    P['nacelle'] = G.diff(P['nacelle'], D.nacelle_cutters())
    vent, vent_floor = D.pylon_cutters(P['pylon'])
    P['pylon'] = G.diff(P['pylon'], vent)
    Q = {k: mm(v) for k, v in P.items()}

    # ---- wing joint: tongue on each panel, slot in the fuselage stub
    yr = 0.70 * S; le, ch, zle, t = G.wing_station(0.70); a = G.WING['incidence']
    xc = (le + 0.30 * ch * np.cos(a)) * S; zc = (zle - 0.30 * ch * np.sin(a) + 0.0375 * ch) * S
    tongue_e = (7.0, 4.0, 1.6); slot_e = (7.0 + 2 * CL, 4.3, 1.6 + 2 * CL)
    wings = {}
    for s, k, f in ((-1, 'wing_L', 'float_L'), (1, 'wing_R', 'float_R')):
        tg = box([xc, s * (yr - tongue_e[1] / 2 + 0.05), zc], tongue_e, a)
        wings[k] = G.union([Q[k], Q[f], tg])
    slots = [box([xc, s * (yr - slot_e[1] / 2 + 0.01), zc], slot_e, a) for s in (1, -1)]

    # ---- propeller (blades + spinner) with pin; hole in the nacelle aft face
    zt = G.THRUST_Z * S; xb = G.SPIN_BASE * S
    pin = cyl(0.80, 3.0 + 0.3, [xb - 1.5 + 0.15, 0, zt], 'x')
    prop = G.union([Q['prop'], Q['spinner'], pin])
    hole = cyl(1.0, 3.6, [xb - 1.8 + 0.25, 0, zt], 'x')

    # ---- fuselage
    fus = G.union([Q[k] for k in ('hull', 'roof', 'fin', 'stab', 'pylon', 'nacelle', 'wing_center')])
    fus = G.diff(fus, [mm(c) for c in D.roof_intake()])

    # ---- centre of mass of the whole model -> stand socket
    allm = [fus, wings['wing_L'], wings['wing_R'], prop]
    vol = sum(m.volume for m in allm); com = sum(m.center_mass * m.volume for m in allm) / vol
    xs = round(float(com[0]), 1)
    keel = trimesh.proximity.ProximityQuery(fus)
    ray_o = np.array([[xs, 0, -20]]); loc, _, _ = fus.ray.intersects_location(ray_o, [[0, 0, 1]], multiple_hits=False)
    zk = float(loc[0, 2])
    R_PIN, FLAT, DEPTH = 1.7, 0.45, 5.0
    socket = d_shape(R_PIN + CL, FLAT, DEPTH + 0.3 + 2.0, [xs, 0, zk - 2.0])
    # hollow fore- and afterbody (1.6 mm walls), clear of wing slots, pylon root and stand socket;
    # each cavity drains through two 2.0 mm holes on the keel line
    WALL = 1.6 / S
    cav = [mm(G.hull_cavity(0.75, 3.25, WALL, z_max=1.30)), mm(G.hull_cavity(4.70, 6.70, WALL, z_max=1.25))]
    drains = []
    for xd in (1.00, 3.05, 4.85, 6.55):
        x_ = xd * S; o = np.array([[x_, 0, -20.0]])
        l, _, _ = fus.ray.intersects_location(o, [[0, 0, 1]], multiple_hits=False)
        drains.append(cyl(1.0, 6.0, [x_, 0, float(l[0, 2]) + 1.0], 'z'))
    fus = G.diff(fus, slots + [hole, socket] + cav + drains)

    # ---- stand (after the V1 stand, improved): open oval frame with a centre spine, swept blade post with a
    # filleted foot, raised name plate in the front cap (reads from the front), chamfered top edges
    zb = zk - 28.0
    stand, stand_info = make_stand(xs, zb, zk)
    dpin = d_shape(R_PIN, FLAT + 0.0, DEPTH + 0.4, [xs, 0, zk - 0.6])
    stand = G.union([stand, dpin])

    parts = {'01_Fuselage': fus, '02_Wing_Left': wings['wing_L'], '03_Wing_Right': wings['wing_R'],
             '04_Propeller': prop, '05_Stand': stand}
    spare = prop.copy(); spare.apply_translation([0, 0, -45.0]); parts['06_Propeller_SPARE'] = spare
    info = {'com_mm': com.round(2).tolist(), 'socket_x_mm': xs, 'keel_z_at_socket_mm': round(zk, 2),
            'vent_mm': dict(x=[D.VENT['x0'] * S, D.VENT['x1'] * S], z=[D.VENT['z0'] * S, D.VENT['z1'] * S],
                            floor_y=[[v * S for v in vent_floor[1]], [v * S for v in vent_floor[-1]]]),
            'stand_mm': stand_info,
            'roof_intake_mm': dict(x0=G.ROOF['x0'] * S, depth=G.ROOF['intake_d'] * S, r=G.ROOF['intake_r'] * S, zc=G.ROOF['zc_v'][0] * S),
            'bow_strip_mm': {k: ([v * S for v in G.BOW_STRIP[k]] if isinstance(G.BOW_STRIP[k], list) else G.BOW_STRIP[k] * S)
                             for k in G.BOW_STRIP}}
    for k, m in parts.items():
        m.export(os.path.join(out, 'N8421B_V2_%s.stl' % k))
        info[k] = dict(watertight=bool(m.is_watertight), bodies=len(m.split(only_watertight=False)),
                       volume_cm3=round(m.volume / 1000, 3), extents_mm=m.extents.round(2).tolist())
    json.dump(info, open(os.path.join(out, 'checks.json'), 'w'), indent=1)
    print(json.dumps(info, indent=1))

if __name__ == '__main__':
    build(sys.argv[1])
