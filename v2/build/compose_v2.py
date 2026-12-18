"""Collect the V2 deliverables from a build run into the v2/ folder: renders (single views and composed sheets),
sticker files, web model, final .blend. The print ZIP is made separately by package_v2.py.

python3 compose_v2.py <work_dir> <v2_dir>
work_dir holds fr/{painted,resin,decals}, rdec/, sheet/, final/ as written by the build chain."""
import sys, os, shutil
from PIL import Image, ImageDraw, ImageFont

W, OUT = sys.argv[1], sys.argv[2]
R = os.path.join(OUT, 'renders'); DEC = os.path.join(OUT, 'decals'); WEB = os.path.join(OUT, 'web')
for d in (R, DEC, WEB): os.makedirs(d, exist_ok=True)
FB = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'; FR = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
fb = lambda s: ImageFont.truetype(FB, s); fr = lambda s: ImageFont.truetype(FR, s)
img = lambda *p: Image.open(os.path.join(W, *p)).convert('RGB')

def save(im, name, folder=R): im.save(os.path.join(folder, name), optimize=True)

def grid(tiles, labels, title, cols=2, tw=800, th=450):
    rows = (len(tiles) + cols - 1) // cols
    g = Image.new('RGB', (cols * tw, rows * th + 60), 'white'); d = ImageDraw.Draw(g)
    d.text((20, 14), title, font=fb(30), fill='black')
    for i, (t, l) in enumerate(zip(tiles, labels)):
        x, y = (i % cols) * tw, 60 + (i // cols) * th
        g.paste(t.resize((tw, th), Image.LANCZOS), (x, y)); d.text((x + 14, y + 10), l, font=fb(24), fill='white')
    return g

# 01 painted
save(img('fr', 'painted', 'pres_L.png'), '01_painted_presentation.png')
save(img('fr', 'painted', 'pres_R.png'), '01b_painted_right.png')
save(img('fr', 'painted', 'rear.png'), '01c_painted_rear.png')
# 02 painted views, 03 resin views
save(grid([img('fr', 'painted', v + '.png') for v in ('side_L', 'side_R', 'top', 'front')], ['Left', 'Right', 'Top', 'Front'],
          'N8421B 1:72 V2 - painted (livery as stickers)'), '02_painted_views.png')
save(grid([img('fr', 'resin', v + '.png') for v in ('side_L', 'top', 'front', 'rear')], ['Left', 'Top', 'Front', 'Rear'],
          'N8421B 1:72 V2 - resin print, unpainted'), '03_resin_views.png')
# 03b resin details: crops of the resin presentation view
p = img('fr', 'resin', 'pres_L.png')
crops = [((400, 290, 820, 560), 'Cabin, hatches, windows, roof fairing'), ((600, 120, 1000, 390), 'Nacelle, pylon window, intakes'),
         ((980, 60, 1420, 560), 'Fin, rudder cut-out, tailplane')]
tiles = []
for b, l in crops:
    c = p.crop(b); c = c.resize((int(c.size[0] * 520 / c.size[1]), 520), Image.LANCZOS); tiles.append((c, l))
g = Image.new('RGB', (sum(t.size[0] for t, _ in tiles) + 20 * (len(tiles) - 1), 580), 'white'); d = ImageDraw.Draw(g); x = 0
d.text((14, 12), 'N8421B 1:72 V2 - resin details', font=fb(30), fill='black')
for t, l in tiles:
    g.paste(t, (x, 60)); d.text((x + 12, 70), l, font=fb(22), fill='white'); x += t.size[0] + 20
save(g, '03b_resin_details.png')
# 04 actual size: top view is orthographic, 12.4 m full size across 1600 px
im = img('fr', 'painted', 'top.png'); d = ImageDraw.Draw(im); ppm = 1600 / (12.4 * 1000 / 72)
x0, y0 = 60, 860
d.rectangle([x0, y0 - 14, x0 + 100 * ppm, y0], fill='white')
for k in range(0, 101, 10):
    d.line([x0 + k * ppm, y0 - 14, x0 + k * ppm, y0 - (30 if k % 50 == 0 else 22)], fill='white', width=2)
d.text((x0, y0 - 64), '100 mm', font=fb(28), fill='white')
cx, cy = 1050, 640; d.rectangle([cx, cy, cx + 85.6 * ppm, cy + 54 * ppm], outline='white', width=3)
d.text((cx + 10, cy + 10), 'bank card\n85.6 x 54 mm', font=fr(22), fill='white')
d.text((40, 20), 'Actual size: span 160.9 mm, length 119.2 mm, height on stand 73.6 mm', font=fb(26), fill='white')
save(im, '04_scale_reference.png')
# 05 assembly
im = img('fr', 'resin', 'exploded.png'); d = ImageDraw.Draw(im)
d.text((30, 20), 'N8421B 1:72 V2 - assembly (glue: thin CA / superglue)', font=fb(34), fill='white')
y = 750
for t in ['1  Wings 02 (left) + 03 (right): slide the root tongues into the fuselage slots, glue',
          '2  Propeller 04: pin into the nacelle rear bore, glue (06 = spare)',
          '3  Stand 05: D-shaped pin into the socket under the hull, glue',
          'Fit clearance 0.2 mm per side - dry-fit first, never force']:
    d.text((30, y), t, font=fr(28), fill='white'); y += 38
save(im, '05_assembly.png'); im.save(os.path.join(W, 'N8421B_V2_assembly.png'))
# 06 stickers on the model
a, b = img('fr', 'decals', 'pres_L.png'), img('fr', 'decals', 'pres_R.png')
g = Image.new('RGB', (1600, 510), 'white'); g.paste(a.resize((800, 450), Image.LANCZOS), (0, 60)); g.paste(b.resize((800, 450), Image.LANCZOS), (800, 60))
ImageDraw.Draw(g).text((14, 14), 'N8421B 1:72 V2 - the cut sticker set mapped onto the model (as built)', font=fb(28), fill='black')
save(g, '06_stickers_on_model.png')
# decals
for f in ('N8421B_V2_stickers_1-72.pdf', 'N8421B_V2_stickers_1-72.svg'): shutil.copy(os.path.join(W, 'sheet', f), os.path.join(DEC, f))
save(img('sheet', 'pg-1.png'), 'N8421B_V2_stickers_preview.png', DEC)
g = Image.new('RGB', (1600, 1860), 'white'); d = ImageDraw.Draw(g)
d.text((20, 15), 'N8421B 1:72 V2 - sticker placement (left above, right below). Registration position from N8407W, not N8421B-verified.', font=fb(24), fill='black')
g.paste(img('rdec', 'guide_L.png'), (0, 60)); g.paste(img('rdec', 'guide_R.png'), (0, 960))
save(g, 'N8421B_V2_sticker_placement.png', DEC)
# web model, final blend
shutil.copy(os.path.join(W, 'final', 'N8421B_V2.glb'), os.path.join(WEB, 'N8421B_V2.glb'))
shutil.copy(os.path.join(W, 'final', 'N8421B_Lake_Renegade_1-72_V2_FINAL.blend'), os.path.join(OUT, 'N8421B_Lake_Renegade_1-72_V2_FINAL.blend'))
print('ok')
