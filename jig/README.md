# Log jig system

Digital Woodcraft, IAAC MAA01 2026/27. **Status 20.12.2026: designed and ready to cut; nothing has been cut, built or tested yet.** Loads are hand calculations; values marked **(A)** in `system/README.md` are assumptions.

The jigs hold a log on the robot table so that the scan, Rhino and the robot share one coordinate system, the **jig frame**: six ArUco markers per module for the scan, three probe holes for the robot. Everything is 21 mm birch plywood from a CNC and bought standard hardware: no bearings, no turned or welded parts.

![The same module three times: LJ1's V-cradles, LJ2 and LJ3](system/images/SYS_00_overview.png)

*The same module three times. Front left: LJ1's V-cradles. Front right: LJ2, the lobed disc dock in the robot cell. Back: LJ3, the scan and mounting station on trestles.*

## The parts of the system

| Part | What it does | Where |
|---|---|---|
| **Module** | LJ1's base, 1400 × 700 × 42: T-slots for the inserts, six marker pockets, probe holes P1–P3, located by two pins in the robot table | Under every setup |
| **LJ1** | Holds the log in two V-cradles under ratchet straps: one-sided work, cross-cuts on the overhang. The V-cradle part of the system | Robot cell |
| **LJ2** | Turns the log between two lobed discs in 24 steps of 15°, locked by a pin, without a new scan after each turn | Robot cell |
| **LJ2H** | Hybrid: one disc at end A, LJ1's V-cradle at end B; measure again after every turn | Robot cell |
| **LJ3** | Station: mount the discs on the next log and scan it from all sides while the robot cuts | Outside the cell, on trestles |
| **V-support** | Adjustable mid support for long logs and severing cuts | On any module |

Two modules joined by a splice plate take logs up to about 2.25 m between the discs.

## What is where

| Where | What |
|---|---|
| `LJ1_README.md` | LJ1's own build and use guide: jig frame, markers, assembly, scan registration, probing |
| `LJ1_log_jig_v1.3dm`, `DXF/`, `markers/`, `_build/`, `images/` | LJ1 v1: Rhino model, DXFs for two sheets, marker sheet and tiles, generator, pictures |
| `system/README.md` | The system in detail: every part, number, load check, risk and open question |
| `system/guide/LJ_assembly_guide.pdf` | Assembly guide, A3, 19 pages: run order, files, cutting, glue-ups, assembly, set-up, use, checks |
| `system/hardware_list.xlsx` | Bought parts per build stage with shop links in Spain; plywood, cutters and fixing screws |
| `system/nesting/` | The six sheets (DXF, one RhinoCAM file, `nesting.json`) and the machine files: `cnc_raptor_xsl/` (`.nc`) and `cnc_shopbot/` (`.sbp`) |
| `system/aruco_markers/` | Marker tiles as STEP files, face down: IDs 0–5, 10–15, 20–25, and 12 more for the optional posts |
| `system/*.3dm` | Concept models: LJ2, LJ2 on two modules, LJ3, LJ2H |
| `system/images/` | The Rhino pictures used in the READMEs and the guide |
| `system/_build/` | The scripts that make all of the above |

## Cutting

- **Which files:** for the system, cut the six sheets in `system/nesting/`. They hold every part, LJ1's included: module M1, two cradles, eight wedges. M1 differs from the LJ1 v1 files in three points: the bottom layer in two halves of 700 × 700, 12 dowels 8 × 40 that line up the layers, and probe holes Ø8 × 5 instead of Ø4. The LJ1 v1 DXFs in `DXF/` (two sheets, Ø6 cutter) stay for a jig on its own; a base cut from them works the same in the system.
- **Material and tools:** six sheets of 2500 × 1250 × 21 birch plywood; one Ø8 compression end mill for everything, and a 90° V-bit for the ring numbers on sheet 6.
- **Two programs per sheet, three on sheet 6:**
  - **P1** the fixing holes; then the sheet is screwed to the spoilboard through them;
  - **P2** holes, probe holes, pockets, inside profiles, the cut-outs cleared, the parts in the ring openings, the ring openings, and the outside profiles with tabs;
  - **P3** (sheet 6 only) the ring numbers.
- **Held by screws only:** every part hangs in tabs (3 mm of wood, 10 mm long), and every inside cut-out that would leave a loose piece wider than 1.5 mm is cleared through.
- **Machines:** 13 G-code files (`.nc`) for the CNC-STEP Raptor X-SL and the same 13 programs for a ShopBot (`.sbp`, the same moves; the machine needs a cutting area of at least 2500 × 1250). About 6.6 h of cutting. The feeds in the files are starting values: set them at the machine or take them from the lab's tool library.
- **Checked:** `system/_build/check_cnc.py` reads every file on its own (cuts, depths, tabs, holes, cleared cut-outs, screw clearance, order) and compares each `.sbp` with its `.nc`. No file has run on a machine yet.
- **Test first:** cut sheets 5, 6 and 4 before sheets 1–3, and dry-fit one disc stand with its disc and lock pin.

Run order and set-up: `system/nesting/cnc_raptor_xsl/README.md` and pages 5–6 of the guide.

## Markers

ArUco `DICT_4X4_50`: a 96 mm black square on a 128 × 128 × 5 tile in a 5 mm pocket. One rounded corner (R13) lets a tile in one way only. IDs 0–5 sit on module M1 (as on LJ1), 10–15 on module M2, 20–25 on the station module; 6–9, 16–19 and 26–29 on the optional marker posts; 30–35 are reserved. Tiles to print in black and white: `system/aruco_markers/` (STEP, all IDs) or `markers/3d_print/` (STL, IDs 0–5); a paper sheet is in `markers/`. Registration and the scale check: `LJ1_README.md`, steps 4 and 5.

## In the robot cell

- **Jig frame:** origin on the top face of the module at its centre, +X along the log from pin A to pin B, +Z up.
- **Probing:** touch P1 (−520, −330), P2 (520, −330) and P3 (−520, 330) with a pointed 90° spike. In module M1 (Ø8 holes) it stops 4.0 mm below the top face, in an LJ1 v1 base (Ø4 holes) 2.0 mm. The steps: `LJ1_README.md`, step 7 (w = 4.0 for M1).
- **Turning (LJ2):** at index k the log has turned k × 15° about the disc axis, 340 mm above the module top. The master script has no index or jig frame input yet: see *Interface note for the master script* in `system/README.md`.

## Rebuilding

Rhino 8 and Python 3. Edit the design in `system/_build/jc_dock.py`, then run the chain in `system/_build/README.md`: the builders in Rhino make the models, `nest_sheets.py` the sheets, `check_cnc.py` checks the machine files, `hardware_list.py` writes the list, the capture scripts the pictures and `build_guide.py` the guide. The machine files come from a CAM program that is not part of this repository; `system/nesting/LJ_system_sheets_RhinoCAM.3dm` holds the sheets with one layer per operation, to make them again in RhinoCAM. For LJ1 v1 on a sheet that is not 21 mm: `_build/build_log_jig.py`.

## Open questions

Agreed on 20.12.: module M1 as described above; pins and clamp holes as drawn until the robot table is measured; logs over about 60 kg are lifted and turned by more people; the second set of wedges is left out for now; machine files for the Raptor X-SL and a ShopBot.

Still open:

1. Robot table: do one or two modules fit, and does the robot reach along 2.8 m?
2. Log lengths and weights: how many over 2.3 m, over 60 kg, over 145 kg?
3. ShopBot: which model, with a cutting area of at least 2500 × 1250?
4. Raptor X-SL: what do M7 and M8 switch, and how thick is the spoilboard (for the screw length)?
5. LJ3 takes logs up to 872 mm between the discs. Longer logs: a second station module, or mounting and scanning at LJ2 with the robot locked out?
6. Hybrid (LJ2H) or LJ2 as the standard setup in the cell?
7. Has a base already been cut from the LJ1 v1 files? It can serve as module M1, with the spike 2.0 mm deep instead of 4.0.

More, with the numbers behind them: *Open questions* in `system/README.md`.

## Limits

- **Saw loads are not proven.** Test the chainsaw on a scrap log first (see *Limits* in `LJ1_README.md`).
- **Accuracy:** expect about ±2 mm between scan and cut.
- **Weight:** a green log of Ø350 × 1.5 m weighs about 130 kg (900 kg/m³); logs over 145 kg need a check first
  ([system/README.md](system/README.md)). Plan how to lift it.
