# N8421B Lake LA-250 Renegade 1:72: final audit report

Date: 18 Dec 2026 · Blender 4.3.2 · Built from the original model `N8421B_1-72.blend` (supplied separately; not part of this repository).

## 1. Summary for a beginner
- **Will the colours print?** No. A resin printer prints in one colour. You will collect a **plain white (or grey) model**. The colours exist only in the Blender file and the renders. Colour formats (3MF/OBJ with textures) are not used by normal resin print shops, so they are not supplied.
- **What you will receive:** six matte one-colour parts (fuselage, 2 wings, propeller, spare propeller, stand), washed and cured, with small support marks underneath. Assembly takes about 15 minutes with superglue.
- **Recommended material:** **ABS-like (tough) standard resin in white**. It is less brittle than standard resin and fine for 1:72 detail. A white model already matches the real aircraft's base colour. **Fallback:** standard grey resin (then prime and paint white).
- **Simplest finish:** white resin → glue → exact-fit stickers from `decals/` (windows and all livery elements, see section 8). The model looks good without them.
- **Professional painting** of this livery would likely cost about €80–200 (estimate, not a quote), which is beyond the budget. Ask the print shop for an optional quote only.

## 2. What was wrong and what was fixed

| # | Finding | Evidence | Visible at 1:72? | Action |
|---|---|---|---|---|
| 1 | Fin height checked (fin top 46.0 mm above keel = 3.31 m) | overlay of the model outline on telephoto side photos of LA-250s **N8407W** (2018) and **N218L** (2023): fin top, fin leading edge, tailplane height, nacelle and pylon all match within ≈ 0.5 mm at the ≈ 5° nose-up attitude the aircraft has on its gear; fin above tailplane ≈ 9.8 / 10.5 mm in the photos vs 10.6 mm in the model. The N8421B photo also shows the fin well above the tailplane. AOPA Pilot (Mar 1986): the LA-250 tailplane sits "above the center line of the propeller" and the rudder is "completely below the horizontal tail"; model: tailplane z 35.4 mm > prop axis 32.4 mm ✓ (the reverted 35.8 mm fin would have put it at 29.9 mm, below the axis) | — | **No change: original fin is correct.** An earlier reduction to 35.8 mm (based on a small, distorted N124L photo and a level-attitude assumption) was wrong and has been reverted |
| 1b | Hull V-bottom has two large openings (x≈8–44 mm and 57–76 mm) | sections, under-side renders | yes, from below | **Kept as in the original** (owner's decision). A closed/smoothed bottom was built and tested, then reverted on request. The openings also drain the hollow fuselage |
| 2 | Stand pin round, so the model could rotate | geometry | handling | **Fixed**: D-flat on pin plus matching rib in socket, 0.2 mm clearance |
| 3 | Paint base cream/ivory; the c.1995 photo shows white | airport-data photo 435216 | yes (renders) | **Fixed** in Blender (material + textures) |
| 4 | No spare for the most fragile part | — | — | **Added** `06_Propeller_SPARE` |
| 5 | Propeller suspected undersized (bounding box 23 mm) | measured tip radius about the axis: **Ø27.0 mm = 76.5 in**; TCDS: 3-blade, 76 in | — | **No change needed**: correct |

**How accurate was the original?** Overall good. Length 120.0 mm = 8.64 m (Jane's: 8.64 m ✓). Span 162.5 mm = 11.70 m (spec 11.58 m, +1 %). It has the 3-blade 76 in propeller, the pylon engine with "Lake 250" nacelle, the window layout (windscreen + large + small aft window, as in the photo), and a livery matching the only known photo. No shape error was confirmed: fin, tailplane, nacelle and pylon match telephoto side photos of two LA-250s. The open hull bottom is kept as designed in the original.

## 3. Research (time-boxed, 1 pass)
- N8421B = Aerofab "LAKE 250" (LA-250 Renegade), **s/n 86**, airworthiness date 1989-03-10. Built as 6-place (s/n ≥5). FAA status: deregistered 2017 per airport-data (conflicting mirror).
- Model differences vs LA-4-200 (FAA TCDS 1A13): longer hull, larger tail, IO-540 250 hp, 3-blade 76 in prop, cargo door.

| Source | Shows | Reliability |
|---|---|---|
| https://airport-data.com/aircraft/N8421B.html | registry snapshot, s/n 86 | medium |
| https://image.airport-data.com/aircraft/435216.jpg | **only photo of N8421B**, c.1995, left front ¾: white, navy/blue/navy cheatline, "RENEGADE", "Lake 250" on nacelle, fin stripes | high for scheme, date approximate |
| https://flightaware.com/resources/registration/N8421B | registry mirror | medium, conflicts |
| airport-data.com photos of N8407W (2018-04-12) and N218L (2023-03-29), © Florida Metal | telephoto side views of LA-250s, used only to check fin/tail/pylon heights (not reproduced) | high for shape |
| https://aeroresourcesinc.com/proj98-ci/WebContent/uploads/198603-1986%20Lake%20LA-250%20Renegade.pdf | AOPA Pilot, Mar 1986, "Sea Power" (E. G. Tripp): LA-250 tail layout (tailplane above prop centreline, rudder below tailplane); length 28 ft 2 in, height 10 ft, span 38 ft, prop 76 in | high for layout; length differs from Wikipedia (28 ft 4 in) by 0.6 %, not resolved |
| https://lakeamphibclub.com/wp-content/uploads/2021/03/1997_spa_la-4-250_and_la-4-270t_renegade.pdf | Lake club spec sheet 1997: span 38.3 ft, length 28.3 ft, height 10 ft | medium |
| https://seabee.info/pdf/TCDS-1A13_Rev_27.pdf | FAA TCDS: engine, prop, model differences | high |
| https://en.wikipedia.org/wiki/Lake_Renegade | dimensions (Jane's 84–85) | medium-high |
| https://www.avweb.com/features/lake-amphibian/ | 6 seats, larger tail | medium |

Feature status: shape and livery **verified-N8421B** (one photo, left side). Propeller and dimensions **verified-LA-250**. Registration position, size and font are a **reconstruction** (not visible in any photo found).

## 4. Cost and material

| Part | Original cm³ | Final cm³ |
|---|---|---|
| 01 Fuselage | 10.85 | 10.85 (unchanged + stand key) |
| 02 / 03 Wings | 3.40 + 3.40 | unchanged |
| 04 Propeller | 0.13 | unchanged |
| 05 Stand | 2.72 | 2.72 |
| 06 Spare propeller | — | 0.13 |
| **Total net** | **20.50 cm³** | **20.63 cm³ (incl. spare prop)** |

- About 21 ml resin net plus an estimated 30–50 % for supports (≈ 27–31 ml). Weight ≈ 24 g.
- Material alone is only ≈ €3–7 (published standard-resin cost ≈ $0.09–0.20/cm³). **The price is set by set-up, handling and manual support removal, not by resin.**
- **Estimated price: €25–60 incl. VAT** for a local Vienna service (estimate; online platforms add shipping and lead time). Chance of ≤ €50: **reasonable but not guaranteed**. Hobby MSLA services are usually the cheapest.
- Not reduced further: extra hollowing would save < 2 € and add drainage risk; the stand is already a thin ring.

## 5. QC table

| Item | Result | Evidence | Correction | Remaining limitation |
|---|---|---|---|---|
| STL = Blender final | PASS | fresh re-export SHA-256 identical to ZIP files (6/6) | — | — |
| Units / scale | PASS | re-imported: 119.95 × 162.53 × 72.67 mm assembled | — | — |
| Watertight / manifold / single solid | PASS | trimesh: all 6 watertight, consistent winding, 1 shell each | — | 4 near-zero-area tris left; slicers ignore them |
| Sealed voids | PASS | 1 shell; cavity open through the original V-bottom openings, wing slots and socket | — | — |
| Wall thickness | PASS WITH LIMITATIONS | median 1.8 mm fuselage; < 0.6 mm on 1.4 % of samples (chine spray rails, window frames) | — | short supported details ~0.5 mm |
| Propeller | PASS WITH LIMITATIONS | Ø27.0 mm, 3 blades, min ≈ 0.84 mm | spare added | fragile by nature |
| Part fit | PASS | no overlaps; pin clearance 0.20 mm | key added | — |
| Stability | PASS | COM inside base, 19.0 mm margin | — | — |
| Length / span | PASS | 8.64 m / 11.70 m (spec 8.64 / 11.58) | — | span +1 % |
| Height | PASS | fin top 46.0 mm = 3.31 m above keel; matches N8407W / N218L side photos and the AOPA 1986 tail description; on gear (≈ 5° nose-up) this is consistent with the published 3.05 m | — | sister-ship photos, not N8421B itself |
| Livery | PASS WITH LIMITATIONS | matches 1995 photo (left side) | cream → white | right side, registration not photo-verified |
| Physical print | NOT VERIFIED | no test print | — | print shop's responsibility |

## 6. Remaining uncertainties
1. Fin and pylon height are confirmed only on sister ships (N8407W, N218L); the single N8421B photo is a ¾ view and agrees qualitatively.
2. Registration position, size, colour and font on N8421B.
3. Exact cheatline shape on the right side.
4. Hull V-bottom stays open as in the original model (not like the real aircraft's closed planing bottom).

## 7. Assembly
1. Wash hands, dry-fit everything first. Never force: sand the tab lightly if tight.
2. Wings (02 left, 03 right): push the root tabs into the fuselage slots, add a drop of thin superglue (CA).
3. Propeller (04): pin into the rear of the nacelle, glue. Keep 06 as a spare.
4. Stand (05): the D-shaped pin goes into the socket under the hull, flat side to the rear. Glue.
5. Livery: exact-fit stickers `decals/N8421B_stickers_1-72.pdf` (page 1 print & cut at 100 %, page 2 placement, page 3 instructions). Apply after gluing the wings.

## 8. Livery deep-dive and exact-fit stickers
**Source:** the livery textures of `N8421B_Lake_Renegade_1-72_FINAL.blend` (UV map "Paint projection" = orthographic side projection, 30 px/mm), i.e. the same livery as the renders. Not re-drawn from photos.

| Element | Colours | Flat size (mm) | Notes |
|---|---|---|---|
| Cheatline + "RENEGADE" (italic) | navy + blue | front 57 × 8, rear 39 × 11–13 (2 strips), end tab 4.5 × 1.5 | double stripe from the nose along the chine, sweeps up behind the wing root to below the registration; split at the wing root fairing (≈ 12 mm hidden) |
| Fin stripes | navy + blue | upper 12.7 × 11.2, lower 14.2 × 13.2 | two diagonal stripes, cut by the tailplane |
| Registration N8421B | navy | 20.9 × 4.7 | letters 4.1 mm ≈ 0.30 m full size |
| "Lake 250" + swoosh on the nacelle | navy + blue | 21.8 × 5.0 | doubly curved surface |
| Wing float stripe | navy + blue | 12.2 × 5.5 | outer side of each float |
| Windows: windshield, side, aft | tint #273F4B | 14.2 × 13.2, 13.4 × 7.3, 4.1 × 6.2 | stickers replace painting the windows |

Colours (sRGB): white base #F0F0E8, navy #082038, blue #306078, windows #273F4B.

**Method:** coverage per colour from the textures → vector contours → mapped onto the visible 3D surface of the painted model (hidden areas behind wings removed by ray tests) → each surface patch unrolled flat (LSCM + ARAP) → contours carried over → 0.3 mm cut margin. 22 stickers (L1–L11 left, R1–R11 right), each sheet with a full spare set.

**Accuracy:** area-weighted stretch of the unrolled surface: median ≤ 0.1 % and 95th percentile ≤ 0.5 % for cheatlines, fin, registration and floats; windows ≤ 2.3 %; nacelle 5.3 % (doubly curved, warm the film slightly). The windshield sticker area equals the 3D area (103.2 mm²).

**Limits:** the stickers fit this model, not necessarily the real aircraft: registration font/position and the right-side cheatline are NOT VERIFIED (see section 6). Printing white is not needed (clear film on white resin). Physical fit: NOT VERIFIED (no test print).

