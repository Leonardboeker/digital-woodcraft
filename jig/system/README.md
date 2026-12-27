# Log jig system: one module, several inserts

Status 20.12.2026: **ready to cut; not built or tested yet.** Loads are hand calculations. Values marked **(A)** are assumptions. The fabrication files (six sheets; machine files for the CNC-STEP Raptor X-SL and for a ShopBot), the hardware list and an assembly guide are ready: see *Changes in this revision, 20.12.* and `guide/LJ_assembly_guide.pdf`.

Revision 19.12. (evening):

- The disc rim is doubled with a glued rim ring, so the teeth and the lock pin get 42 mm of wood.
- The seat has two layers.
- A new **V-support** carries the log between the discs. It adjusts in height to logs of about Ø90–370 mm; thicker logs hardly sag.

The rotating jig started as a wish from Riaz, one of the seminar's faculty: a jig that holds the log at both ends and turns it. The aim here was to mill the same function simply from plywood sheet. The result is a small system:

- **One base module**, the base of **LJ1**. LJ1 is the seminar's first log jig: a base plate with markers, two V-cradles and ratchet straps (designed, not built yet; the `jig/` folder of the course repository). LJ1's guide there explains the parts used here: the base, the wedges, the probe holes and the robot's touch spike.
- **Inserts** that bolt into its T-slots.

The seminar needs:

- **Machining all around** a log: the log turns about a known axis, in known steps, without a new scan after each turn.
- **Scanning from all sides**, outside the robot cell, while the robot cuts the previous log.
- **Straight logs** from about 0.25 m to 2.25 m between the discs (two modules), and up to 3.6 m with a third module.

Everything is **21 mm birch plywood (CNC) and bought standard hardware**: no bearings, no turned or welded parts.

![Overview](images/SYS_00_overview.png)

*SYS_00. The same module three times. Front left: LJ1's V-cradles. Front right: LJ2, the lobed disc dock in the robot cell. Back: LJ3, the scan and mounting station on trestles.*

| Setup | Job | Where | Inserts on the module | Markers |
|---|---|---|---|---|
| **LJ1** | One-sided work, cross-cuts on the overhang | Robot cell | Two V-cradles, ratchet straps | 0–5 |
| **LJ2** | Machining all around, 15° steps | Robot cell | Two disc stands, the cartridge; V-supports for long logs and severing cuts | 0–5 (module 2: 10–15) |
| **LJ2H** | Machining all around, end B left rough | Robot cell | One disc stand, one LJ1 V-cradle on risers, a strap | 0–5 |
| **LJ3** | Mount the discs, scan, prepare the next log | Outside the cell, on trestles | Two disc stands, V-supports for mounting; logs up to 872 mm between the discs | 20–25 |

**Shared interface:** the **cartridge** = log + two lobed discs. It moves as one unit from LJ3 to LJ2. At index 0 its frame is the jig frame.

## Rules

- 21 mm birch plywood (WBP glue), CNC-cut with one Ø8 compression end mill (inside corners R4 or more; holes up to Ø8 are plunged at Ø8), the ring numbers with a 90° V-bit; glued and screwed.
- Bought hardware only: bolts, nuts, wing nuts, star knobs, screws, fluted beech dowels and beech rod, T-nuts, threaded rods, flat steel bar for the slot plates, epoxy, ratchet straps (steel dowels only in the optional posts).
- Round every edge that hands touch (R3): disc rims, hand slots, cheek tops, V-support flanks.
- **Jig frame as LJ1:** origin at the top centre of module 1, +X from pin A to pin B (along the log), +Z up, mm. Rhino world = jig frame; the scan goes on the `DW::Scan` layer.

---

## The system module

![Module and inserts](images/SYS_01_base_and_inserts.png)

*SYS_01. The empty module and one of each insert: an LJ1 V-cradle (strap not shown), a disc stand with its lobed disc, a V-support on its four M10 rods, and a marker post (optional).*

- **The module is LJ1's base:** 1400 × 700 × 42, two glued layers. Three changes from the LJ1 v1 files, agreed on 20.12. (see *Changes in this revision, 20.12.*): the bottom layer in two halves of 700 × 700 (butt joint at x 0), 12 fluted beech dowels 8 × 40 that line up the layers, and probe holes Ø8 × 5 instead of Ø4. A module cut from the LJ1 v1 files works the same in the system.
  - T-slots 11 wide over 18.5 channels at y ±150 (bolt travel x 100–520 on each half). Each half has its own two channels (x 78–542), closed at both ends: a part cannot pass another or move to the other half, so the parts go in from below, in the order the setup needs.
  - Pin A (−600, 0) Ø20, pin B (600, 0) Ø16 slot ±3. The pins stand 30 mm proud of the table, their tops 12 mm below the module top, so a stand foot may sit over a pin hole.
  - Clamp holes Ø13 at (±450, ±315). Hand holds at x ±670.
  - Probe holes P1 (−520, −330), P2 (520, −330), P3 (−520, 330): Ø8 × 5 in this revision, so the 90° spike stops 4.0 below the top face (LJ1 v1: Ø4, 2.0).
- **Inserts** bolt into the T-slots with LJ1's M10 bolts, slot plates and star knobs. The V-support stands on four M10 threaded rods in the same slots.
- **Markers:** ArUco DICT_4X4_50, 96 mm on 128 mm printed tiles in 5 mm pockets. One tile corner has R13 (pocket R12), the other three R4: the tile fits only one way.

*Photo of the printed tile (X1C, black and white PLA): to follow.*

![LJ1 cradles on the module](images/SYS_02_cradles_on_system_base.png)

*SYS_02. LJ1 is one insert of the system: its two V-cradles on the module, unchanged, the log held by two ratchet straps.*

### Marker IDs

| Module | Tiles on the module | Optional posts |
|---|---|---|
| Robot cell, module 1 | 0–5 (as LJ1) | 6–9 |
| Robot cell, module 2 | 10–15 | 16–19 |
| Station (LJ3) | 20–25 | 26–29 |
| Second station module (reserved, not nested) | 30–35 | 36–39 |

Tile k of a module has ID = first ID + k:

- k = 0, 1, 2 at x −620, 0, 620, y −272;
- k = 3, 4, 5 at x 620, 0, −620, y 272.

All tiles face +Z. Module 2 adds 1400 to x. A stand never covers a tile, wherever it sits.

### Optional marker posts

![Removable marker post](images/SYS_03_removable_marker_post.png)

*SYS_03. LJ2 with the optional posts on the table against the module end faces (three of the four in view), each tile in a 5 mm pocket. Front left: one post slid off its two dowels; the dowels and the threaded insert stay in the end face.*

- Only if a scan shows a scale or tilt error: markers out of the base plane help then. LJ1 keeps its markers flat (decided 15.12.).
- An L-bracket (tile plate 160 × 500, clamp plate, gusset) stands on the table against an end face. Two steel dowels Ø8 locate it, one M8 star knob into a threaded insert holds it. Nothing of it sits on the base top.
- Tile in a 5 mm pocket, centre at z 370, its top edge 24 mm below the post top (z 458), facing ±Y: first ID + 6 at (−780, −340), + 7 at (−780, 340), + 8 at (780, 340), + 9 at (780, −340).

### Two modules for long logs

![Two modules](images/SYS_04_two_modules_long_log.png)

*SYS_04. Two modules end to end, a log of 2.2 m between the discs. Stand A on module 1, stand B on module 2, two V-supports at the third points. A plate screwed across the joint holds the modules together.*

- **Joining:** module 2 sits at +1400. A plate 160 × 300 × 21 is screwed on top across the joint (8 countersunk screws 6 × 40). Line up the T-slots with a straight edge first.
  - The plate stays clear of module 1's pin B, module 2's pin A and the tiles. It covers the two inner hand holds, which are not needed while joined.
  - With two modules the optional posts go only at the two outer ends.
- **Stand positions:** a stand or a V-support sits anywhere at |x| 163–457 on either half of a module; a V-support also fits over the middle of a module (|x| ≤ 25, two rods in each half). Two feet on one half need at least 280 between their centres.
- **Log length between the discs:**

  | Modules | Possible lengths (mm) |
  |---|---|
  | One | 238–252 or 284–872 |
  | Two | 238–252, 284–1032, 1064–1652 or 1684–2272 |
  | Three | 238–252, 284–1032, 1064–1652, 1684–2432, 2464–3052 or 3084–3672 |

  The 32 mm gaps come from the step between two module halves: trim the log to fit.
