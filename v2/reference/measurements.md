# V2 measurements: Lake LA-250 Renegade N8421B (full size)

Frame: **x** aft from the nose tip, **z** up from the forebody keel just ahead of the step, **y** to port. Level attitude = canopy base (lower edge of the hatch opening) horizontal, as in TCDS 1A13 levelling. Units: metres. Divide by 72 for the model (1 m = 13.89 mm).

## 1. Method
1. Landmarks were read by eye on grid crops of three LA-250 side photos (N1402C in flight 2015, N8407W 2018, N218L 2023 mirrored), see `landmarks_px.json`.
2. All centreline landmarks lie in the plane of symmetry, so each photo is a **plane homography** of the true side view. N8407W and N218L were mapped onto N1402C (17 shared points). Residual rms 11 px and 8 px, about 0.5–0.8 mm at 1:72. Remaining scatter is mostly reading/definition noise (hatch open vs. closed, off-plane nacelle edges).
3. Level: mean hatch-sill angle (three photos, ±1.5° each, mean 0.5°).
4. Scale: overall length nose tip → fin top trailing corner = **8.585 m** (AOPA 1986), giving 6.68 mm per pixel in the N1402C photo.
   - Cross-check: the propeller blade in the same photo measures 0.952 m radius. The 76 in Q-tip has a 0.965 m radius; bent tips read slightly short. Agreement −1.3 %.
5. The full outline came from a silhouette of the N1402C flight photo, segmented against a fitted sky gradient.
   - Its keel line agrees with independent N218L keel readings within 0.01–0.02 m.
   - Table: `side_profile.csv` (every 0.05 m).

## 2. Side-view landmarks (mean of n photos; sd = scatter between photos)
| landmark | x | z | n | sd mm |
|---|---|---|---|---|
| nose_tip | -0.000 | 0.551 | 3 | 50 |
| canopy_start | 1.555 | 1.010 | 3 | 29 |
| sill_a | 1.843 | 0.780 | 3 | 33 |
| door_post_base | 2.262 | 0.780 | 3 | 41 |
| sill_b | 2.269 | 0.778 | 3 | 42 |
| sidewin_fb | 2.384 | 0.930 | 2 | 33 |
| roof_top | 2.583 | 1.474 | 1 | – |
| sidewin_rt | 3.091 | 1.307 | 2 | 18 |
| nac_front | 3.120 | 2.496 | 3 | 67 |
| pylon_le_top | 3.542 | 2.100 | 3 | 40 |
| nac_top | 3.547 | 2.703 | 3 | 203 |
| pylon_le_base | 3.592 | 1.590 | 3 | 159 |
| step_corner | 4.174 | 0.119 | 1 | – |
| nac_bottom | 4.179 | 2.081 | 3 | 295 |
| pylon_te_base | 4.290 | 1.353 | 2 | 93 |
| pylon_te_top | 4.595 | 2.049 | 2 | 33 |
| nac_rear_top | 4.670 | 2.611 | 3 | 39 |
| hub | 4.794 | 2.333 | 3 | 31 |
| blade_up_tip | 4.974 | 3.283 | 2 | 39 |
| spinner_tip | 5.283 | 2.298 | 3 | 15 |
| fin_le_root | 6.571 | 1.511 | 3 | 37 |
| stab_le_root | 7.482 | 2.453 | 3 | 130 |
| tail_skid | 7.651 | 0.755 | 2 | 60 |
| fin_top_front | 7.893 | 3.179 | 3 | 25 |
| tail_bottom_corner | 8.200 | 0.884 | 3 | 30 |
| rudder_te_bottom | 8.386 | 0.965 | 3 | 23 |
| fin_te_above_stab | 8.454 | 2.682 | 2 | 95 |
| rudder_te_top | 8.485 | 2.275 | 3 | 39 |
| fin_top_rear | 8.585 | 3.191 | 3 | 18 |

Notes:
- `nac_top` and `nac_bottom` are flat edges with an ill-defined x. Only their z is meaningful: nacelle top ≈ 2.70, bottom ≈ 2.08.
- `pylon_le_base` and `stab_le_root` were read at different features in different photos. The large sd marks them as approximate.

