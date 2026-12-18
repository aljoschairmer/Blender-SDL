"""Blender: import V2 part meshes (full size, metres) and render check views.
blender -b -P render_preview.py -- <parts_dir> <out_dir> [views]"""
import bpy, sys, os, glob, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
pdir, out = argv[0], argv[1]; views = argv[2].split(',') if len(argv) > 2 else ['hero', 'side', 'front', 'top', 'rear']
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def mat(name, rgb, rough=0.45):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    return m
white = mat('white', (0.55, 0.56, 0.58), 0.35); grey = mat('grey', (0.25, 0.25, 0.27)); dark = mat('dark', (0.05, 0.05, 0.06), 0.3)
for f in sorted(glob.glob(pdir + '/*.ply')):
    bpy.ops.wm.ply_import(filepath=f)
    o = bpy.context.selected_objects[0]; o.name = os.path.basename(f)[:-4]
    o.data.materials.append(dark if o.name in ('prop', 'wheel_L', 'wheel_R') else white)
    for p in o.data.polygons: p.use_smooth = True
# auto smooth by angle (4.1+): use operator
for o in bpy.data.objects:
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    try: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    except Exception: pass
    o.select_set(False)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.78, 0.82, 0.88, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 4.0; sun.rotation_euler = (math.radians(40), math.radians(10), math.radians(-30))
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.view_settings.view_transform = 'AgX'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
C = Vector((4.3, 0, 1.3))
V = {'hero': ((-4.5, 11.0, 4.0), 'PERSP', 0), 'side': ((4.3, 30, 1.45), 'ORTHO', 9.4), 'front': ((-30, 0, 1.3), 'ORTHO', 12.4),
     'top': ((4.3, 0, 30), 'ORTHO', 12.4), 'rear': ((16, -9, 5), 'PERSP', 0), 'below': ((0.5, 8, -4.5), 'PERSP', 0),
     'cu_cabin_L': ((1.2, -5.0, 2.2), 'PERSP', 0, (2.4, 0, 1.0)), 'cu_cabin_R': ((1.4, 5.0, 2.0), 'PERSP', 0, (2.6, 0, 1.0)),   # +y = starboard
     'cu_tail': ((6.0, 5.5, 3.8), 'PERSP', 0, (8.0, 0, 2.2)), 'cu_nac': ((0.4, 3.0, 3.4), 'PERSP', 0, (3.4, 0, 2.4)),
     'cu_wing': ((3.0, 5.0, 5.5), 'PERSP', 0, (4.3, 3.5, 1.2))}
for v in views:
    pos, typ, osz = V[v][:3]; cam.location = pos; cam.data.type = typ
    if typ == 'ORTHO': cam.data.ortho_scale = osz
    else: cam.data.lens = 50
    tgt = Vector(V[v][3]) if len(V[v]) > 3 else (C if v != 'side' else Vector((4.3, 0, 1.45)))
    if v == 'top': cam.rotation_euler = (0, 0, math.radians(90))
    else: cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, v + '.png'); bpy.ops.render.render(write_still=True)
