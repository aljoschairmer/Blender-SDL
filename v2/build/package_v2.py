"""Build the V2 print-ready ZIP: 6 STL files, parts list (from checks.json), print spec DE/EN, readme, assembly image.
python3 package_v2.py <stl_dir> <assembly_png> <out_zip>"""
import sys, os, json, zipfile, hashlib, trimesh, numpy as np

ROOT = 'N8421B_Lake_Renegade_1-72_V2_PRINT_READY'
PARTS = [('01_Fuselage', 'fuselage / Rumpf (hull, fin, tailplane, pylon, nacelle)'), ('02_Wing_Left', 'left wing + float / linker Fluegel + Schwimmer'),
         ('03_Wing_Right', 'right wing + float / rechter Fluegel + Schwimmer'), ('04_Propeller', 'propeller + spinner / Propeller + Spinner'),
         ('05_Stand', 'display stand / Staender'), ('06_Propeller_SPARE', 'spare propeller / Ersatzpropeller')]

README = """N8421B  Lake LA-250 Renegade  1:72  -  VERSION 2  -  print-ready files / Druckdaten

PRINT ONLY the 6 STL files in folder STL_PRINT_THESE (1 of each).
NUR die 6 STL-Dateien im Ordner STL_PRINT_THESE drucken (je 1 Stueck).

PARTS_Teileliste.txt                       - parts, quantities, dimensions / Teile, Mengen, Masse
PRINT_SPEC_Druckspezifikation_DE_EN.txt    - material and print notes / Material- und Druckhinweise
N8421B_V2_assembly_Montage.png             - how the parts fit together / Montageuebersicht
SHA256SUMS.txt                             - checksums of the STL files / Pruefsummen
"""

SPEC = """N8421B  Lake LA-250 Renegade  1:72  V2  -  DRUCKSPEZIFIKATION (Deutsch)  /  PRINT SPECIFICATION (English below)

DEUTSCH
- Verfahren: SLA / MSLA / DLP. Schichthoehe 0,05 mm oder feiner nach Ihrer Empfehlung.
- Material: zaehes, nicht sproedes Standardharz (z. B. ABS-like / "Tough"), Farbe WEISS oder hellgrau, matt.
  Alternative: Standardharz grau.
- Massstab 1:72, STL in Millimetern, 100 %, nicht skalieren. 6 Dateien im Ordner STL_PRINT_THESE, je 1 Stueck.
- Ausrichtung, Stuetzen, Slicing und Belichtung bitte durch Sie. Keine Fuellung/zusaetzliche Aushoehlung.
- Rumpf (01) ist innen hohl (Wand 1,6 mm, zwei Kammern: Bug/Kabine und Heck). Vier Ablaufloecher Durchmesser 2,0 mm
  liegen auf der Kiellinie bei x = 13,9 / 42,4 / 67,4 / 91,0 mm (x ab Bugspitze): bitte offen lassen, innen
  gruendlich spuelen, trocknen und vollstaendig nachhaerten. Fluegel, Propeller und Staender sind massiv.
- Gravierte Linien (Tueren, Fenster, Ruder): 0,25 mm breit, 0,15 mm tief. Bitte nicht zuspachteln.
- Stuetzen moeglichst NICHT an: Kabinenfenstern, Rumpfseiten, Oberseiten der Tragflaechen, Leitwerk, Schrift am
  Sockel und an Passflaechen (Fluegelzungen, Propellerstift, Staenderstift).
  Bevorzugt an: Rumpfunterseite (Kiel), Fluegelunterseiten, Unterseite Sockel.
- Empfindlich: Propellerblaetter (min. ca. 0,75 mm), Fluegel- und Ruderhinterkanten (ca. 0,3-0,5 mm),
  Hoehenleitwerk. Stuetzen bitte vorsichtig entfernen.
- Passungen: 0,2 mm Spiel je Seite (Fluegelzunge 7,0 x 4,0 x 1,6 mm in Schlitz 7,4 x 4,3 x 2,0 mm; Propellerstift
  D 1,6 mm in Bohrung D 2,0 mm; D-foermiger Staenderstift). Montage durch Kunden (Sekundenkleber).
- Digitale Pruefung: alle Netze geschlossen (wasserdicht), je 1 Koerper, keine geschlossenen Hohlraeume.
  Ein physischer Probedruck ist NICHT erfolgt.
- Bitte vor Fertigung: Machbarkeit, Gesamtpreis inkl. MwSt. und Termin bestaetigen. Vor jeder sichtbaren
  Aenderung an Geometrie oder Massstab bitte Rueckfrage.

ENGLISH
- Process: SLA / MSLA / DLP. Layer height 0.05 mm or finer, as you recommend.
- Material: tough, non-brittle standard resin (e.g. ABS-like / "tough"), WHITE or light grey, matte.
  Fallback: standard grey resin.
- Scale 1:72, STL in millimetres, 100 %, do not rescale. 6 files in folder STL_PRINT_THESE, 1 of each.
- Orientation, supports, slicing and exposure are left to you. Do not add infill or extra hollowing.
- Fuselage (01) is hollow inside (1.6 mm wall, two chambers: bow/cabin and rear). Four 2.0 mm drain holes on
  the keel line at x = 13.9 / 42.4 / 67.4 / 91.0 mm (x from the nose tip): keep open, flush inside thoroughly,
  dry and fully post-cure. Wings, propeller and stand are solid.
- Engraved lines (doors, windows, control surfaces): 0.25 mm wide, 0.15 mm deep. Please do not fill.
- Avoid supports on: cabin windows, fuselage sides, wing upper surfaces, tail, lettering on the base and on
  mating surfaces (wing tongues, propeller pin, stand pin).
  Preferred: hull underside (keel), wing undersides, underside of the base.
- Fragile: propeller blades (min. approx. 0.75 mm), wing and control-surface trailing edges (approx. 0.3-0.5 mm),
  tailplane. Please remove supports carefully.
- Fits: 0.2 mm clearance per side (wing tongue 7.0 x 4.0 x 1.6 mm in slot 7.4 x 4.3 x 2.0 mm; propeller pin
  dia. 1.6 mm in hole dia. 2.0 mm; D-shaped stand pin). Assembly by the customer (CA glue).
- Digital checks: all meshes closed (watertight), one solid each, no sealed internal voids.
  No physical test print has been made.
- Before production, please confirm feasibility, total price incl. VAT and date. Please ask before any visible
  change to geometry or scale.
"""