- **Long logs** get two V-supports at the third points (see *V-support* below). How many fit between the stands, from the stand and foot positions above:

  | Modules | V-supports between the stands |
  |---|---|
  | One | none under L 518; one, over the middle of the module, for 518–843; two for 844–872 |
  | Two | one for 873–1003; two or more from 1004 |
- **Weight:** logs over 145 kg need a check first (seat, turning, hoist). A green log Ø350 × 2.3 m weighs about 200 kg (900 kg/m³ **(A)**).

---

## LJ2 Lobed disc dock (robot cell)

![LJ2 perspective](images/LJ2_01_dock_perspective.png)

*LJ2_01. LJ2 on the robot table (grey placeholder: real size and hole pattern unknown). Stand A at x −455, stand B at x 447, log 860 mm between the discs.*

### How it works

- **Discs:** each log end is screwed to a plywood disc with 24 round lobes on its rim (a cycloid curve, like a cycloidal gear): tips R279, roots R271. The two discs and the log are the cartridge.
  - The disc is a 21 mm hub plate.
  - A 21 mm **rim ring** (R226 out to the lobes) is glued on its outboard face. Lobes, lock holes and seat contact are therefore 42 thick; the hub with the screws and hand slots stays 21.
- **Seat:** each disc drops into a stand of cheek, two saddle plates and cheek, glued into one 84 mm block.
  - The two saddle plates carry the **toothed seat**: the disc's own rim plus 0.5 mm, over ±30° at the bottom, so five lobes sit in it.
  - The cheeks cover the disc face outside R240 on both sides and keep it upright.
  - Axis: y 0, z 340 above the base top.
- **Lock pin:** every lobe has a hole at R258, through hub and ring. An M12 × 120 bolt goes through cheek, the lobe at 6 o'clock and cheek, in both stands.
  - The teeth find the position; the pin keeps the disc from lifting or turning under cutting loads.
  - A wing nut on the last 10 mm of thread keeps it in, and a cord ties it to the stand.
  - To pull the pin, take the wing nut off first. Then pull the bolt about 110 mm: it leaves the lobe and still hangs in the outboard cheek.
- **Index:** the number on the rim ring at 12 o'clock is the index (0–23, 15° steps).
- **Turning by hand,** at the four hand slots and the rim. At each step the disc rides 8.5 mm up over the teeth and drops into the next position: each step can be felt and heard. Let it down gently.
- **Stands** bolt into the T-slots anywhere at |x| 163–457 on either half.
  - The foot slots run along x, 63–125 mm from the stand centre, so LJ1's Ø40 star knobs clear the 84 mm block.
  - LJ2 and LJ3 use the same stand positions: measure x with a tape from the module centre (there is no engraved scale).

![Stand A outboard](images/LJ2_02_stand_A_outboard.png)

*LJ2_02. Stand A from outboard: the lobed disc at index 0 with its rim ring (numbers on the ring), the lock pin under the disc (hex head), four hand slots in the hub. In the middle: the screw circles and three push bolts.*

![Toothed seat](images/LJ2_07_toothed_seat.png)

*LJ2_07. Outboard cheek, webs and lock pin left out, cartridge lifted 60 mm: the toothed seat in the two saddle plates, 42 wide like the disc rim. The lock hole in the inboard cheek shows through.*

![Index 2, pin pulled](images/LJ2_03_index2_pin_pulled.png)

*LJ2_03. Turned by hand to index 2 (30°): the number 2 is at 12 o'clock. The lock pin is pulled out of the lobe (wing nut off).*

![End view](images/LJ2_04_end_view_lobes_swing.png)

*LJ2_04. End view from −X. Red ring: the largest swing radius allowed between the stands, 310 mm (axis height 340 minus 30 mm to the base). Dark ring: what the sample log needs, 167 mm.*

![Top view with keep-out](images/LJ2_05_top_view.png)

*LJ2_05. Top view, +Y up. Red: the 130 mm keep-out next to each disc; it holds the screws in the log ends, and the tool never enters it. The log must be 260 mm longer than the part. The sample log has a natural sweep.*

![Empty dock with frame](images/LJ2_06_empty_dock_frame.png)

*LJ2_06. Empty dock with the jig frame (X red, Y green, Z blue, origin at the base top centre) and the turning axis, shown as a grey rod at z 340.*

### Turning force by hand

At each step the cartridge rises 8.5 mm, highest at half a step (7.5°).

- The torque is largest at the start of a step, weight × 98 mm. At 5° it is weight × 61 mm; at half a step it falls to zero.
- Friction adds about 70 %: the rim slides in the seat like a plain bearing, friction torque = μ × weight × 0.279 m (μ 0.25 **(A)**).
- The forces below are at the rim (R279). At the hand slots (R205) they are about 1.4 times higher.

| Log (+ 8.2 kg discs) | Torque without friction | With friction **(A)** | One person, at the rim | Two people, one at each disc |
|---|---|---|---|---|
| 25 kg | 32 N·m | 55 N·m | 115–195 N | 55–100 N each |
| 60 kg | 65 N·m | 112 N·m | 235–400 N | 115–200 N each |
| 145 kg | 147 N·m | 252 N·m | 525–905 N | 265–450 N each |

- **Up to about 25 kg:** one person. **Up to about 60 kg:** two people, one at each disc, turning together.
- **Heavier logs** (decided 20.12.): more people lift the log a little at both discs and turn it together, about one person per 25 kg **(A)**; robot locked out, lock pins in again before anyone lets go. Other options, not chosen:
  - lower lobes: eccentricity 3 instead of 4 gives 6.4 mm lift and about 15 % less torque (22 % before friction), but the seat then holds less (76 mm off-centre instead of 98);
  - slings from a hoist that take part of the weight while turning;
  - a lever bolted to the disc: the turning bar of an earlier draft, dropped in favour of the hand slots.
- **Holding:** the seat alone keeps a log from running away up to about 98 mm off-centre (mass centre beside the axis), friction not counted. The lock pins hold the exact index. Never leave the log with both lock pins out and nobody at the discs.

### Turning procedure

1. Take the wing nuts off. Pull the wedges out of the V-supports, if any. Pull lock pin B, then lock pin A.
2. Turn by hand at the hand slots, one step at a time, and count. With two people: one at each disc, turning together.
3. At the planned index: insert lock pin A, then lock pin B, wing nuts on. Push the wedges back in. Finish every turn in the same direction: the play is then taken up the same way each time.
4. Check that both discs show the same number at 12 o'clock and that it is the planned index. Before cutting, the robot's touch spike (a pointed probe in the tool flange) touches one witness point. The witness points are three cup washers screwed to the bark before the scan, so the scan knows where they are.

### Main dimensions

