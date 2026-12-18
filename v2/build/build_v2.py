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

def text_solid(lines, heights, width_mm, depth, origin):
    """engraving cutter from text (DejaVu Sans Bold), centred at origin (x along +x, reading from -y side)."""
    px = 40; W = int(width_mm * px); H = int(sum(h * 1.5 for h in heights) * px)
    im = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(im); y = 0
    for t, h in zip(lines, heights):
        f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(h * px * 1.37))
        w = dr.textlength(t, font=f); dr.text(((W - w) / 2, y), t, fill=255, font=f); y += int(h * 1.5 * px)
    a = np.asarray(im) > 127
    cnts, hier = cv2.findContours(a.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    polys = []
    for c, h in zip(cnts, hier[0]):
        if len(c) < 3: continue
        p = c[:, 0, :] / px; p = np.c_[p[:, 0] - W / px / 2, -(p[:, 1] - H / px / 2)]
        ar = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
        outer = h[3] < 0
        if (ar > 0) != outer: p = p[::-1]          # outer CCW, holes CW (Positive fill rule)
        polys.append(p)
    cs = mf.CrossSection([p for p in polys])
    M = mf.Manifold.extrude(cs, depth + 1.0).translate([origin[0], origin[1], origin[2] - depth])
    return G.from_mf(M)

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
    P['nacelle'] = G.diff(P['nacelle'], D.nacelle_cutters() + (D.nacelle_grooves(P['nacelle']) if grooves else []))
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
    fus = G.union([Q[k] for k in ('hull', 'fin', 'stab', 'pylon', 'nacelle', 'wing_center', 'wheel_L', 'wheel_R')])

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

    # ---- stand: oval base, tapered post, D pin; engraved name plate on the base
    zb = zk - 28.0
    base = trimesh.creation.cylinder(radius=1.0, height=1.6, sections=96); base.apply_scale([31, 19, 1])
    base.apply_translation([xs, 0, zb + 0.8])
    bev = trimesh.creation.cylinder(radius=1.0, height=0.6, sections=96); bev.apply_scale([30.4, 18.4, 1]); bev.apply_translation([xs, 0, zb + 1.9])
    sec = []
    for z, r in ((zb + 1.2, 3.4), (zb + 6.0, 2.6), (zk - 1.2, 2.2), (zk - 0.4, 2.2)):
        a_ = np.linspace(0, 2 * np.pi, 40, endpoint=False); sec.append(np.c_[xs + r * np.cos(a_), r * 0.8 * np.sin(a_), np.full(40, z)])
    post = G.loft(sec)
    dpin = d_shape(R_PIN, FLAT + 0.0, DEPTH + 0.4, [xs, 0, zk - 0.6])
    stand = G.union([base, bev, post, dpin])
    txt = text_solid(['N8421B', 'LAKE LA-250 RENEGADE  ·  1:72'], [4.0, 2.2], 54, 0.4, [xs, -9.5, zb + 2.2])
    txt.apply_translation([0, 0, 0])
    stand = G.diff(stand, [txt])

    parts = {'01_Fuselage': fus, '02_Wing_Left': wings['wing_L'], '03_Wing_Right': wings['wing_R'],
             '04_Propeller': prop, '05_Stand': stand}
    spare = prop.copy(); spare.apply_translation([0, 0, -45.0]); parts['06_Propeller_SPARE'] = spare
    info = {'com_mm': com.round(2).tolist(), 'socket_x_mm': xs, 'keel_z_at_socket_mm': round(zk, 2),
            'vent_mm': dict(x=[D.VENT['x0'] * S, D.VENT['x1'] * S], z=[D.VENT['z0'] * S, D.VENT['z1'] * S],
                            floor_y=[[v * S for v in vent_floor[1]], [v * S for v in vent_floor[-1]]])}
    for k, m in parts.items():
        m.export(os.path.join(out, 'N8421B_V2_%s.stl' % k))
        info[k] = dict(watertight=bool(m.is_watertight), bodies=len(m.split(only_watertight=False)),
                       volume_cm3=round(m.volume / 1000, 3), extents_mm=m.extents.round(2).tolist())
    json.dump(info, open(os.path.join(out, 'checks.json'), 'w'), indent=1)
    print(json.dumps(info, indent=1))

if __name__ == '__main__':
    build(sys.argv[1])