def main(stl, asm, out_zip):
    c = json.load(open(os.path.join(stl, 'checks.json')))
    L = ['N8421B  Lake LA-250 Renegade  1:72  V2  -  PARTS / TEILELISTE',
         'Print each file ONCE (6 files = 1 complete set incl. spare propeller).',
         'Jede Datei EINMAL drucken (6 Dateien = 1 kompletter Satz inkl. Ersatzpropeller).', '',
         '#  File / Datei                          Qty  X x Y x Z (mm)            Volume    Part / Teil']
    tot = 0.0; B = []
    for k, desc in PARTS:
        e = c[k]['extents_mm']; v = c[k]['volume_cm3']; tot += v
        L.append(f"{k[:2]} N8421B_V2_{k + '.stl':28s}  1   {e[0]:6.2f} x {e[1]:5.2f} x {e[2]:5.2f}   {v:5.2f} cm3  {desc}")
        if k != '06_Propeller_SPARE': B.append(trimesh.load(os.path.join(stl, f'N8421B_V2_{k}.stl')).bounds)
    B = np.array(B); ext = B[:, 1].max(0) - B[:, 0].min(0)
    L += [f"{'':58s}Total net: {tot:5.2f} cm3", '(net part volume, without supports / ohne Stuetzen)', '',
          f'Assembled / Zusammengebaut:  span {ext[1]:.1f} mm  x  length {ext[0]:.1f} mm  x  height on stand {ext[2]:.1f} mm',
          'Units: millimetres, scale 100 %. Files are in assembly position - orient individually.',
          'Einheiten: Millimeter, 100 %. Dateien liegen in Montageposition - bitte einzeln ausrichten.']
    sums = []
    with zipfile.ZipFile(out_zip, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(f'{ROOT}/README_FIRST_ZUERST_LESEN.txt', README)
        z.writestr(f'{ROOT}/PARTS_Teileliste.txt', '\n'.join(L) + '\n')
        z.writestr(f'{ROOT}/PRINT_SPEC_Druckspezifikation_DE_EN.txt', SPEC)
        z.write(asm, f'{ROOT}/N8421B_V2_assembly_Montage.png')
        for k, _ in PARTS:
            f = f'N8421B_V2_{k}.stl'; data = open(os.path.join(stl, f), 'rb').read()
            z.writestr(f'{ROOT}/STL_PRINT_THESE/{f}', data); sums.append(f'{hashlib.sha256(data).hexdigest()}  {f}')
        z.writestr(f'{ROOT}/SHA256SUMS.txt', '\n'.join(sums) + '\n')
    print('\n'.join(L)); print('\n'.join(sums))

if __name__ == '__main__':
    main(*sys.argv[1:4])
