"""A4 print&cut sticker sheet (PDF with CutContour spot colour + SVG), placement guide, instructions."""
import sys, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sticker_set import build, parts, NAVY, BLUE, WIN, BLACK
from shapely import affinity
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import CMYKColorSep, Color, black
from reportlab.lib.utils import ImageReader

OUTDIR = sys.argv[1]; RF = sys.argv[2]
A4W, A4H = 210, 297; M = 10
COLS = {'navy': NAVY, 'blue': BLUE, 'win': WIN, 'black': BLACK}
SPARE = {'registration N8421B', 'nacelle Lake 250', 'wing float stripe', 'aft window', 'cheatline end tab'}
def opt(fmt, *labels):
    """'fmt' with the ids filled in, or '' when no such sticker exists."""
    q = ids(*labels); return fmt % q if q else ''

def ids(*labels):
    """'L4/R4' style id list for the given sticker names (both sides)."""
    out = []
    for lb in labels:
        q = [o['id'] for o in stk if o['label'] == lb or o['label'].startswith(lb + ' (')]
        if q: out.append('/'.join(q))
    return ', '.join(out)

stk = build()
# ---- shelf packing: set A (main) + set B (complete spare) ----
GAP = 3.0; LBL = 2.6
avail_w = A4W - 2 * M
def lblw(o, tag): return len(o['id'] + tag) * 1.45 + 0.5
def pack(objs, tag, top):
    objs = sorted(objs, key=lambda o: -o['h'])
    out = []; x = M; y = top; shelf_h = 0
    for o in objs:
        w, h = max(o['w'], lblw(o, tag)), o['h'] + LBL
        if x + w > M + avail_w:
            x = M; y -= shelf_h + GAP; shelf_h = 0
        out.append((o, tag, x, y - h)); x += w + GAP; shelf_h = max(shelf_h, h)
    return out, y - shelf_h
place, yA = pack(stk, '', A4H - 32)
SEP = yA - 6
placeB, bottom = pack(stk, '*', SEP - 4)
place += placeB
assert bottom > 30, f'sheet overflow, bottom at {bottom:.1f} mm'

def rings(g):
    for p in parts(g):
        yield list(p.exterior.coords), [list(r.coords) for r in p.interiors]

# ---------------- PDF ----------------
cut_col = CMYKColorSep(0, 1, 0, 0, spotName='CutContour', density=1)
pdf = canvas.Canvas(f'{OUTDIR}/N8421B_V2_stickers_1-72.pdf', pagesize=(A4W * mm, A4H * mm))
pdf.setTitle('N8421B Lake LA-250 Renegade 1:72 V2 - exact-fit sticker sheet')

def path_from(g, ox, oy):
    p = pdf.beginPath()
    for ext, holes in rings(g):
        for ring in [ext] + holes:
            p.moveTo((ox + ring[0][0]) * mm, (oy + ring[0][1]) * mm)
            for xx, yy in ring[1:]: p.lineTo((ox + xx) * mm, (oy + yy) * mm)
            p.close()
    return p

def header(title, sub):
    pdf.setFillColor(black); pdf.setFont('Helvetica-Bold', 13); pdf.drawString(M * mm, (A4H - 14) * mm, title)
    pdf.setFont('Helvetica', 7.5)
    for i, t in enumerate(sub): pdf.drawString(M * mm, (A4H - 19.5 - 3.6 * i) * mm, t)

header('N8421B  Lake LA-250 Renegade  1:72  V2  -  exact-fit stickers / passgenaue Aufkleber',
       ['PRINT AT 100 % (no "fit to page"). Check the 50 mm bar and 10 mm square below. Magenta hairline = spot colour "CutContour" (cut path, not printed).',
        'Shapes are unrolled from the 3D model surface (true size, distortion mostly < 1 %). L = left side, R = right side. Names: page 3. Placement: page 2.'])
for o, tag, ox, oy in place:
    for k in ('win', 'black', 'navy', 'blue'):
        if k in o['layers'] and not o['layers'][k].is_empty:
            c = COLS[k]; pdf.setFillColorRGB(c[0] / 255, c[1] / 255, c[2] / 255)
            pdf.drawPath(path_from(o['layers'][k], ox, oy), stroke=0, fill=1, fillMode=0)
    pdf.setStrokeColor(cut_col); pdf.setLineWidth(0.25)
    pdf.drawPath(path_from(o['cut'], ox, oy), stroke=1, fill=0)
    pdf.setFillColor(black); pdf.setFont('Helvetica-Bold', 5.5)
    pdf.drawString(ox * mm, (oy + o['h'] + 0.6) * mm, f"{o['id']}{tag}")
