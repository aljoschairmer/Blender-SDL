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
| Step (forebody keel → afterbody heel) | x ≈ 4.12–4.17, step height ≈ 0.12 | silhouette, step_corner |
| Forebody keel | nearly straight, z 0.05 → 0.00 from x 1.2 to the step; forefoot rises to z 0.40 at the nose tip | side_profile.csv |
| Afterbody keel | straight, rising from 0.13 (x 4.2) to 0.87 (x 8.1): about 9.6° | side_profile.csv |
| Cabin roof top | z ≈ 1.48 at x 2.4–2.9 | silhouette |
| Hatch (windshield + door) | x 1.56 → 2.26, sill z 0.78 | landmarks |
| Side window | x 2.38 → 3.09, z 0.93 → 1.31 | landmarks |
| Aft cabin window (small) | x 3.175 → 3.35, z 0.97 → 1.27 | N8421B photo, left side; right side **NOT VERIFIED** (assumed symmetric) |
| Cargo door (right side only) | x 2.375 → 3.18, z 0.775 → 1.31 | type photos; **NOT VERIFIED** for N8421B |
| Propeller plane (hub) | x 4.79, thrust line z ≈ 2.32, level within 1° | hub, spinner_tip |
| Spinner tip | x 5.28 on N1402C (large pointed spinner, 2015). **N8421B photo:** small pointed spinner, ≈ 0.2 m long and ≈ 0.2 m dia., nacelle aft end blunt (aft face ≈ 0.72 × max. height). The model follows N8421B: spinner x 4.765 → 4.975, r 0.115 | landmark; N8421B ratios from one oblique photo, **NOT VERIFIED** |
| Nacelle | front x 3.12; z 2.08 → 2.70 (0.62 tall) | landmarks |
| Stabilizer | root LE x ≈ 7.48 at z ≈ 2.45, **above the thrust line** (AOPA ✓) | landmarks |
| Fin | LE root (6.57, 1.51); top front (7.89, 3.18); top rear (8.585, 3.19); **keel → fin top ≈ 3.2** | landmarks |
| Rudder | TE x 8.39–8.49, from z 0.97 to 2.28, below the stab (AOPA ✓) | landmarks |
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
| Wing floats | at ±3.62 (62.5 % semi-span), width ≈ 0.33 | three-view front |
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
| Canopy frames | raised 0.14 mm, 0.33 mm wide, around the hatch glazing (glass edge 0.03 m inside the hatch line, lower frame at z 0.86); centre bar between the gull-wing hatches 0.6 mm wide, 0.18 mm proud | hatch frames seen on N8421B, N218L, N1404Y; widths **NOT VERIFIED** |
| Chine spray strip | lip 0.03 m (0.42 mm model) from x 0.6 to 3.6, fading out at the bow and aft | photos (N8421B, N1404Y); width **NOT VERIFIED** |
| Nose gear door | engraved outline on the bow bottom, x 0.35 → 1.50, y ± 0.20 | door plate seen under the bow with the gear down (N8421B, N1404Y); size **NOT VERIFIED** |
| Keel strip | forebody, x 0.20 → step, 0.5 mm wide, 0.14 mm proud (model) | typical; **NOT VERIFIED** for N8421B |
| Cowl parting lines | vertical joint at x 3.75 (sides and top), split line at z 2.28 | N1402C photo (faintly also N8421B); **NOT VERIFIED** |
| Pylon vent | recess x 4.03 → 4.20, z 1.68 → 1.92, 0.3 mm deep (model), both sides | dark rectangular opening on the N8421B photo (left side); right side assumed; **NOT VERIFIED** |
| Not modelled | water rudder (not visible on the three-view), black bow bumper (only on N1404Y, an LA-270T; the N8421B bow is white), antennas, lights, pitot, hinges | owner chose no small parts |
| Afterbody deadrise | 24° | **NOT VERIFIED** |
| Wing incidence | 3° | **NOT VERIFIED** |
| Propeller sense | counter-clockwise seen from behind | derived: IO-540-C4B5 is a standard-rotation engine (clockwise from the accessory end, which faces forward in the pusher); not checked on a photo |
| Axes | x aft, y to starboard, z up (right-handed, as Blender and slicers read the STL); left wing / port side is −y | |
| Pose | gear retracted, canopy closed, hull bottom closed, model on a stand | agreed with the user |
| Hollowing | hull cavities x 0.75 → 3.25 and 4.70 → 6.70, wall 1.6 mm (model), 4 drains Ø 2.0 mm in the keel | resin saving; all other parts solid |
| Livery | V1 N8421B scheme carried over: hull by a cubic least-squares map through 33 landmarks on the chine line, deck and windows (keeps the cheatlines straight, lower cheatline on the chine as in V1; up to ≈ 2.7 mm local misfit at the V1 window corners), fin by thin-plate spline; "Lake 250" redrawn in a bold italic serif as on the N8421B photo | `build/livery.py` |

## 6. Open points / conflicts
- **Height 10 ft (3.048 m)** in AOPA/SPA is ground → fin top with the gear down. N8407W on the ground gives ≈ 3.02 m, consistent. In flight pose the model uses keel → fin top ≈ 3.2 m, from three consistent photos. The three-view suggests 3.35–3.44, but it is not an LA-250-specific drawing: **NOT VERIFIED**.
- Overall length: AOPA 8.585 m is used. Jane's 8.636 m would scale everything by +0.6 % (0.3 mm on the model).
- N8421B-specific details (antennas, lights) follow the N8421B photo where visible; otherwise they follow the type.
