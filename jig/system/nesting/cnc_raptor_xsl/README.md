# CNC files: the big CNC at Pujades (CNC-STEP Raptor X-SL)

G-code for the six nested sheets of the log jig system, for the IAAC's CNC-STEP Raptor X-SL (KinetiC-NC control, after the IAAC post `CNC_STEP_BCN`). The same programs for a ShopBot are in `../cnc_shopbot/` (`.sbp`, the same moves).

Status 20.12.2026: **checked by script, not run on the machine yet.** Feeds are set at the machine or taken from the lab's tool library; the values in the files are starting values.

## Files

| Sheet | Main parts | P1 fixing holes | P2 holes, pockets, profiles | P3 V-bit |
|---|---|---|---|---|
| 01 | Module M1 top layer and bottom half L, two station long ribs, a cross rib, two risers, an LJ1 cradle foot, two post tile plates | 24 holes, 1.5 min | 56.5 min | – |
| 02 | Station top layer, M1 bottom half R, five risers, two feet, two cross ribs | 25 holes, 1.6 min | 54.6 min | – |
| 03 | Module M2 top layer, station bottom half L, six feet, cross rib, V-plate | 27 holes, 1.7 min | 66.9 min | – |
| 04 | Station bottom half R, M2 bottom halves L and R, eight cheeks, cradle V-plate | 25 holes, 1.8 min | 70.9 min | – |
| 05 | Disc hub A, fifteen V-plates, five saddle plates, three cradle V-plates | 25 holes, 1.6 min | 51.0 min | – |
| 06 | All four rim rings, three disc hubs, three saddle plates, eight webs, LJ1's cradle foot, end webs and wedges, the splice plate, the other post parts | 24 holes, 1.6 min | 83.7 min | 3.2 min |

- File names: `sheetNN_P1_fixing_holes.nc`, `sheetNN_P2_holes_pockets_profiles.nc`, `sheet06_P3_engrave_ring_numbers.nc`.
- Times are computed from the feeds and moves (rapids at 15 m/min), without acceleration: about 397 min (6.6 h) in all. Expect more on the machine.
- Geometry: `../LJ_system_sheets_RhinoCAM.3dm` (one layer per operation) and `../sheetNN.dxf`. Parts and placements: `../nesting.json`.
- `cnc_check.txt`: the result of the independent check (below).

## Tools and feeds

| Tool | Used in | Spindle | Feed | Plunge |
|---|---|---|---|---|
| T1 end mill Ø8, 2 flutes, at least 25 mm cutting length | P1, P2 | 18000 rpm | 3000 mm/min | 1000 mm/min |
| V-bit 90° | P3 | 18000 rpm | 2000 mm/min | 600 mm/min |

- Profiles cut in three passes of 7.33 mm (climb, inside first).
- Every move down into wood runs at the plunge feed, including the step-downs between passes and the drops behind the tabs.
- Holes Ø8 are plunged in pecks of 8 mm. Larger holes and slots are profiled. Pockets (5 deep) are cleared with a helix entry.
- An inside cut-out that would leave a loose waste piece wider than 1.5 mm is cleared as a through pocket instead (the hand holds and the channels of the module layers, the Ø20 pin holes, the slots in the cradle feet, risers and cradle V-plates, and the four openings of each disc hub: 78 on six sheets): three levels, innermost ring first, helix entry, 70 % stepover. Only chips are left (a Ø1 core, a 0.2 mm sliver).

## Run order, per sheet