pdf.setDash(2, 2); pdf.setStrokeColor(black); pdf.setLineWidth(0.3)
pdf.line(M * mm, SEP * mm, (A4W - M) * mm, SEP * mm); pdf.setDash()
pdf.setFont('Helvetica', 6.5); pdf.drawString(M * mm, (SEP + 1.2) * mm, 'Set A')
pdf.drawString(M * mm, (SEP - 3.2) * mm, 'Set B (*) = complete spare set / kompletter Ersatzsatz')
# calibration
yb = 18
pdf.setFillColor(black); pdf.rect(M * mm, yb * mm, 50 * mm, 1.2 * mm, stroke=0, fill=1)
for k in range(0, 51, 10): pdf.rect((M + k) * mm, (yb + 1.2) * mm, 0.3 * mm, 1.5 * mm, stroke=0, fill=1)
pdf.setFont('Helvetica', 6.5); pdf.drawString((M + 53) * mm, (yb + 0.3) * mm, '50 mm')
pdf.setLineWidth(0.3); pdf.setStrokeColor(black); pdf.rect((M + 70) * mm, (yb - 2) * mm, 10 * mm, 10 * mm, stroke=1, fill=0)
pdf.drawString((M + 82) * mm, (yb + 0.3) * mm, '10 x 10 mm')
pdf.setFont('Helvetica', 6)
pdf.drawString(M * mm, 10 * mm, 'Colours (sRGB): navy #082038  blue #306078  windows #273F4B  bow strip #101010 (matte)  (white = model / clear film).  '
               'Source: V2 livery (v2/build/livery.py), unrolled from the V2 print surface with LSCM + ARAP.')
pdf.showPage()

# ---------------- page 2: placement guide ----------------
header('Placement guide / Platzierung', ['Numbers match the sticker sheet; each dot marks the centre of that sticker. Orthographic side views of the painted model.',
                                         'Glue wings and stand first. Long cheatlines come in two parts (front / rear) that butt together.'])
PX = 1600 / 135.0   # render_livery.py guide views: 135 mm over 1600 px, centre x=60 z=23
for i, (side, img) in enumerate([('L', 'guide_L.png'), ('R', 'guide_R.png')]):
    W_mm = 190; H_mm = W_mm * 900 / 1600; ox = M; oy = A4H - 30 - (i + 1) * (H_mm + 12)
    pdf.drawImage(ImageReader(f'{RF}/{img}'), ox * mm, oy * mm, W_mm * mm, H_mm * mm)
    s = W_mm / 1600.0
    pdf.setFont('Helvetica-Bold', 8); pdf.drawString(ox * mm, (oy + H_mm + 2) * mm, 'LEFT side / linke Seite' if side == 'L' else 'RIGHT side / rechte Seite')
    for o in [q for q in stk if q['side'] == side]:
        a = o['pos3d']; X = 800 + (a[0] - 60) * PX * (1 if side == 'L' else -1); Z = 450 - (a[2] - 23) * PX
        cx, cy = ox + X * s, oy + H_mm - Z * s
        pdf.setFillColorRGB(0.85, 0.1, 0.1); pdf.circle(cx * mm, cy * mm, 2.1 * mm, stroke=0, fill=1)
        pdf.setFillColorRGB(1, 1, 1); pdf.setFont('Helvetica-Bold', 5.2); pdf.drawCentredString(cx * mm, (cy - 0.7) * mm, o['id'])
    pdf.setFillColor(black)
pdf.showPage()

