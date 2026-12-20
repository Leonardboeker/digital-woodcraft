# Build scripts: log jig system

These scripts make everything in this folder: the Rhino models, the nested sheets (DXF and one RhinoCAM file), the marker STEP files, the hardware list, the check of the machine files, the images, the four concept 3dm files and the assembly guide. All values are in mm. Rhino world = jig frame.

Edit the design in `jc_dock.py` and run the chain again. The numbers in the folder's README come from these scripts: the checks the builders return, `nest_sheets.py` and `lobe_study.py`.

## Requirements

- **Rhino 8** (its Python 3) for the builders, the captures and the export.
  - Run a script with `_-RunPythonScript "<path>"`, or open it in the Script Editor and run it.
  - Each script puts its own folder on `sys.path`, so it finds `jc_lib.py` and `jc_dock.py`.
  - The last value a script assigns to `result` holds its checks.
- **Python 3** outside Rhino for the rest:
  - `ezdxf` and `shapely` (nest_sheets.py);
  - `shapely` (lobe_study.py, check_cnc.py, cnc_preview.py);
  - `numpy` and `Pillow` (crop_images.py);
  - `openpyxl` (hardware_list.py); `openpyxl`, `Pillow` and Google Chrome (build_guide.py prints the PDF headless);
  - `opencv-contrib-python` below version 5, only to remake `marker_bits.json`.