1. **Measure the sheet** at the four corners and the middle. The programs assume 21 mm; sheets of 20.5–21.5 mm work. Through cuts go to Z −22, about 1 mm into the spoilboard. The tabs are 3 mm on a 21 mm sheet: on a thinner sheet they are thinner by the difference, on a thicker one thicker. The rib notches (21.3) and the foot dados (84.5, four plates) are drawn for 21.0: on thicker sheets ease them by hand.
2. **Origin.** Lay the sheet against the stops, edges along X and Y. Set X0 Y0 at the lower left corner of the sheet. Set Z0 on the top face of the sheet.
3. **P1, fixing holes** (T1): 24–27 holes Ø8 through, 12 mm in from the edges, plus a few between the parts.
4. **Screw the sheet down** through every P1 hole (the spoilboard is fixed to the machine, and the screws are all that hold the sheet): 5 mm screws with a head of 12 mm or more (washer head, or pan head on a large M5 washer, DIN 9021 Ø15), at most 21 + spoilboard − 5 long (5 × 35 on a 19 mm spoilboard). They are reused from sheet to sheet. In P2 and P3 the cutter centre stays at least 13 mm from every screw centre below Z 6 (the closest is 16.2 mm).
5. **P2** (T1), in this order:
   1. holes Ø8 through;
   2. probe holes Ø8, 5 deep;
   3. pockets, 5 deep;
   4. inside profiles, cut free without tabs (only chips come loose);
   5. the inside cut-outs with a larger waste piece, cleared through;
   6. the parts nested inside the rim ring openings, with tabs;
   7. the rim ring openings, with tabs;
   8. the outside profiles, with tabs.
6. **Sheet 06 only: P3.** Change to the 90° V-bit. Set Z0 again on the top face with the new tool. P3 engraves the ring numbers 0.5 deep, while the parts still hang in their tabs.
7. **Take the parts out.** First pencil each part's code on it (sheet plan, layer 00). Cut the tabs (flush-cut saw or multi-tool) and trim the stubs flush: a router with a flush-trim bit whose bearing runs on the clean part of the edge, not on the stub, or a block plane.

**First sheet: an air run.** Work offset Z +25 and feed override 25 %, watch one full pass, then reset Z0 on the stock.

## Tabs

- Outside profiles and the rim ring openings keep 3 to 8 tabs, depending on the length of the contour (under 600 mm: 3; under 1500: 4; under 3000: 6; longer: 8).
- A tab is 3 mm of wood: its top is 4 mm above the Z −22 floor. It is 10 mm long at the cutter centre line and 18 mm long at the part edge.
- Tabs sit on open, straight stretches of the edge: never in a slot, a notch or a tight curve.
- No loose waste: the inside cut-outs have no tabs, and those that would leave a piece wider than 1.5 mm are cleared completely (see *Tools and feeds*). Keep the hood closed all the same.

## The check

`_build/check_cnc.py` reads the G-code independently, without any CAM software, and compares it with `nesting.json`. All 13 files pass (and the 13 ShopBot files). It checks that:

- only plain G-code words appear (G0, G1, G21, G64, G90, M3, M5, M7, M8, M9, M30, T, S, F, X, Y, Z), with no decimal commas;
- the spindle runs at 18000–24000 rpm before any cut and stops at the end;
- feeds stay within 10–12000 mm/min;
- every move into fresh wood runs at the plunge feed or slower;
- rapids cross over at Z 15 or higher;
- the tool stays on the sheet and never goes below Z −22;
- the cutter never enters a part, checked depth by depth;
- every hole is plunged at its centre and every pocket is cleared;
- every inside profile frees its cut-out, and every cut-out with a loose piece wider than 1.5 mm is cleared through;
- every outside profile has the expected tabs: count, length 10 ± 1 mm, 3 mm of wood, open space in front;
- the screw clearance holds;
- the operations run in the order above;
- the V-bit only traces the ring numbers, 0.5 deep, and misses none.

Eight deliberately broken copies were all caught. Each had one fault: a rapid at Z 0.5, a rapid across the sheet at Z 5, a hole moved 0.5 mm, a whole hole moved, a tab removed, a cut to Z −23, a path pushed into a part, or a drop at the cutting feed. A ninth copy without the operation that clears the cut-outs failed too.

The check does not simulate the KinetiC-NC control itself, the machine's acceleration or the real cutting forces.
