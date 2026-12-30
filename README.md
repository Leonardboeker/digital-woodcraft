# Digital Woodcraft – robot scripts

Grasshopper scripts for the IAAC seminar **MAA01 2026/27 · Digital Woodcraft – Adaptive Fabrication for Irregular
Timber Streams** (faculty: Marielena Papandreou, Sheikh Rizvi Riaz). Version 0.17.0, see [CHANGELOG.md](CHANGELOG.md).

You design with ten logs in Rhino and draw your cuts on them, one layer per kind of cut. Two scripts turn the cuts into
PRC robot commands for the ABB IRB 6700: the design script puts one log with its cuts on the jig, the master script plans
and checks the robot path. Every team sends its finished program through this repo to the one person at the robot.

| You are | Start with |
|---|---|
| A student | [SETUP.md](SETUP.md) before the first session, then [STUDENTS.md](STUDENTS.md): one sheet, two sides. Steps 1–5 are the first session, step 6 (sharing) the second. |
| The operator at the robot | [Many laptops, one robot](#many-laptops-one-robot), then [Tool set](#tool-set-one-file-for-all-tools) and [IAAC tools](#iaac-tools--placeholders-until-measured) |
| A teacher | [Teaching with this repo](#teaching-with-this-repo): what to prepare, the two sessions, one live demo |
| An AI assistant | [AGENTS.md](AGENTS.md), its guide to this repo |

The rest of this README explains how the scripts work and what they check. Words such as TCP, RAPID or kerf are
explained at the end, in [Words used here](#words-used-here).

![From the log on the jig to the robot, in six steps](docs/img/overview.png)

## How it fits together

1. **Hold the log.** A jig from `jig/` holds it: LJ1's V-cradles, or LJ2's lobed discs, which turn the log in 15°
   steps. Their ArUco markers and probe points are meant to give the scan, Rhino and the robot one shared coordinate
   system, the jig frame. Designed, not built yet; the scan is registered outside these scripts, and the master does
   not take the jig frame yet (see [Log jig](#log-jig-jig)).
2. **Design with the logs.** `rhino/DW_Start.3dm` holds ten logs with their bark and their names, and the table with the
   jig. A team moves and turns the logs, puts them together and draws its cuts on them. `DW_Design.gh` then takes one
   log at a time, with its cuts, onto the jig: that is onto the `DW::` layers, with the log's scan mesh on `DW::Stock`
   ([more](#dw_designgh-from-the-design-to-the-jig)).
3. **Geometry on the DW layers.** The interface between all parts: a line on `DW::Drill` is a hole, a closed curve on
   `DW::Pocket` is a pocket, a flat surface on `DW::Saw` is a chainsaw cut, and so on. `DW_Design.gh` writes them; a drawing
   by hand or any other Grasshopper script can too.
4. **Robot program.** `DW_Master.gh` turns every layer into robot paths, with the course's tools from
   `tools/tool_set.json` ([Tool set](#tool-set-one-file-for-all-tools)), in the order set in 10 PROGRAM ORDER. It
   connects them through a safe plane above the log, turns each tool only at a travel height where it cannot touch
   anything ([Safe moves](#safe-moves-between-cuts)), and checks that every target is reachable, nothing collides, the
   wrist neither goes straight nor winds up, and no cut is deeper than the cutter reaches
   ([What 11 CHECK tests](#what-11-check-tests)). The checks see the cell as it is drawn, with simple stand-in shapes
   for the tools, in PRC's simulation: [Limits of the checks](#limits-of-the-checks) says what they do not cover.
5. **Share.** Row 12 of the master saves the program as `exchange/<team>.json`, together with the tool set it planned
   with, the PRC build, the cell (stock, table and jig) and the operations you drew. You upload that one file on the
   GitHub page; no git needed.
6. **Run.** The person at the robot pulls the team file in `DW_Robot_Operator.gh`. It keeps the robot off when the
   team's tools or cell do not fit this cell, and the live run also waits for a measured tool set with its loads. It
   compares the PRC build with its own, draws the team's operations over the cell, simulates the program and runs it,
   live over RWS or as a RAPID file.
7. **Look without Rhino.** The [viewer](#viewer-team-files-in-the-browser) shows any team file in the browser: the
   log and jig, the drawn operations and the robot paths, with a timeline.

## Layers are the interface

The master script takes all its geometry from the `DW::` layers of the open Rhino file (all but `DW::Scan` and the
label layer `DW::NC`), plus a G-code file from `nc/` if you want one. So a cut is a plain line, curve or surface, drawn
in Rhino on the layer of its operation. One person per team then opens the master in Grasshopper, checks the result in
row 11 and saves the team file in row 12. Three ways lead onto the layers, and G-code is a fourth:

- **From the design** (the [student sheet](STUDENTS.md)): draw on the `ASM::` layers, over the logs of your design.
  `DW_Design.gh` puts one log with its cuts on the jig and on the `DW::` layers.
- **Straight on the jig:** draw on the `DW::` layers over a log that already lies there.
- **From your own Grasshopper file:** write the same geometry onto the `DW::` layers.
- **CAM:** a 3-axis G-code file in `nc/` comes in through row 09.

![The example log rhino/DW_Example.3dm: one feature per layer, each in its layer colour](docs/img/layers_example.png)

*`rhino/DW_Example.3dm`: one feature per layer, on the placeholder table and jig. The lines are drawn thicker here,
and the drill lines, which lie inside the log, are drawn through the bark.*

| Layer | Colour (RGB) | Draw | Row |
|---|---|---|---|
| `DW::Stock` | brown 150,110,70 | The stock (log) as a closed solid or a mesh, not as a block; several objects are fine | 02 |
| `DW::Table` | grey 140,140,140 | The robot table as solids or meshes (collision and saw check) | 10 |
| `DW::Jig` | dark grey 90,90,90 | Cradles, straps and clamps as solids or meshes (collision and saw check) | 10 |
| `DW::Drill` | red 214,39,40 | One straight line per hole, from the entry down to the bottom (the higher end is the entry) | 03 |
| `DW::Pocket` | orange 255,127,14 | Closed, flat outlines on the stock surface | 04 |
| `DW::Contour` | purple 148,103,189 | Flat curves on the stock surface; the tool side is set in row 05 | 05 |
| `DW::Slot` | pink 227,119,194 | Slot centre lines (slot as wide as the cutter) | 06 |
| `DW::Slot_Inclined` | cyan 23,190,207 | Straight centre lines for tilted slots | 07 |
| `DW::Saw` | olive 188,189,34 | One flat surface per chainsaw cut (see row 08) | 08 |
| `DW::NC` | green 44,160,44 | Only a label in the example; NC files go into `nc/` | 09 |
| `DW::Scan` | teal 0,137,123 | Point clouds (mm, jig frame), one per log, read only by the design scripts | – |

Every operation has one colour, the same in three places: its Rhino layer, its input group in Grasshopper and its
path in the viewport. Keep the colours when you add layers of your own: a new operation gets a new colour in all three
places.

**Where things are.** The start file, the template and the example are drawn in robot coordinates: the robot base at the
world origin, the log along Y on the table, its far side toward +X. The master plans every robot move in these
coordinates, so the log and the features go where the table and the jig are. In the start file and the template both are
on locked layers, so that nobody moves them by accident.

![The example cell from above: the robot base at the world origin, the log along Y on the table, its near side toward the robot and its far side toward +X](docs/img/cell_top_view.png)

*The example cell from above (`rhino/DW_Example.3dm`), with the robot at the drill holes. The dashed outline is a jig
cradle under the log.*

**Depth from a sublayer.** Rows 04 to 07 cut every curve as deep as their depth slider, unless the curve sits on a
sublayer named `depth` and a number in millimetres: a curve on `DW::Pocket::depth 15` is cut 15 mm deep, one on
`DW::Slot::depth 7.5` 7.5 mm. Write a space, a decimal point if needed and no unit. Each depth gets its own sublayer,
so one file can hold pockets of several depths.

**What the master reads**
- Hidden objects, and everything on a hidden layer, are not cut. Locked objects are. `DW::Stock`, `DW::Table` and
  `DW::Jig` count even when hidden.
- Every curve must lie on the stock. The master tests it at every eighth of its length: one of these points (for a
  drill line its entry) within 5 mm of the stock surface keeps it. A saw surface must cut into the stock. Anything
  else, a leftover at Z 0 for example, is left out and marked magenta, and Valid reads `False` until you move or
  delete it. A curve that is kept but runs more than 5 mm off the stock somewhere is cut deeper or shallower than its
  layer says there: 11 REAL DEPTH marks it orange, as a warning (see 11 Depth check under [Notes per
  row](#notes-per-row)).
- An object that its row cannot read also makes Valid read `False`, and a red tag marks it: a typo in a layer name, a
  depth sublayer such as `depth 5mm`, something on the layer `DW` itself, or the wrong kind of object. A hole and an
  inclined slot are straight lines, the other milled cuts are curves, a saw cut is one flat surface, and stock, table
  and jig are solids, surfaces or meshes. A point, a text or a block is none of these: `Explode` a block first. An
  outline or a straight line that stands upright, drawn in a side view, is marked too: the cutter comes from above.
- A hole, a pocket outline or a contour that cannot be cut is left out too, and Valid reads `False`: a hole that is
  not a straight line (a circle, for example), an outline that is not flat (projected onto the bark) or crosses
  itself, a pocket outline that is not closed or too narrow for the cutter. The magenta tag on it gives the reason.
- A row with nothing to cut adds nothing to the program. Some of its components then turn orange (no data); that is
  expected. What counts is the list in 11 STATUS.

## The team's six steps

[STUDENTS.md](STUDENTS.md) has them all: open the start file, design with the logs, draw the cuts, put one log on the
jig, check that Valid reads `True`, share it. Two inputs of the master are for later: **01 STRATEGY** sets how the rows
cut (step down, stepover, feed), and **10 PROGRAM ORDER** sets the order of the rows.

## Teaching with this repo

What the students do is short: design with the logs in Rhino, draw the cuts on them, push one log onto the jig, read
Valid, save, upload. The two scripts do the rest. To teach it you need this section, the
[live demo](docs/live_demo.md) and, for the robot, [Many laptops, one robot](#many-laptops-one-robot). Leave the log jigs
in `jig/` and the NC import (row 09) out until the teams have that path working: both are optional.

**A week before the first session**

1. Name one release (Releases on the repo's GitHub page, for example `v0.17.0`). Students and the operator download
   that one, so every laptop and the robot run the same scripts.
2. Check the PRC licence: do the laptop test of [SETUP.md](SETUP.md) on a laptop with the free Community licence. If
   Valid reads `True` there, tell the students that it is enough. The scripts were tested with a membership licence.
3. Send SETUP.md to every student: Rhino 8, PRC with its licence, the course files and a test, about 30 minutes.
4. Give each team a name (`team01`, `team02` and so on). Every team starts from `rhino/DW_Start.3dm`: ten practice logs,
   L21 to L30, generated, not scanned. When the real logs are scanned, a teacher puts them into that file
   ([Adding logs to the library](#adding-logs-to-the-library-teachers)), gives it to the teams and says which team works
   with which logs: each exists only once.
5. Ask each team for one GitHub user name. The repo owner adds them (Settings → Collaborators → Add people), and the
   operator too, who uploads the tool set. Each person accepts the invitation that GitHub sends by mail. Without that
   nobody can upload in the second session.

**First session**, steps 1–5 of [STUDENTS.md](STUDENTS.md): design with the logs, draw cuts, push one log onto the jig,
read Valid, watch the robot path in the simulation. Suggested times, not rehearsed yet: live demo 20 minutes; the rest,
at least an hour, for designing, drawing and checking. One log with one cut that reads Valid is a good first goal.

**Second session**, step 6: save the team file, upload it, and the operator checks and runs it. Suggested: live
demo 10 minutes; save, upload and Check upload 20; then the operator file, team by team, about 5 minutes each. Prepare
the operator laptop: the same release, and for every team file its log, because Cell Ok stays `False` until that log lies
on `DW::Stock` in the open Rhino file. For the practice logs import `rhino/practice_logs/L24.3dm` (and so on) into
`rhino/DW_Template.3dm`: there each one lies as the design script puts it on the jig. A real log has no such file yet.
Make it in the team's Rhino file after the push: select the log on `DW::Stock` and `Export` it as `R01.3dm`. While the
tool set holds placeholder values the live Run stays closed, and the session ends with the simulation in the operator
file.

**Program time.** The panel *Time (s)* in 11 STATUS shows how long the robot will take. Milling a lot of wood is slow:
with the placeholder cutter (10 mm ball nose at 20 mm/s) a slot of 120 mm takes about a minute, a saw cut a little
more, a pocket of 60 × 200 mm and 15 mm deep 7 minutes, and one of 60 × 600 mm and 38 mm deep almost an hour. Give the
teams a time limit before they draw.

**One live demo** opens each session: [docs/live_demo.md](docs/live_demo.md), step by step, with what the room sees.
Rehearse it once.

**A laptop fails the test.** Check in this order: Rhino 8 (8.19 or newer), the unpacked folder, *Parametric Robot
Control* running with an active licence, then F5 in Grasshopper. Still not? That student draws in Rhino, and a
teammate opens the file in the master: one working laptop per team is enough.

**A team is stuck.** Read the first STOP line, in the viewport or in 11 STATUS, and look it up in
[common problems](docs/agents-problems.md).

**During the course** main keeps changing, the named release does not. Uploads, **Pull tool set** and **Pull from
GitHub** go through main whatever version was downloaded, so the measured tool set and the team files reach everyone.
So change the tool set's values during the course, not its format. A fix becomes a new release: announce it, and
everyone downloads it again.

## Working with an AI assistant

You may point an AI assistant (Claude, ChatGPT, Copilot, Cursor and others) at this repo. [`AGENTS.md`](AGENTS.md) is
its guide: it asks who you are, keeps a student to the six steps of [STUDENTS.md](STUDENTS.md) and says what an
assistant must not touch. Tools that follow the `AGENTS.md` convention, such as Codex and Cursor, read it on their
own; Claude Code reads [`CLAUDE.md`](CLAUDE.md), one line that imports it; in a chat app, say "read AGENTS.md first".
Optional: with an MCP server an assistant can read your open Rhino file and draw in it ([how to install
one](docs/agents-reference.md#mcp-servers-for-a-live-rhino)). An assistant never says that a program is safe: the
operator checks again at the robot, then cuts.

---

*From here on: how the scripts work and what they check. Students do not need it for the first sessions.*

## The master script

One row per operation, read from left to right. Every operation has one colour, the same for its Rhino layer, its
input group and its path in the viewport; the stock's group is brown, the other input groups are blue, the steps are
grey. The inputs sit in one column on the left, and every group has a heading and a short note on what it does. The C#
components have their source in `scripts/`. The master has the small tool blocks (Pull Tool Set, Tool Value, Tool
Lines), the NC reader, the travel moves (Safe Moves Spindle and Safe Moves Chainsaw), the tool clearance test (Motion
Check), three tests of what the status can rely on (Drawn Objects: every object fits its layer; Curve Check: every
hole and outline can be cut; Simulation State: PRC's answer belongs to the program as it is now), the status list
(Viewport Status), the marks on the cuts it means (Marked Cuts), the team file save (Cell Parts, Save Team File) and
the upload check. The operator has the team file pull, the same tool blocks with Spindle TCP, Chainsaw TCP and Save
Tool Set, the tool check, the team file check (Cell Parts, Team Cell, Team Operations), Simulation State and the
switch that ends a run by itself (Run Latch). None of them has more than five inputs or outputs. Everything else is
native Grasshopper and PRC.

![Master script canvas](docs/img/canvas_master.png)

*Click a canvas image to open it at full size.*

**Conventions**
- Millimetres. All speeds are **mm/s**, because PRC works in mm/s (mm/min ÷ 60).
- Every target plane lies on the wood with **Z pointing out of the material**.
- Tool numbers come from the tool set: **1 = spindle, 2 = chainsaw** (RAPID `tool_1`, `tool_2`). The number is also
  the PRC tool name.
- The program: home → stop ("Spindle: set 18000 rpm and start it", the rpm from the tool set) → joint move to the
  spindle's travel height above its first path → the spindle paths in the order of 10 PROGRAM ORDER → up to the travel
  height → home → stop ("spindle off, mount the chainsaw, start it") → joint move to the chainsaw's travel height above
  its first cut → the saw cuts → up → home → message "program done". A part with no paths is left out with its stop,
  so a program without saw cuts has no tool change.
- Every path enters and leaves through the safe plane, and the tool turns only at its travel height (next section).
- **Spin direction:** the spindle's tool X axis is level and points from the middle of the stock toward the robot base,
  in every spindle row and in the NC file (02 SPIN DIRECTION). One direction for all cuts keeps the wrist from turning
  between them.

## Safe moves between cuts

All moves between two cuts are made in one place, so nobody has to think about them per row.

- **The safe plane (row 02)** lies flat above the stock: the top of all stock objects plus "Safe height above stock"
  from 01 STRATEGY (50 mm by default). The viewport draws it as a blue-grey frame (RGB 90,130,170) over the stock.
- **Each operation row (03–09)** only makes its own cut: fast to the approach point, plunge, feed, back out along
  the tool axis.
- **10 SAFE MOVES** puts every path, one by one, through PRC's Safe Plane component: down from the safe plane at
  the start of the path, up to it at the end. Between two paths that point the same way (within 1°) the tool crosses
  at safe height.
- **10 TRAVEL MOVES:** the tool turns only at its travel height: the top of the stock and jig + the reach of the tool
  (the farthest point of its shape from the TCP) + the safe height. Up there no part of the tool's stand-in shape can
  touch the stock or the jig, whichever way it points. Between two paths that point different ways the tool goes
  straight up to the travel height, across, turns on the spot above the next path and goes straight down into it. Each
  tool block starts with a joint move (PTP) from home to its travel height above its first path, already turned that
  way (arm in front, elbow up, wrist not flipped: posture 000), and ends straight up before it goes home. The straight
  travel moves run at the approach speed, the joint move from home at 250 mm/s like the moves home. In the example the
  spindle travels at 1,360 mm (1,007 + 303 + 50) and the chainsaw at 1,825 mm (1,007 + 768 + 50); the Status line of
  each Safe Moves block shows its sum. PRC notes "Speed limit" under the spindle's travel moves: the turns on the spot
  have no length, so their programmed speed is more than the wrist axes can do, and the robot turns at the axes' top
  speed. The override scales these turns like every other move.
- **Safe Moves reads PRC's path objects.** It needs the first and last target of each path. PRC has no component that
  gives them, and taking them from the rows would need a second wire per row in 10 PROGRAM ORDER, kept in the same
  order by hand. So Safe Moves reads them from PRC's path object, read only. If a PRC update changes that object, its
  Status line says what is missing and which PRC build is installed, and Valid stays `False`: no program runs without
  these moves.
- **10 SIMULATION** runs the whole program, these moves included, against the stock, the table and the jig from
  10 CELL, with PRC's collision check on (programmed and interpolated positions). PRC checks the robot and each tool's
  body (the stand-ins of 10 TOOLS), not the cutter or the bar. The chainsaw's sweep is checked in 08 SAW CHECK, the
  cutter, the collet nut and the wood in 11 DEPTH CHECK and 11 TOOL CLEARANCE.
- **11 STATUS** shows the result: one line per check, and Valid.
- The safe plane is flat. A jig that stands above it needs a larger safe height.

![Spindle milling the example pocket, with the safe plane drawn as a blue-grey frame above the log](docs/img/sim_spindle.png)

![10 PROGRAM ORDER, SAFE MOVES and TRAVEL MOVES](docs/img/row10_safe_moves.png)

## What 11 CHECK tests

Row 11 checks the program in four ways. **11 CHECK** counts what makes it fail. **11 DEPTH CHECK** and **11 REAL
DEPTH** test every cut against the cutter. **11 TOOL CLEARANCE** goes through PRC's simulation pose by pose (about
every 10 mm of the tool tip, with poses added where the tool turns) and tests what PRC does not: the wrist, and the
tools against the table, the jig and the wood. **11 STATUS** lists one line per check in a panel: OK in green, `!` in
orange (look at it; it does not block), STOP in red. Top left in the Rhino viewport stand the first line, every `!`
and STOP line, and one green line that counts the other OK lines. Valid reads `True` only without a STOP, and only
then can 12 SHARE save. PRC works in the background: until it has answered for the program as it is now, an orange
line says so and Valid stays `False`. If a block this list depends on is switched off (locked) or in error, however
far back it sits, the status adds a line for it: `STOP <name> failed or is switched off: <reason>`. Tags in the
viewport mark where a line applies; right-click 11 STATUS > Preview hides them. The marks on the cuts come from the
*Marked Cuts* blocks and hide the same way.

![11 TOOL CLEARANCE and 11 STATUS](docs/img/row11_status.png)

| Line in 11 STATUS (shortened) | `!` when | STOP when |
|---|---|---|
| Cutting paths | – | there is none |
| Curves left out, magenta (not on the stock, not flat, not closed, crossing themselves or too narrow for the cutter) | – | one or more |
| Curves cut deeper or shallower than their layer says, more than 5 mm off the stock (orange, 11 REAL DEPTH) | one or more | – |
| Saw cuts that cannot run (08 SAW CHECK) | – | one or more |
| Cuts deeper than the cutter reaches (11 DEPTH CHECK) | – | one or more |
| Objects on unknown DW layers, with unreadable depth names or of the wrong kind | – | one or more |
| Robot positions colliding; robot positions out of reach (PRC) | – | one or more |
| Robot positions near a singularity (PRC) | one or more | – |
| NC file (09 NC READER, only when one is picked) | moves faster than the master's feed: capped and counted; words it skips (G41, G92 and others) | a rapid move (G0) ends below the NC zero or passes through the log; a canned cycle (G73–G89), an arc in G18 or G19, an arc without I, J or R, a decimal comma; no such file; no cutter feed in the tool set |
| Wrist A5 | closer than 20° to straight | closer than 10° |
| A4 or A6 near its end stop | – | within 5° |
| Wrist winding: A4 or A6 within a tool block | beyond 90° | beyond 180° |
| No tool touches the table or the jig | nothing lies on `DW::Table` or `DW::Jig` | any part of a tool touches them: cutter or bar, collet nut, spindle body, saw motor or holder |
| The stock mesh is not closed | it has holes (a scan): the two wood tests below may miss cuts | – |
| Only the cutter and the bar go into the wood | – | the rest of a tool comes closer than 10 mm |
| The cutter reaches every cut from its own side | – | the tool axis would pass more than 5 mm of wood beyond its cut |
| Safe Moves Spindle, Safe Moves Chainsaw | – | a path it cannot read, or an input missing |
| PRC has simulated this program | no answer from PRC yet for the program as it is now: Valid stays `False` | – |
| Motion check | – | it cannot read PRC's simulation |
| *name* failed or is switched off | – | a block the status depends on is locked or in error |

**The limits are fixed.** They are named constants, not sliders, so nobody can loosen a safety check by dragging one.
The motion limits sit at the top of `scripts/motion_check.cs` and `scripts/safe_moves.cs`, the depth limits are fixed
numbers in 11 DEPTH CHECK and the ON THE STOCK groups. A change is a change to the course's safety rules: make it in
the repo, with its reason, not in a team's copy. The operator file cannot tell whether a team changed its copy
([Limits of the checks](#limits-of-the-checks)).

| Limit | Value | Why |
|---|---|---|
| `A5Warn`, `A5Stop` | 20°, 10° | At A5 = 0 the wrist is straight (singular): A4 and A6 can spin half a turn for a tiny move. |
| `WindWarn`, `WindStop` | 90°, 180° | The cable and hoses along the wrist wind up when A4 or A6 keeps turning one way. Counted from where each tool block starts, on purpose: the robot goes home between the blocks. The absolute angle of A4 and A6 is checked only against the end stops (`LimitGap`). |
| `LimitGap` | 5° | At its end stop A4 or A6 stops the robot in the middle of a cut. |
| `WoodMargin` | 10 mm | Bark and scan noise: the collet nut and the tool bodies keep this distance from the wood. |
| `WoodGap` | 5 mm | The cutter's axis may pass this much wood beyond its cut (bark, scan noise), no more. |
| `Step` | 10 mm | No point of a tool moves more than this between two tested poses, so the 10 mm margin cannot be skipped. |
| `SameAngle` | 1° | Paths that point the same way within it cross on the safe plane. A turn of 1° moves the farthest point of the chainsaw about 13 mm (768 mm × tan 1°), well inside the safe height. |
| depth + 10 mm ≤ stickout | 10 mm | Room for the collet nut above the deepest cut. |
| milled depth ≤ flute − 2 mm | 2 mm | The flutes run out toward the shank and do not cut cleanly there. |
| on the stock, real depth | 5 mm | Curves pushed from a scan sit 1 to 2 mm off the surface; a curve at Z 0 is far beyond it. |

## Limits of the checks

The checks show mistakes in the drawing and the program before anyone stands at the robot. They are not a
safety system, and they see only what is in the files:

- **The cell as drawn.** PRC and 11 TOOL CLEARANCE test the robot and simple stand-in shapes of the tools against the
  stock, table and jig in the Rhino file: the spindle as a cylinder with the collet nut's radius, the chainsaw as a box
  for its motor and holder that starts 40 mm in front of the flange (the first 40 mm are not tested). A wider spindle
  housing, cables, hoses, straps, clamps or anything else not in the file is not tested. PRC simplifies the stock, table
  and jig to slightly larger shapes, up to 7 mm outside the bark of the practice logs (*Tolerance* in 10 CELL): so it can
  stop a tool that just misses the wood.
- **No margin to the table and the jig.** 11 TOOL CLEARANCE keeps the tools 10 mm from the wood, but at the table and
  the jig only touching is a STOP: a tool that passes them 1 mm away is not flagged.
- **The real log.** Nothing checks that the log on the table sits where the model says. The operator looks before
  every run; the jigs meant to fix this are designed, not built.
- **Team files are trusted.** The operator file runs PRC's simulation and the tool check again in its own cell, but
  takes the depth, wrist, wood and saw checks from the team file. Nothing proves that the team's master was unchanged.
- **Placeholder tools.** Until the tools are measured, their sizes and TCPs are placeholders and their loads 0.001 kg.
  The operator file shows a `!` for both and keeps the live Run off until the tool set reads `measured` and the loads
  are filled in. The simulation still works with placeholders, and so does the RAPID file: such a file is for
  RobotStudio, not for the robot. `measured` only says that both TCPs were typed and saved, not that they are right,
  and nothing about the other sizes: the operator's steps at the robot decide.
- **The chainsaw.** 08 SAW CHECK tests the bar's sweep against the table and the jig, wood before the surface, the
  bar's reach, the bar tip in the wood and a bar that meets no wood. Kickback itself, the chain brake and a log that
  moves during the cut are not checked.
- **Between the tested poses.** The tool shapes are tested so that no point of a tool moves more than 10 mm between
  two tests (`Step`). The wrist (A5, the winding, the end stops) is read only at PRC's own poses, which are few in a
  turn on the spot: 8 in the example's 30° turn.
- **Narrow necks and corners.** Where a pocket has a neck narrower than the cutter, the wood in the neck stays, and no
  line says so. Inside corners keep the cutter's radius. Compare the paths with your outlines before you save.
- **Not on the robot yet.** Everything here has run in PRC's simulation only. The first runs follow the cell's own
  safety rules: the fence and the emergency stops, a dry run in the air, a low override and the hand on the enabling
  device.

## Notes per row

**01 Tool set and strategy.** Pull tool set fetches the newest tool set; the panel beside it names the tool set in
use. The cutter, its feeds and both TCPs come from the tool set, and each row reads the values it uses
([Tool set](#tool-set-one-file-for-all-tools)); nothing about the tools is typed in the master. The sliders in
01 STRATEGY set how the rows cut with that cutter: a step down larger than the cutter radius is cut back to the radius,
the stepover is a share of the cutter diameter (at most half), and Feed lowers the cutter's feed and plunge together
(30 to 100 %). 01 DERIVED shows the values used.

**03 Drill – direction and pecks.** The higher end of each line is taken as the entry, so it does not matter which way
you drew it. A level line has no higher end: tilt it a little. Each peck goes one *step down* (01 STRATEGY) deeper,
and the drill comes back above the hole after every peck, to clear the chips.

**05 Contour – tool side.** The curve must be flat. On a closed curve "Outside" and "Inside" mean what they say,
whichever way the curve was drawn. On an open curve "Outside" is the right-hand side of the drawing direction, seen
from above, and "Inside" the left: flip the curve (Rhino `Flip`) to change sides. "On the line" runs the cutter centre
on the curve.

**06 and 07 Slots – drawing direction.** For the robot it does not matter which way you drew a slot: rows 06 and 07
mill every line away from the robot or to its left, and the spindle points the same way whichever way the line was
drawn (02 SPIN DIRECTION). An inclined slot reads its drawing direction only for the side it leans to: a positive tilt
points the cutter down and to the left of the drawing direction, seen from above. Flip the line (Rhino `Flip`) or
change the sign of the tilt to lean the other way.

**07 Inclined slot – cutter offset correction.** Tilting a ball-end cutter about its tip moves the cut off the drawn
line. Row 07 tilts the tool about the ball centre, one cutter radius above the tip, so the cut stays on the line.
For a flat end mill the tool set says `"end": "flat"`: row 07 then tilts about the tip.

![Row 07](docs/img/row07_cutter_offset.png)

**08 Chainsaw – a surface per cut.**
- Draw each cut as a **flat surface**: the face you want to keep. Its **normal points to the waste side**, where the
  kerf goes (the bar runs half a kerf off the surface). Its **bottom edge is the depth**. A tilted surface gives a bevel.
- Draw it across the whole log and at least 50 mm past the far side (30 mm plus the saw stroke): the bar tip stays in
  the air there, away from kickback. The viewport draws the normal as a red arrow.
- The cut: above the far end at approach speed, into the wood at half the saw feed, then down in passes ("Saw
  passes"), pulling back by the stroke and forward again each time (a saw-tooth path). The last 20 mm of wood, where
  the bar breaks out at the bottom, go at half feed again. Then up at the retract speed. The saw stops exactly on every
  target (`FINE`).
- **08 SAW CHECK** turns a cut red, and Valid `False`, when the bar's sweep hits the table or the jig, wood lies
  before the surface (toward the robot), the bar is too short for the width of the log, the bar tip would touch the
  wood, or the bar meets no wood: the surface lies flat, or closer to the log's end than half a kerf. A deep cut
  between two cradles pinches the bar: that is only a warning, saw in the overhang where you can.

![Row 08: chainsaw input, cut frame](docs/img/row08_chainsaw.png)

![08 SAW CHECK](docs/img/row08_saw_check.png)

**09 NC file** (optional, not for the first sessions). A 3-axis G-code file, read by the C# component in row 09
(`scripts/nc_reader.cs`). The file path in 09 NC INPUT is empty by default, so the program has no NC part; pick
`nc/example_pocket.nc` there to try it.
- G0/G1/G2/G3 with I/J or R, G17, G20/G21, G90/G91. F is read as mm/min and divided by 60. Arcs become 1 mm chords and
  the path blends with `z1`. An arc that ends on its start point (CAM output rounded to 0.01 mm) is a full circle.
- No cut runs faster than the feed the master uses (`cutter.feed` × Feed in 01 STRATEGY): a faster F is capped and
  counted in 11 STATUS (`!`, with the share when Feed is below 100 %), a slower F stays.
- Plunges run at the file's F too, capped at that feed, not at the plunge speed: set the plunge feed in your CAM to the
  tool set's plunge, for example F300 = 5 mm/s for the course cutter.
- A rapid move (G0) is a STOP when it ends below the NC zero or passes through the log (the stock mesh). A straight
  retract up the NC Z axis is not tested: the cutter has just cut its way down there.
- Keep rapid moves above the log. The master knows only the uncut log, so a CAM file that rapids down into a pocket
  it has already cleared (in some CAM programs called minimum retraction) gets this STOP too: set the retract and
  feed heights in your CAM above the top of the log, so every move into the log runs at feed.
- A STOP in 11 STATUS: canned cycles (G73–G89) and arcs in G18 or G19, which it cannot cut, an arc without I, J or R,
  decimal commas (`X12,5`), and a file path that does not exist. For a path from another computer it first looks for
  the same file name in the repo's `nc/`.
- A `!` in 11 STATUS: G28/G30/G53 moves are skipped; G10/G92 offsets and G41/G42 cutter compensation are ignored; a
  program that starts in G91 starts at the NC zero. Without an F before the first cut it uses 5 mm/s.
- The NC zero sits on the plane "NC zero in Rhino" (world origin by default). The example file is written in Rhino
  world coordinates.
- Each NC target is turned about its Z axis so that the tool's X points toward the robot (02 SPIN DIRECTION), like
  every other spindle row.
- 11 DEPTH CHECK does not read the NC path: 11 TOOL CLEARANCE tests the cutter against the wood pose by pose there.
- PRC's own Import Generic NC is not used: it has no input for the NC zero.

![Row 09](docs/img/row09_nc.png)

**10 Program order.** Every row plugs into a numbered slot: spindle slots 1 to 6 hold rows 03 to 07 and the NC file,
slots 7 and 8 are free for rows of your own; the chainsaw has slot 1 for row 08 and a free slot 2. To change the order,
move the wires between the slots. A new row of your own: copy a row, change it, and plug its last output into a free
slot.

**11 Check** counts what makes a program fail: a target out of reach or colliding, a saw cut red, a cut too deep
(11 DEPTH CHECK), a curve left out, something unread on the `DW::` layers, no cutting path. 11 TOOL CLEARANCE adds the
wrist and the tools, and **11 STATUS** lists every line with OK, `!` or STOP: Valid reads `True` only without a STOP
([What 11 CHECK tests](#what-11-check-tests)).

**11 Depth check.** PRC checks the robot and the tool bodies, not the cutter, so the master checks every cut against
the cutter in the tool set. Every cut: its depth plus 10 mm at most the stickout, or the collet nut hits the wood; a
drill hole is as deep as its line is long. Pockets, contours and slots, inclined ones included: at most the flute
length − 2 mm. A tilted drill line (tilt measured from the surface where it goes in) and an inclined slot also leave
room for the nut: at most stickout − 10 / cos(tilt) − nut radius × tan(tilt), because the nut comes nut radius ×
tan(tilt) closer to the wood on the tilted side and the 10 mm are a true distance from it. The depth of a pocket,
contour or slot is its layer's depth plus the height of the wood that stands above its curve; where the curve hangs in
the air beside a round log, nothing is added. The first pass goes one step down below the curve, so all the wood above
it is cut in that one pass: draw on the log's highest line. A cut that is too deep turns red. **11 REAL DEPTH** draws
a curve orange where it runs more than 5 mm off the stock: a warning, because there the cut is deeper or shallower
than its layer says. The panel under the check says what the cuts need, for example `cuts need stickout 96.8 mm, flute
24.6 mm`: the team file carries this line to the robot operator's Tool check. 11 DEPTH CHECK does not read the NC path
(09); 11 TOOL CLEARANCE tests the cutter there, pose by pose.

**12 Share** writes the team file only while Valid in 11 STATUS reads `True`. Save info then keeps the line "Saved …";
when the program or the cell changes later, it asks you to save again. Besides the program it carries the tool
set the team planned with (its name, checksum and values), the strategy (step down, stepover, feed), what the cuts
need from the cutter, the PRC build, the cell (the stock, table and jig objects) and every curve and saw surface the
rows cut, with its layer and colour, so the person at the robot sees what you planned on and which path belongs to
which operation. Hidden objects are left out, as they are not cut. What each line holds: `exchange/README.md`.

**Feeds and speeds.** Feed (mm/min) = rpm × flutes × chip load. The tool set's 20 mm/s (1,200 mm/min) with a two-flute
cutter at 18,000 rpm is 0.03 mm per tooth, which tends to burn wood. The operator can lower the rpm or raise the feed
in the tool set (`tools/README.md`), start slow and look at the chips: dust or burn marks mean the chips are too thin.
Teams can only lower the feed, with Feed in 01 STRATEGY.

## Tool set: one file for all tools

A team that plans with a 20 mm cutter while the robot holds a 10 mm one cuts the wrong part, and a TCP typed a few
centimetres wrong puts the tool into the wood. So the tools are defined once, in `tools/tool_set.json`, and both
scripts read that file: the cutter (diameter, flute length, stickout, nut radius, end), the spindle (tool number, TCP,
rpm), the chainsaw (tool number, TCP, bar, cutting length, kerf), all feeds and speeds, and a mesh of each tool if
there is one. Nobody types a tool value into a script.

- **Master:** every row reads the values it uses, in its own input group: a yellow panel holds the key, the
  value's path in the file (`cutter.diameter`, `chainsaw.bar_length`, `spindle.tcp`), and the **Tool Value** block
  beside it shows the value. Every value in the file is checked: one missing or impossible value turns every Tool Value
  red, and nothing is planned. **Pull tool set** (row 01) fetches the newest file from GitHub; a different copy that was
  there is first kept in `tools/_kept/`. The panel beside it names the tool set: name, checksum, placeholder or
  measured. 11 DEPTH CHECK checks every cut against the cutter.
- **Team file:** Tool Lines in row 12 writes the tool set into it, with what the cuts need from the cutter.
- **Operator, row 02:** reads the same file with the same blocks. The measured TCPs go into three panels per tool,
  and **Spindle TCP** and **Chainsaw TCP** in 02 TOOL SET show which TCP counts: the typed one, or the file's while
  all three panels are empty. A mesh goes into each tool's Mesh input. **Save tool set** writes the TCPs and meshes
  into the file; upload it to GitHub, and the teams pull it. The status turns to `measured` only when both TCPs are
  typed: a mesh alone does not change it, and one TCP alone is refused while the other is still a placeholder. The old
  file stays when it is locked or read-only.
- **Operator, 03 TOOL CHECK:** compares the team file's tools with the cell's, and names the cutter to mount. A line
  starting with **BLOCKED** keeps Run (row 05) and the RAPID file (row 06) off: another cutter diameter or cutter end,
  too little stickout or flute for the team's cuts, a larger collet nut than the team planned with, other tool
  numbers, a shorter chainsaw bar or cutting length, a TCP more than 20 mm off, or a feed or speed faster than the
  cell's tool set allows (cutter feed and plunge, chainsaw feed and retract, approach). Mount the cutter the team
  planned with and enter it in `tools/tool_set.json` (then F5; measure the spindle's TCP again), or let the team plan
  again with the cell's tool set. A line starting with `!` needs a look but blocks neither the simulation nor the
  RAPID file: a TCP 0.5 to 20 mm off (the simulation in this cell uses the cell's TCP, so Valid decides), another
  kerf, a longer bar, a slower feed or speed, another spindle rpm (the program's first stop asks for the team's),
  placeholder values, row 04 without a load line for both tools (see [Many laptops](#many-laptops-one-robot)), or a
  team file saved before 0.14. A team file saved before 0.16 names no approach speed: the check says so and does not
  compare it. The check's second output, **Live**, is True only without a BLOCKED line, with the tool set reading
  `measured`, the loads of both tools filled in in row 04, and a team file that names its tool set. The live Run (row
  05) needs Live and Cell Ok; the RAPID file needs only Ok and Cell Ok, because it is run from the pendant at a low
  override.

What each field means, who changes the file and how: `tools/README.md`.

## Many laptops, one robot

One person sits at the robot, and everyone else keeps working on their own laptop. Each team writes only its own
`exchange/<team>.json`, so nobody overwrites anybody else, as long as every team uses only the name it was given
(`team01`, `team02`, …). The file name is the team name in lower case, with ä, ö, ü and ß written as ae, oe, ue and
ss, other accents dropped and a trailing `.json` removed; then every run of characters other than a–z, 0–9, `-` and
`_` becomes one `_`, and `_` at either end is dropped ("Team A", "Süd 2" and "team01.json" become `team_a.json`,
`sued_2.json` and `team01.json`). Save team file, Check upload and Pull use the same rule. Anyone can download the
repo, but uploading needs write access: each team needs a GitHub account that the repo owner adds as a
collaborator. The repo is public, so anyone can read
the team files: keep names and anything private out of team names and layer names.

- **Teams:** download the course version → design in `DW_Start.3dm` → push one log with `DW_Design.gh` → check it in
  `DW_Master.gh` → Save in row 12 → upload the team file → Check upload in row 12 ([STUDENTS.md](STUDENTS.md)).
- **Operator:** prepare the cell once, check each team's file, then run it. The three parts below go through it step
  by step.

### The operator's preparation, once

The operator laptop needs the same software as the teams ([SETUP.md](SETUP.md)) and the same release. The operator
also needs write access to the repo, to upload the tool set.

1. **The cell in Rhino.** Start from `rhino/DW_Template.3dm`. Unlock `DW::Table` and `DW::Jig` in the Layers panel,
   replace the placeholders by the real table and jig, where they stand seen from the robot's base, and lock both
   layers again. The checks see only what is in this file. Give it to the teacher: the same table and jig must replace
   the placeholders in `rhino/DW_Start.3dm`, and in the file of every team that has already begun, or their cell does
   not match yours and Cell Ok stays `False`. If this jig holds a log in another place than the placeholder, the teams
   also need a `DW_Design.gh` with that place in *Jig plane (placeholder clamping)* (*04 CLAMPING INPUT*): the origin
   lies on the supports under the middle of the log, X runs along the log.
2. **The tools.** Measure the cutter, the collet nut and the chainsaw's bar, write the sizes into
   `tools/tool_set.json` ([tools/README.md](tools/README.md)) and press **F5**. Then measure both TCPs with the spike
   method, type them into the TCP panels in 02 (see [IAAC tools](#iaac-tools--placeholders-until-measured)) and press
   **Save tool set**. Upload the file and tell the teams to press **Pull tool set**. The status `measured` speaks for
   the two TCPs only, not for the sizes.
3. **The tool loads, before the first run.** Once the names of the controller's calibrated tools are known, put them
   into the two lines of **04 CONTROLLER TOOLS** that start with `! tool_`, and remove the `!` in front of these two
   lines only. Without them the robot moves the tools as if they weighed 0.001 kg.

Until steps 2 and 3 are done, the tool check's Live stays `False` and the live Run (row 05) stays off. The simulation
works before that. Row 06 also writes its RAPID file then, but only for RobotStudio: **a file made with placeholder
tools or without the loads must not run on the robot.**

### Each team's file

1. Set **Run** in row 05 to `False` before you pull or change anything. If it is still on, it switches itself off when
   another team file or tool set is loaded.
2. Open the cell's Rhino file. Delete the last team's log from `DW::Stock`, then import this team's log file: it lands
   where it lies on the jig. Only this one log may be there. Then open `DW_Robot_Operator.gh`.
3. Type the team's name in 01, as the team typed it in the master, and press **Pull from GitHub**. Go on only when
   the panel says `Pulled …` or `… is already the newest one on GitHub`. Typing the name alone loads the copy that
   already lies in your `exchange/` folder, and that one can be old.
4. Read **03 TOOL CHECK**. It compares the team's tools with the cell's tool set (row 02) and names the cutter to
   mount. A line starting with BLOCKED keeps the robot off ([Tool set](#tool-set-one-file-for-all-tools)).
5. Read **03 TEAM FILE CHECK**. *Cell Ok* must read `True`: the team's stock, table and jig match this cell within
   5 mm, a stock lies on `DW::Stock`, and every object in the file was read. It compares only the outer box of each,
   so look at the drawing too: the team's cell is drawn in orange over yours, and its operations in their layer
   colours (untick one in **03 SHOW INPUT** to hide it). *Team Cell* lists the file's time on this computer (when it
   was pulled, not when the team saved it), the number of moves, the program time and the team's strategy. A line
   starting with `!` needs a look, for example another PRC build. A team file saved before 0.11 carries no cell and
   stays blocked: let the team save it again.
6. Check 04 against the controller. **Valid** must read `True`: PRC has simulated the program with this cell's tools
   against this cell's stock, table and jig. Scrub the simulation from start to end.

*Pull* needs no git, no GitHub Desktop and no login, as the repo is public. If the copy already there differs, it is
first copied to `exchange/_kept/`, so nothing is lost; if it is locked or read-only, Pull says so and leaves it as it
is. A full path in the Team panel opens a team file from elsewhere, e.g. a USB stick. With a git clone, GitHub Desktop
then lists the pulled file as changed; it is the version from GitHub, so discard that change before you pull the repo.

What the operator file checks again in this cell, and what it takes from the team file:

| Checked again in this cell | Taken from the team file |
|---|---|
| Reach and collisions: PRC simulates the program with this cell's tools against this cell's stock, table and jig (Valid, rows 05 and 06) | The depth checks: 11 DEPTH CHECK and 11 REAL DEPTH |
| The tools: cutter, stickout and flute against what the cuts need, collet nut, tool numbers, TCPs, chainsaw, feeds and speeds (03 TOOL CHECK) | The wrist and wood tests of 11 TOOL CLEARANCE |
| The cell: the outer boxes of the team's stock, table and jig against this cell's, to 5 mm (03 TEAM FILE CHECK) | The saw checks of 08 SAW CHECK, and what the cuts need from the cutter |

Only a master whose Valid in 11 STATUS reads `True` saves a team file. Nothing in the team file proves that the team
used an unchanged master, so the right column is trusted, not checked again ([Limits of the
checks](#limits-of-the-checks)).

### At the robot, every run

The cell's own safety rules come first. These steps come on top of them. There are two ways to start a program:

- **05 live over RWS:** set Run to `True`. The panel *Run allowed* shows `1` only while all four are open: the Run
  toggle, the tool check's Live, Cell Ok and the program's Valid (row 06's core); otherwise the robot gets no program.
  Switch Run on last. With one of the others closed, it goes back to `False` by itself, and so it does when one closes
  later: the caption of the block *Run Latch* says why. A run never starts again on its own.
  The robot's IP, user and password go into the core's settings (double-click the core). Never save the file with Run
  on or with the password in it.
- **06 RAPID file**, for a cell without RWS: double-click the core in 06, set Save File = True and pick a folder. PRC
  writes a `.mod` file.
  - Run it on the robot only when the tool set reads `measured` and both loads are filled in. The file itself is
    written with placeholders too.
  - Load it only if Valid in 06 reads `True`: PRC writes the file even when a target is out of reach or collides.
  - Look at the file's time. The program reaches the file only while the tool check's Ok and Cell Ok are `True`;
    while one is not, the `.mod` of the last program stays in the folder.
  - RobotWare 7.1 and later load modules as `.modx` in UTF-8: open the file in RobotStudio and save it (it converts
    the file), or save it as UTF-8 without BOM under the name `.modx` (RAPID overview, RW 7, section Modules).
  - Both cores get the same program, so their times must match.

Every run, in this order:

1. **The cutter.** Measure the diameter and the stickout of the cutter that is really in the collet: the scripts know
   only what `tools/tool_set.json` says. Another cutter or another stickout also moves the tool tip. So write its
   values into that file and press **F5**, measure the spindle's TCP again, type it in 02 and press **Save tool set**.
   Then read the tool check again.
2. **Dry run**, for every new program: the log is off the jig, and both tools stay off. Start at 10 % override with
   the hand on the enabling device. At each stop press Start without switching a tool on; mount the chainsaw at the
   tool change, but leave it unplugged.
3. **The log.** It sits on the jig as drawn, the straps are tight, and nothing lies in the path of the chainsaw. A real
   log lies as drawn only if its team pushed it with the clamping *three probed points* (*04 CLAMPING INPUT* of
   `DW_Design.gh`), touched in this very clamping. Taken off and clamped again, it needs new points, a new push and a
   new team file.
4. **The run.** Start at 10 % override again, with the hand on the enabling device, and watch the first approach above
   the wood before you raise the speed. The Override slider in 05 ROBOT INPUT scales every programmed speed of the
   live run: it starts at 10 % and goes up to 25 %. A higher limit is the operator's decision after a dry run. The
   slider does not reach a RAPID file: there set the override on the pendant.
5. **The stops.** The program stops with a message on the pendant: set the spindle to the rpm it names, start it,
   leave the robot's reach and press Start. At the tool change it stops again: switch the spindle and the robot's
   motors off, and mount and tighten the chainsaw while it is unplugged. Leave the robot's reach, then plug the saw in
   and start it the way the cell's rules say, switch the motors on and press Start. At the end the program asks you to
   switch the tool off.
6. **Afterwards** set Run back to `False`.

Never upload passwords or robot logins. PRC stores the core settings (robot IP, save folder) inside the .gh file, so
do not upload the .gh files after changing them locally.

**Why this helps.** One person can stay at the robot while the teams keep working on their laptops, and the operator
runs whichever program is ready. The teams can also share their operations: every program sits in `exchange/` as a
plain file, so anybody can open another team's program in the operator file and simulate it, or look at it in the
viewer.

The idea (teams push their programs to GitHub, the person at the robot pulls them) comes from a workshop by Pit
Siebenaler (IAAC). This repo does it with plain files in git and contains no code from that workshop.

![The operator file on the example cell: the team's cell in orange over the real one, its operations in their layer colours, each with its name](docs/img/operator_team_cell.png)

![Operator canvas](docs/img/canvas_operator.png)

## Viewer: team files in the browser

`viewer/` draws a team file without Rhino: the log, table and jig the team planned with, the operations it drew in
their layer colours, and the robot paths per operation, with a timeline and a stand-in of the tool moving along them.
Tick operations on and off in the list on the right; drag to turn the view, right-drag to move it, wheel to zoom.

- **Online:** the link in the About box, top right on the repo's GitHub page, opens the viewer on the example. Pick
  another team in the list at the top: it shows every file in `exchange/`, a minute or two after the upload.
- **On your laptop:** in the repo folder run `python -m http.server 8000 --bind 127.0.0.1`,
  then open http://127.0.0.1:8000/viewer/?team=example. Opening `index.html` straight from the folder does not work: browsers
  load its modules only from a server.

**Download STL** (top of the side panel) saves what the view shows as one binary STL in mm, in the robot base frame.
The log in it is not cut: the viewer computes no material removal, so it is the log the team planned with, at most
5,000 triangles per object. With it come the table and the jig, and the ticked curves, saw surfaces and robot paths
(the paths as thin tubes). Untick the drawn curves and the robot paths to get the log, table and jig alone.

It reads only the team file, so it shows what was uploaded, not the robot: no reach, no collisions, and the time is a
lower bound (linear moves at their programmed speed, no acceleration, no joint moves). The simulation in PRC, at the
operator laptop, is the one that counts. Files saved before 0.12 show their robot paths only. Built with three.js
(MIT licence, `viewer/vendor/`). The idea of looking at a team's file in the browser also comes from Pit Siebenaler's
workshop; the viewer contains no code from it.

![Viewer](docs/img/viewer.png)

## DW_Design.gh: from the design to the jig

The first script a team uses. You place your logs as blocks in an assembly, draw the cuts on them on the `ASM::` layers,
and push **one log at a time** onto the `DW::` layers, where `DW_Master.gh` reads it. Every log is reduced once to a
block; designing never reads a point cloud, but the fine scan travels with every placed copy. It was made together with
Claude (an AI assistant) and has run on generated logs only. The master does not depend on it: whatever lies on the
`DW::` layers counts, also drawn by hand.

Open `rhino/DW_Start.3dm` with it: ten practice logs, L21 to L30, lie there, with bark and name. Each lies on a layer of
its own, so the layer's light bulb takes a log out of the assembly and back in. The circle on the floor is the place of
the robot that `DW_Master.gh` shows; a design built there would stand in its way in the picture, not in the check.

![The start file](docs/img/start_file.png)

![Design script canvas](docs/img/canvas_design.png)

*Row 01 is switched off, so its wires show orange (no data), like every wire whose list is empty for the example.
That is expected.*

The script starts with *00 START HERE* at the top left: one blue group, *00 INPUT*, with what you touch while you
work, *Active log*, *Team name* and the push button. Below it stand four blocks, one row each, read top to bottom.
Inside a row the data flows from left to right, and groups that work side by side stand one above the other. Blue
groups hold what you set, each just before the group that uses it; the steps are grey, red groups write into the
Rhino file and yellow ones only preview. Wires are drawn inside a group only. What a group reads from another group
arrives at a small named box at its left edge; that wire is hidden, so no wire runs between groups or through a
caption. Select the box to see where it comes from.

| Block | What it does |
|---|---|
| 00 START HERE | What you touch while you work: the log to cut next, your team name and the push |
| 01 REDUCE | **Teachers only, switched off in the file.** Turns each scan on `DW::Scan` into a log block |
| 02 LIBRARY | Lists the log blocks in the file: length, diameters, volume and source |
| 03 FREE BLOCK | Reads what you placed and drew: blocks on `ASM::Logs` and its sublayers (a log that is off is left out), joints on the other `ASM::` layers |
| 04 TO THE LAYERS | Takes the active log and its joints onto the jig, checks them and pushes them |

Eight example joints, from a rafter pair to a cove as in a log cabin, drawn and simulated:
[docs/examples.md](docs/examples.md). They come with `rhino/DW_Example_Joints.3dm` and
`grasshopper/DW_Joint_Blocks.gh`, a file of native components that draws a saw cut, a pocket, a groove and a screw on
two log blocks.

### Quick start

1. Open `rhino/DW_Start.3dm`, save it under your team name, then open `grasshopper/DW_Design.gh`. An example with
   finished joints is `rhino/DW_Example_Assembly.3dm`; 20 more log blocks, L01 to L20, are in
   `rhino/DW_Template_Assembly.3dm` (`Insert` them on `ASM::Logs`).
2. **Place logs.** Move and turn them with `Move`, `Rotate`, `Rotate3D` or the Gumball. **Never scale or mirror a log**:
   04 lists it and refuses to push it. The orange line on the bark is the log's top line: the robot reaches the log from
   that side. **A log that is off is not in the assembly:** switch its layer off with the light bulb, or `Hide` the
   block, and 03 no longer lists it, it takes no cuts and it cannot be pushed. Switch it on again and it is back. A cut
   that is hidden, or whose layer is off, is not read either.
3. **Draw the cuts** over the placed logs:

   | Cut | Draw | Layer | Becomes |
   |---|---|---|---|
   | hole, screw, bolt | a line along its axis, through all the logs it holds | `ASM::Drill` | a pilot hole in each log |
   | lap, mortise | a closed flat outline over the log | `ASM::Pocket::depth 30` | a pocket that deep |
   | groove | its centre line over the log | `ASM::Slot::depth 20` | a slot that deep |
   | saw cut | a flat surface facing the waste | `ASM::Saw` | a chainsaw cut |

   Add sublayers for other depths, for example `ASM::Pocket::depth 15`. **The height of a curve does not matter:** the
   script moves it straight up or down, seen from above the log, until it lies on the bark, and its depth counts from
   there. **Which log a cut belongs to:** a drill line goes into every log it passes; a curve goes to the log whose top
   line is nearest to its middle, a saw surface to the log whose middle line is (both within 300 mm, set in
   *04 ASSIGNMENT INPUT*). Give an object a log's name (Properties, Name) to decide yourself: a curve or a saw surface
   then goes to that log wherever it lies, a drill line only if it passes through it. Any other name is ignored. A grey
   tag in Rhino shows the log of every cut, or `! no log`.
4. **Choose the log to cut** in *00 INPUT*, at the top left of the canvas: type its name into *Active log* (L24).
   *04 STATUS* writes its status top left in every viewport (the first line, every STOP and `!` line, and a count of any
   other OK lines): a STOP line (red) holds the push, a `!` line (orange) warns, a tag marks what a line is about, and
   the OK line (green) says what goes out.
5. In the same group type your team name and press **Push the active log to the DW layers**; it works only while no
   line says STOP. Then in `DW_Master.gh`: **F5**, check that Valid in 11 STATUS reads `True`, and type team and log
   into **12 SHARE**, for example `team01 L24`: one team file per log.
6. **Next log:** change *Active log* and push again. A push replaces everything the last one wrote, the scan on
   `DW::Stock` too.

### What the push does

- **Laid on the bark.** A curve is moved along the log's own vertical, never bent or tilted, until the first of its
  eighth points touches the scan: the test the master uses. So it can be drawn above the log or below it.
- **Frames.** Each log keeps the frame it was scanned in on the jig (the log frame, log along X). Its block instance
  in the assembly says where it stands; 04 takes the joints back through the inverse of that placement and then onto
  the jig. Measured: drawn and pushed geometry agree to better than 0.000001 mm, wherever the log stands.
- **Clamping**, chosen in *04 CLAMPING INPUT*. *placeholder position on the jig*: the log lies where the template's
  jig holds it. *three probed points*: type the three reference points as touched with the spike at the robot (robot
  frame, one `x,y,z` per line); the log is fitted onto them, and the push only works when they agree with the block's
  reference points within 5 mm.
- **What lands where.** Pilot holes on `DW::Drill`; pocket and slot curves, laid on the bark, on their
  `DW::Pocket::depth …` and `DW::Slot::depth …` layers; saw surfaces on `DW::Saw`; the fine scan mesh of the log on
  `DW::Stock` (a hole starts at its surface); a copy of the log block on `ASM::Jig`.
- **Pilot holes** start where the line enters the scan and go as deep as the wood, the *Pilot hole depth* and the
  nut allow. A tilted line brings the collet nut closer to the wood: it gets at most stickout − 10 / cos(tilt) −
  nut radius × tan(tilt), rounded down to 0.1 mm to stay within the master's limit. The tilt is measured from the
  surface where the line goes in (the angle between the line and the scan's surface normal there), so on sloping
  wood an upright line counts as tilted too. The 10 mm are a true distance from the wood, so along a tilted line
  they take 10 / cos(tilt) of the depth; the master's depth check uses the same rule. Stickout and nut radius come
  from `tools/tool_set.json` through two *Tool Value* blocks in *04 PILOT HOLE INPUT*, the same blocks as in the
  master (key in the yellow panel, value under the block); they find `tools/` from the folder of the saved `.gh`, so
  keep `DW_Design.gh` in `grasshopper/`. A line too tilted for 10 mm of pilot hole, flatter than 30 degrees on the
  jig, or begun more than 10 mm inside the wood is left out; 04 STATUS counts it and tags it.
- **Checks before the push**, one STOP line each in *04 STATUS*: the active log is a block of this file, is placed
  exactly once (a log that is off does not count), is not scaled or mirrored, its clamping fits, its fine scan was
  found, it has a cut, and none of its curves lies beside it, seen from above. A `!` line warns of cuts that belong to
  no log, of objects on a layer that is not read (such as `depth30` without the space), of objects on `ASM::Logs` that
  are no log, and of drill lines that are left out. The master's own rules still apply: a pocket outline must be flat.
  A block that feeds 04 STATUS and is switched off or in error adds its own STOP line.
- It uses Rhino 8's **Content Cache** (name `dw_design`): a new push replaces the objects of the last one and leaves
  everything else on those layers alone. Rhino must be idle: if a command runs, press Esc and push again.

### Adding logs to the library (teachers)

1. Open `rhino/DW_Start.3dm`: the teams design in this file, so the real logs belong there. Put each cloud on
   `DW::Scan` as its log will lie on the jig, all of them in the same place: along the X axis, the middle at 0,0, the
   underside at height 0. What points up is the side the robot can reach; there the orange line goes. Name each cloud
   after the tag on its log, such as `R01` (Properties, Name): a new name, L21 – L30 are taken, without spaces and
   without `* ? #`.
2. In `DW_Design.gh` select the 01 groups and enable them (**Ctrl+E**; they are disabled so the file costs nothing
   for students). Set *Source of the clouds* in *01 SOURCE INPUT* to *scan*. The panel in *01 KEYS AND VALUES* lists the
   logs it found.
3. Press **Store the logs as blocks** at the end of row 01. Each centre line runs from the thick end of the log to
   the thin end, however the cloud lies. The rings stand where the log is whole: at least 10 mm inside the sawn
   ends, and further in where an end is tilted or stepped (*01 SAWN ENDS*). Each log becomes three blocks: `R01`
   (the orange line, the name plate, curves, reference points, User Text `id`, `length_mm`, `diameter_max_mm`,
   `diameter_min_mm`, `volume_m3`, `source`) with `R01 scan` (the cloud) and `R01 mesh` (the fine mesh, which the teams
   see) inside. A log is stored once; to redo one, delete its three blocks first.
4. Disable the 01 groups again (**Ctrl+D**), then delete the clouds on `DW::Scan`: they live on in the blocks.
5. Place each log once: make `ASM::Logs` the current layer, then `Insert`, the log's name, and click a free spot. Its
   orange line must run from one end to the other. Delete the practice logs the course does not need, save the file and
   give it to the teams.
6. Mark the three reference points on the log right after the scan (two on the top line, one 45° round the log),
   so they can be probed at the robot.

### Limits

- **Synthetic logs only so far:** L01 – L20 and the start file's L21 – L30 are generated test logs, not scans (User
  Text `source = synthetic`). L21 – L30 are made to behave more like a scan: bark with furrows, sawn branch stubs,
  oval and slightly bent, sawn ends with checks.
- Grasshopper's query does not notice a layer's light bulb by itself. A Geometry Pipeline beside it in
  *03 PLACED LOGS* makes it look again; its wire carries no data and shows orange. *Count hidden logs and cuts* in the
  same group (`False`) decides whether a log or a cut that is off still counts.
- **An unnamed cut belongs to the nearest log that is on.** Switch a log off, and an unnamed cut drawn on it can go to a
  log near it and be pushed with that log. A cut that carries its log's name (Properties, Name) stays with its log. So
  name the cuts where logs touch before you switch logs off, and look at the tags before you push.
- A master that was open in another Grasshopper tab during the push can miss a cut of a kind its layer did not hold
  before, the first saw surface for example. So press **F5** in the master after every push, as step 5 says.
- A real scan with a million points makes big files: every log block carries its cloud. Thin the clouds first; those of
  the practice logs have about 50 000 points each.
- Joints are mapped onto the master's operations one to one; nothing checks whether two logs really fit.
- The reference points are computed, not picked; the probed clamping has not met a real log yet.
- The jig frame is a placeholder until the cell is measured.
- Native Rhino 8 components and no plugins; the only script components are two *Tool Value* blocks and the
  *Viewport Status* block, the same as in the master (C#, `scripts/tool_value.cs`, `scripts/viewport_status.cs`).
  Tested in Rhino 8.

The earlier single-log proposal is kept as `grasshopper/DW_Design_SingleLog.gh` with `rhino/DW_Example_Design.3dm`;
[this picture](docs/img/design_cloud_to_cuts.png) shows what it does.

## Log jig (`jig/`)

A small system of plywood jigs on one base module (1400 × 700, the base of LJ1): **LJ1** holds a log in two
V-cradles, **LJ2** turns it between two lobed discs in 24 steps of 15°, **LJ2H** uses one disc and one V-cradle, and
**LJ3** is the station where the discs go onto the next log and it is scanned. A V-support carries long logs in the
middle, and two modules take logs up to about 2.25 m between the discs. **Designed and ready to cut; not cut, built
or tested yet.** Overview, cutting and open questions: [`jig/README.md`](jig/README.md). LJ1's build and use guide:
[`jig/LJ1_README.md`](jig/LJ1_README.md). Each part in detail, the assembly guide and the hardware list:
`jig/system/`.

<p>
  <img src="jig/system/images/SYS_00_overview.png" width="48%" alt="The same module three times: LJ1's two V-cradles, LJ2's disc stands with a log, and LJ3 on trestles">
  <img src="jig/images/LJ1_03_empty_jig_markers_frame.png" width="48%" alt="The empty jig with its six ArUco markers, the probe points P1 to P3 and the jig frame">
</p>

How it ties into the scripts:
- **Scan:** the six ArUco markers of a module sit at known positions in the jig frame. Fitting them (outside these
  scripts, in your scan or photogrammetry software, see `jig/LJ1_README.md` step 4) puts the scan into that frame,
  and the registered cloud goes onto `DW::Scan`, where row 01 of `DW_Design.gh` turns it into a log block.
- **Robot:** touching the probe holes P1, P2 and P3 with a pointed calibration spike gives the jig frame in robot
  coordinates. A 90° spike stops **4.0 mm below the top face** in the Ø8 holes of module M1 (cut from the system's
  sheets), and 2.0 mm below it in the Ø4 holes of a base cut from the LJ1 v1 DXFs.
- **Turning:** on LJ2 the log turns about the disc axis, 340 mm above the module top; at index k it has turned
  k × 15°. The master has no index input yet (*Interface note for the master script* in `jig/system/README.md`).
- **CNC:** six sheets of 21 mm birch plywood, one Ø8 end mill and a 90° V-bit for the ring numbers: G-code for the
  CNC-STEP Raptor X-SL and the same programs for a ShopBot, in `jig/system/nesting/`. LJ1 alone can still be cut from
  its two sheets in `jig/DXF/`.
- **Cell:** draw the jig on `DW::Jig` and the robot table on `DW::Table`, so the collision and saw checks see them.

![The six sheets of the system, 2500 × 1250, with LJ1's parts on them](jig/system/images/NEST_00_all_sheets.png)

**Still open: jig frame and robot coordinates.**
- The jig and the scan work in the jig frame (Rhino world = jig frame, log along X). The master works in robot
  coordinates (robot base at the world origin, log along Y, far side +X) and has no jig frame input yet.
- Until it has one: `DW_Design.gh` fits the active log onto its three reference points probed at the robot (clamping
  *three probed points*), so what it pushes is already in robot coordinates. For geometry drawn in the jig frame, and
  for `DW_Design_SingleLog.gh` (set its *Far side direction* to the jig's Y axis that points away from the robot):
  before running the master, move the stock and the pushed geometry with Orient3Pt from P1, P2, P3 of the jig model
  onto the same points probed on the robot (`jig/LJ1_README.md`, step 7). Take P1 to P3 in the model where the spike
  stops as well (4.0 mm below the top face in M1, 2.0 mm in an LJ1 v1 base), or everything lands that much low.
- The same three points could define a work object on the controller (origin P1, X toward P2, Y toward P3), so the
  program runs in the jig frame. The master writes all targets in the robot base frame for now.

## IAAC tools – placeholders until measured

The values come from the IAAC robot and tool list. All tool sizes in `tools/tool_set.json` are **placeholders** until
the tools are measured at the cell.

- **Robot:** ABB IRB 6700-150/3.20 with OmniCore controller (RobotWare 7, RWS 2 over HTTPS). The script puts the
  robot base at the world origin, without a linear track.
- **Tool 1, spindle:** IAAC Small Spindle, Suhner UAL 23-RF, 1.8 kW, 2,500–23,500 rpm, collets 3–12 mm, so only
  cutters with a shank in that range fit (the file itself takes diameters from 1 to 30 mm). TCP placeholder: 300 mm
  along the flange axis; cutter placeholder: ball nose 10 mm, 40 mm flutes, 100 mm stickout.
- **Tool 2, chainsaw:** an electric chainsaw on a custom metal holder, probably a Makita with a 450 mm bar (to be
  checked on its type plate). In the script the bar sticks out sideways, along tool X; the TCP is the lower edge of the
  bar nose. Placeholders: bar 450 mm (cutting length bar − 35 mm), holder (flange to bar edge) 350 mm, kerf 7 mm,
  which gives `tframe [[450,0,350],[0.7071,-0.7071,0,0]]`. The holder must be long enough to keep the wrist above the
  log in a deep cut: with 250 mm the wrist hit the log in the example. Measure the kerf on a test cut.
- **Tool shapes:** both tools are simple stand-in solids until a real mesh is set, and the checks keep testing the
  stand-ins after that: a set mesh is drawn, not tested. The spindle's stand-in is a cylinder with the collet nut's
  radius from the tool set (`cutter.nut_radius`), so PRC and 11 TOOL CLEARANCE follow a changed nut; the chainsaw's
  is a box for its motor and holder. The box starts 40 mm in front of the flange face: right at the flange, PRC 1.825
  counts it as colliding with the robot's own wrist. The 40 mm are a stand-in until the holder is measured. In the
  operator file, 02 SPINDLE
  INPUT and 02 CHAINSAW INPUT each have a Mesh input: model the tool with its holder as one mesh on a flange at the
  world origin (Z out of the flange, in mm), right-click the input > Set one Mesh, then Internalise data. **Save tool
  set** writes the meshes into `tools/tool_set.json`, so every copy of the repo gets them with the next Pull. Keep the
  meshes in a Rhino file as well.
- **Before cutting**, measure both TCPs with the spike method (4 poses with a long and a short spike, tool length from
  the holder face) and type them into the TCP X, Y and Z panels in 02 of the operator file (a decimal comma is fine;
  anything that is not a number in mm turns the Spindle TCP or Chainsaw TCP block red and stops the tools). Then press
  **Save tool set** and upload `tools/tool_set.json`: the teams pull it in row 01 of the master, and 03 TOOL CHECK
  flags a team that planned with other values. PRC writes its tools with that TCP but with a load of 0.001 kg:
  **04 CONTROLLER TOOLS** copies only the load of the controller's calibrated tools (`tool_1.tload := tSpindle.tload;`),
  once their names are known. Until both lines are filled in, the tool check shows a `!` line and keeps the live Run
  off.

![Chainsaw in its cut](docs/img/sim_chainsaw.png)

*The chainsaw in its cut, with the log and the saw surface drawn see-through: the bar runs through the log and its tip
stays past the far side.*

## What is in here

| Path | What it is |
|---|---|
| `STUDENTS.md` | The student sheet: the six steps of the first two sessions, and how to draw each cut on a round log |
| `SETUP.md` | What to install before the first session: Rhino 8 and PRC, the course files, a test, a GitHub account per team |
| `AGENTS.md`, `CLAUDE.md` | The guide for AI assistants; `CLAUDE.md` is one line that imports it for Claude Code |
| `docs/agents-problems.md` | Common problems: what you see, why, and what to do. For students and teachers too |
| `docs/agents-checks.md`, `docs/agents-reference.md` | Details of the guide for AI assistants: what each check means, names and files |
| `docs/live_demo.md` | The live demo step by step, split over the two sessions |
| `docs/examples.md` | Eight example joints for the design script: what you draw, what the robot cuts, how they go together |
| `grasshopper/DW_Master.gh` | The script each team uses: one row per operation, program order, simulation, check, save |
| `grasshopper/DW_Robot_Operator.gh` | For the one person at the robot: loads a team file, checks tools and cell, shows the team's operations, runs it live over RWS or writes it as a RAPID file |
| `grasshopper/DW_Design.gh` | The design script, the first one a team uses: an assembly of log blocks, pushed onto the jig log by log |
| `grasshopper/DW_Joint_Blocks.gh` | Draws a saw cut, a pocket, a groove and a screw on two log blocks (native components only) |
| `grasshopper/DW_Design_SingleLog.gh` | The earlier one-log design script: point cloud → drill lines, slot, saw cuts |
| `rhino/DW_Start.3dm` | **Start file for a team:** ten **synthetic** logs, L21 – L30, with bark and name, the table, the jig (placeholders, on locked layers) and the layers to draw on |
| `rhino/DW_Template.3dm` | The empty cell: the `DW::` layers, the table and the jig. For the operator, and for drawing straight on the jig |
| `rhino/DW_Example.3dm` | Example log with one feature per layer |
| `rhino/practice_logs/` | The ten practice logs of the start file, one file each, placed in the template's jig: for the operator |
| `rhino/DW_Template_Assembly.3dm` | 20 more **synthetic** log blocks, L01 – L20, for `DW_Design.gh` |
| `rhino/DW_Example_Assembly.3dm` | Example for `DW_Design.gh`: three **synthetic** logs placed, with joints |
| `rhino/DW_Example_Joints.3dm` | The eight example joints on **synthetic** log blocks, and two spare logs for the joint blocks |
| `rhino/DW_Example_Design.3dm` | Example for `DW_Design_SingleLog.gh`: a **synthetic** test cloud on `DW::Scan` |
| `nc/example_pocket.nc` | Example 3-axis G-code (a pocket in the example log) |
| `tools/tool_set.json` | Course tools: cutter, spindle, chainsaw, feeds, speeds, TCPs, meshes (`tools/README.md`) |
| `scripts/tool_value.cs`, `scripts/tool_pull.cs`, `scripts/tool_lines.cs`, `scripts/tool_tcp.cs`, `scripts/tool_save.cs` | Source of the tool blocks: Tool Value, Pull Tool Set, Tool Lines, Spindle TCP and Chainsaw TCP, Save Tool Set (`tools/README.md`) |
| `scripts/safe_moves.cs`, `scripts/motion_check.cs`, `scripts/viewport_status.cs` | Source of the master's travel moves (Safe Moves), the tool clearance test (Motion Check) and the status in the viewport (Viewport Status, also 04 STATUS of `DW_Design.gh`) |
| `scripts/drawn_objects.cs`, `scripts/curve_check.cs`, `scripts/simulation_state.cs`, `scripts/marked_cuts.cs` | Source of what stands behind the master's status: every object fits its layer (Drawn Objects), every hole, pocket outline and contour can be cut (Curve Check), PRC's answer belongs to the program as it is now (Simulation State, also in the operator file), the marks on the cuts a line means (Marked Cuts) |
| `scripts/tool_check.cs`, `scripts/nc_reader.cs`, `scripts/cell_parts.cs`, `scripts/save_team_file.cs`, `scripts/pull_team_file.cs`, `scripts/team_cell.cs`, `scripts/team_operations.cs`, `scripts/run_latch.cs` | Source of the other C# components (tool check, NC import, the cell for the team file, team file save, pull and upload check, team file check, the team's drawn operations, the switch that ends a run by itself) |
| `exchange/` | Team programs as JSON, one file per team; what a file holds: `exchange/README.md` |
| `viewer/` | Team file viewer for the browser (three.js) |
| `jig/` | The log jig system (designed, not built yet): LJ1 with its Rhino model, DXFs and markers; in `jig/system/` LJ2, LJ2H and LJ3, six sheets with machine files for the Raptor X-SL and a ShopBot, the assembly guide and the hardware list. Start at `jig/README.md` |
| `docs/img/` | Pictures of the canvases, the example files and the simulation |
| `CHANGELOG.md` | What changed in each version |

## Not included

- No tool changer: the tool change is manual (the program stops with a message on the pendant).
- No linear track and no turntable: the robot base sits at the world origin. Set up your cell before cutting.
- Tool shapes and TCPs are placeholders until the tools are measured and saved in the tool set. The checks test
  stand-in shapes built from the tool set's sizes; a mesh set in the operator file is drawn, not tested. PRC tests the
  robot and the tool bodies against the cell; 11 TOOL CLEARANCE adds the collet nut and the wood, 08 SAW CHECK the
  chainsaw's sweep, and 11 DEPTH CHECK every cut's depth.
- Scanning and registration happen outside these scripts: `jig/LJ1_README.md` describes the markers and the fit, and
  the registered cloud goes onto `DW::Scan`. The jigs are designed, not built or tested.
- NC import is 3-axis only.

## Open questions

- Which IRB 6700 cell, base frame and track position does the seminar use? The table and jig in the Rhino files are
  placeholders until the cell is measured.
- Real TCP and load of the spindle and the chainsaw, the names of their calibrated tools on the controller, the bar
  length, the holder geometry and the kerf.
- Can the program switch the spindle and the chainsaw through a controller output, instead of stopping for the
  operator?
- Meshes or CAD files of both end effectors with their holders, to replace the stand-in tool shapes.
- How wide is the spindle housing? The checks test the spindle as a cylinder with the collet nut's radius
  (`cutter.nut_radius`), so a wider housing is not tested yet.
- Which cutters (diameter, length) are available for the Suhner spindle?
- Do the fixed limits of 11 TOOL CLEARANCE suit the cell, above all the winding of A4 and A6 (`!` beyond 90°, STOP
  beyond 180°) for the spindle's cable and hoses? And is 25 % the right highest override for a first live run?
- The robot table's hole pattern for the jig pins, and how the jig frame gets into the master (a work object or a
  frame input).

## Words used here

| Word | Meaning here |
|---|---|
| PRC | The Grasshopper plug-in that simulates the robot and writes its program (build 1.825 here, see [SETUP.md](SETUP.md)). |
| RAPID | ABB's robot language. Row 06 of the operator file writes the program as a RAPID file for the controller. |
| RWS | Robot Web Services, ABB's network link. Row 05 of the operator file runs the program live over it. |
| TCP | Tool centre point: the point and direction at the tool's tip that the robot moves along the paths. Each tool has its own, measured on the controller. |
| Work object | A frame on the controller that the program's targets refer to. |
| A1 to A6 | The robot's six axes, counted from the base. A4, A5 and A6 form the wrist. |
| Singularity | A pose where two axes line up, such as A4 and A6 when A5 is straight. Small moves then need very fast axis turns. |
| Winding | How far A4 or A6 turns from where it started in one tool block. The tool's cable and hoses wind up with it. |
| Override | The speed scale on the controller's pendant, in percent of the programmed speed. |
| FINE, z1 | ABB zones: with FINE the robot stops exactly on the target, with z1 it may round the corner within 1 mm. |
| Tool set | `tools/tool_set.json`: sizes, feeds, speeds, TCPs and loads of all course tools, in one file. |
| Team file | `exchange/<team>.json`: one team's program, with everything the operator needs to check it. |
| Stand-in shape | A simple solid (cylinder, box) that stands for a tool in the checks until the real tool is measured. |
| Valid | The master's result in 11 STATUS: `True` only without a STOP and once PRC has simulated the program. Only then can a team file be saved. |
| OK, !, STOP, BLOCKED | Status words: fine; look at it; the program stops here; the operator file keeps the robot off. |
| Live, Cell Ok | The operator file's gates: the tool check's Live (nothing BLOCKED, a measured tool set, tool loads filled in) and Cell Ok (the outer boxes of the team's cell match this one within 5 mm, a stock lies on `DW::Stock`). The live Run needs both; the RAPID file needs Cell Ok and the tool check's Ok. |
| Collet, collet nut | The clamp that holds the cutter in the spindle, and the nut that tightens it. The nut is wider than the cutter. |
| Stickout | How far the cutter sticks out of the collet. |
| Flute length | The cutting part of the cutter. Above it the shank does not cut. |
| Step down, stepover | How deep each pass goes, and how far the next pass moves sideways. |
| Chip load | How much each cutting edge takes per turn: feed ÷ (rpm × flutes). |
| Kerf | The width of wood a saw chain removes. |
| G-code, NC file | A CAM program for a CNC machine: G0 is a rapid move, G1 a straight cut, G2 and G3 are arcs. Row 09 reads 3-axis files. |
| Jig | The frame that holds the log in a known place for the scan and the robot. |
| Point cloud, registration | The scan as points. Registering moves them into the jig's frame. |
| ArUco marker | A printed square code that scan software finds, to locate the jig. |
| Block | A Rhino block instance. In `DW_Design.gh` each log is one. |
| Release | A fixed version of the repo, named like `v0.17.0`, on the repo's Releases page. The course uses one, so that everyone runs the same scripts. |

---

Shared for the IAAC MAA01 seminar Digital Woodcraft. PRC is made by Robots in Architecture.
