"""Blender: V2 print parts (mm) with the V2 livery textures, rendered as the finished model.
Texture mapping as V1: u = 0.0075 x + 0.025, v = 0.01875 z + 0.0375 (model mm), per side.
Port (-y) faces use *0.png, starboard (+y) faces *1.png. Glazing and prop by face position.
blender -b -P render_livery.py -- <stl_dir> <tex_dir> <out_dir> [views] [samples] [decal_wrap_dir]
With decal_wrap_dir (decals/wrap.py output) the model is plain white and the cut stickers are added as thin
meshes on the surface: the as-built preview of the sticker set.
Environment options: V2_STAND=1 adds the stand; V2_RESIN=1 renders bare light-grey resin; V2_GLB=<path> exports
the textured model (glazing baked into the textures, *g.png) as glTF binary; V2_BLEND=<path> saves the scene
with packed textures. View 'exploded' moves the parts apart (assembly picture)."""
import bpy, bmesh, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
sdir, tdir, out = argv[:3]
views = argv[3].split(',') if len(argv) > 3 else ['hero_L', 'hero_R', 'side_L', 'side_R', 'top', 'front']
if views == ['-']: views = []                     # export only
spp = int(argv[4]) if len(argv) > 4 else 64
DEC = argv[5] if len(argv) > 5 else None
STAND, RESIN = os.environ.get('V2_STAND') == '1', os.environ.get('V2_RESIN') == '1'
GLB, BLEND = os.environ.get('V2_GLB'), os.environ.get('V2_BLEND')
os.makedirs(out, exist_ok=True)
S = 1000 / 72; SU, CU, SV, CV = 0.0075, 0.025, 0.01875, 0.0375
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def pmat(name, rgb, rough=0.4, img=None, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if img:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(tdir, img)); t.extension = 'EXTEND'
        t.interpolation = 'Cubic'; nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = (*rgb, 1)
    return m
M = dict(white=pmat('white', (0.80, 0.80, 0.77), 0.35, coat=0.3), glass=pmat('glass', (0.02, 0.025, 0.035), 0.08, coat=1.0),
         tyre=pmat('tyre', (0.03, 0.03, 0.03), 0.8), prop=pmat('prop', (0.04, 0.04, 0.045), 0.45),
         stand=pmat('stand', (0.022, 0.045, 0.095), 0.45, coat=0.2), gold=pmat('gold', (0.62, 0.42, 0.16), 0.35, metal=0.7), resin=pmat('resin', (0.62, 0.62, 0.60), 0.55),
         black=pmat('black', (0.012, 0.012, 0.013), 0.75))      # matte black bow strip
for k in ('body0', 'body1', 'engine0', 'engine1', 'float0', 'float1'):
    M[k] = pmat(k, None, 0.35, img=(k + 'g.png') if GLB and k.startswith('body') else k + '.png', coat=0.3)

GLASS = bpy.data.images.load(os.path.join(tdir, 'glass.png'))
def add_glass(m):
    """mix the paint with dark glazing where glass.png (same UV) is black."""
    nt = m.node_tree; paint = nt.nodes['Principled BSDF']; outn = nt.nodes['Material Output']
    g = nt.nodes.new('ShaderNodeBsdfPrincipled'); g.inputs['Base Color'].default_value = (0.015, 0.02, 0.03, 1)
    g.inputs['Roughness'].default_value = 0.05; g.inputs['Coat Weight'].default_value = 1.0
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = GLASS; t.extension = 'EXTEND'
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(t.outputs['Color'], mix.inputs['Fac']); nt.links.new(g.outputs['BSDF'], mix.inputs[1])
    nt.links.new(paint.outputs['BSDF'], mix.inputs[2]); nt.links.new(mix.outputs['Shader'], outn.inputs['Surface'])
M['white_fus'] = pmat('white_fus', (0.80, 0.80, 0.77), 0.35, coat=0.3, img='whiteg.png' if GLB else None)
if not GLB:
    for k in ('white_fus', 'body0', 'body1'): add_glass(M[k])

