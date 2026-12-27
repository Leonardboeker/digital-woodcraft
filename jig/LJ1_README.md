# LJ1 Log Jig v1: build and use guide

Digital Woodcraft, IAAC MAA01 2026/27. **Status: design, not built or tested yet.**

LJ1 is the V-cradle part of the log jig system: overview, cutting and open questions in [README.md](README.md). This guide is for the LJ1 v1 files (two sheets, Ø4 probe holes). LJ1 cut from the system's six sheets is cut and assembled as the assembly guide says (`system/guide/LJ_assembly_guide.pdf`; its bottom layer comes in two halves with 12 dowels, page 7). The markers (section 2) and the use (section 5) are the same as here, with one difference: its probe holes are Ø8, so the spike stops 4.0 mm below the top face (w = 4.0 in step 7).

The jig holds one log (Ø150–350 mm, 0.6–1.5 m long) in two V-cradles on a flat plywood base. Six ArUco markers and three probe holes tie the scan, Rhino and the robot to one coordinate system: the **jig frame**.

![LJ1 with a sample log](images/LJ1_01_assembly_perspective.png)

## Files

| File | What |
|---|---|
| `LJ1_log_jig_v1.3dm` | Rhino model, mm. Rhino world is the jig frame. Parts per layer, a sample log, the flat parts nested on two sheets, and an empty layer `DW::Scan` |
| `DXF/parts/` | One DXF per part type, named `LJ1-<code>_<name>_x<qty>_T21.dxf` |
| `DXF/sheets/` | The parts nested on two sheets, 2500 × 1250 |
| `markers/LJ1_ArUco_markers_DICT_4X4_50_96mm_print-100pct.pdf` | Marker sheet. Print at 100 % |
| `markers/LJ1_markers_jig_frame.csv` / `.json` | Marker centres and corners, probe points and pins, all in the jig frame |
| `markers/3d_print/` | Marker tiles as STL pairs (white + black) |
| `_build/build_log_jig.py` | Generator for the DXFs and marker files, if the sheet is not 21 mm |
| `images/` | Rhino views of the model |

## Jig frame

- **Origin:** on the top face of the base, at its centre, midway between the two table pins. That is 42 mm above the table.
- **Axes:** +X runs along the log, from pin A (round hole) to pin B (slot). +Z points up, and Y = Z × X. Units are mm.
- **One frame for everything:** the 3dm, the DXF labels, the marker CSV and the probe points all use it.

## 1. Cut the parts (CNC, 3-axis)

Birch plywood 21 mm, two sheets of 2500 × 1250.

![The parts nested on the two sheets](images/LJ1_07_flat_parts_sheets.png)

| Part | Qty | Size |
|---|---|---|
| BT base top layer: T-slots, 6 marker pockets, 3 probe holes | 1 | 1400 × 700 |
| BB base bottom layer: channels for the bolt heads | 1 | 1400 × 700 |
| CF cradle foot plate | 2 | 280 × 450 |
| CV cradle V-plate, 90° V | 4 | 450 × 236 |
| CE cradle end web | 4 | 142 × 236 |
| W wedge | 8 | 200 × 40 |

| DXF layer | Operation |
|---|---|
| `1_DRILL_DIA4_DEPTH5` | Drill Ø4, 5 deep (probe holes) |
| `2_POCKET_DEPTH5.0` | Pocket 5.0 deep from the sheet top (marker pockets) |
| `3_INSIDE_THRU` | Inside contours, through |
| `4_OUTSIDE_THRU` | Outside contours, through |
| `0_INFO_NO_CUT` | Labels and marker IDs. Do not cut |

- **Measure the sheet first.** Slots and tenons are drawn for 21.0 mm, with 0.3 mm play per joint. For any other thickness, set `T` in `_build/build_log_jig.py` and run it again (Python with numpy, ezdxf, shapely, scipy, opencv-contrib-python < 5, reportlab, pypdfium2).
- **Cutter:** Ø6 or smaller, because the inside corners have R3.1 dog-bones.
- **Order:** drill, then pocket, then inside, then outside. Use tabs for the small parts (W, CE).
- **BT:** cut it with the good face up; the pockets and probe holes are on its top face. Zero Z on the sheet top.
- **Marker IDs:** write each ID next to its pocket (positions in the BT DXF, info layer).

## 2. Make the markers

- **Dictionary:** `cv2.aruco.DICT_4X4_50`, IDs 0–5. The black square is 96.0 mm, the tile is 128 × 128 × 5.
- **3D print (recommended):**
  - load the `_white` and `_black` STL of one ID as one object with two parts, PLA white and black;
  - the STLs lie face down; use 0.2 mm layers;
  - check that the black square measures 96.0 mm.
- **Fit:** the big corner radius fits one way only. Each tile goes into the pocket with its ID, with double-sided tape. Its face must sit flush with the base (z = 0).
- **Paper instead:** print the PDF at 100 % and check the 100 mm bar. Glue it onto a 5 mm board cut to the tile outline (grey line).

