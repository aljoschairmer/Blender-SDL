# N8421B · Lake LA-250 Renegade · 1:72 — Version 2.0 (full remodel): plan

Status: **preparation only, modelling not started.** Version 1 (everything in the repository root) stays unchanged; all V2 work lives in `v2/`.

## Goal
Same as V1: a print-ready 1:72 resin model of N8421B (gift, print shop in Vienna, budget about €50). New in V2: the airframe is **modelled from scratch** from a fully evaluated reference set, aiming for the highest accuracy that the sources allow. Every dimension is traced to a source, or marked NOT VERIFIED.

## Fixed facts (sources: V1 `REPORT.md`, section 3)
| Item | Value | Source / confidence |
|---|---|---|
| Aircraft | Aerofab LAKE 250 (LA-250 Renegade), s/n 86, airworthiness 1989-03-10, 6 seats | registry (airport-data, FAA mirror) |
| Length | 8.64 m (28 ft 4 in) vs 28 ft 2 in (AOPA 1986) vs 28.3 ft (Lake club 1997) | conflict of 0.6 %: resolve in phase 1 |
| Span | 11.58 m (38 ft); club sheet 38.3 ft | high / medium |
| Height | 3.05 m (10 ft), on gear | high |
| Propeller | 3 blades, 76 in (1.93 m), pusher | TCDS 1A13 + AOPA |
| Tail layout | tailplane above the propeller axis; rudder completely below the tailplane | AOPA Pilot, Mar 1986 |
| Attitude on gear | about 5° nose-up | V1 photo overlays (N8407W, N218L) |
| Fin top | 3.31 m above the keel; fin above tailplane ≈ 0.7–0.76 m | V1 overlays, 2 sister aircraft |

## Reference inventory
Photos are used for measurement only and are **never** copied into the repository (copyright). Each one is recorded with its source so it can be fetched again.

| Ref | Aircraft / type | View | Best use |
|---|---|---|---|
| airport-data 435216 (© James A Van Dyke) | **N8421B**, c. 1995 | left front ¾ | livery (primary), canopy, nacelle, windows |
| airport-data, © Florida Metal | N8407W LA-250, 2018 | telephoto side | side profile, tail, pylon |
| airport-data, © Florida Metal | N218L LA-250, 2023 | telephoto side, taxiing | side profile, fin top |
| airport-data | N1402C (2014 side, 2015 in flight) | side | profile with gear up |
| airport-data | N110W (2 × side, 2007) | side | profile |
| airport-data | N124L (2009) | rear ¾ | tail, hull rear |
| airport-data | N127L Turbo (2010) | front ¾ | nose, canopy, floats |
| airport-data | N1400T (2005) | ¾ | general |
| airport-data | **N8418B** (1996, side + ¾, 500 px) | side, ¾ | same registration block and era as N8421B (serial number not checked): livery and shape |
| user upload 2026-12-18 (9 photos) | **N1404Y LA-270T Turbo Renegade** | both sides, nacelle, tail, float, nose | right side of the scheme; canopy hatch, side window, pylon, float, gear, nose cap details |
| AOPA Pilot 03/1986 (PDF) | LA-250 | text, photos | dimensions, layout |
| Lake club spec sheet 1997 (PDF) | LA-4-250 / LA-4-270T | table | dimensions |
| FAA TCDS 1A13 | LA-4 family | text | engine, propeller, model differences |

### Findings from the N1404Y photos (LA-270T, evaluated 2026-12-18)
- Same airframe family; the nacelle differs (turbo intakes, "TURBO 270"). Use it for the airframe with care and **not** for the nacelle.
- Livery uses the same factory layout, but with **inverted colours**: blue outside and navy inside, in a brighter royal blue. N8421B (1995 photo) has navy outside and blue inside, as in V1. → Colours for N8421B come only from its own photo.
- These features are confirmed on a real aircraft, on **both sides**:
  - nested chevron cheatline at the nose, with "RENEGADE" in bold italic;
  - rear cheatline as two strips, the upper one kicking up at the fin root (a straight kick of about 45° on N1404Y; V1 has a rounded hook — NOT VERIFIED for N8421B);
  - fin stripes parallel to the fin leading edge, interrupted by the tailplane;
  - registration on the fin base below the tailplane, aft of the kick;
  - stepped stripe on the wing floats.
- N1404Y-specific items, not for N8421B: US flag, duck sticker, stylised italic registration font.

## Work plan
1. **Reference dossier** (`v2/reference/REFERENCES.md`: links and measurements, no images)
   - Run a targeted search for a dimensioned LA-4 / LA-250 three-view drawing, the maintenance manual, hull lines, the wing airfoil and the float and sponson geometry.
   - Fetch all photos again and calibrate each camera (focal length, pose) against known dimensions.
   - Resolve the length conflict.
2. **Blueprint**
   - Build a measured side / top / front view by fitting all calibrated photos together.
   - For every station, record the value and its spread across photos.
3. **Modelling from scratch** (scripted Blender)
   - Hull: stations / cross-sections lofted, a closed planing bottom with step, spray rails, sponsons.
   - Canopy and windows.
   - Wing: airfoil, dihedral, flaps, wingtip floats.
   - Pylon and nacelle: "Lake 250" version, intakes.
   - Tail with the correct tailplane height.
   - Propeller: 76 in, 3 blades.
   - Gear: see decision A.
4. **Validation**
   - Overlay the silhouette on every calibrated photo and report the error per feature in mm (scaled).
   - Compare with V1 in a difference report.
5. **Print engineering**
   - Part split, wall thickness ≥ 0.6 mm, drain/vent holes, keys, stand.
   - The same QC as V1 (watertight, overlaps, centre of mass, SHA match of the ZIP).
6. **Livery and stickers**: reuse the V1 pipeline (texture → exact-fit stickers) on the new surface.
7. **Delivery** in `v2/`
   - ZIP, .blend, renders, `REPORT_V2.md`, stickers, print-shop email.
   - The web page gets a V1/V2 switch.

## Open decisions (owner)
- **A. Landing gear:** retracted, in flight on the stand as in V1? Or extended, as a standing model? Extended is more fragile at 1:72.
- **B. Hull bottom:** closed like the real aircraft (planing bottom with step, small drain holes for resin printing). Recommended for accuracy.
- **C. Canopy:** closed (recommended) or open hatches as in most photos?
- **D. Location:** `v2/` folder on `main` (recommended) or a separate branch.