import json
_ck = os.path.join(sdir, 'checks.json')
VENT = json.load(open(_ck)).get('vent_mm') if os.path.exists(_ck) else None
BOW = json.load(open(_ck)).get('bow_strip_mm') if os.path.exists(_ck) else None
STD = json.load(open(_ck)).get('stand_mm') if os.path.exists(_ck) else None
RI = json.load(open(_ck)).get('roof_intake_mm') if os.path.exists(_ck) else None
def in_bow(x, y, z, n):
    # black bow strip (geom.BOW_STRIP / bow_strip_mask): deck strip from the windshield to the stem, nose cap ahead of its seam
    if not BOW or x > BOW['x_end']: return False
    bx, bh = BOW['x'], BOW['hw']; hw = bh[-1]
    for i in range(len(bx) - 1):
        if x <= bx[i + 1]: hw = bh[i] + (bh[i + 1] - bh[i]) * max(0.0, x - bx[i]) / (bx[i + 1] - bx[i]); break
    sx, sz = BOW['cap_sx'], BOW['cap_sz']
    if z > BOW['cap_z0'] - BOW['cap_k'] * x:                 # nose cap: above the chine, ahead of the side-view seam
        xs = sx[-1]
        for i in range(len(sz) - 1):
            if z <= sz[i + 1]: xs = sx[i] + (sx[i + 1] - sx[i]) * (z - sz[i]) / (sz[i + 1] - sz[i]); break
        if x < xs: return True
    return abs(y) < hw and n.z > 0.35 and z > BOW['deck_z0'] + BOW['deck_k'] * (x - BOW['cap_x'])
def bow_bisect(bm):
    # cut the bow faces exactly on the strip's outline planes (geom.bow_strip_planes) so its edges render clean
    if not BOW: return
    bx, bh = BOW['x'], BOW['hw']; lim = BOW['x_end'] + 3.0
    planes = [((bx[i], sg * bh[i], 0), (-sg * (bh[i + 1] - bh[i]), bx[i + 1] - bx[i], 0))       # side edge segments (normal sign irrelevant)
              for sg in (-1, 1) for i in range(len(bx) - 1)]
    sx, sz = BOW['cap_sx'], BOW['cap_sz']
    planes += [((sx[i], 0, sz[i]), (sz[i + 1] - sz[i], 0, -(sx[i + 1] - sx[i]))) for i in range(len(sx) - 1)]   # cap seam
    planes += [((BOW['x_end'], 0, 0), (1, 0, 0)), ((0, 0, BOW['cap_z0']), (BOW['cap_k'], 0, 1)), ((BOW['cap_x'], 0, BOW['deck_z0']), (-BOW['deck_k'], 0, 1))]
    for co, no in planes:
        fs = [f for f in bm.faces if f.calc_center_median().x < lim]
        geom = list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, dist=1e-6)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
def in_vent(x, y, z):
    # recess floor and walls of the pylon side vent (dark opening in the N8421B photo)
    if not VENT or not (VENT['x'][0] - 0.05 < x < VENT['x'][1] + 0.05 and VENT['z'][0] - 0.05 < z < VENT['z'][1] + 0.05): return False
    f = (x - VENT['x'][0]) / (VENT['x'][1] - VENT['x'][0]); fl = VENT['floor_y'][0 if y > 0 else 1]
    return abs(y) < fl[0] + f * (fl[1] - fl[0]) + 0.08

def classify(o, part):
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    if part == 'fus': bow_bisect(bm)
    uv = bm.loops.layers.uv.new('UV')
    names = list(M); [me.materials.append(M[n]) for n in names]; idx = {n: i for i, n in enumerate(names)}
    for f in bm.faces:
        c = f.calc_center_median(); n = f.normal; x, y, z = c
        side = '0' if n.y < 0 else '1'; mat = 'white'
        if part == 'fus':
            if in_bow(x, y, z, n): mat = 'black'
            elif 1.5 * S < x < 2.37 * S and abs(y) < 0.33 and z > 0.95 * S: mat = 'white'      # centre bar between the hatches
            elif in_vent(x, y, z) and abs(n.y) > 0.8: mat = 'glass'                       # vent floor only; reveal stays white
            elif RI and x < RI['x0'] + RI['depth'] + 0.05 and math.hypot(y, z - RI['zc']) < RI['r'] + 0.04: mat = 'glass'   # roof intake: walls and floor dark
            elif z > 27.5 and 38 < x < 70:
                if abs(n.y) > 0.2: mat = 'engine' + side
            elif x > 85 and z > 26 and abs(y) > 2.5: pass          # stabilizer: white
            elif abs(n.y) > 0.5: mat = 'body' + side                # hull sides only, not the vee bottom (deadrise 21-24 deg)
            else: mat = 'white_fus'
        elif part == 'wing':
            if abs(n.y) > 0.2 and z < 16.5 and abs(abs(y) - 3.62 * S) < 4.0: mat = 'float' + side
        elif part == 'prop':
            r = math.hypot(y, z - 2.32 * S); sp = (x / S - 4.765) / 0.495       # spinner: keep in step with geom.SPIN_*
            rs = 0.17 * max(0.0, 1 - min(max(sp, 0.0), 1.0) ** 1.4) ** 0.65
            mat = 'white' if (sp < 0 and r < 0.17 * S) or (0 <= sp <= 1.01 and r < (rs + 0.006) * S) else 'prop'
        elif part == 'stand':                                    # navy stand, gold raised name plate letters
            mat = 'gold' if STD and x < STD['x_cap'] and z > STD['z_plate_top'] + 0.02 else 'stand'
        if DEC and mat not in ('tyre', 'prop', 'stand', 'gold'): mat = 'white'
        if RESIN: mat = 'resin'
        f.material_index = idx[mat]
        for l in f.loops: co = l.vert.co; l[uv].uv = (SU * co.x + CU, SV * co.z + CV)
    bm.to_mesh(me); bm.free()