## 3. Derived side-view dimensions
| Item | Value | Basis |
|---|---|---|
| Step (forebody keel → afterbody heel) | x ≈ 4.12–4.17, step height ≈ 0.12; in the bottom only, the chine runs on through the step and rises aft | silhouette, step_corner; N1402C in flight (gear up) |
| Forebody keel | nearly straight, z 0.05 → 0.00 from x 1.2 to the step; forefoot rises to z 0.40 at the nose tip | side_profile.csv |
| Nose (rounded cap) | dome at the stem: sections drawn in about (y 0, z 0.55) by √(1 − (1 − x/r)²), r 0.06 across (round in plan), 0.02 above and 0.15 below the centre (chin curving back into the keel as on the owner's D-registered LA-250 photo) (blended over ±0.06 so there is no crease); deck line at full height to x ≈ 0.02, chin under the cap rounding back into the forefoot | N8421B photo through the solved camera: nose outline at y 0 matches top_c to the tip (z 0.670 at x −0.01, 0.685 at 0.014, 0.701 at 0.041), front at x −0.02…0.01 down to z 0.38; dome and chin shape from the owner's LA-250 photos and N1404Y. Radii **NOT VERIFIED** |
| Afterbody keel | straight, rising from 0.13 (x 4.2) to 0.87 (x 8.1): about 9.6° | side_profile.csv |
| Cabin roof top | z ≈ 1.48 at x 2.4–2.9 | silhouette |
| Hatch (windshield + door) | x 1.56 → 2.26, sill z 0.78 | landmarks |
| Side window | x 2.38 → 3.08, sill z 0.94, top z 1.272 at the front falling to 1.252 at the aft edge, corner r 0.055; glass up to the outline (no white frame) | N8421B photo back-projected onto the hull side (±0.01 m); front edge hidden there → N1402C / N218L landmarks |
| Aft cabin window (small) | ahead of the wing root: long straight front edge, vertical at x 3.229 (parallel to the aft edge of the side window, 0.149 m behind it), top edge with the side window's top slope, vertical aft edge at x 3.412, straight bottom edge rising aft from the low front corner, corner radius 0.034; z 1.019 → 1.238; glass flush, no engraved outline | N8421B photo: outline ray-cast onto the V2 hull, then compared row by row with a render through the solved camera (front edge, aft edge and bottom within 1–2 px); right side **NOT VERIFIED** (assumed symmetric) |
| Cargo door (right side only) | not engraved (owner's request); painted over like the rest of the side | type photos |
| Propeller plane (hub) | x 4.79, thrust line z ≈ 2.32, level within 1° | hub, spinner_tip |
| Spinner tip | x 5.28 on N1402C. **N8421B photo (solved camera):** pointed spinner, tip x 5.25-5.26, base r 0.16-0.18 (upper outline within 3 px); nacelle aft end blunt (aft face ≈ 0.72 × max. height). N8418B (LA-250) shows dia ≈ 0.32 m. Model: spinner x 4.765 → 5.26, r 0.17 (the first V2 value, 0.21 m long and r 0.115, was too small: owner) | landmark; N8421B photo, one oblique view, **NOT VERIFIED** beyond ±0.02 m in r |
| Propeller blades | 3 blades, D 1.93 m (76 in). Paddle planform: chord ~0.08 at the root, widening to ~0.21 at ~70 % radius, round tip; black, no bent Q-tip visible (first V2 version had mid-chord maximum and a Q-tip: owner said the blades look different) | N8421B photo (lower blade, solved camera), N8418B photo; chord **NOT VERIFIED** (±0.03 m) |
| Nacelle | front x 3.12; z 2.08 → 2.70 (0.62 tall) | landmarks |
| Stabilizer | root LE x ≈ 7.48 at z ≈ 2.45, **above the thrust line** (AOPA ✓) | landmarks |
| Fin | LE root (6.57, 1.51); top front (7.89, 3.18); top rear (8.585, 3.19); **keel → fin top ≈ 3.2**. Below the deck the section thins to 6 % so it stays inside the aft hull (the rudder's lower end behind the hull keeps 12 %) | landmarks |
| Rudder | below the stab, full depth to the hull bottom. Hinge line x = 8.034 + 0.213 (z − 2.062) (7.79 at z 0.93 → 8.08 at z 2.28). TE near vertical x 8.48–8.49 from z 1.1 to 2.25, large rounded lower aft corner (≈ 8.41 / 0.95) meeting the hull bottom at ≈ 8.15 / 0.90 | hinge: N8421B photo (rays to the centre plane, 8.034 / 2.062 and 7.945 / 1.75) and N8407W tail photo (homography, lower end 7.80 / 0.87); TE: landmarks and N8407W. On the N8421B photo the rudder is deflected ≈ 7° to starboard (apparent TE 8.40 on the centre plane), so its TE is not used there |
| Fin / rudder trailing-edge cut-out | triangular opening the elevator runs in: above the stab the TE runs straight down to a corner at (8.555, 2.825), then one diagonal edge (dx/dz ≈ 1.6) forward and down onto the stab top at x 8.03; below the stab the rudder top runs just under it at z 2.37–2.39 and rounds into the TE at ≈ 2.28 | N218L side photo (corner 8.557 / 2.811, apex on the stab 8.13 / 2.55, rudder top 8.11 / 2.37 → 8.44 / 2.39; tail-local homography, residuals ≤ 0.05 m); N8421B photo (8.59 / 2.87 → 8.16 / 2.61, occluded by the stab below, line extends to 7.98 at the stab top); N8407W (corner 8.59 / 2.77) |
| Wing root at the hull side | LE x ≈ 3.40, TE x ≈ 4.96, chord ≈ 1.56 | N1402C, near wing seen from below |

## 4. Plan and front view
From the all-aero silhouette three-view: low resolution, proportions only, scaled to the 11.582 m span. Where the three-view and the photos disagree, the photos win.

| Item | Value | Note |
|---|---|---|
| Span | 11.582 (38 ft) | AOPA |
| Wing chord root / tip | 1.60 / 0.97, linear taper | three-view 1.64 / 0.97, photo root 1.56 |
| Wing LE sweep | tip LE 0.28 aft of root LE; TE swept forward 0.39 | three-view |
| Wing root LE | x 3.40 | photo. The three-view gives 3.15: it sits about 0.2–0.3 m forward of the photos overall (nacelle too) |
| Dihedral | ≈ 4–5° | three-view front |
| Airfoil | NACA 4418 root → 4412 tip | Lednicer |
| Wing floats | at ±3.62 (62.5 % semi-span), plan width 0.30 (three-view ≈ 0.33). Side view: length 0.88 from x 3.58 to 4.46: rear 0.02 ahead of the flap/aileron hinge line (75 % chord, 4.48-4.49 across the float width), front 0.02 behind the wing leading edge (3.56); top buried in the wing, ~0.66 visible below it; flat top, near-vertical upper front edge running into a large radius (0.30 L × 0.55 H) at the bottom front, bottom falling 0.03 aft, straight vertical rear edge; flat sides, rounded bottom edges (r 0.09), rounded nose in plan | N8407W (same scheme), N218L, N1402C photos; fore-aft position from the N1402C side photo, where the float top meets the wing 0-0.10 behind the leading edge and ends ~0.3 ahead of the trailing edge (N8407W and N218L agree); the owner set the rule that the float must not reach under the flaps (earlier positions with the rear edge at the TE, from N1404Y and the three-view, were too far aft). Position **NOT VERIFIED** beyond ±0.1 m; N8421B's floats are not on its photo. Proportions read against the wing chord at the float station (1.23 m): **NOT VERIFIED** beyond ±0.05 m |
| Hull beam | ≈ 1.03 at the cabin front; ≈ 1.28–1.42 at the wing (incl. sponsons and gear fairings) | three-view plan/front |
| Deadrise (forebody) | ≈ 21° | three-view front, low-res |
| Nacelle | 1.0 wide, 0.62–0.70 tall | three-view front + photos |
| Pylon thickness | ≈ 0.22 | three-view front |
| Stabilizer | span ≈ 3.1–3.15; chord ≈ 1.1; rectangular in plan | three-view |
| Wheel track | 3.40 (11 ft 2 in) | SPA 1997 |

## 5. Model decisions (not measured)
| Item | Value | Note |
|---|---|---|
| Control surfaces | flap 0.70 → 3.90, aileron 3.90 → 5.62 (y from the centreline), hinge at 75 % chord; elevator hinge 65 %; port trim tab y 0.25 → 0.75 | typical for the type, **NOT VERIFIED** |
| Panel lines | engraved 0.25 mm wide × 0.15 mm deep on the model | printable minimum |
| Canopy frames | no raised frame and no engraved line around the glass (owner's request: flush glazing); the white hatch frame is paint only (glass edge 0.03 m inside the hatch outline, lower edge at z 0.86); centre bar between the gull-wing hatches 0.6 mm wide, 0.18 mm proud | hatch frames seen on N8421B, N218L, N1404Y; widths **NOT VERIFIED** |
| Chine spray strip | lip 0.03 m (0.42 mm model) from x 0.6 to 3.6, fading out aft; at the bow it keeps 0.012 m from x 0.07 forward into the nose cap, so the chine stays a crisp edge on both sides up to the cap | photos (N8421B, N1404Y); chine edge running into the cap on the owner's LA-250 photos; width **NOT VERIFIED** |
| Nose gear door | engraved outline on the bow bottom, x 0.35 → 1.50, y ± 0.20 | door plate seen under the bow with the gear down (N8421B, N1404Y); size **NOT VERIFIED** |
| Keel strip | forebody, x 0.20 → step, 0.5 mm wide, 0.14 mm proud (model) | typical; **NOT VERIFIED** for N8421B |
| Pylon window / vent | x 3.975 → 4.205, z 1.735 → 1.965, rounded corners, 0.5 mm deep (model), both sides; dark floor, white reveal | N8421B photo back-projected onto the V2 pylon (±0.01 m); right side assumed (mirror) |
| Roof fairing | round tube on the cabin roof from x 2.745 into the pylon leading edge; dia. 0.16 m at x 2.85 → 0.19 @3.05 → 0.20 aft; top z 1.711 @2.85, highest 1.739 @3.05, then sloping down to the pylon (1.731 @3.20, 1.716 @3.35, 1.694 @3.50); open round intake mouth (dia. 0.10 m, centre z 1.61, 0.25 m deep, dark) inside a thin rounded lip, as on N1404Y; the nose hangs free (round underside, roof seen under it); from 0.05 m behind the lip the tube's full width drops into the roof (sides flaring to 1.15 × r), the underside sloping down aft over 0.22 m | N8421B photo: mouth position/size and the top line matched to ≤ 1 px against a render through the solved camera (edge gradients, top line ≤ 0.5 px); underside from the contrast-enhanced photo and the N1404Y side photo; long low tube also on N8407W / N218L; not on N1402C (2015). Width of the lower body **NOT VERIFIED** |
| Nacelle intakes | upper intake 0.46 × 0.20 m (corner r 0.07), lower slot 0.30 × 0.08 m, rounded openings | N8421B photo; sizes **NOT VERIFIED** |
| Black bow strip (paint) | matte black non-skid strip on the bow deck from the windshield (x 1.50) to the stem; half-width 0.04 + 0.16 (1 − (1 − x/1.5)^2.2): 0.04 at the tip, 0.07 at x 0.15, 0.12 at 0.4, 0.20 at the windshield (straight segments between 13 samples); behind the cap its lower edge is also kept above z = 0.66 + 0.2 (x − 0.024). Black nose cap (enlarged at the owner's request to match the D-registered LA-250 photos): the whole rounded nose front down to z 0.43 (about 70 % of the nose height, well below the chine at 0.56), rear seam in side view x 0.038 @ z 0.43, 0.044 @ 0.44, 0.042 @ 0.46, 0.036 @ 0.50, 0.035 @ 0.56–0.60, 0.030 @ 0.64, 0.024 @ 0.70 and above (plane segments); navy chevron tip (x 0.045, z 0.638) ~0.01 behind the seam; chin below z 0.43 white. Print: one black sticker per side, meeting on the centreline | Owner's LA-250 photos (front three-quarter and side: walkway narrowing into a black dome cap covering most of the nose front with a small white chin below, stripe tip just behind the seam in the upper part of the cap); N1404Y photos; N8421B photo through the solved camera: strip edge behind the tip at \|y\| 0.01–0.06 (a constant 0.12 put it 0.04 m too low); the cap itself faces away from that camera. Widths **NOT VERIFIED** beyond ±0.02 m |
| Not modelled | water rudder (not visible on the three-view), antennas, lights, pitot, hinges | owner chose no small parts |
| Afterbody deadrise | 12° at the step (chine continuous) → 24° from x 5.3 | **NOT VERIFIED** |
| Wing incidence | 3° | **NOT VERIFIED** |
| Propeller sense | counter-clockwise seen from behind | derived: IO-540-C4B5 is a standard-rotation engine (clockwise from the accessory end, which faces forward in the pusher); not checked on a photo |
| Axes | x aft, y to starboard, z up (right-handed, as Blender and slicers read the STL); left wing / port side is −y | |
| Pose | gear retracted, canopy closed, hull bottom closed, model on a stand | agreed with the user |
| Stand | after the V1 stand: solid oval plate 66 × 40 mm, 2.2 mm thick, 0.4 mm top chamfer (no openings, owner's request), swept blade post (foot 9 mm aft of the socket, filleted), raised name plate in the front cap (N8421B / LAKE LA-250, 0.5 mm), D-pin into the hull socket at the centre of mass, keel 28 mm above the table | design choice, not a measurement |
| Hollowing | none: all parts solid (earlier hull cavities with 4 drains were removed: trapped resin and suction cups on the first print, owner) | owner |
| Livery (hull, fin, nacelle) | traced from the N8421B photo: camera solved from 9 landmarks (mean 5.7 px, 1 px ≈ 6 mm on the hull), every port-side texel ray-cast onto the V2 surface, visibility-tested and coloured from the photo; stripe edges read at 0.05 m steps (±0.01 m). Bow chevron: tips x 0.045 (navy, z 0.64) / 0.335 (navy inner) / 0.445 (blue) / 0.825 (blue inner): visible apex pixels on the photo ray-cast onto the V2 hull (the 0.01 m back-projection grid had read the thin points 0.035 m too far aft: 0.08 / 0.37 / 0.48 / 0.83); a render through the solved camera matches all four within 1–3 px; edges ahead of x 2.6 smoothed per edge and pinned to the tips (max 0.013 from the trace); upper pair navy 0.05 / gap 0.02 / blue 0.05, rising from z 0.69–0.75 at the bow to 0.76–0.80 at x 6.0; lower pair descends to the chine by x 1.4 (navy 0.295–0.335) and runs aft to the hull bottom | `build/photo_livery.py`, `build/livery.py`; hull x 3.3–4.9 in the wing shadow interpolated |
| Rear cheatline | the upper pair runs straight aft under the wing and kicks up at x 6.67 (rounded corner) into one straight band to the fin top rear corner: navy forward edge x = 8.015 + 0.73 (z − 2.65), navy 0.07 wide at z 1.75 → 0.11 at z 3.0, white gap 0.025, blue behind it reaching the trailing edge above z ≈ 2.75 | N8421B photo: kick seen under the wing, fin seen above the wing (the two agree within 0.01 m); z 0.85–1.6 hidden by the wing |
| Lettering | RENEGADE: heavy oblique sans (~18°), "GADE" fills x 2.625 → 3.17, z 0.468 → 0.595 as on the photo ("REN" hidden: same spacing); "Lake 250": medium serif italic, x 3.29 → 4.06, base z 2.385 on the blue line | N8421B photo; typefaces are close matches, not the original artwork |
| Registration | N8421B large on the rear fuselage below fin and stab, across the rising stripes, which stop with level cuts 0.035 m below and above the letter band: box x 6.80 → 8.10, z 1.24 → 1.53 (letters 0.29 m), same heavy oblique sans as RENEGADE | N8407W tail photo (same scheme, letters mapped by a homography on 7 landmarks), N1402C the same place; hidden by the wing on the N8421B photo: **NOT VERIFIED** for N8421B |
| Main gear | retracted into the wing root, flush (not modelled) | N1402C in flight, gear up: hull side clean; N8421B photo: hull stripes unbroken where V2.0 had an exposed wheel |

## 6. Open points / conflicts
- **Height 10 ft (3.048 m)** in AOPA/SPA is ground → fin top with the gear down. N8407W on the ground gives ≈ 3.02 m, consistent. In flight pose the model uses keel → fin top ≈ 3.2 m, from three consistent photos. The three-view suggests 3.35–3.44, but it is not an LA-250-specific drawing: **NOT VERIFIED**.
- Overall length: AOPA 8.585 m is used. Jane's 8.636 m would scale everything by +0.6 % (0.3 mm on the model).
- N8421B-specific details (antennas, lights) follow the N8421B photo where visible; otherwise they follow the type.
