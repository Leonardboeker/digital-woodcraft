# CNC files: ShopBot (.sbp)

The six nested sheets of the log jig system as ShopBot programs (OpenSBP), after the IAAC post `ShopBot_MTC` for a ShopBot with manual tool change. They make **the same moves in the same order** as the G-code for the CNC-STEP Raptor X-SL in `../cnc_raptor_xsl/`; `_build/check_cnc.py` compares them move by move.

Status 20.12.2026: **checked by script, not run on a ShopBot yet.** Feeds are set at the machine or taken from the lab's tool library; the values in the files are starting values.

## Before the first sheet: the cutting area

The files reach X 0–2492 and Y 0–1242: the P1 fixing holes sit 12 mm in from the edges of a 2500 × 1250 sheet, and the cutter is Ø8. The ShopBot needs a cutting area of at least 2500 × 1250. A PRSalpha 96-48 cuts about 2413 × 1194 mm, too small for these sheets: it would need a nesting for smaller sheets.

## Files

| File | Program | Time |
|---|---|---|
| `sheetNN_P1_fixing_holes.sbp` | P1: fixing holes Ø8 through; then screw the sheet down | 2.0–2.2 min each |
| `sheetNN_P2_holes_pockets_profiles.sbp` | P2: holes, pockets, inside profiles, cleared cut-outs, outside profiles with tabs | 57.0, 55.2, 67.9, 71.7, 52.1, 85.3 min (sheets 01–06) |
| `sheet06_P3_engrave_ring_numbers.sbp` | P3: the ring numbers, 90° V-bit, 0.5 deep | 3.2 min |
| `cnc_check.txt` | The result of the independent check | |

About 405 min in all, computed without acceleration (jogs at 15 m/min). It is a little more than for the Raptor, because on the ShopBot every move in Z alone runs at the Z speed.

## What the files do

- They start like the lab's own ShopBot files: a units check (`IF %(25)=0 THEN GOTO UNIT_ERROR`, the file stops unless the software is set to mm), `SA` (absolute), `CN, 90`, `C6`, `PAUSE 2`, and end with `C7` and `END`.
- `TR,18000` sets the spindle speed. `MS,50,16.667` sets the speeds in mm/s: 50 = 3000 mm/min in XY, 16.667 = 1000 mm/min in Z, so every plunge and step-down runs at the plunge speed. The V-bit file uses `MS,33.333,10` (2000 and 600 mm/min).
- `M3` cuts, `J2` and `JZ` jog. There is no `JS` line: jogs run at the jog speed set in the control software.
- Straight moves only, no arcs.
- One tool per file. Before P3 change to the 90° V-bit and set Z0 again on the top face of the sheet.

## Run order, origin, fixing screws, tabs

As for the Raptor, in `../cnc_raptor_xsl/README.md`: measure the sheet, X0 Y0 at its lower left corner and Z0 on its top face, P1, screw the sheet down through every P1 hole, P2, on sheet 06 P3, then cut the tabs. The first sheet gets an air run: Z0 set 25 mm above the sheet and a slow speed, one full pass watched.

## The check

`_build/check_cnc.py` reads these files independently and runs the same checks as for the `.nc` files (cuts, depths, tabs, holes, cleared cut-outs, screw clearance, order). It also checks the ShopBot commands: the units check first, `C6` before any cut, `C7` and `END` at the end, `TR` at most 18000, `MS` speeds within 1.3–300 mm/s. Then it compares every move with the `.nc` file of the same name: all 13 pairs make the same moves within 0.001 mm (`same_moves_as_nc` in `cnc_check.txt`).

Deliberately broken copies were all caught: a cutting move shifted 2 mm (cuts into a part), one shifted 0.01 mm (differs from the `.nc`), `MS,400`, `TR,24000`, no `C7`, no units check.

The check does not simulate the ShopBot control itself, its acceleration or the real cutting forces.