parts = {'01_Fuselage': 'fus', '02_Wing_Left': 'wing', '03_Wing_Right': 'wing', '04_Propeller': 'prop'}
if STAND: parts['05_Stand'] = 'stand'
for k, part in parts.items():
    bpy.ops.wm.stl_import(filepath=os.path.join(sdir, 'N8421B_V2_%s.stl' % k))
    o = bpy.context.selected_objects[0]; o.name = k; classify(o, part)
    bpy.context.view_layer.objects.active = o
    # fuselage: 45 deg, so the chine (crease >= 50 deg from x 0.05 back, with the bow lip) renders as one crisp edge
    # up to the nose cap; with 35 deg the old fading crease flickered between sharp and smooth near the bow
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(45 if part == 'fus' else 35)); o.scale = (0.072,) * 3; o.select_set(False)

if DEC:
    import numpy as np
    dm = dict(navy=pmat('d_navy', (0.0024, 0.0144, 0.0395), 0.3, coat=0.5), blue=pmat('d_blue', (0.0296, 0.117, 0.188), 0.3, coat=0.5),
              win=pmat('d_win', (0.020, 0.050, 0.070), 0.05, coat=1.0), film=pmat('d_film', (0.80, 0.80, 0.77), 0.15, coat=0.6),
              black=pmat('d_black', (0.012, 0.012, 0.013), 0.7))
    for k, mt in dm.items():
        d = np.load(os.path.join(DEC, 'decal_%s.npz' % k)); V, F = d['V'], d['F']
        me = bpy.data.meshes.new('decal_' + k); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
        ob = bpy.data.objects.new('decal_' + k, me); sc.collection.objects.link(ob); me.materials.append(mt)
        ob.scale = (0.072,) * 3
        for pl in me.polygons: pl.use_smooth = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.80, 0.84, 0.90, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.45
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.5; sun.data.angle = math.radians(8); sun.rotation_euler = (math.radians(40), math.radians(10), math.radians(-30))
sc.render.engine = 'CYCLES'; sc.cycles.samples = spp; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.view_settings.view_transform = 'AgX'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
C = Vector((4.3, 0, 1.3))
V = {'hero_L': ((-4.5, -11.0, 4.0), 'PERSP', 0), 'hero_R': ((-4.5, 11.0, 4.0), 'PERSP', 0),
     'side_L': ((4.3, -30, 1.45), 'ORTHO', 9.4), 'side_R': ((4.3, 30, 1.45), 'ORTHO', 9.4),
     'front': ((-30, 0, 1.3), 'ORTHO', 12.4), 'top': ((4.3, 0, 30), 'ORTHO', 12.4), 'rear': ((16, -9, 5), 'PERSP', 0),
     'cu_cabin_L': ((1.2, -5.0, 2.2), 'PERSP', 0, (2.4, 0, 1.0)), 'cu_cabin_R': ((1.4, 5.0, 2.0), 'PERSP', 0, (2.6, 0, 1.0)), 'cu_tail': ((6.0, -5.5, 3.8), 'PERSP', 0, (8.0, 0, 2.2)),
     'cu_nac': ((0.4, -3.0, 3.4), 'PERSP', 0, (3.4, 0, 2.4)), 'cu_nac_aft': ((6.2, -2.6, 3.0), 'PERSP', 0, (4.3, 0, 2.2)),
     'photo_L': ((-1.6, -9.8, 1.0), 'PERSP', 0, (4.3, 0, 1.7)),
     'cu_bow_bot': ((-1.2, -3.6, -1.6), 'PERSP', 0, (1.3, 0, 0.35)),
     'cu_aft_low': ((11.0, -5.2, 0.5), 'PERSP', 0, (6.2, 0, 0.75)), 'cu_wing_low': ((2.2, -5.5, -0.3), 'PERSP', 0, (3.6, 0, 0.55)),
     'cu_under': ((3.0, -6.5, -2.6), 'PERSP', 0, (4.6, 0, 0.45)), 'cu_under_aft': ((9.5, -4.0, -1.5), 'PERSP', 0, (5.8, 0, 0.6)),
     'cu_notch': ((6.6, -3.6, 3.2), 'PERSP', 0, (8.3, 0, 2.6)),
     'cu_nose_L': ((-1.6, -2.6, 1.2), 'PERSP', 0, (0.55, 0, 0.75)), 'cu_nose_F': ((-3.2, -0.9, 1.1), 'PERSP', 0, (0.3, 0, 0.75)),
     'cu_nose_R': ((-1.6, 2.6, 1.2), 'PERSP', 0, (0.55, 0, 0.75)),
     # placement guide for the sticker sheet: 135 mm across 1600 px, centred on model x 60, z 23 mm
     'guide_L': ((4.32, -30, 1.656), 'ORTHO', 9.72, (4.32, 0, 1.656)), 'guide_R': ((4.32, 30, 1.656), 'ORTHO', 9.72, (4.32, 0, 1.656))}