## 3. Hardware

| Item | Qty |
|---|---|
| Steel dowels Ø20 (pin A) and Ø16 (pin B), set in the robot table 1200 apart, 30 mm proud | 1 + 1 |
| Hex bolts M10 × 70 (DIN 933), each epoxied to a 40 × 18 × 4 steel slot plate | 8 |
| Star knobs M10 with through thread, Ø40, plus Ø30 washers | 8 |
| Threaded rods M16 × 180, with 2 nuts and 2 washers each | 4 |
| Ratchet straps 35 mm, LC ≥ 1000 daN | 2 |
| M12 bolts or clamps for the base (the table pattern is still open) | 4 |
| PVA glue D3 | |

## 4. Assemble

1. **Base:** glue BT onto BB, using two dowels in the pin holes to align them. Keep glue out of the slots, channels and holes, and press flat until dry.
2. **Cradles (×2):** push both CE through one CV, slide on the second CV, then set the frame onto CF. Square it and glue it. Fit the M16 rods, firm but not tight.
3. **Bolts:** from below, slide the 8 bolts with their plates into the BB channels, up through the BT slots. Put a washer and a knob on each.
4. **Cradles on:** set each cradle over its 4 bolts, then fit the washers and knobs. Tighten them by hand only, never with a lever.
5. **Table:** set the base onto the pins, round hole A at −X, and clamp it at the 4 holes.

The jig weighs about 38 kg: lift it with two people, using the hand holds.

## 5. Use, per log

1. **Set the cradles.** Each cradle centre goes 215–405 mm from the jig centre (about 1/5 of the log length in from each end, away from the cuts). Shift the feet in y (±60) until the log sits in both Vs.
2. **Fix the log.** Lay the straps under the rods first, then place the log. Put wedges where a flank does not touch, then ratchet both straps tight.
3. **Scan.** The markers must stay visible. Seen from above, the log must stay within |y| ≤ 208 mm over the marker rows. You need at least 3 markers, from both rows.
4. **Register.**
   - Detect the markers in the images and get their 4 corners in 3D.
   - Fit them rigidly (no scale) to the corners in `LJ1_markers_jig_frame.csv`, matched by ID and corner index.
   - An RMS below 1 mm is good. Above 3 mm, a tile is swapped or misdetected.
   - With photogrammetry (for example Metashape), enter the CSV corners as ground control points.
5. **Check the scale.** The markers all lie in one plane, so heights can still come out scaled. In the registered scan:
   - the tops of the V-plates must be at z = 236.0;
   - each V-plate must be 450.0 wide.

   More than 1 mm off on the height, or 2 mm on the width, means the scan is scaled: scan again from more viewpoints.
6. **Hand over.** Put the registered point cloud on the Rhino layer **`DW::Scan`** (mm, Rhino world = jig frame). The design script reads it there.
7. **Find the jig on the robot.**
   - Touch P1 (−520, −330), P2 (520, −330) and P3 (−520, 330) with a **pointed calibration spike** in the collet. Never use a flat end mill: its contact point is unclear. A 90° tip stops 2.0 mm below the top face.
   - In Grasshopper: `Plane 3Pt` (P1, P2, P3) → `Point Oriented` (u 520, v 330, w 2.0) → `Plane Origin`. The result is the **Jig frame** plane in robot coordinates. The master script has no input for it yet (see Limits).
   - Check: |P2 − P1| = 1040 ± 1, |P3 − P1| = 660 ± 1, and the angle at P1 is 90° ± 0.1°.
8. **Cut.**
   - **One joint, one setup:** finish every cut of a joint before the log is loosened or turned.
   - After turning the log, scan and register again.
   - Do not touch straps, knobs or wedges between scan and cut. If anything moves, scan again.

## Limits

- **Saw loads are not proven.** The hand calculation gives about 7× margin for a chainsaw. But in an earlier IAAC thesis, a V-groove with ratchet straps held under milling, and then the work holding proved insufficient under a circular saw. Test the chainsaw on a scrap log first, re-tension the straps after the first cut, and cut only on the overhang (never between the cradles). Kickback is not covered.
- **Accuracy:** expect about ±2 mm between scan and cut.
- **Logs** of Ø350 × 1.5 m weigh about 130 kg green (900 kg/m³); logs over 145 kg need a check first. Plan how to
  lift them in.
- **Still open:** the robot table's hole pattern (pins and clamps) and the robot cell. The master script works in robot coordinates and has no jig frame input yet; until it has one, move the design onto the probed points with Orient3Pt (see the main README).

## Background

These rules come from N. Trouw, *Onodrim*, MRAC thesis, IAAC 2025/26, pp. 50–53 and 62–67:
- a log strapped onto a horizontal bar moved 19.5 mm while milling, while a V-groove with straps held;
- probing with a flat 12 mm bit was too vague, so a calibration spike replaced it;
- the scans had a uniform scale error of about 0.7 %, probably from coplanar markers;
- every repositioning broke the match between log and scan.