# ---------------- page 3: instructions ----------------
header('How to make and apply / Herstellung und Anbringen', [])
txt = [
 ('EN', ''),
 ('', 'Best: print & cut on CLEAR glossy sticker foil (inkjet or laser), cutter reads the "CutContour" path (Silhouette, Cricut, Brother ScanNCut, or any sign shop).'),
 ('', 'Alternative: print on CLEAR waterslide decal paper, seal with clear varnish, cut along the magenta line by hand, soak and slide on.'),
 ('', 'White is not printed: the white model shows through the clear film. Print at 100 %, check the 50 mm bar and the 10 mm square.'),
 ('', 'Order: bow strip (' + ids('bow strip') + ', left and right half meet on the centre line) -> windows (' + ids('windshield', 'side window', 'aft window') + ') -> cheatline front (' + ids('cheatline front + RENEGADE') + ') -> cheatline rear (' + ids('cheatline rear') + ')' + opt(' -> lower rear strip (%s)', 'cheatline lower rear')),
 ('', '-> registration (' + ids('registration N8421B') + ') -> fin stripes (' + ids('fin stripe upper', 'fin stripe lower') + ') -> nacelle (' + ids('nacelle Lake 250') + ') -> floats (' + ids('wing float stripe') + ').'),
 ('', 'Glue wings and stand first. Front and rear cheatline parts butt together. Windshield (' + ids('windshield') + ') wraps over the roof to the centre line (~3 % stretch).'),
 ('', 'Use tweezers and a soft cloth. Nacelle sticker (' + ids('nacelle Lake 250') + ') sits on a doubly curved surface (~5 % stretch): warm gently with a hair dryer and press on.'),
 ('', 'Engraved panel lines: the film bridges them; press the film into the line with a toothpick if you want it to show.'),
 ('', 'Finish with a thin coat of clear satin varnish so the film edges disappear.'),
 ('DE', ''),
 ('', 'Am besten: Print & Cut auf KLARER, glaenzender Aufkleberfolie; der Plotter schneidet entlang "CutContour" (Silhouette, Cricut, ScanNCut, Werbetechnik).'),
 ('', 'Alternative: auf KLARES Wasserschiebebild-Papier drucken, mit Klarlack versiegeln, an der Magenta-Linie ausschneiden, einweichen, aufschieben.'),
 ('', 'Weiss wird nicht gedruckt: das weisse Modell scheint durch die klare Folie. Mit 100 % drucken, 50-mm-Balken und 10-mm-Quadrat nachmessen.'),
 ('', 'Reihenfolge: schwarzer Bugstreifen (' + ids('bow strip') + ', linke und rechte Haelfte stossen auf der Mittellinie) -> Fenster (' + ids('windshield', 'side window', 'aft window') + ') -> Zierstreifen vorne (' + ids('cheatline front + RENEGADE') + ') -> hinten (' + ids('cheatline rear') + ')' + opt(' -> unterer Streifen hinten (%s)', 'cheatline lower rear')),
 ('', '-> Kennzeichen (' + ids('registration N8421B') + ') -> Finnenstreifen (' + ids('fin stripe upper', 'fin stripe lower') + ') -> Gondel (' + ids('nacelle Lake 250') + ') -> Schwimmer (' + ids('wing float stripe') + ').'),
 ('', 'Fluegel und Staender vorher kleben. Vorderer und hinterer Zierstreifen stossen aneinander. Frontscheibe (' + ids('windshield') + ') laeuft ueber das Dach bis zur Mittellinie (~3 % Dehnung).'),
 ('', 'Mit Pinzette und weichem Tuch andruecken. Gondel-Aufkleber (' + ids('nacelle Lake 250') + ') liegt auf doppelt gekruemmter Flaeche (~5 % Dehnung): leicht foehnen und andruecken.'),
 ('', 'Gravierte Blechstoesse: die Folie ueberbrueckt sie; wer sie sehen will, drueckt die Folie mit einem Zahnstocher in die Linie.'),
 ('', 'Zum Schluss duenn seidenmatt klarlackieren, dann verschwinden die Folienkanten.'),
]
y = A4H - 28
for tag, t in txt:
    if tag: pdf.setFont('Helvetica-Bold', 9); pdf.drawString(M * mm, y * mm, tag); y -= 5; continue
    pdf.setFont('Helvetica', 7.2); pdf.drawString(M * mm, y * mm, t); y -= 4.4
y -= 4
pdf.setFont('Helvetica-Bold', 8); pdf.drawString(M * mm, y * mm, 'Sticker list / Liste'); y -= 4.5
pdf.setFont('Courier', 6.8)
pdf.drawString(M * mm, y * mm, 'ID   name                        size (mm)      cut pieces  stretch p95'); y -= 3.6
for o in stk:
    s = o['src']; n = len(parts(o['cut']))
    pdf.drawString(M * mm, y * mm, f"{o['id']:4s} {o['label']:27s} {o['w']:5.1f} x {o['h']:4.1f}    {n}           {s['strain_p95']*100:.1f} %")
    y -= 3.4
pdf.showPage(); pdf.save()

# ---------------- SVG of page 1 ----------------
def svg_path(g, ox, oy):
    d = []
    for ext, holes in rings(g):
        for ring in [ext] + holes:
            d.append('M ' + ' L '.join(f'{ox + x:.3f},{A4H - (oy + y):.3f}' for x, y in ring) + ' Z')
    return ' '.join(d)
L = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{A4W}mm" height="{A4H}mm" viewBox="0 0 {A4W} {A4H}">',
     '<title>N8421B 1:72 V2 exact-fit stickers</title>', '<g id="artwork">']
for o, tag, ox, oy in place:
    for k in ('win', 'black', 'navy', 'blue'):
        if k in o['layers'] and not o['layers'][k].is_empty:
            c = COLS[k]; L.append(f'<path fill="rgb{c}" fill-rule="evenodd" d="{svg_path(o["layers"][k], ox, oy)}"/>')
    L.append(f'<text x="{ox:.2f}" y="{A4H - (oy + o["h"] + 0.8):.2f}" font-family="Helvetica,Arial" font-size="1.9" font-weight="bold">{o["id"]}{tag}</text>')
L.append('</g><g id="CutContour" fill="none" stroke="#EC008C" stroke-width="0.1">')
for o, tag, ox, oy in place: L.append(f'<path d="{svg_path(o["cut"], ox, oy)}"/>')
L.append(f'</g><g id="calibration"><rect x="{M}" y="{A4H - yb - 1.2}" width="50" height="1.2"/><text x="{M + 53}" y="{A4H - yb}" font-size="2.3" font-family="Helvetica,Arial">50 mm</text>'
         f'<rect x="{M + 70}" y="{A4H - yb - 8}" width="10" height="10" fill="none" stroke="#000" stroke-width="0.1"/></g></svg>')
open(f'{OUTDIR}/N8421B_V2_stickers_1-72.svg', 'w').write('\n'.join(L))
print('placed', len(place), 'stickers; lowest shelf at', round(bottom, 1), 'mm')