V['exploded'] = ((-5.0, -12.5, 5.5), 'PERSP', 0, (4.3, 0, 0.6))
V['pres_L'] = ((-5.5, -13.5, 3.2), 'PERSP', 0, (4.3, 0, 0.4)); V['pres_R'] = ((-5.5, 13.5, 3.2), 'PERSP', 0, (4.3, 0, 0.4))
V['rear'] = ((17.5, -10.0, 5.0), 'PERSP', 0, (4.3, 0, 0.6)); V['photo_match'] = ((0, 0, 0), 'PERSP', 0, (1, 0, 0))
if GLB:
    bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', use_selection=False, export_apply=True)
if BLEND:
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
OFF = {'02_Wing_Left': (0, -1.6, 0), '03_Wing_Right': (0, 1.6, 0), '04_Propeller': (1.3, 0, 0), '05_Stand': (0, 0, -1.4)}
for v in views:
    for k, d in OFF.items():
        if k in bpy.data.objects: bpy.data.objects[k].location = d if v == 'exploded' else (0, 0, 0)
    pos, typ, osz = V[v][:3]; cam.location = pos; cam.data.type = typ
    if typ == 'ORTHO': cam.data.ortho_scale = osz
    else: cam.data.lens = 50
    tgt = Vector(V[v][3]) if len(V[v]) > 3 else (Vector((4.3, 0, 1.45)) if v.startswith('side') else C)
    if v == 'top': cam.rotation_euler = (0, 0, math.radians(90))
    else: cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    if v == 'photo_match':          # camera solved from a reference photo (scratch tool, not a deliverable view)
        import json as _j; from mathutils import Matrix
        cj = _j.load(open(os.environ['V2_CAM'])); rv = Vector(cj['rv']); ang = rv.length
        Rm = Matrix.Rotation(ang, 3, rv.normalized()) if ang > 0 else Matrix.Identity(3)   # world -> camera (OpenCV rows)
        fx, fy, fz = Rm[0], Rm[1], Rm[2]
        M = Matrix(((fx[0], -fy[0], -fz[0]), (fx[1], -fy[1], -fz[1]), (fx[2], -fy[2], -fz[2])))
        cam.location = Vector(cj['C']); cam.rotation_euler = M.to_euler(); cam.data.type = 'PERSP'
        cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0; cam.data.lens = cj['f'] * 36.0 / cj['W']
        sc.render.resolution_x, sc.render.resolution_y = cj['W'], cj['H']; sc.render.film_transparent = True
    sc.render.filepath = os.path.join(out, v + '.png'); bpy.ops.render.render(write_still=True)