| Item | Value |
|---|---|
| Module | 1400 × 700 × 42 (LJ1's base) |
| Turning axis | y 0, z 340 above the base top |
| Disc | Hub 21 thick plus a glued rim ring 21 thick (R226 to the lobes): 42 at the rim. 24 lobes, a 25-pin cycloid (pin circle R289, pin radius 14, eccentricity 4): tips R279, roots R271 |
| Lock holes | Ø12.5 at R258, one in each lobe, through hub and ring; in the cheeks Ø13 at z 81.5 (the seated disc rests 0.5 below the axis) |
| Numbers | 13 high at R236 on the rim ring, engraved 0.5 deep |
| Hand slots | Four in the hub, R187–222 (35 wide), 36° long, centred at 45° + 90° steps; 4 mm inside the ring |
| Stand block | 520 wide × 280 high × 84 thick (cheek, two toothed saddle plates, cheek); cheek scallop R240 |
| Cheek relief | 5 deep on each inner face out to R285: a 52 mm slot for the 42 mm rim |
| Seat | Rim + 0.5 over ±30° (five lobes), beyond it R299 (20 mm clear); seat bottom at z 60.5 |
| Stand foot | 280 × 400 with a 5 mm dado for the block (84.5 wide); four bolt slots |
| Log between the discs | 238–252 or 284–872 (one module); 238–252, 284–1032, 1064–1652 or 1684–2272 (two modules) |
| Log end at the disc | r ≤ 175 keeps the hand slots free (12 mm clear); up to r 220 fits inside the cheeks but covers the hand slots (turn at the rim) |
| Swing radius between the stands | ≤ 310; next to the stands (inside the keep-out) ≤ 175 |
| Weights | Module about 27 kg, stand about 5.5 kg, disc about 4 kg (hub 3, ring 1), V-support about 5 kg **(A)** |

### CNC parts (21 mm birch)

| Part | Qty | Size | Features |
|---|---|---|---|
| Module | 1 per setup (2 for long logs) | 1400 × 700, two layers | LJ1's base; in this revision the bottom layer in two halves 700 × 700, 12 dowel holes Ø8 and probe holes Ø8 × 5 |
| Foot (SYS-SF) | 1 per stand or V-support | 280 × 400 | Four bolt slots 11 wide, centres 63–125 mm from the stand centre, at y ±150; 5 mm dado 84.5 wide (pare it for a thicker block); four holes Ø8 at y ±100 and ±185, countersunk from below by hand |
| Saddle plate | 2 per stand | 520 × 176 | Toothed seat; two dowel holes Ø8 at (±165, z 60) |
| Cheek | 2 per stand | 520 × 264 | Scallop R240 with a 3 × 45° chamfer at the top (by hand router, chamfer bit); lock hole Ø13 at z 81.5; dowel holes Ø8; relief pocket 5 deep on the inner face out to R285 |
| Web | 2 per stand | 108 × 200 | Triangular, on the outboard face |
| Disc hub | 1 per disc, 2 per log in process | Ø558 over the tips | 24 lock holes Ø12.5; screw holes Ø8.5, six each on R45, R80, R110; three T-nut holes Ø12 at R60; centre hole Ø8 for the centring pin; six dowel holes Ø8 at R240; four hand slots. Discs A and B are mirror images: two parts |
| Rim ring | 1 per disc | Ø558 over the tips, open inside R226 | 24 lock holes Ø12.5; six dowel holes Ø8 at R240; numbers (V-bit) on its outer face. Glued on the hub's outboard face with six fluted dowels 8 × 40, lined up by three M12 bolts (or straight Ø12 rods) through lock holes 120° apart during the glue-up |
| V-plate (SYS-VP) | 4 per V-support | 400 × 185 | 90° V, 150 deep, apex 35 above the lower edge; two holes Ø8 at y ±160, 110 above the lower edge; glued into one 84 mm block on two beech pins 8 × 80 |
| Splice plate | 1 per module joint | 160 × 300 | Only for two modules; eight holes Ø8, countersunk by hand for screws 6 × 40 |
| Marker post | 4, optional | Tile plate 160 × 500, clamp plate 99 × 102, gusset 99 × 102 | Tile pocket 5 deep; clamp plate holes Ø9 and 2 × Ø8.2 |
| Riser (hybrid) | up to 7 | 280 × 450 | LJ1's cradle foot outline with four round holes Ø11 at x ±115, y ±150 |

All parts with their quantities per build stage, and the nested sheets, are in *Cutting* below.

- **Fit:** the relief pockets give each disc rim a 52 mm slot, so the plywood thickness does not matter.
  - In LJ2 the cartridge is pushed toward stand A. Stand B is slid up until it just touches disc B, then backed off 0.5 mm.
  - In the hybrid the disc may tilt about 1° in its slot.
- **Finish:** seal the disc rims and the seat teeth with hardening oil, then wax them.

### Hardware (all standard)

| Item | Qty | Note |
|---|---|---|
| Hex bolt M12 × 120, plain shank (DIN 931) + wing nut M12 + cord | 1 per stand | Lock pins |
| Hex bolt M10 × 70 epoxied to a slot plate (40 × 18 × 4, sawn from flat bar) + large washer + star knob M10 | 4 per stand | In the T-slots, as LJ1. The head sits with two flats along the plate's long edges, so it fits the 18.5 channel and cannot spin |
| Structural screw 8 × 120 (Torx), pilot Ø5 in the end grain | 6 per disc | On the largest screw circle with ≥ 30 mm of wood outside it |
| T-nut M10 + hex bolt M10 × 80 | 3 per disc | Push bolts: bridge a gap up to 15 mm between disc and an end that is not square |
| Cup washer + screw 4 × 30 | 3 per log | Witness points for the robot's touch spike |
| Beech pin 8 × 80, cut from an 8 mm beech rod | 2 per stand or V-support | Align the four plates of the block during the glue-up. 60 mm pieces of the same rod are the centring pins at LJ3 (2 per log) |
| Fluted beech dowel 8 × 40 | 6 per disc | Line up the rim ring on the hub (R240) |
| Structural screw 6 × 60, countersunk | 4 per stand or V-support | From below through the foot into the block (two into each middle layer), at y ±100 and ±185 |
| Threaded rod M10, 240–250 long (four from a 1 m rod) + 3 hex nuts M10 + 3 washers M10 + star knob M10 with through thread | 4 per V-support | Channel nut, clamp nut on the module top, height nut under the foot; washer and knob on top |
| LJ1 wedge (part W, 200 long, 40 to 4 wide) | 2 per V-support | Two of LJ1's eight wedges |
| Countersunk screw 6 × 40 | 8 per module joint | Splice plate |
| Steel dowel Ø8 × 22, threaded insert M8, star knob M8 | 2 + 1 + 1 per post | Optional posts |
| Threaded rod M10 + hex nut M10 (thread-locker) + washer | 4 per hybrid cradle | Replace the cradle's M10 × 70 foot bolts. Length = risers + shim + cradle foot + 61 (177 for the sample). LJ1's star knobs on top |
| Shim set 1.5, 3, 6, 12 mm (plastic sheet or plywood), 280 × 450 with the four Ø11 holes | 1 per hybrid cradle | Fine height under the risers |
| Hardening oil, paste wax | – | Disc rims and seat teeth |

All bought parts per build stage, with shop links in Spain, packs and costs: `hardware_list.xlsx` (35 rows; the 14 rows with a price found add up to about €183 **(A)**).

### Loads (hand calculation, not tested)

| Check | Calculation | Result |
|---|---|---|
| Load per stand | (145 + 8.2) kg × 9.81 / 2 | 751 N |
| Turning | see the table above | by hand: two people up to about 60 kg, more people above |
| Holding torque, chainsaw | 300 N at up to r 0.31 m = 93 N·m | 360 N on one lock pin at R258 (about half each with both pins in) |
| Lock pin in plywood | 360 N on 12 × 42 mm | about 0.7 MPa **(A)** |
| Stand tipping | 300 N at z 340 over bolt rows 300 apart | 340 N per row of two knobs, against about 1 kN per knob **(A)** |
| Index play | lock pin 11.7–12.0 in disc Ø12.5 and cheek Ø13.0 | up to ±0.23° (±0.7 mm at r 175); the weight in the seat usually takes it up one way |

**Saw limits**

- A cut from above between the supports pinches the bar.
- A severing cut leaves two halves hanging on the screws.
- Deep or severing cuts only with a V-support and its wedges beside the cut.
- The core left at a milled tenon stays at least 60 × 120 **(A)**.
- The chainsaw stays simulation-only until a scrap-log test.

### Registration and index

- **Dock frame:** probe P1 (−520, −330), P2 (520, −330), P3 (−520, 330) with the robot's 90° touch spike, as on LJ1. Check 1040 ± 1 and 660 ± 1. With two modules the jig frame stays on module 1.
- **Log frame** = jig frame at index 0.
- **Index transform**, a = (0, 0, 340), θ = k × 15° about +X (a positive turn looks clockwise from −X):
  - log point at index k: `p_J = Rx(θ) · (p − a) + a`
  - scan taken at index k, back to the log frame: `p = Rx(−θ) · (p_scan − a) + a`
- **Lobes:** lobe j sits at −90° − 15j (from +Y toward +Z) at index 0 and is labelled (j + 12) mod 24. At index k, lobe k is pinned at 6 o'clock and the number k is at 12 o'clock.
- **Checks:**
  1. Best-fit (Kabsch) RMS under 1 mm on the module markers.
  2. Disc diameter over the tips in the scan 558 ± 1, vertical and horizontal.
  3. Merged partial scans: overlap mismatch under 1.5 mm median.
  4. Before each job the spike touches one witness point. Up to 2 mm: go. 2–4 mm: touch all three and apply a rigid correction. More: scan again.
  5. Once per dock: touch a witness point on a test log at 0°, 90°, 180°, 270°, fit the circle, store the measured axis.

---

## V-support: the adjustable mid support (system insert)

![V-support section](images/SYS_05_V_support_section.png)

*SYS_05. Section through V-support 1 of the long log (x 300), seen from −X. Four M10 rods (two hidden behind two) stand in the module's T-slots; the foot rests on the red height nuts and is clamped by star knobs. The bark is not round: at index 0 the gap is 23 mm across one flank, filled by an LJ1 wedge, and 70 mm across the other, left open.*

### Why

Between the discs the log hangs free and sags. Sag of a green log held at both ends, counted as simply supported (E about 8 GPa, 900 kg/m³ **(A)**):

| Log | From its own weight | Under 300 N at mid-span |
|---|---|---|
| Ø150 × 0.9 m | 0.01 mm | 0.02 mm |
| Ø150 × 2.2 m | 0.24 mm | 0.33 mm |
| Ø120 × 2.2 m | 0.37 mm | 0.82 mm |
| Ø150 × 3.6 m | 1.7 mm | 1.5 mm |

Turning the log flips its sag: a scan at index 0 and a cut at index 12 can differ by twice the sag.

- Short logs on one module need no support.
- Long or thin logs need one. So do side loads from the cutter, vibration and every severing cut.

### What it is

- **Foot:** the disc stand's foot (SYS-SF), the same part with the same slots.
- **V-block:** four 21 mm V-plates (SYS-VP, 400 × 185, 90° V, 150 deep) glued into one 84 mm block. It sits in the foot's dado and is screwed from below like a stand (four screws 6 × 60).
- **Rods:** the foot floats on four M10 threaded rods 250 long. On each rod, from the bottom up:
  1. a hex nut in the T-slot channel;
  2. a washer and a clamp nut on the module top, which lock the rod;
  3. a height nut and a washer under the foot;
  4. a washer and a star knob on top, which clamp the foot.
- **Wedges:** two of LJ1's wedges (part W, 200 long, tapering 40 → 4) fill the gap between V and bark at each index.

### Where and how high

- **Position:** anywhere the four rods find the T-slots: |x| 163–457 on either half of a module, or |x| ≤ 25 over the middle of a module (two rods in each half). Long logs: two supports at the third points (SYS_04). How many fit: see *Two modules for long logs*.
- **Height:** the V apex sits at z = lift + 51 above the module top. The lift on the height nuts is 20–172, so the apex sits at z 71–223.
- **Log range:** a round log centred on the axis touches the V at z 340 − 1.41 r.
  - With the V 6 mm below the bark, a support serves logs from r 78 to r 186 at its position.
  - Thinner logs, down to about r 45, are held by the wedges alone.
  - Thicker logs need no support (sag under 0.1 mm), and none fits under them.
- **Rod length:** 240–250, four from a 1 m rod (about 249 each). Their tops never stand above the V flanks: at the lowest lift a 250 rod ends level with the flank tops at y ±150. The knob still finds thread at the highest lift with rods of 230 or more.

### Setting up and use

1. **Channel nuts:** before the module goes onto the table, put four hex nuts M10 into the T-slot channels from below, at the support position: two in each channel of the half, or one in each of the four channels over the module middle.
   - A nut cannot pass the 11 mm slot, and it cannot turn in the 18.5 mm channel (17 across flats, 19.6 across corners). So the rods screw in and out from above.
   - A paper strip taped along each channel keeps the parts in while the module is turned over. At LJ3 the channels are open between the cross ribs: hold a nut up from below while its rod finds it.
2. **Rods:** mark each rod 29 mm from one end. Screw that end down into its nut until it stops on the table, then tighten a washer and the clamp nut on the module top, the rod held still by two nuts locked together on its top: the nut lifts up under the top layer and the mark meets the module top. The rod end stays 13 mm above the module bottom.
3. **Foot, before any log:** set the height nuts to lift 283 − 1.41 r (r = log radius at the support; lift measured from the module top), washers on. Put the foot with its V-block over the rods, then washers and star knobs on top. With a log in the V the foot can neither go on nor come off: it stays on its rods while cartridges come and go.
4. **Height:** with the log in, turn it once through its indices. Where the bark comes lowest over the V, set the V about 6 mm below it (a 6 mm hardboard strip as a feeler): knobs loose, height nuts up (one turn moves the V 1.5 mm; a thin 17 mm spanner), knobs tight after it.
5. **Wedges, at each index:** push one wedge down each flank, thin end first, until it is snug. Do not drive it: it must not lift the log.
   - A gap over 40 mm across a flank stays open.
   - If a wedge is too thick for a gap, or both flanks stay open, reset the height for that range of indices. The sample long log needs two heights per full turn.
6. **Turning:** wedges out before turning, and back in after it (see *Turning procedure*).
7. **Log out:** wedges out. The V is 6 mm below the bark, so the cartridge lifts out of it; the support stays as it is. Reset the height nuts for the next log before its cartridge comes in.

Lift 289 − 1.41 r touches a round log of radius r; 283 − 1.41 r leaves 6 mm. At LJ3 the supports carry the log for mounting (lift 289 − 1.41 r) and are lowered 6 mm for the scan (see *LJ3*).

### Numbers (sample long log, two modules, 2.2 m between the discs)

The bark is not round, so one height cannot serve all 24 indices: a wedge fills at most 56.6 mm vertical (40 across the flank). Each support of the sample needs two settings per full turn:

| Support | x | Rods at x | Setting | Lift | Apex z | For the indices | Gap (vertical) |
|---|---|---|---|---|---|---|---|
| 1 | 300 | 206, 394 | 1 | 23.7 | 74.7 | 0, 1, 11–23 | 6–44 mm |
| | | | 2 | 75.0 | 126.0 | 2–10 | 6–56 mm |
| 2 | 1030 | 936, 1124 | 1 | 56.7 | 107.7 | 0–3, 10–23 | 6–53 mm |
| | | | 2 | 110.6 | 161.6 | 4–9 | 6–27 mm |

SYS_04 and SYS_05 show setting 1 at index 0.

- **The sample log** (2.2 m, mean radius about 130 mm) weighs about 110 kg (900 kg/m³ **(A)**). That is above the limit of about 60 kg for two people (see *Turning force by hand*): more people lift and turn it.
- Its own sag is only 0.08 mm (0.04 mm under 300 N), so here the supports take the cutting loads and the vibration.

- **Vertical stiffness:** the rods are short columns, practically rigid.
- **Sideways stiffness:** the four rods bend as fixed–fixed beams, about 1270 N/mm with 120 mm of free rod and about 650 N/mm at the highest lift (150 mm free). For comparison, a Ø150 × 2.2 m log at mid-span gives about 900 N/mm.
- **Load:** 300 N from a chainsaw beside the support puts about 75 N on each rod.
- **Keep-out:** the V-block and its wedges are a keep-out for the tool, like the discs.

---

## LJ2H Hybrid: one disc and one V-cradle (robot cell)

![Hybrid](images/HYB_01_disc_and_V_cradle.png)

*HYB_01. The hybrid on one module: stand A with its lobed disc at x −455 turns end A and holds each step; end B lies in LJ1's V-cradle at x 400, raised on four 21 mm risers and a shim, under a ratchet strap. The log ends rough beyond the cradle.*

![V end](images/HYB_02_V_end_risers_strap.png)

*HYB_02. The V end: LJ1's cradle, unchanged, on its riser stack (four risers and a shim). LJ1's star knobs clamp cradle, shim and risers on four M10 threaded rods; the rods run down through the stack to nuts in the T-slot channels (hidden). The ratchet strap runs over the log and under the cradle's tie rods, as on LJ1.*

The idea: one end turns and indexes as in LJ2, the other end simply lies in LJ1's V and is strapped down. One stand and one disc instead of two, and end B needs no square cut.

- **End A:** stand A, disc A, lock pin and index exactly as in LJ2.
- **End B:** LJ1's right cradle (foot, two V-plates, two end webs, two tie rods) on a stack of 21 mm risers and a shim, so that the section in the V sits on the turning axis.
  - The risers have the cradle foot's outline with four round holes and stay centred. The cradle on top still shifts ±60 across in its own slots.
- **Rods:** M10 threaded rods replace the four foot bolts, since LJ1's M10 × 70 are too short. Rod length = risers + shim + cradle foot + 61.
  - Each rod has a hex nut locked flush on its lower end with thread-locker. A nut cannot pass the 11 mm slot and cannot turn in the 18.5 mm channel, so the rods go in from below, through the T-slots, before the module goes onto the table.
  - Washers and LJ1's star knobs on top clamp cradle, shim and risers.
- **Height:** for a round log of radius r at the cradle, the V apex sits at 340 − 1.41 r, so risers plus shim = 269 − 1.41 r. The shim set (1.5, 3, 6, 12 mm) makes the height in 1.5 mm steps:

| Log radius at the cradle | 75 | 100 | 125 | 150 | 175 |
|---|---|---|---|---|---|
| Risers (21 mm) + shim | 7 + 16.5 | 6 + 1.5 | 4 + 7.5 | 2 + 15 | 1 + 0 |

- **Distance:** keep at least 800 mm between disc A and the cradle, for example stand A at x −455 and the cradle at x 345–405.
  - A step lifts end A by 8.5 mm while end B stays, so the disc tilts in its slot.
  - For the sample this is 0.57° plus 0.19° from the runout of the log, inside the 1.03° the 5 mm cheek relief allows.

### Mounting and turning

1. Measure the girth at the cradle position (r = girth / 2π) and stack risers and shim from the table. Stand A on one half of the module, the cradle on the other half, cradle knobs loose.
2. Disc A in its seat, pinned at index 0.
3. Lay the log in the V, end A on a V-support inboard of stand A (at x −170 or over the module middle; its foot on the rods before the log). Set the V so that the end centre meets disc A's centre hole. Check the height: the top of the log at the cradle stands 340 + r above the module top (±2 mm); correct with the shim.
4. Drive the six screws, using the push bolts where there is a gap. The axis now runs from disc A through the section in the V, so the sweep of the log does not swing it out of the V when it turns.
5. Push the log toward stand A: disc A against the outboard cheek is the axial datum. Then:
   - tighten the four cradle knobs;
   - lay the strap under the tie rods and over the log as on LJ1 and ratchet it tight;
   - lower the V-support 6 mm (four turns of each height nut); it stays on its rods;
   - fix three witness points and scan.

**Turning:**

1. Loosen the strap and the cradle knobs, and pull the lock pin.
2. Turn by hand at disc A; a second person can help at the log.
3. Push toward stand A, put the lock pin in, and tighten the knobs and the strap.

The cradle slides across with the log, because the bark is not round (up to ±16.7 mm for the sample log). **Measure again after every turn:** touch the three witness points and apply the rigid correction, or scan. The V end is not an exact bearing.

| Check (sample log, r about 125 at the cradle) | Result |
|---|---|
| Risers and shim; cradle shift across | 4 + 10.9 mm (shims 6 + 3 + 1.5; the rest is within the ±2 mm check); −7 mm (the slots allow ±60) |
| Section in the V over 24 steps | ±16.7 mm across (the cradle follows); ±2.9 mm up and down |
| Disc tilt: one step plus the runout | 0.57° + 0.19° = 0.76°; the relief allows 1.03° (disc to cradle 855 mm) |
| M10 rods | risers + shim + cradle foot + 61 = 177 mm |
| Log length, disc face to the rough end | 1074 mm |
| Turning torque, 25 kg / 60 kg log, strap loose: lift at the disc end, friction in the seat (μ 0.25) and in the V (bark on plywood, μ 0.4) **(A)**, half the log on each end | about 36 / 77 N·m: about 130 / 275 N at the rim |

**Limits:**

- Every turn needs a new measurement.
- The cradle wants a roughly round, knot-free section: move it (x 345–405 with stand A at −455) to a clean one.
- The cradle and the strap (x ±71 around the cradle) are a keep-out like the disc. The overhang beyond the cradle is free for cross-cuts, as on LJ1.
- There is no cartridge to bring from LJ3: mount and scan the log in the cell.
- Long logs: the cradle on module 2.

**Parts:**

- From LJ2: stand A with its four M10 × 70 bolts, slot plates and star knobs, its lock pin M12 × 120 with wing nut, and disc A with its rim ring.
- From LJ1: the right cradle and its strap.
- New: up to seven risers (sheet S1), a shim set, and four M10 threaded rods with locked nuts and washers.
- For loading: a V-support.

---

## LJ3 Scan and mounting station

![LJ3 scan dock](images/LJ3_01_scan_dock.png)

*LJ3_01. A station module on a half-lapped rib frame on two workshop trestles (blue placeholders). Stands and discs are the LJ2 parts; markers 20–25. V-supports (lowered 6 mm under the log for the scan) not shown.*

![Mounting on V-supports](images/LJ3_02_mounting_on_supports.png)

*LJ3_02. Mounting: the log rests on two V-supports while the discs, seated and pinned at index 0, are screwed to its ends. Then each V-support is lowered 6 mm, and the log hangs from the discs.*

![Cartridge lifted](images/LJ3_03_cartridge_lifted.png)

*LJ3_03. The cartridge (log and two discs) lifted out of the stands: it moves as one unit to LJ2.*

- **Purpose:** mounting and scanning happen outside the cell while the robot cuts.
- **Module:** a station module on a half-lapped rib frame: two long ribs 1380 × 120 at y ±280, four cross ribs 680 × 120 at x ±200 and ±600. Clamp the frame to the trestle beams. The pin holes stay unused. Between the cross ribs the channels are open from below; the ribs at x ±200 cross the channels, those at ±600 do not (the channels end at x ±542).
- **Log length:** LJ3 is one station module, so it takes logs up to 872 mm between the discs. Longer logs need a second station module (markers 30–35 reserved, not nested) on a longer rib frame, or mounting and scanning at LJ2 with the robot locked out: still open (see *Open questions*).
- **V-supports** carry the log for mounting (see *V-support*): two fit from L 844, one over the module middle from L 518; a shorter log rests on stacked offcuts. For the scan each is lowered 6 mm: the log hangs from the discs, and the cartridge later lifts out of the V.
- **No cutting on LJ3.**

### Mounting a log

1. Cross-cut both ends roughly square (gap under 15 mm). The log is 260 mm longer than the part. Measure the end radii: over 175 the hand slots are covered (turn at the rim), over 220 an end does not fit between the cheeks.
2. Set the stands to the log length. Both discs sit in their seats, pinned at index 0. **Mount discs only this way:** then both discs are in phase and the lock pins fit at every index.
3. Mark the centre of each end (largest inscribed circle, hardboard template) and drill it Ø12, about 30 deep.
4. V-support feet on their rods first, at lift 289 − 1.41 r, where the V touches the log (r = log radius at the support). Lay the log on them and roll it so that any bow points up or down. A 60 mm piece of the 8 mm beech rod goes through the centre hole of each disc into the end hole: adjust the height nuts until both pins enter. An end that stays more than a few mm off: trim it or choose another log.
5. Slide stand B up until disc B touches the end and tighten its knobs (stand B stays loose until here).
6. Set the three push bolts where there is a gap. Drive six screws 8 × 120 per disc from outboard, through the cheek opening: pilots Ø5, about 100 deep, with a long bit. The centring pins stay in.
7. Fix three witness points (cup washers, screws 4 × 30) on the log. Lower each V-support 6 mm (four turns of each height nut): the log hangs from the discs for the scan, and the cartridge later lifts out of the V.

**Scanning:** phone orbit at two heights, or three partial scans at index 0, 8 and 16. Register each one to the module markers, turn it back by its index and merge. Check as on LJ2. The lowered V-supports hide part of the underside at each index, not at all three.

### Transfer to LJ2

- **Weight:** log up to 145 kg plus two discs of about 4.5 kg each with their hardware **(A)**.
- **Up to 50 kg:** two people. Above: more people (about one per 25 kg **(A)**), or a hoist with two round slings (250 kg or more each), choked around the log about 150 mm inboard of each disc.
- **Before lifting:** turn the cartridge back to index 0 (both discs read 0), wing nuts off, pull lock pin B, then A.
- **Seating in LJ2:**
  1. Any V-supports on their rods first, set for this log (see *V-support*). Stand A at its x position (tape from the module centre), stand B's knobs loose.
  2. Lower disc A into stand A, then disc B into stand B.
  3. Lock pins in at index 0 in both stands, wing nuts on.
  4. Push the cartridge toward stand A. Slide stand B up until it just touches disc B, back off 0.5 mm and tighten.
  5. Then set the height and the wedges of each V-support.
- **Parking:** on two notched blocks, never on the disc rims alone.
- **Transfer accuracy:** seat 0.2, stand position in the T-slots ±0.5, tape ±0.5 **(A)**. Measure the axis in both docks with the same test log and store the difference.

---

## Cutting: six sheets, one end mill

![All sheets](images/NEST_00_all_sheets.png)

*NEST_00. The six sheets, 2500 × 1250, 21 mm birch: 32 mm margin, 20 mm between the parts. The build stages are mixed so that the least plywood is used; LJ1's own parts (module M1, two cradles, eight wedges) are on them too.*

![Sheet 6](images/NEST_01_ring_number_sheet.png)

*NEST_01. Sheet 6, the last: three disc hubs, the four rim rings with their numbers (V-bit, the last job of all) and small parts nested in the ring openings, which are cut before the openings.*

- **Machines:** the CNC-STEP Raptor X-SL at Pujades (KinetiC-NC control, G-code `.nc` in `nesting/cnc_raptor_xsl/`) or a ShopBot (`.sbp` in `nesting/cnc_shopbot/`, the same moves). Three programs per sheet:
  - **P1** the fixing holes; the sheet is then screwed down through them;
  - **P2** holes, probe holes, pockets, inside profiles, the inside cut-outs cleared through, the parts in the ring openings, the ring openings, and the outside profiles with tabs;
  - **P3** (sheet 6 only) the ring numbers with the 90° V-bit.
- 13 files per machine, about 397 min of cutting (6.6 h) on the Raptor without acceleration (ShopBot about 405 min), 150 fixing holes, 524 tabs, 78 cut-outs cleared. Run order, tools, feeds and the check: `nesting/cnc_raptor_xsl/README.md`, `nesting/cnc_shopbot/README.md` and pages 5–6 of the guide.
- **Tool:** one Ø8 compression end mill for everything. Holes up to Ø8 are plunged at Ø8 (the Ø4, Ø5.5 and Ø6.5 holes of the drafts are now Ø8); bigger holes and slots are profiled.
- **Held by screws only:** the sheet is held by the P1 screws, so every part hangs in tabs, and every inside cut-out that would leave a loose waste piece wider than 1.5 mm is cleared completely (a through pocket, innermost ring first). No loose wood comes near the cutter.
- **Feeds:** set at the machine or taken from the lab's tool library. The files carry 3000 mm/min, 1000 mm/min plunge and 18000 rpm as starting values.
- **Plywood:** sheets of 20.5–21.5 mm work. The rib notches (21.3) and the foot dados (84.5, four plates) are drawn for 21.0: on thicker sheets ease them by hand.
- **Fixing screws:** 5 mm, head 12 mm or more, at most 21 + spoilboard − 5 long. The cutter centre stays at least 13 mm from every screw centre (the closest is 16.2).
- **Layers** in the DXFs and in `LJ_system_sheets_RhinoCAM.3dm`: `00_INFO_NO_CUT`, `01_FIX_D8_THRU`, `02_DRILL_D8_THRU`, `03_DRILL_D8_DEPTH5`, `04_POCKET_D8_DEPTH5`, `05_INSIDE_D8_THRU`, `06_OUTSIDE_NESTED_D8_THRU`, `07_INSIDE_OPENING_D8_THRU`, `08_OUTSIDE_D8_THRU`, `09_ENGRAVE_VBIT90_DEPTH0.5`.
- **Test first:** cut sheets 5, 6 and 4 before sheets 1–3. They hold the cheeks, saddle plates, hubs and rim rings: dry-fit a stand block with a disc and its lock pin before the modules are cut.
- **By hand:** countersinks (foot screws from below, splice plate from above), the scallop chamfers, the R3 edges and the tab stubs.
- **Not nested:** the shim set; a second set of wedges for V-supports in use while LJ1's cradles hold theirs (left out for now; sheet 5 has room for it).

| Sheet | Fill | Fixing holes | Parts |
|---|---|---|---|
| 01 | 83 % | 24 | M1 top layer, M1 bottom half L, cradle foot, 2 risers, 2 long ribs, cross rib, 2 post tile plates |
| 02 | 86 % | 25 | M1 bottom half R, station top layer, 2 feet, 5 risers, 2 cross ribs |
| 03 | 79 % | 27 | M2 top layer, station bottom half L, 6 feet, V-plate, cross rib |
| 04 | 74 % | 25 | M2 bottom half L, M2 bottom half R, station bottom half R, cradle V-plate, 8 cheeks |
| 05 | 50 % | 25 | 3 cradle V-plates, 5 saddle plates, 15 V-plates, disc hub A |
| 06 | 62 % | 24 | cradle foot, 4 cradle end webs, 8 wedges, 3 saddle plates, 8 webs, disc hub A, 2 disc hubs B, 2 rim rings A, 2 rim rings B, splice plate, 2 post tile plates, 4 post clamp plates, 4 post gussets |

| Code | Part | Qty per stage | Size | Note |
|---|---|---|---|---|
| BT-M1 | base top layer, module M1 = LJ1's base (IDs 0–5) | LJ1: 1 | 1400 × 700 | pockets and probe holes on the top face: cut it good face up |
| BB-M1L | base bottom layer, module M1 = LJ1's base (IDs 0–5), half L (x < 0) | LJ1: 1 | 700 × 700 | glued under the whole top layer, butt joint at x 0; 8 mm dowels line up both layers |
| BB-M1R | base bottom layer, module M1 = LJ1's base (IDs 0–5), half R (x > 0) | LJ1: 1 | 700 × 700 | glued under the whole top layer, butt joint at x 0; 8 mm dowels line up both layers |
| LJ1-CF | LJ1 cradle foot plate | LJ1: 2 | 280 × 450 |  |
| LJ1-CV | LJ1 cradle V-plate | LJ1: 4 | 450 × 236 |  |
| LJ1-CE | LJ1 cradle end web | LJ1: 4 | 142 × 236 |  |
| LJ1-W | LJ1 wedge | LJ1: 8 | 200 × 40 |  |
| SYS-SF | foot (disc stand or V-support) | S1: 3, S2: 4, S3: 1 | 280 × 400 | 5 mm dado on the top face; countersink the four 8 mm holes from below (6 × 60 screws) |
| LJ2-SS | saddle plate (toothed seat, two glued per stand) | S1: 4, S2: 4 | 520 × 176.3 |  |
| LJ2-SC | cheek | S1: 4, S2: 4 | 520 × 264 | relief pocket on the inner face (runs out at the edges) |
| LJ2-SW | web | S1: 4, S2: 4 | 108 × 200 |  |
| SYS-VP | V-support plate (four glued per support) | S1: 4, S2: 8, S3: 4 | 400 × 185 | two 8 mm dowels line up the four layers |
| LJ2-DA | disc hub A (faces −X) | S1: 1, S2: 1 | 558 × 558 | handed: A and B are mirror images |
| LJ2-RA | rim ring A (glued on hub A) | S1: 1, S2: 1 | 558 × 558 | numbers on the outer face (V-bit); handed as the hubs; six 8 mm dowels into the hub |
| LJ2-DB | disc hub B (faces +X) | S1: 1, S2: 1 | 558 × 558 | handed: A and B are mirror images |
| LJ2-RB | rim ring B (glued on hub B) | S1: 1, S2: 1 | 558 × 558 | numbers on the outer face (V-bit); handed as the hubs; six 8 mm dowels into the hub |
| LJ2H-RS | riser under the V-cradle | S1: 7 | 280 × 450 |  |
| BT-ST | base top layer, station module ST (IDs 20–25) | S2: 1 | 1400 × 700 | pockets and probe holes on the top face: cut it good face up |
| BB-STL | base bottom layer, station module ST (IDs 20–25), half L (x < 0) | S2: 1 | 700 × 700 | glued under the whole top layer, butt joint at x 0; 8 mm dowels line up both layers |
| BB-STR | base bottom layer, station module ST (IDs 20–25), half R (x > 0) | S2: 1 | 700 × 700 | glued under the whole top layer, butt joint at x 0; 8 mm dowels line up both layers |
| LJ3-RL | station long rib | S2: 2 | 1380 × 120 | notches 21.3 wide (21.0 sheet + 0.3): ease them for a thicker sheet |
| LJ3-RC | station cross rib | S2: 4 | 680 × 120 | notches 21.3 wide (21.0 sheet + 0.3): ease them for a thicker sheet |
| BT-M2 | base top layer, module M2 (IDs 10–15) | S3: 1 | 1400 × 700 | pockets and probe holes on the top face: cut it good face up |
| BB-M2L | base bottom layer, module M2 (IDs 10–15), half L (x < 0) | S3: 1 | 700 × 700 | glued under the whole top layer, butt joint at x 0; 8 mm dowels line up both layers |
| BB-M2R | base bottom layer, module M2 (IDs 10–15), half R (x > 0) | S3: 1 | 700 × 700 | glued under the whole top layer, butt joint at x 0; 8 mm dowels line up both layers |
| SYS-SP | splice plate | S3: 1 | 160 × 300 | countersink the eight 8 mm holes (6 × 40 screws) |
| SYS-PT | marker post tile plate (optional) | S3: 4 | 160 × 500 | pocket face out; keyed corner top-left seen from outside |
| SYS-PC | marker post clamp plate (optional) | S3: 4 | 99 × 102 |  |
| SYS-PG | marker post gusset (optional) | S3: 4 | 99 × 102 |  |

Stages: LJ1 = the first jig, S1 robot cell (LJ2 and the hybrid), S2 station (LJ3), S3 long logs.

---

## Changes in this revision, 20.12.

Fabrication: the parts were nested again for one Ø8 end mill, the machine files were written for the CNC-STEP Raptor X-SL and for a ShopBot and checked by script, and the assembly guide (`guide/LJ_assembly_guide.pdf`, 19 pages A3) was written and reviewed three times. The guide is the reference for building.

| Topic | Before | Now | Why |
|---|---|---|---|
| Cutter | Ø6 cutter, drill sizes per hole | One Ø8 compression end mill; holes up to Ø8 plunged at Ø8; the ring numbers with a 90° V-bit at the end of sheet 6 | One tool for all six sheets, one tool change |
| Sheets | 7 sheets in three stages, or 5 cut all at once; CAM at the machine | 6 sheets with the stages mixed, LJ1's parts included; 32 mm margin, 20 mm gaps; G-code: P1 fixing holes, P2 the rest, P3 the numbers | Least plywood; ready to cut |
| Module bottom layer (agreed 20.12.) | One piece 1400 × 700 (LJ1 v1) | Two halves 700 × 700, butt joint at x 0 | Nests on 2500 × 1250 sheets |
| Layer alignment | Glue and screws | 12 fluted beech dowels 8 × 40 in through holes | The halves and the top layer line up |
| Probe holes (agreed 20.12.) | Ø4 × 5: the 90° spike stops 2.0 below the top face | Ø8 × 5: it stops 4.0 below (w = 4.0 in the master) | The end mill plunges them; a 60° cone would bottom out, a Ø6 ball would not centre |
| Pins in the 84 mm blocks | Steel dowels Ø8 × 80 | 8 × 80 pieces of an 8 mm beech rod | Wood, cut to length in the workshop |
| Hub and rim ring | Lined up by three M12 bolts | Plus six fluted dowels 8 × 40 at R240 | The ring cannot slide while the glue sets |
| Log-end centre | Ø3 pilot, a nail through the disc centre hole | Ø12 hole about 30 deep; a 60 mm piece of the 8 mm beech rod through the Ø8 hub centre hole | Shows within about 2 mm whether the end sits on the axis; the pins stay in |
| V-support use | Set after the log is on; taken off for the scan | Foot on its rods before the log, preset at lift 283 − 1.41 r; lowered 6 mm for the scan; stays on its rods (wedges out, the cartridge lifts out of the V) | The foot can neither go on nor come off with a log in the V |
| V-support rods | 250 long | 240–250 (four from a 1 m rod) | Five 1 m rods for all supports and the hybrid |
| Slot plates | LJ1's | Sawn from 40 × 4 flat bar; the M10 head epoxied with two flats along the plate | Bought bar; the head cannot spin in the 18.5 channel |
| Stand positions | An engraved scale along the T-slots (never drawn) | A tape from the module centre | Nothing to engrave |
| LJ3 | Two V-supports for mounting, any length | One station module: logs up to 872 mm between the discs; longer logs still open | Found in the review: both stands sit on one module |
| Machine files | CNC-STEP Raptor X-SL only | The same toolpaths also as ShopBot `.sbp`; plain headers | The ShopBot files are needed too |
| Inside cut-outs | Profiled: the waste came loose in the last pass | A cut-out that would leave a loose piece wider than 1.5 mm is cleared as a through pocket: 78 on six sheets, about 53 min more | The sheet is held by screws only: no loose waste near the cutter |

Known, not yet changed in the files:

- The stand webs (108 long) overhang the foot by 10 mm. A web of 98 fits: change `WEB_L` before the next nesting and machine files.

## Changes in this revision, 19.12.

Earlier drafts of this folder had a round disc in a plain saddle, a turning bar, a coupling key between the modules and an LJ4 pallet deck for forked pieces. Their images are not part of this folder.

| Topic | Before | Now | Why |
|---|---|---|---|
| Base | 2000 × 700 base | LJ1's base as the module; 1, 2 or 3 modules end to end | One module type; long logs on two modules |
| Disc | Round Ø480 disc in a plain saddle, index holes at R215 | 24 round lobes in a toothed seat, a lock hole in every lobe at R258 | Finds each step by itself, holds off-centre logs, longer lever for the pin |
| Disc rim | 21 thick | 42 thick: a 21 mm rim ring (R226 to the lobes) glued on the outboard face, with the lock holes and the numbers | More wood at the teeth and the pin: pin bearing 0.7 MPa instead of 1.4, stiffer rim; disc 4.1 kg instead of 3 |
| Seat | One saddle plate, 63 mm block | Two saddle plates (seat 42 wide), 84 mm block | Matches the 42 mm rim |
| Lock pin | M12 × 100 | M12 × 120 | Longer block |
| Turning | Turning bar bolted to the disc | By hand at four hand slots in each disc | Simpler, nothing loose |
| Foot slots | Centres 45–125 mm from the stand centre; stands at \|x\| 145–475 | 63–125 mm; stands at \|x\| 163–457 | The Ø40 knobs clear the 84 mm block; log lengths now have 32 mm gaps (trim the log) |
| Mid support | – | V-support: the stand foot with a V-block on four M10 rods, height on nuts, LJ1 wedges at each index | The log sags between the discs; also cutting forces, vibration and severing cuts |
| Loading rests (LJ3) | V-plates on stacked pads | Replaced by V-supports | One part for loading and supporting |
| Module joint | Key with tenons in the hand holds (drafted) | Plate screwed across the joint | Simplest |
| Marker posts | Fixed on the base | Optional L-brackets at the module end faces | Removable, nothing on the base top |
| Marker IDs | 6–15 (LJ2), 16–25 (LJ3) | Per module: 0–5, 10–15, 20–25; posts first ID + 6–9 | LJ1 unchanged |
| LJ4 pallet deck (forks) | Concept | Parked, not in this folder | Straight logs only |
| Hybrid LJ2H | – | One disc stand at end A, LJ1's V-cradle on risers with a strap at end B | One disc; end B stays rough |
| Hybrid risers | Four slots | Four round holes Ø11 | The stack stays centred; only the cradle slides |
| Hybrid height and distance | Shims 3, 6, 9, 12; disc to cradle ≥ 700 | Shims 1.5, 3, 6, 12; disc to cradle ≥ 800 (cradle x 345–405) | 1.5 mm steps; the disc tilt stays inside the relief |
| Cheek relief | 0.3 deep | 5 deep: a 52 mm slot for the 42 mm rim | The hybrid tilts the disc up to about 0.8° |
| Lock holes in the cheeks | z 82 | z 81.5 | The seated disc rests 0.5 below the axis |
| Foot screws | 6 × 80 at y ±100 and ±220 (two outside the foot) | 6 × 60 at y ±100 and ±185 | Two screws missed the foot, and 80 mm reached the seat; now all four sit in the foot, about 20 mm below the seat |
| Marker post tiles | On the face at z 400, 6 mm over the post top | In a 5 mm pocket at z 370 | The tile stood 6 mm over the post top; now flush and protected, as on the module |
| Cutting | – | Seven nested sheets in three stages, or five cut all at once | Ready for CAM |

## Alternatives assessed

| Alternative | Verdict |
|---|---|
| **Steel rotator held at both ends** | No useful gain in stiffness at 100–300 N; a welded frame distorts 1–3 mm and needs machining; €600–2,000 **(A)** and lead time over the holidays. A possible lab fixture after the seminar. |
| Round disc in a plain saddle (the first version of LJ2) | Turns by sliding only; holds by friction and the pin alone. Replaced by the lobed disc. |
| Plywood rotator with bought bearings and shafts | Turns more easily, but breaks the "no bearings" rule; shafts must fit the bearings. |
| Octagon end plates rolled on a flat base | Each 45° roll moves the log 232 mm sideways; a chip under a facet tilts it. Only up to about 60 kg. |
| Bark rollers | Axis undefined. Rejected. |
| Robot-driven positioner | External axis, drive, controller options, calibration; €10–30k and weeks **(A)**. Not available. |
| A fixed V as mid support, without wedges | The bark is not round: a fixed V touches at one index and stands off at the others. Rejected in favour of the V-support with wedges. |

The price of the simple version:

- heavy logs cannot be turned by hand;
- the rims and teeth wear;
- 130 mm is lost at each end (the end faces cannot be machined);
- the wedges at the V-supports are reset by hand after every turn.

## Interface note for the master script

The master script is the course's Grasshopper definition that turns the cut geometry into robot programs. It is not changed here; for whoever edits it:

- Add an **index** input k (0–23).
- Rotate the probed jig plane by θ = k × 15° about the line through `J.PointAt(0, 0, 340)` along `J.XAxis`, and feed it into the **Jig frame** input.
- Keep the fixture collision geometry on the **unrotated** plane: stands, discs, keep-out, V-supports and wedges.
- Module M1 has Ø8 probe holes (agreed 20.12.): the 90° spike stops 4.0 below the top face, w = 4.0 instead of 2.0.
- A scan taken at index k goes back to the log frame with `Rx(−θ)` about the same line.
- The hybrid (LJ2H) uses the same transform; after each turn the witness touch or a scan corrects the pose, because the V end may shift a few mm.

## Open questions

Answered on 20.12.:

- **Module M1:** two bottom halves, dowel holes and Ø8 probe holes, as in this revision.
- **Robot table:** the hole pattern can wait; build the pins and clamp holes as drawn.
- **Heavy logs:** up to about 60 kg two people turn the log at the discs; heavier logs are lifted and turned by hand, with more people.
- **Second set of wedges:** left out for now (sheet 5 has room for it).
- **Machines:** ShopBot files as well as the Raptor files. Feeds are set at the machine or come from the lab's tool library. The spoilboard is fixed to the machine; the sheet is held by the P1 screws.

Still open:

1. Robot table: do one or two modules fit, and does the robot reach along 2.8 m?
2. Which log lengths and weights are planned? How many over 2.3 m, over 60 kg, over 145 kg?
3. ShopBot: which model? These sheets need a cutting area of at least 2500 × 1250 (P1 drills 12 mm from the edges); a PRSalpha 96-48 cuts about 2413 × 1194 and would need a nesting for smaller sheets.
4. Is there a hoist at the cell and at the scan area?
5. Which chainsaw, and are deep or severing cuts planned?
6. How many logs are in process at once (number of disc pairs)?
7. Lock pin: the plain M12 bolt (up to ±0.23°), or a bought shoulder screw ISO 7379 Ø12 in Ø12.2 holes reamed through the glued stand (about ±0.05°)?
8. Optional posts: keep them in reserve or drop them?
9. Hybrid (one disc, LJ1's cradle) or LJ2 (two discs) as the standard setup in the cell? The hybrid needs one stand and one disc less, but a measurement after every turn.
10. V-supports: one per setup for severing cuts and two for long logs, as planned?
11. LJ3 takes logs up to 872 mm between the discs. Longer logs: a second station module (markers 30–35 reserved; not nested) on a longer rib frame, or mount and scan at LJ2 with the robot locked out?
12. Raptor X-SL: what do M7 and M8 switch? Spoilboard thickness, for the screw length (at most 21 + spoilboard − 5).

## Risks

| Risk | Effect | Response |
|---|---|---|
| Turning force higher than estimated | Logs too heavy to turn by hand | Test one disc and stand first; oil and wax; two people; limit the log weight or use lower lobes |
| Lobe and tooth wear, crushed plywood edges | Play, index drifts | Hardening oil; spare discs; measure the axis again after the workshop |
| Plywood thickness varies | Disc binds between the cheeks | Relief pockets: a 52 mm slot for the 42 mm rim |
| Rim ring glued off-line | Lock holes do not line up, pins bind | Six dowels, and three M12 bolts (or Ø12 rods) through lock holes as pins during the glue-up |
| A cut-out comes loose on a table without vacuum | The piece is thrown or caught by the cutter | Every cut-out with a loose piece wider than 1.5 mm is cleared completely; every part hangs in tabs (both checked by `check_cnc.py`) |
| ShopBot smaller than the sheet | The outer fixing holes or parts cannot be reached | Check the cutting area first: at least 2500 × 1250 |
| Cutter meets a fixing screw on the CNC | Broken end mill | The cutter centre stays at least 13 mm from every screw centre (checked by `check_cnc.py`); heads 12 mm or more; screws at most 21 + spoilboard − 5 long |
| Table too small or out of reach | Long setups do not fit | Measure the cell first; start with one module |
| Saw loads unproven | Movement, pinch | Scrap test; V-support and wedges beside the cut; saw simulation-only until then |
| V-support soft sideways at a high lift | The log moves a little under side loads | Keep the V low where the log allows (about 650 N/mm at the highest lift, 1270 N/mm with 120 mm of free rod); witness touch after heavy cuts |
| Cutter meets a screw | Tool break | Keep-out painted on the log and as a red volume in the master |
| Screws pull out of cracked end grain | Log shifts | Largest screw circle the end allows; witness touch |
| Wrong index | Cut on the wrong side | Engraved numbers; both discs must read the same; touch before each job |
| Dock transfer worse than assumed | Scan off | Axis offset per dock; fallback: scan in LJ2 |
| Hybrid: the V end shifts when the log turns | Pose error of a few mm | Measure after every turn (three witness points or a scan); cradle on a round, knot-free section |

## Work plan

| Step | When | What |
|---|---|---|
| 1 | as soon as possible | Open questions to the faculty and the robot lab. Order the hardware (`hardware_list.xlsx`); book the CNC |
| 2 | 07.–08.01 | Cell survey: table size, pins, clamp pattern, reach. One or two modules? |
| 3 | 08.–14.01 | Cut sheets 5, 6 and 4 first and dry-fit a stand block with a disc and its lock pin; then sheets 1–3. Build one module, one stand, one disc with its rim ring and one V-support. First test as the hybrid with LJ1's cradle: turning force, lift, wear, pin fit, V-support and wedges. Then the second stand and disc, scrap-log cuts |
| 4 | 14.–20.01 | LJ3 station, transfer test LJ3 → LJ2; module 2 for long logs if needed |
| 5 | before 21.01 | Index input in the master; marker tiles printed; procedures printed at the jigs |

## What a builder still needs

The guide covers the cutting order, the glue-ups, the assembly, the set-up and the use. Still needed:

- The feeds from the lab's tool library, set at the machine; the meaning of M7/M8 on the Raptor; for the ShopBot, a cutting area of at least 2500 × 1250; an air run on the first sheet.
- The robot table interface (pins, clamps) from the cell survey.
- Answers to the open questions above.

## Files

| File | What |
|---|---|
| `guide/LJ_assembly_guide.pdf` | The fabrication and assembly guide, A3, 19 pages: run order, files, cutting, glue-ups, assembly, set-up, use and checks |
| `hardware_list.xlsx` | Bought parts per build stage with shop links in Spain, packs and costs (formulas); a fabrication sheet with plywood, cutters, fixing screws and glue |
| `images/` | 30 real Rhino captures: the concept and nesting images above, and GUIDE_01–10 for the guide |
| `LJ2_lobed_disc_dock_concept.3dm`, `LJ2_two_modules_long_log_concept.3dm`, `LJ3_scan_mount_dock_concept.3dm`, `LJ2H_hybrid_disc_and_V_cradle_concept.3dm` | Concept models in the jig frame, cleaned of paths and user names |
| `nesting/` | `sheet01.dxf` … `sheet06.dxf` (2500 × 1250, layers 00–09), `LJ_system_sheets_RhinoCAM.3dm` (all six sheets, one layer per operation) and `nesting.json` (parts, stages, placements) |
| `nesting/cnc_raptor_xsl/` | The 13 G-code files for the CNC-STEP Raptor X-SL, their README (run order, tools, feeds, tabs) and `cnc_check.txt` (the independent check) |
| `nesting/cnc_shopbot/` | The same 13 programs for a ShopBot (`.sbp`), their README (what differs) and `cnc_check.txt` (the same check, plus a move-by-move comparison with the `.nc` files) |
| `aruco_markers/` | 18 marker tiles as STEP files, face down for printing (IDs 0–5, 10–15, 20–25); `optional_posts/` 12 more |
| `_build/README.md` | How to rebuild models, sheets, images and 3dm files |
| `_build/jc_lib.py`, `_build/jc_dock.py` | Shared helpers; module, stand, lobed disc, V-support, wedges, cartridge and checks |
| `_build/build_lj1s.py`, `build_lj2.py`, `build_lj2long.py`, `build_lj3.py`, `build_lj2h.py`, `build_kit.py` | Builders (Rhino 8, Python 3) |
| `_build/nest_sheets.py` | Nests all parts from the outline functions the models use (plain Python, ezdxf and shapely), with self-checks |
| `_build/build_fab_3dm.py`, `export_marker_steps.py` | The RhinoCAM file; the marker STEP files |
| `_build/check_cnc.py`, `cnc_preview.py` | Independent check of the machine files; sheet 6 as its programs leave it |
| `_build/hardware_list.py`, `hardware_links.json` | The hardware workbook |
| `_build/capture_guide.py`, `guide_labels.json`, `build_guide.py`, `iaac_logo.svg` | The guide images, the part-number anchors and the guide PDF |
| `_build/capture_concepts.py`, `capture_nesting.py`, `crop_images.py` | Captures and cropping |
| `_build/export_concepts.py` | Writes the four 3dm files |
| `_build/lobe_study.py` | Lift, turning torque and rim forces of the lobed disc (plain Python and shapely); the source of the turning tables for LJ2 and the hybrid |
| `_build/make_marker_bits.py`, `marker_bits.json` | ArUco bit patterns for the marker tiles in the models |
