# Digital Woodcraft – robot scripts

Grasshopper scripts for the IAAC seminar **MAA01 2026/27 · Digital Woodcraft – Adaptive Fabrication for Irregular
Timber Streams** (faculty: Marielena Papandreou, Sheikh Rizvi Riaz).

You draw your cuts on the wood in Rhino, one layer per kind of cut. The master script turns them into PRC robot
commands for the ABB IRB 6700. Every team sends its finished program through this repo to the one person at the robot.

![From the log on the jig to the robot, in six steps](docs/img/overview.png)

## How it fits together

1. **Hold the log.** The LJ1 jig in `jig/` holds one log. Its ArUco markers and probe points are meant to give the
   scan, Rhino and the robot one shared coordinate system, the jig frame. Designed, not built yet; the scan is
   registered outside these scripts, and the master does not take the jig frame yet (see [Log jig](#log-jig-jig)).
2. **Design from a point cloud** (optional). `DW_Design.gh` turns a point cloud into sections, a top edge and a
   centre line, places holes, a slot and saw cuts on them and pushes these lines onto `DW::Drill`, `DW::Slot` and
   `DW::Saw`. It is a proposal made together with Claude, tested on a synthetic cloud so far, see
   [below](#dw_designgh--a-proposal).
3. **Lines on the DW layers.** The interface between all parts: a line on `DW::Drill` is a hole, a closed curve on
   `DW::Pocket` is a pocket, and so on. Draw them by hand, or push them from any Grasshopper script.
4. **Robot program.** `DW_Master.gh` turns every layer into robot paths, connects them through a safe plane above the
   log and checks that every target is reachable and nothing collides.
5. **Share.** Row 13 of the master saves the program as `exchange/<team>.json`. You push that one file to GitHub.
6. **Run.** The person at the robot pulls the repo, opens a team file in `DW_Robot_Operator.gh`, checks it and runs it,
   live over RWS or as a RAPID file.

## Layers are the interface

The master script takes all its geometry from the `DW::` layers of the open Rhino file (all but `DW::Scan` and the label layer `DW::NC`), plus a
G-code file from `nc/` if you want one. So designing needs no Grasshopper: draw plain lines and curves in Rhino and put
each one on the layer of its operation. One person per team then opens the master in Grasshopper, checks the result in
row 12 and saves the team file in row 13.

- **Rhino only:** draw the line and put it on its layer; the master reads it from there.
- **Grasshopper:** write the same lines onto the layers from your own definition. `DW_Design.gh` shows one way to do it.
- **CAM:** a 3-axis G-code file in `nc/` comes in through rows 09 and 10.

![The example log rhino/DW_Example.3dm: one feature per layer, each in its layer colour](docs/img/layers_example.png)

*`rhino/DW_Example.3dm`: one feature per layer. The lines are drawn thicker here, and the log is see-through so that
the drill lines inside it show.*

| Layer | Colour (RGB) | Draw | Row |
|---|---|---|---|
| `DW::Stock` | brown 150,110,70 | The stock (log) as a closed solid | 02 |
| `DW::Table` | grey 140,140,140 | Table and supports as solids (collision only) | 11 |
| `DW::Drill` | red 214,39,40 | A line from the entry point down to the bottom of each hole | 03 |
| `DW::Pocket` | orange 255,127,14 | Closed outlines on the stock surface | 04 |
| `DW::Contour` | purple 148,103,189 | Curves on the stock; the side the cutter runs on is set in row 05 | 05 |
| `DW::Slot` | pink 227,119,194 | Slot centre lines (slot as wide as the cutter) | 06 |
| `DW::Slot_Inclined` | cyan 23,190,207 | Straight centre lines for tilted slots | 07 |
| `DW::Saw` | olive 188,189,34 | Chainsaw cut lines on top of the stock | 08 |
| `DW::NC` | green 44,160,44 | Only a label in the example; NC files go into `nc/` | 09, 10 |
| `DW::Scan` | teal 0,137,123 | Point cloud of a scan (mm, world coordinates), read only by `DW_Design.gh` | – |

Every operation has one colour, the same in three places: its Rhino layer, its input group in Grasshopper and its
path in the viewport. Keep the colours when you add layers of your own: a new operation gets a new colour in all three
places.

## Quick start for teams

You need Rhino 8 with Grasshopper, PRC 1.817 or newer (Robots in Architecture) with a licence, and GitHub Desktop.

1. Clone the repo with GitHub Desktop (File → Clone repository).
2. Open `rhino/DW_Example.3dm`, then `grasshopper/DW_Master.gh`.
3. Draw your features on the `DW::` layers (table above). Every row picks up its own layer.
4. Set the cutter and the speeds in **01 SETTINGS**.
5. **12 CHECK** must read `True`: every target reachable, no collision. Scrub the Simulation slider in 11 ROBOT INPUT.
6. In **13 SHARE** type your team name and press Save. This writes `exchange/<team>.json` in your clone. The script finds that
   folder from the .gh file, so keep `DW_Master.gh` in `grasshopper/`; a copy saved elsewhere writes somewhere else.
7. In GitHub Desktop: commit that one file, then Push.

## The master script

One row per operation, read from left to right. Blue groups are general settings, grey groups are the steps. The inputs
sit in one column on the left, and every group has a heading and a short note on what it does. Only two
components are C# (the NC reader and the team file save, source in `scripts/`); everything else is native Grasshopper
and PRC.

![Master script canvas](docs/img/canvas_master.png)

*Click a canvas image to open it at full size.*

**Conventions**
- Millimetres. All speeds are **mm/s**, because PRC works in mm/s (mm/min ÷ 60).
- Every target plane lies on the wood with **Z pointing out of the material**.
- Tool numbers: **1 = spindle, 2 = chainsaw** (RAPID `tool_1`, `tool_2`). The number is also the PRC tool name.
- Program order (row 11): home → rows 03–07 → NC file → home → stop for the tool change → chainsaw (row 08) → home.
  Every path enters and leaves through the safe plane (next section).

## Safe moves between cuts

All moves between two cuts are made in one place, so nobody has to think about them per row.

- **The safe plane (row 02)** lies flat above the stock: the top of the stock plus "Safe height above stock" from
  01 SETTINGS (50 mm by default). The viewport draws it as a blue-grey frame (RGB 90,130,170) over the stock.
- **Each operation row (03–10)** only makes its own cut: fast to the approach point, plunge, feed, back out along
  the tool axis.
- **11 SAFE MOVES** puts every path, one by one, through PRC's Safe Plane component: down from the safe plane at
  the start of the path, up to it at the end. Between two paths the tool always crosses at safe height. The top
  component takes the spindle rows in program order, the bottom one the chainsaw.
- **11 SIMULATION** runs the whole program, these moves included, against the stock and the table from 11 CELL;
  **12 CHECK** shows the result. `True` means every target is reachable and nothing collides. The tool hulls count; the cutter and the chainsaw
  bar do not, since they are meant to cut.
- The plane is flat. A log that rises above it, or a jig higher than the stock, needs a larger safe height.

![Spindle milling the example pocket, with the safe plane drawn as a blue-grey frame above the log](docs/img/sim_spindle.png)

![11 SAFE MOVES and 11 PROGRAM](docs/img/row11_safe_moves.png)

## Notes per row

**07 Inclined slot – cutter offset correction.** Tilting a ball-end cutter about its tip moves the cut off the drawn
line. Row 07 tilts the tool about the ball centre, one cutter radius above the tip, so the cut stays on the line.
For a flat end mill set "Cutter end" to "Flat end": it then tilts about the tip.

![Row 07](docs/img/row07_cutter_offset.png)

**08 Chainsaw – drop cut.**
- Draw each line on top of the stock towards the far side: the bar tip goes to the **end** of the line.
- Each line must be **shorter than the bar**.
- The saw goes above the end point, drops to the cut depth at saw feed (5 mm/s by default), then comes back up. It
  stops exactly on every target (`FINE`).
- The motor and holder sit behind the start of the line and come down beside the stock. Keep that side free of
  supports and jig parts.
- The bevel angle turns the cut about the drawn line.

![Row 08](docs/img/row08_chainsaw.png)

**09 / 10 NC file.** Two ways to run a 3-axis G-code file; pick one with the value list in 09 NC INPUT.
- **09 own reader** (`scripts/nc_reader.cs`): G0/G1/G2/G3 with I/J or R, G17, G20/G21, G90/G91. F is read as mm/min and
  divided by 60. Arcs become 1 mm chords and the path blends with `z1`. G18/G19 arcs are cut as straight lines; canned cycles and G28/G30/G53
  moves are skipped, all with a warning in Info. Without an F before the first cut it uses 5 mm/s. If the saved file
  path does not exist (a file picked on another computer), it looks for the same file name in the repo's `nc/`.
- **10 PRC import** (PRC's Import Generic NC), for comparison: arcs stay arcs (MoveC) and it blends with `z50`. Its
  Orient Point input has no effect, and its targets are turned 180° about Z against row 09, so axis 6 turns about
  180° on the first move.
- The NC zero sits on the plane "NC zero in Rhino" (world origin by default). The example file is written in Rhino
  world coordinates.

![Rows 09 and 10](docs/img/rows09_10_nc.png)

**Feeds and speeds.** Feed (mm/min) = rpm × flutes × chip load. At the default 20 mm/s (1,200 mm/min) a two-flute
cutter at 18,000 rpm takes 0.03 mm per tooth, which tends to burn wood. Lower the rpm or raise the feed, start slow
and look at the chips: dust or burn marks mean the chips are too thin.

## Many laptops, one robot

One person sits at the robot, and everyone else keeps working on their own laptop. Each team writes only its own
`exchange/<team>.json`, so nobody overwrites anybody else, as long as every team picks its own name. The file name is
the team name in lower case; every run of characters other than a–z, 0–9, `-` and `_` becomes one `_`, and `_` at
either end is dropped ("Team A" becomes `team_a.json`). Anyone can clone the repo, but pushing needs write access: each
team needs a GitHub account that the repo owner adds as a collaborator.

- **Teams:** Pull → work in `DW_Master.gh` → Save in row 13 → commit the team file → Push.
- **Operator:** Pull → open the team's Rhino file → open `DW_Robot_Operator.gh` → pick the team file in 01 → set 02 to
  the tool values of the team's master and check 04 against the controller → Valid must read `True`, scrub the
  simulation. The team file holds only the program: the stock and the table for the check come from `DW::Stock` and
  `DW::Table` of the open Rhino file (03 CELL). Then one of two ways to the robot:
  - **05 live over RWS:** Run = True at a low override, and back to False after the run. Never save the file with
    Run on. The robot's IP goes into the core's settings (double-click the core).
  - **06 RAPID file**, for a cell without RWS: double-click the core in 06, set Save File = True and pick a folder,
    then load the `.mod` on the controller (FlexPendant or RobotStudio). Both cores get the same program, so their
    times must match.
- Never commit passwords or robot logins. PRC stores the core settings (robot IP, save folder) inside the .gh file,
  so do not commit the .gh files after changing them locally.

**Why this helps.** One person can stay at the robot while the teams keep working on their laptops, and the operator
runs whichever program is ready. The teams can also share their operations: every program sits in `exchange/` as a
plain file, so anybody can open another team's program in the operator file and simulate it.

The idea (teams push their programs to GitHub, the person at the robot pulls them) comes from a workshop by Pit
Siebenaler (IAAC). This repo does it with plain files in git and contains no code from that workshop.

![Operator canvas](docs/img/canvas_operator.png)

## DW_Design.gh – a proposal

**An idea, not a fixed part of the seminar:** a proposal made together with Claude (an AI assistant), to show how a
scan could feed the layers. Use it, change it or leave it out: the master does not depend on it.

You **design** operations with sliders, one button **pushes** the result onto the `DW::` layers, and `DW_Master.gh`
reads those layers exactly as before.

![Design script: point cloud, sections, top edge and centre line, then drill lines, a slot and saw cuts](docs/img/design_cloud_to_cuts.png)

*The synthetic test cloud with what row 02 derives from it (sections, top edge, centre line) and what rows 03 to 05
design on top (holes, slot, saw cuts). Drawn thicker than in Rhino.*

![Design script canvas](docs/img/canvas_design.png)

### Quick start

Row numbers below are those of the design script, not of the master.

1. Open `rhino/DW_Example_Design.3dm`, then `grasshopper/DW_Design.gh`.
2. **Row 01 Source.** The default is a **synthetic test cloud: random points on the example log (`DW::Stock`) plus
   noise. It is not a scan.** To use the cloud object on `DW::Scan` instead, switch *Source* to "Scan layer DW::Scan"
   (in this example file that object is the synthetic cloud too, named "SYNTHETIC test cloud - not a scan").
3. **Row 02** thins the cloud, cuts sections along the log's own axis, wraps each one in a convex outline and derives
   the **top edge** and the **centre line** as smooth curves.
4. **Rows 03 to 05** design the drill holes, the slot and the saw cuts from those curves.
5. **Row 06:** press *Push to Rhino layers*. Then switch to `DW_Master.gh` and press **F5** (Solution, Recompute) once,
   so that it reads the new layers.

| Row | Design | Lands on | What the master expects |
|---|---|---|---|
| 03 | holes spread along the top edge, straight down | `DW::Drill` | a line from the entry point down to the hole bottom |
| 04 | one curve on the log surface, beside the top edge | `DW::Slot` | slot centre line on the stock surface, following the log |
| 05 | one cross cut per section, from a margin before the near edge to the far side | `DW::Saw` | lines on top of the stock, drawn to the far side, each shorter than the bar |

Defaults on the example log: 5 holes (60 mm deep), 1 slot curve, 6 cuts of about 350 to 370 mm (longest cut 400 mm; the
master's default bar is 450 mm). With them **12 CHECK reads `True`** in the master.

### What the push does

- It uses Rhino 8's **Content Cache** (name `dw_design`). It tags what it writes, so a new push **replaces** the old
  objects instead of stacking more; fewer objects remove the extra ones. The tag is saved in the `.3dm`, so this also
  holds after closing and reopening the file.
- It does **not** touch other objects on those layers. The master reads *every* object on a layer. If you start from
  the original `rhino/DW_Example.3dm`, delete its example objects on `DW::Drill`, `DW::Slot` and `DW::Saw` before the
  first push (`rhino/DW_Example_Design.3dm` has them removed already).
- The script sets `DW::Drill`, `DW::Slot` and `DW::Saw` to the colours of the layer table above, so the Rhino layer,
  the input group and the preview share one colour. `DW::Scan` is new and teal (0,137,123).
- Rhino must be idle: if a command is running, press Esc and push again. An empty result removes the old objects.

### Design and master in the same Rhino

- Grasshopper solves **only the file in front**: switching to the other file enables it and pauses the one you left
  (checked through the Grasshopper API).
- The master reads its layers through Geometry Pipelines. A master that sat in the background does not notice the first
  push into empty layers by itself: switch to it and press **F5**. Replacing objects that are already there it picked
  up on its own in a test.
- Tested with a copy of the master: Valid `True` after every push (2, 3, 4 and 5 holes), program time about 1150 s with
  the defaults.
- A shared file (the design script writes it, the master reads it) would also work, but is not built.

### Your own scan

- Put the point cloud object on the layer `DW::Scan` (sublayer of `DW`, colour 0,137,123) and switch *Source* to
  "Scan layer DW::Scan". Millimetres, Rhino world coordinates. Several cloud objects are merged, hidden and locked ones
  count too. Keep nothing else on that layer.
- The log lies roughly flat with its axis across the *Far side direction* (horizontal, away from the robot; default +X,
  as the master expects: robot at the world origin, log in front of it at +X with its axis along Y). Change that vector if your setup differs.

### Limits

- A section is a convex outline, so a hollow log is filled. Cuts are spaced evenly along the fitted axis.
- The slot offset must stay inside the width of the log.
- Rhino's *Geometry Pipeline* cannot read point clouds, so the script uses *Query Model Objects* and *Model Object*.
- Rhino's own *Point Cloud Section* and *Contour* gave no usable result on noisy clouds in the tests, so the script cuts
  its own slabs of points (slider *Section slab thickness*).
- No real scan was available yet: the registration of a scan into the world frame is not part of this script.
- Native Rhino 8 components only, no C#, no plugins. Tested in Rhino 8.36.

## Log jig (`jig/`)

LJ1 holds one log (Ø150–350 mm, 0.6–1.5 m long) in two V-cradles on a plywood base. **Design, not built or tested
yet.** Parts, CNC files, markers, assembly and use: [`jig/README.md`](jig/README.md).

<p>
  <img src="jig/images/LJ1_01_assembly_perspective.png" width="48%" alt="LJ1 log jig with a sample log, held by two V-cradles and two straps">
  <img src="jig/images/LJ1_03_empty_jig_markers_frame.png" width="48%" alt="The empty jig with its six ArUco markers, the probe points P1 to P3 and the jig frame">
</p>

How it ties into the scripts:
- **Scan:** the six ArUco markers sit at known positions in the jig frame. Fitting them (outside these scripts, in
  your scan or photogrammetry software, see `jig/README.md` step 4) puts the scan into that frame, and the registered
  cloud goes onto `DW::Scan`, where `DW_Design.gh` reads it.
- **Robot:** touching the probe points P1, P2 and P3 with a calibration spike gives the jig frame in robot coordinates.
- **CNC:** the plywood parts are cut on a 3-axis CNC from two sheets of 21 mm birch plywood (DXFs in `jig/DXF/`).

![The jig parts nested on two sheets of 2500 × 1250 plywood](jig/images/LJ1_07_flat_parts_sheets.png)

**Still open: jig frame and robot coordinates.**
- The jig, the scan and the design script work in the jig frame (Rhino world = jig frame, log along X). The master
  works in robot coordinates (robot base at the world origin, log along Y, far side +X) and has no jig frame input yet.
- Until it has one: in `DW_Design.gh` set *Far side direction* to the jig's Y axis that points away from the robot.
  Before running the master, move the stock and the pushed geometry with Orient3Pt from P1, P2, P3 of the jig model
  onto the same points probed on the robot (`jig/README.md`, step 7).
- The master reads the log from `DW::Stock` as a solid (Brep or extrusion). A scanned log needs a solid there too; a
  mesh is not read.

## IAAC tools – placeholders until measured

The values come from the IAAC robot and tool list. All tool sizes in the script are **placeholders**.

- **Robot:** ABB IRB 6700-150/3.20 with OmniCore controller (RobotWare 7, RWS 2 over HTTPS). The script puts the
  robot base at the world origin, without a linear track.
- **Tool 1, spindle:** IAAC Small Spindle, Suhner UAL 23-RF, 1.8 kW, 2,500–23,500 rpm, collets 3–12 mm (so the
  cutter diameter slider runs from 3 to 12 mm). TCP placeholder: 300 mm along the flange axis.
- **Tool 2, chainsaw:** electric chainsaw on a custom metal holder. In the script the bar sticks out sideways, along
  tool X; the TCP is the lower edge of the bar nose. Placeholders: bar 450 mm, holder (flange to bar edge) 250 mm,
  which gives `tframe [[450,0,250],[0.7071,-0.7071,0,0]]`.
- **Tool shapes:** both tools are simple stand-in solids. The real meshes of the spindle and the chainsaw with their
  holders would make the collision check meaningful, and more operations can be built on them.
- **Before cutting**, measure both TCPs with the spike method (4 poses with a long and a short spike, tool length from
  the holder face), then copy the controller's calibrated tools, load included, in **04 CONTROLLER TOOLS** of the
  operator file. PRC itself writes its tools with a 0.001 kg load.

![Chainsaw above its cut line](docs/img/sim_chainsaw.png)

## What is in here

| Path | What it is |
|---|---|
| `grasshopper/DW_Master.gh` | The script each team uses: one row per operation, simulation, check, save |
| `grasshopper/DW_Robot_Operator.gh` | For the one person at the robot: loads a team file, checks it, runs it live over RWS or writes it as a RAPID file |
| `grasshopper/DW_Design.gh` | Optional design script (a proposal): point cloud → curves → drill, slot and saw lines on the `DW::` layers |
| `rhino/DW_Example.3dm` | Example log with one feature per layer |
| `rhino/DW_Example_Design.3dm` | Example for the design script, with a **synthetic** test cloud on `DW::Scan` |
| `nc/example_pocket.nc` | Example 3-axis G-code (a pocket in the example log) |
| `scripts/nc_reader.cs`, `scripts/save_team_file.cs` | Source of the only two C# components (NC import, team file save) |
| `exchange/` | Team programs as JSON, one file per team |
| `jig/` | LJ1 log jig (designed, not built yet): Rhino model, DXFs for the CNC, ArUco markers, guide in `jig/README.md` |
| `docs/img/` | Pictures of the canvases, the example files and the simulation |

## Not included

- No tool changer: the tool change is manual (the program stops with a message on the pendant).
- No linear track and no turntable: the robot base sits at the world origin. Set up your cell before cutting.
- Tool shapes and TCPs are placeholders. The chainsaw bar is drawn but not checked for collisions, since it is
  meant to cut.
- Scanning and registration happen outside these scripts: `jig/README.md` describes the markers and the fit, and the
  registered cloud goes onto `DW::Scan`. The jig is designed, not built or tested.
- NC import is 3-axis only.

## Open questions

- Which IRB 6700 cell, base frame and track position does the seminar use?
- Real TCP and load of the spindle and the chainsaw, the bar length and the holder geometry.
- Meshes or CAD files of both end effectors with their holders, to replace the stand-in tool shapes.
- Which cutters (diameter, length) are available for the Suhner spindle?
- The robot table's hole pattern for the jig pins, and how the jig frame gets into the master.
- How each team's Rhino file (stock and table) reaches the operator; the team file carries only the program.

---

Shared for the IAAC MAA01 seminar Digital Woodcraft. PRC is made by Robots in Architecture.