- **The LJ1 v1 model**, `LJ1_log_jig_v1.3dm`, with the layer tree "LJ1 Log Jig v1". It is in `jig/` in the course repository. Three builders copy parts from it (`build_lj1s.py`, `build_lj2h.py`, `build_kit.py`): the cradles, the strap and the sample log.
- **LJ1's generator**, `build_log_jig.py`. `nest_sheets.py` builds LJ1's parts with it, set for the 8 mm end mill (loaded read only; LJ1's files stay as they are), so that module 2 and the station module get LJ1's base. It looks in `../../_build/` counted from this folder: `jig/_build/` in the course repository.

## Order

| Step | Where | Script | Makes |
|---|---|---|---|
| 1 | Rhino 8 | `_Import` the LJ1 v1 model into an empty mm document | layer tree "LJ1 Log Jig v1" |
| 2 | Rhino 8 | `build_lj1s.py` | LJ1's V-cradles as an insert on the system module |
| 3 | Rhino 8 | `build_lj2.py` | LJ2, the lobed disc dock on one module |
| 4 | Rhino 8 | `build_lj2long.py` | LJ2 on two modules with a 2.2 m log and two V-supports |
| 5 | Rhino 8 | `build_lj3.py` | LJ3, the scan and mounting station |
| 6 | Rhino 8 | `build_lj2h.py` | LJ2H, the hybrid: one disc and LJ1's cradle on risers |
| 7 | Rhino 8 | `build_kit.py` | The view-only scene for image SYS_01 (module and one of each insert) |
| 8 | Python 3 | `python nest_sheets.py` | `../nesting/`: six sheet DXFs `sheet01.dxf` … `sheet06.dxf` and `nesting.json` |
| 9 | Rhino 8 | `capture_concepts.py` | 18 images in `../images/` |
| 10 | Rhino 8 | `capture_nesting.py` | NEST_00 and NEST_01 in `../images/` |
| 11 | Python 3 | `python crop_images.py` | Trims the white margins of all images (re-runs change nothing) |
| 12 | Rhino 8 | `export_concepts.py` | The four concept 3dm files in `../` |
| 13 | Python 3 | `python scrub_3dm.py <the four 3dm files>` | Replaces the Windows account name in the files; English view names |
| 14 | Rhino 8 | `build_fab_3dm.py`, then `scrub_3dm.py` on its file | `../nesting/LJ_system_sheets_RhinoCAM.3dm`: one parent layer per sheet, one sublayer per operation |
| 15 | Rhino 8 | `export_marker_steps.py` | `../aruco_markers/`: 18 tile STEP files (IDs 0–5, 10–15, 20–25), `optional_posts/` 12 more |
| 16 | Python 3 | `python hardware_list.py` | `../hardware_list.xlsx` (links from `hardware_links.json`) |
| 17 | – | a CAM program (not part of this folder) | the 13 machine files in `../nesting/cnc_raptor_xsl/` (`.nc`) and the same 13 in `../nesting/cnc_shopbot/` (`.sbp`) |
| 18 | Python 3 | `python check_cnc.py` | `cnc_check.txt` in both machine folders; exits non-zero if a file fails |
| 19 | Python 3 | `python cnc_preview.py 6` | `cnc_preview_sheet06.json`: sheet 6 as its programs leave it, read from the G-code |
| 20 | Rhino 8 | `capture_guide.py`, then `python crop_images.py "GUIDE_*.png"` | GUIDE_01 … GUIDE_10 in `../images/` (exploded views, sheet 6 after cutting, the channel parts seen from below); the part-number anchors in `guide_labels.json` |
| 21 | Python 3 | `python build_guide.py` | `../guide/LJ_assembly_guide.pdf`, A3, 19 pages; stops if any text box overflows |

Notes on the steps:

- **2–7:** each builder deletes and rebuilds only its own layer tree, so they can run in any order and again. They all share one document.
- **2–6:** each builder returns its checks in `result`. Each check's name says what its value must be:
  - a limit such as `(>= 12)`, or a count such as `(5)`;
  - a statement that must be True, such as "stand bolts reach LJ1's slots";
  - a question that must be False, such as "a stand covers a tile" or "riser stack covers a tile";
  - a "(bad list)", which must be empty;
  - no mark: the value is only reported (radii, lengths, sizes).
- **9:** `ONLY = ["LJ2_03_index2_pin_pulled"]` before the run redoes single images.
- **9 and 10:** the images are real viewport captures in Rendered mode, 2000 px wide (the nesting views 3000 and 2400).
- **12:** set `out_dir` before the run to write the files elsewhere. Each file is checked by reading it back.
- **13:** `scrub_3dm.py` is a separate tool, not part of this folder.
  - openNURBS writes the account name of whoever saves into every 3dm, and no API sets it.
  - The tool swaps one fixed name for another of the same length (`OLD`, `NEW` at its top), fixes the checksum and checks the file for paths. It also renames the standard views and their construction planes that a German Rhino stores ("Perspektive", "Drauf", "Rechts"); no API reaches the construction plane names.
  - Set `OLD` to your own account name first.
- **17:** both sets of machine files come from one set of toolpaths, written from `nesting.json` with a CAM program that is not part of this folder; nothing else here needs it, and `check_cnc.py` checks the files without it. To make them again in RhinoCAM, use `../nesting/LJ_system_sheets_RhinoCAM.3dm`: one sublayer per operation, the layer name gives the tool and the depth. Keep what the check expects: the order of the operations, tabs 10 mm at the cutter centre line with 3 mm of wood, and the cut-outs with a loose piece wider than 1.5 mm cleared as through pockets.
- **18:** the check reads the G-code and the ShopBot files itself and compares them with `nesting.json`: words or commands, spindle, feeds, plunges, safe height, depth, no cut into a part (depth by depth), holes, pockets, freed and cleared cut-outs, tabs (count, length, wood left, open space in front), screw clearance, order and the V-bit paths. Each `.sbp` must also make the same moves as its `.nc`.
- **20:** the guide scene is view-only and not exported. `ONLY = [...]` and `OUT = "<folder>"` before the run redo single images elsewhere.
  - For the exploded views (GUIDE_01, 03–07) and the channel view (GUIDE_10) the capture also finds, for every numbered part, the point of its largest face that is seen from the camera, in image pixels, and merges them into `guide_labels.json` (number, x, y, badge offset). A re-run keeps the entries of the images it did not redo.
  - `crop_images.py` then shifts those points by the crop of each image and stores the new image size. `build_guide.py` refuses to build when a size in `guide_labels.json` no longer matches its picture: run step 20 again, including the crop.
  - The numbers must match the "No." column of the parts list on the guide page; parts that are not drawn (screws, consumables) have none.
- **21:** `--keep-html` also writes the HTML and the JPEG copies to `../guide/_html/` for checking; move that folder away before sharing. The build prints every picture that leaves more than 8 mm of its box unused: widen or narrow the picture's column in its page function to fix it.

## Files

| File | What |
|---|---|
| `jc_lib.py` | Shared helpers: document setup, solids, plates with holes, bolts, knobs, straps, the sample log, ArUco tiles, viewport capture |
| `jc_dock.py` | The design: all dimensions, module, stand, lobed disc with rim ring, lock pin, V-support, wedges, cartridge, keep-out, the outline of every CNC part, and the checks |
| `build_*.py` | One scene each (table above) |
| `nest_sheets.py` | Builds every concept part from the outline functions in `jc_dock.py`, nests them, writes DXFs with CAM layers and checks margins, gaps and holes |
| `lobe_study.py` | Lift curve of the lobed disc in its seat, turning torque with and without friction, forces at the rim, and the hybrid's torque; the source of both turning tables. Runs in about 20 s |
| `capture_concepts.py`, `capture_nesting.py`, `capture_guide.py`, `crop_images.py` | Images |
| `build_fab_3dm.py` | The RhinoCAM file: all six sheets, one layer per operation |
| `export_marker_steps.py` | STEP files of the two-colour marker tiles, face down for printing |
| `hardware_list.py`, `hardware_links.json` | The hardware workbook: quantities per build stage, shop links in Spain, packs and costs as formulas |
| `check_cnc.py` | Independent check of the 26 machine files (13 `.nc`, 13 `.sbp`) against `nesting.json` |
| `cnc_preview.py`, `cnc_preview_sheet06.json` | Sheet 6 after its programs, from the G-code (parts, waste, tabs, pocket floors, grooves) |
| `build_guide.py`, `iaac_logo.svg` | The assembly guide PDF |
| `export_concepts.py` | The four concept 3dm files: only the concept's own layers and materials, helper layers hidden, notes in the file |
| `make_marker_bits.py`, `marker_bits.json` | ArUco DICT_4X4_50 bit patterns, so Rhino can draw real, detectable markers without OpenCV |

## Changing the design

All dimensions sit at the top of `jc_dock.py`, each with a comment. Asserts there stop a run when two values no longer fit together. Examples:

- the V-support rods must not stand above the V flanks at the lowest lift;
- the knob must still find thread at the highest lift.

After a change, run steps 2–21 again and compare the checks with the folder's README. A change to a part outline changes the sheets, so the machine files must be written and checked again (17, 18).
