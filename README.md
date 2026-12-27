# Digital Woodcraft – robot scripts

Grasshopper scripts for the IAAC seminar **MAA01 2026/27 · Digital Woodcraft – Adaptive Fabrication for Irregular
Timber Streams** (faculty: Marielena Papandreou, Sheikh Rizvi Riaz). Version 0.16.7, see [CHANGELOG.md](CHANGELOG.md).

You draw your cuts on the wood in Rhino, one layer per kind of cut. The master script turns them into PRC robot
commands for the ABB IRB 6700. Every team sends its finished program through this repo to the one person at the robot.

| You are | Start with |
|---|---|
| A student | [SETUP.md](SETUP.md) before the first session, then [STUDENTS.md](STUDENTS.md): one page. Steps 1–3 are the first session, steps 4–5 (sharing) the second. |
| The operator at the robot | [Many laptops, one robot](#many-laptops-one-robot), then [Tool set](#tool-set-one-file-for-all-tools) and [IAAC tools](#iaac-tools--placeholders-until-measured) |
| A teacher | [Teaching with this repo](#teaching-with-this-repo): the first sessions, one live demo, a fixed version for the course |
| An AI assistant | [AGENTS.md](AGENTS.md), its guide to this repo |

The rest of this README explains how the scripts work and what they check. Words such as TCP, RAPID or kerf are
explained at the end, in [Words used here](#words-used-here).

![From the log on the jig to the robot, in six steps](docs/img/overview.png)

## How it fits together

1. **Hold the log.** A jig from `jig/` holds it: LJ1's V-cradles, or LJ2's lobed discs, which turn the log in 15°
   steps. Their ArUco markers and probe points are meant to give the scan, Rhino and the robot one shared coordinate
   system, the jig frame. Designed, not built yet; the scan is registered outside these scripts, and the master does
   not take the jig frame yet (see [Log jig](#log-jig-jig)).
2. **Design an assembly of logs** (optional, later in the course). `DW_Design.gh` keeps each scanned log as a Rhino block. You place the
   blocks, draw the joints between them in Rhino and push one log at a time onto the `DW::` layers, with its scan
   mesh on `DW::Stock`. It is a proposal made together with Claude, tested on synthetic logs so far, see
   [below](#dw_designgh--a-proposal).
3. **Geometry on the DW layers.** The interface between all parts: a line on `DW::Drill` is a hole, a closed curve on
   `DW::Pocket` is a pocket, a flat surface on `DW::Saw` is a chainsaw cut, and so on. Draw them by hand, or push them
   from any Grasshopper script.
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
label layer `DW::NC`), plus a G-code file from `nc/` if you want one. So designing needs no Grasshopper: draw plain
lines, curves and surfaces in Rhino and put each one on the layer of its operation. One person per team then opens the
master in Grasshopper, checks the result in row 11 and saves the team file in row 12.

- **Rhino only:** draw the geometry and put it on its layer; the master reads it from there.
- **Grasshopper:** write the same geometry onto the layers from your own definition. `DW_Design.gh` shows one way.
- **CAM:** a 3-axis G-code file in `nc/` comes in through row 09.

![The example log rhino/DW_Example.3dm: one feature per layer, each in its layer colour](docs/img/layers_example.png)

*`rhino/DW_Example.3dm`: one feature per layer, on the placeholder table and jig. The lines are drawn thicker here,
and the log is see-through so that the drill lines inside it show.*

| Layer | Colour (RGB) | Draw | Row |
|---|---|---|---|
| `DW::Stock` | brown 150,110,70 | The stock (log) as a closed solid or a mesh; several objects are fine | 02 |
| `DW::Table` | grey 140,140,140 | The robot table as solids or meshes (collision and saw check) | 10 |
| `DW::Jig` | dark grey 90,90,90 | Cradles, straps and clamps as solids or meshes (collision and saw check) | 10 |
| `DW::Drill` | red 214,39,40 | One line per hole, from the entry down to the bottom (the higher end is the entry) | 03 |
| `DW::Pocket` | orange 255,127,14 | Closed outlines on the stock surface | 04 |
| `DW::Contour` | purple 148,103,189 | Curves on the stock; the tool side is set in row 05 | 05 |
| `DW::Slot` | pink 227,119,194 | Slot centre lines (slot as wide as the cutter) | 06 |
| `DW::Slot_Inclined` | cyan 23,190,207 | Straight centre lines for tilted slots | 07 |
| `DW::Saw` | olive 188,189,34 | One flat surface per chainsaw cut (see row 08) | 08 |
| `DW::NC` | green 44,160,44 | Only a label in the example; NC files go into `nc/` | 09 |
| `DW::Scan` | teal 0,137,123 | Point clouds (mm, jig frame), one per log, read only by the design scripts | – |

Every operation has one colour, the same in three places: its Rhino layer, its input group in Grasshopper and its
path in the viewport. Keep the colours when you add layers of your own: a new operation gets a new colour in all three
places.

**Where things are.** The template and the example are drawn in robot coordinates: the robot base at the world origin,
the log along Y on the table, its far side toward +X. The master plans every robot move in these coordinates, so the
log and the features go where the template's table and jig are.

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
- Every curve must lie on the stock: at least one of its points at every eighth of its length, or for a drill line its
  entry, within 5 mm of the stock surface. A saw surface must cut into the stock. Anything else, a leftover at Z 0 for
  example, is left out and drawn magenta, and Valid reads `False` until you move or delete it. A curve that is kept
  but runs more than 5 mm off the stock somewhere is cut deeper or shallower than its layer says there: 11 REAL DEPTH
  draws it orange, as a warning (see 11 Depth check under [Notes per row](#notes-per-row)).
- Objects on a `DW::` layer that no row reads also make Valid read `False`: a typo in a layer name, a depth sublayer
  the rows cannot read (`depth 5mm`), or a line on `DW::Saw` (saw cuts are surfaces since version 0.11).
- A row with nothing to cut adds nothing to the program. Some of its components then turn orange (no data); that is
  expected. What counts is the list in 11 STATUS.

## Quick start for teams

Teams start with [STUDENTS.md](STUDENTS.md). This longer list, for later, adds the tool set, the strategy and the
program order. You need Rhino 8 with Grasshopper and PRC 1.825 (Robots in Architecture) with a licence:
[SETUP.md](SETUP.md) says how to install them and test the laptop. Git is not needed. For the upload in step 8 each
team needs a GitHub account that the repo owner has added as a collaborator.

1. Get the course version: on the repo's GitHub page open **Releases**, take the version your teacher names, download
   **Source code (zip)** and unpack it ([a fixed version for the course](#teaching-with-this-repo)).
2. Open `rhino/DW_Template.3dm` and save it under your team name (File → Save As). It holds the `DW::` layers and the
   cell: the robot table and the jig, placeholders until the real cell is measured. Then open
   `grasshopper/DW_Master.gh`.
3. Import the log file your teacher hands out (File → Import): the log lands on `DW::Stock` in the template's jig.
   Do not move it: the robot works in these coordinates. Draw your features on the `DW::` layers (table above).
   Every row picks up its own layer. `rhino/DW_Example.3dm` shows one feature per layer.
4. The rows read the course's tools from `tools/tool_set.json`: the cutter, the spindle, the chainsaw, their feeds and
   speeds (see [Tool set](#tool-set-one-file-for-all-tools)). Press **Pull tool set** in row 01 when the course
   announces new tool values. Set how the rows cut in **01 STRATEGY**: step down, stepover, feed.
5. Change the order of the rows in **10 PROGRAM ORDER** if you need another one.
6. **Valid** in 11 STATUS must read `True`. Every check writes one line there: OK (green), `!` (orange: look at it)
   or STOP (red). Top left in the Rhino viewport you see the first line, every `!` and STOP line and a count of the
   other OK lines. Valid reads `True` only without a STOP, and tags in the viewport show where a line applies.
   The checks: every target reachable, no collision, no saw cut that cannot run, no
   cut deeper than the cutter reaches, no curve left out, nothing unread, at least one cutting path, and the wrist and
   tool tests of 11 TOOL CLEARANCE ([What 11 CHECK tests](#what-11-check-tests)). Scrub the Simulation slider in
   10 ROBOT INPUT.
7. In **12 SHARE** type the team name your teacher gave you (such as `team01`) and press **Save team file**. This
   writes `exchange/<team>.json`, and only while Valid in 11 STATUS reads `True`. The script finds that folder from
   the .gh file, so keep `DW_Master.gh` in `grasshopper/`.
8. Upload it: on the repo's GitHub page open `exchange/`, then **Add file → Upload files**, drop your team file,
   keep Commit directly to the main branch (a new branch or a pull request is not read) and press Commit changes.
   Uploading needs write access: the repo owner adds each team's GitHub account as a collaborator.
   Then press **Check upload** in 12 SHARE: it says whether GitHub has exactly the file you saved.

## Teaching with this repo

What the students do is short: draw on the layers in Rhino, read Valid, save, upload. The master does the rest, and
the sections after this one explain how. They are for the operator at the robot and the teacher.

**Two sessions.** The first teaches steps 1–3 of [STUDENTS.md](STUDENTS.md): draw on the layers, read Valid, watch
the robot path in the simulation. The second, about 30 to 60 minutes, adds steps 4–5 and the push and pull between the
teams and the robot: save the team file, upload it, and the operator runs it. Leave `DW_Design.gh` and the NC import
(row 09) out until the teams have that path working: both are optional, and the master runs without them.

**Before the first session.** Send [SETUP.md](SETUP.md) a week ahead: every student installs Rhino 8 and PRC and
tests the laptop on the example, so the session does not start with installing. Hand out each team's log as a Rhino
file with the log on `DW::Stock`, already placed in the template's jig, and give each team its name: `team01`,
`team02` and so on. Collect one GitHub user name per team and add them as collaborators before the second session.

**One live demo**, with `rhino/DW_Example.3dm` and `DW_Master.gh`. In the first session: Valid reads `True`; a
pocket outline moved off the log makes it `False`, and undo makes it `True` again; a pocket drawn too deep stops it;
the robot path in the simulation. In the second: Save team file, the upload page without committing, the viewer. Step
by step, with what the room sees: [docs/live_demo.md](docs/live_demo.md). Nobody has run it in this order yet:
rehearse it once.

**A fixed version for the course.** main keeps changing; the course should not. Each version of the repo is also a
release on its GitHub page (Releases, for example `v0.16.7`).
- Before the first session, name one release. Students and the operator download that one (Source code, zip), so
  every laptop and the robot run the same scripts.
- Uploads, **Pull tool set** and **Pull from GitHub** still go through main, whatever version was downloaded: the
  measured tool set and the team files reach everyone. So during the course change the tool set's values, not its
  format.
- A fix during the course becomes a new release: announce it, and everyone downloads it again.

## Working with an AI assistant

You may point an AI assistant (Claude, ChatGPT, Copilot, Cursor and others) at this repo. [`AGENTS.md`](AGENTS.md) is
its guide: it asks who you are, keeps a student to the five steps of [STUDENTS.md](STUDENTS.md) and says what an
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
Lines), the NC reader, the travel moves (Safe Moves Spindle and Safe Moves Chainsaw), the tool clearance test
(Motion Check), the status list (Viewport Status), the team file save (Cell Parts, Save Team File) and the upload
check. The operator has the team
file pull, the same tool blocks with Spindle TCP, Chainsaw TCP and Save Tool Set, the tool check and the team file
check (Cell Parts, Team Cell, Team Operations). None of them has more than five inputs or outputs. Everything else is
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
  (the farthest point of its shape from the TCP) + the safe height. Up there no part of the tool can touch the stock
  or the jig, whichever way it points. Between two paths that point different ways the tool goes straight up to the
  travel height, across, turns on the spot above the next path and goes straight down into it. Each tool block starts
  with a joint move (PTP) from home to its travel height above its first path, already turned that way (arm in front,
  elbow up, wrist not flipped: posture 000), and ends straight up before it goes home. The straight travel moves run
  at the approach speed, the joint move from home at 250 mm/s like the moves home. In the example the spindle travels
  at 1,333 mm (980 + 303 + 50) and the chainsaw at 1,815 mm (980 + 785 + 50); the Status line of each Safe Moves
  block shows its sum. PRC notes "Speed limit ×2" under the spindle's travel moves: the two turns on the spot have no
  length, so their programmed speed is more than the wrist axes can do, and the robot turns at the axes' top speed.
  The override scales these turns like every other move.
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
- The safe plane is flat. A log that rises above it, or a jig higher than the stock, needs a larger safe height.

![Spindle milling the example pocket, with the safe plane drawn as a blue-grey frame above the log](docs/img/sim_spindle.png)

![10 PROGRAM ORDER, SAFE MOVES and TRAVEL MOVES](docs/img/row10_safe_moves.png)

## What 11 CHECK tests

Row 11 checks the program in four ways. **11 CHECK** counts what makes it fail. **11 DEPTH CHECK** and **11 REAL
DEPTH** test every cut against the cutter. **11 TOOL CLEARANCE** goes through PRC's simulation pose by pose (about
every 10 mm of the tool tip, with poses added where the tool turns) and tests what PRC does not: the wrist, and the
tools against the table, the jig and the wood. **11 STATUS** lists one line per check in a panel: OK in green,
`!` in orange (look at it; it does not block), STOP in red. Top left in the Rhino viewport stand the first line, every
`!` and STOP line, and one green line that counts the other OK lines. Valid reads `True` only without a STOP, and only
then can 12 SHARE save. A block that feeds this list and is switched off (locked) or in error writes no line of its
own, so the status adds one for it: `STOP <name> failed or is switched off: <reason>`. Blocks further back are not
covered: never switch a block off to make Valid read `True`. Tags in the viewport mark where a line applies;
right-click 11 STATUS > Preview hides them.

![11 TOOL CLEARANCE and 11 STATUS](docs/img/row11_status.png)

| Line in 11 STATUS (shortened) | `!` when | STOP when |
|---|---|---|
| Cutting paths | – | there is none |
| Curves not on the stock, left out (magenta) | – | one or more |
| Curves cut deeper or shallower than their layer says, more than 5 mm off the stock (orange, 11 REAL DEPTH) | one or more | – |
| Saw cuts that cannot run (08 SAW CHECK) | – | one or more |
| Cuts deeper than the cutter reaches (11 DEPTH CHECK) | – | one or more |
| Objects on unknown DW layers, with unreadable depth names or saw lines | – | one or more |
| Robot positions colliding; robot positions out of reach (PRC) | – | one or more |
| Robot positions near a singularity (PRC) | one or more | – |
| NC file (09 NC READER, only when one is picked) | moves faster than the master's feed: capped and counted | a rapid move (G0) ends below the NC zero or passes through the log; no cutter feed in the tool set |
| Wrist A5 | closer than 20° to straight | closer than 10° |
| A4 or A6 near its end stop | – | within 5° |
| Wrist winding: A4 or A6 within a tool block | beyond 90° | beyond 180° |
| No tool touches the table or the jig | – | any part of a tool touches them: cutter or bar, collet nut, spindle body, saw motor or holder |
| The stock mesh is not closed | it has holes (a scan): the two wood tests below may miss cuts | – |
| Only the cutter and the bar go into the wood | – | the rest of a tool comes closer than 10 mm |
| The cutter reaches every cut from its own side | – | the tool axis would pass more than 5 mm of wood beyond its cut |
| Safe Moves Spindle, Safe Moves Chainsaw | – | a path it cannot read, or an input missing |
| Motion check | – | it cannot read PRC's simulation |
| *name* failed or is switched off | – | a block that feeds the status is locked or in error |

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
| `SameAngle` | 1° | Paths that point the same way within it cross on the safe plane. A turn of 1° moves the farthest point of the chainsaw about 14 mm (785 mm × tan 1°), well inside the safe height. |
| depth + 10 mm ≤ stickout | 10 mm | Room for the collet nut above the deepest cut. |
| milled depth ≤ flute − 2 mm | 2 mm | The flutes run out toward the shank and do not cut cleanly there. |
| on the stock, real depth | 5 mm | Curves pushed from a scan sit 1 to 2 mm off the surface; a curve at Z 0 is far beyond it. |

## Limits of the checks

The checks make mistakes in the drawing and the program visible before anyone stands at the robot. They are not a
safety system, and they see only what is in the files:

- **The cell as drawn.** PRC and 11 TOOL CLEARANCE test the robot and simple stand-in shapes of the tools against the
  stock, table and jig in the Rhino file: the spindle as a cylinder with the collet nut's radius, the chainsaw as a box
  for its motor and holder that starts 40 mm in front of the flange (the first 40 mm are not tested). A wider spindle
  housing, cables, hoses, straps, clamps or anything else not in the file is not tested.
- **No margin to the table and the jig.** 11 TOOL CLEARANCE keeps the tools 10 mm from the wood, but at the table and
  the jig only touching is a STOP: a tool that passes them 1 mm away is not flagged.
- **The real log.** Nothing checks that the log on the table sits where the model says. The operator looks before
  every run; the jigs meant to fix this are designed, not built.
- **Team files are trusted.** The operator file runs PRC's simulation and the tool check again in its own cell, but
  takes the depth, wrist, wood and saw checks from the team file. Nothing proves that the team's master was unchanged.
- **Placeholder tools.** Until the tools are measured, their sizes and TCPs are placeholders and their loads 0.001 kg.
  The operator file shows a `!` for both and keeps the live Run off until the tool set reads `measured` and the loads
  are filled in. The simulation and the RAPID file still work with placeholders, and `measured` only says that values
  were typed and saved, not that they are right: the operator's steps before the first run decide.
- **The chainsaw.** 08 SAW CHECK tests the bar's sweep against the table and the jig, wood before the surface, the
  bar's reach and the bar tip in the wood. Kickback itself, the chain brake and a log that moves during the cut are
  not checked.
- **Between the tested poses.** The tool shapes are tested so that no point of a tool moves more than 10 mm between
  two tests (`Step`). The wrist (A5, the winding, the end stops) is read only at PRC's own poses, which are few in a
  turn on the spot: 8 in the example's 30° turn.
- **Pockets narrower than the cutter.** A pocket outline whose middle lies closer to its edge than the cutter radius,
  a slit narrower than the cutter for example, gets no path and no message. Compare the pocket paths in the viewport
  with your outlines before you save.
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
you drew it. A level line has no higher end: tilt it a little. The drill goes down one step down per peck and comes
back above the hole after every peck, to clear the chips.

**05 Contour – tool side.** On a closed curve "Outside" and "Inside" mean what they say, whichever way the curve was
drawn. On an open curve "Outside" is the right-hand side of the drawing direction, seen from above, and "Inside" the
left: flip the curve (Rhino `Flip`) to change sides. "On the line" runs the cutter centre on the curve.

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
  before the surface (toward the robot), the bar is too short for the width of the log, or the bar tip would touch the
  wood. A deep cut between two cradles pinches the bar: that is only a warning, saw in the overhang where you can.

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
- Warnings in Info: G18/G19 arcs are cut as straight lines; canned cycles (G73–G89) are skipped until G80 or the next
  G0–G3; G28/G30/G53 moves are skipped; G10/G92 offsets and G41/G42 cutter compensation are ignored; a program that
  starts in G91 starts at the NC zero. Without an F before the first cut it uses 5 mm/s. If the saved file path does
  not exist (a file picked on another computer), it looks for the same file name in the repo's `nc/`.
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
contour or slot is its layer's depth plus how far its point farthest from the stock lies off the surface; above the
surface or below it, both count as deeper. A cut that is too deep turns red. **11 REAL DEPTH** draws a curve orange
where it runs more than 5 mm off the stock: a warning, because there the cut is deeper or shallower than its layer
says. The panel under the check says what the cuts need, for example `cuts need stickout 94.6 mm, flute 22 mm`: the
team file carries this line to the robot operator's Tool check. 11 DEPTH CHECK does not read the NC path (09); 11 TOOL
CLEARANCE tests the cutter there, pose by pose.

**12 Share** writes the team file only while Valid in 11 STATUS reads `True`. Besides the program it carries the tool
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
  into the file (status `measured`); upload it to GitHub, and the teams pull it. It refuses when no TCP is typed
  and no mesh set, so `measured` stands only for values really set, and it keeps the old file when the file is locked
  or read-only.
- **Operator, 03 TOOL CHECK:** compares the team file's tools with the cell's, and names the cutter to mount. A line
  starting with **BLOCKED** keeps Run (row 05) and the RAPID file (row 06) off: another cutter diameter or cutter end,
  too little stickout or flute for the team's cuts, a larger collet nut than the team planned with, other tool numbers,
  a shorter chainsaw bar or cutting length, a TCP more than 20 mm off, or a feed or speed faster than the cell's tool
  set allows (cutter feed and plunge, chainsaw feed and retract, approach). Mount the cutter the team planned with, or
  let the team plan again with the cell's tool set. A line starting with `!` needs a look but blocks neither the
  simulation nor the RAPID file: a TCP 0.5 to 20 mm off (the simulation in this cell uses the cell's TCP, so Valid
  decides), another kerf, a longer bar, a
  slower feed or speed, another spindle rpm (the program's first stop asks for the team's), placeholder values, row 04
  holding only comments (no tool loads yet, see [Many laptops](#many-laptops-one-robot)), or a team file saved before
  0.14. A team file saved before 0.16 names no approach speed: the check says so and does not compare it. The check's
  second output, **Live**, is True only without a BLOCKED line, with the tool set reading `measured` and the loads in
  row 04 filled in: the live Run (row 05) needs Live, while the simulation and the RAPID file need only Ok, because a
  RAPID file is run from the pendant at a low override.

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

- **Teams:** download the course version → work in `DW_Master.gh` → Save in row 12 → upload the team file → Check upload in
  row 12 (Quick start, step 8).
- **Operator, in Grasshopper:** download the course version once → open the cell's Rhino file, with the real table and jig and
  the log on `DW::Stock` → open `DW_Robot_Operator.gh` → type the team's name in 01, as the team typed it in the
  master, and press **Pull from GitHub**.
  - Pull fetches `exchange/<team>.json` from the newest version of the repo on GitHub into your `exchange/` folder.
    It needs no git, no GitHub Desktop and no login, as the repo is public. If the copy already there differs, it is
    first copied to `exchange/_kept/`, so nothing is lost; if the copy here is locked or read-only, Pull says so and
    leaves it as it is. A full path in the Team panel opens a team file from elsewhere, e.g. a USB stick; quotes
    around it, as Windows' Copy as path adds them, are fine. With a git clone, GitHub Desktop then lists the pulled
    file as changed; it is the version from GitHub, so discard that change before you pull the repo.
  - **03 TOOL CHECK** compares the team's tools with the cell's tool set (row 02) and names the cutter to mount; a
    line starting with BLOCKED keeps the robot off, and its output Live also needs a measured tool set and the loads
    of row 04 (see [Tool set](#tool-set-one-file-for-all-tools)).
    In **03 TEAM FILE CHECK**, Team Cell lists the file's time on this computer (when it was unpacked or pulled, not
    when the team saved it), the number of moves, the program time in this cell and the team's strategy. A line
    starting with `!` needs a look, for example another PRC build. **Cell Ok** below it is the same script without
    the RAPID moves (Team Cell reads those, so one block would be a cycle). It keeps Run (row 05) and the RAPID file
    (row 06) off until the team's stock, table and jig match this cell within 5 mm, a stock lies on `DW::Stock` and
    every object in the file was read; its caption reads `Cell Ok: True` or `Cell Ok: False`. A team file saved
    before 0.11 carries no cell and stays blocked: let the team save it again. The team's cell is drawn in orange
    over yours, and Team Operations draws its operations in their layer colours, each layer with its name above it.
    **03 SHOW INPUT** lists the operations: untick one to hide it.
    The check follows the file: after a new Pull it updates by itself.
  - Mount the cutter the tool check names, check 04 against the controller, and Valid must read `True`. Scrub the
    simulation.

  What the operator file checks again in this cell, and what it takes from the team file:

  | Checked again in this cell | Taken from the team file |
  |---|---|
  | Reach and collisions: PRC simulates the program with this cell's tools against this cell's stock, table and jig (Valid, rows 05 and 06) | The depth checks: 11 DEPTH CHECK and 11 REAL DEPTH |
  | The tools: cutter, stickout and flute against what the cuts need, collet nut, tool numbers, TCPs, chainsaw, feeds and speeds (03 TOOL CHECK) | The wrist and wood tests of 11 TOOL CLEARANCE |
  | The cell: the team's stock, table and jig against this cell's, to 5 mm (03 TEAM FILE CHECK) | The saw checks of 08 SAW CHECK, and what the cuts need from the cutter |

  Only a master whose Valid in 11 STATUS reads `True` saves a team file. Nothing in the team file proves that the team
  used an unchanged master, so the right column is trusted, not checked again ([Limits of the
  checks](#limits-of-the-checks)).
- **Operator, before the first run:**
  1. Measure both TCPs with the spike method and type them into the TCP panels in 02 (see [IAAC
     tools](#iaac-tools--placeholders-until-measured)). Press Save tool set and upload `tools/tool_set.json`
     (`tools/README.md`).
  2. Fill in the tool loads in **04 CONTROLLER TOOLS**: once the names of the controller's calibrated tools are known,
     remove the `!` in front of the two lines. While every line there starts with `!`, the robot moves the tools as if
     they weighed 0.001 kg, and the tool check (03) shows a `!` line. Until both steps are done, the tool check's Live
     stays False and the live Run (row 05) stays off; the simulation and the RAPID file work before that.
- **Operator, at the robot, every run:**
  1. Check that the log sits on the jig as drawn, the straps are tight and nothing lies in the path of the chainsaw.
  2. Start at a low override with the hand on the enabling device. The Override slider in 05 ROBOT INPUT scales every
     programmed speed of the live run: it starts at 10 % and goes up to 25 %. A higher limit is the operator's decision
     after a dry run. Watch the first approach above the wood before you raise the speed.
  3. The program stops with a message on the pendant: set the spindle to the rpm it names, start it and press Start.
     At the tool change it stops again: spindle off, mount the chainsaw, start it, press Start. At the end it asks you
     to switch the tool off.
  4. **05 live over RWS:** set Run to True. The panel *Run allowed* shows `1` only while all four are open: the Run
     toggle, the tool check's Live, Cell Ok and the program's Valid (row 06's core); otherwise the robot gets no
     program. Set Run back to False after the run: a new Pull does not reset it. Never save the file with Run on. The
     robot's IP, user and password go into the core's settings (double-click the core); never save the file with the
     password.
  5. **06 RAPID file**, for a cell without RWS: double-click the core in 06, set Save File = True and pick a folder.
     The program reaches the file only while the tool check's Ok and Cell Ok are True; a placeholder tool set does not
     block it.
     PRC writes a `.mod` file. RobotWare 7.1 and later load modules as `.modx` in UTF-8: open the file in RobotStudio
     and save it (it converts the file), or save it as UTF-8 without BOM under the name `.modx` (RAPID overview, RW 7,
     section Modules). Both cores get the same program, so their times must match. The Override slider does not
     reach this file: set the speed on the pendant.
- Never upload passwords or robot logins. PRC stores the core settings (robot IP, save folder) inside the .gh file,
  so do not upload the .gh files after changing them locally.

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

## DW_Design.gh – a proposal

**An idea, not a fixed part of the seminar:** a proposal made together with Claude (an AI assistant), to show how
scanned logs could become an assembly and then robot cuts. Use it, change it or leave it out: the master does not
depend on it. Not for the first sessions ([Teaching with this repo](#teaching-with-this-repo)).

You place your logs as blocks in an assembly, draw the joints between them on the `ASM::` layers, and push **one log
at a time** onto the `DW::` layers, where `DW_Master.gh` reads it exactly as before. Every log is reduced once to a
block; designing never reads a point cloud, but the fine scan travels with every placed copy.

To try it out, open `rhino/DW_Playground.3dm`: ten test logs, L21 to L30, lie in the assembly already, as a log yard.
Each lies on a layer of its own, so the layer's light bulb takes a log out of the assembly and back in.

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

1. Open `rhino/DW_Example_Assembly.3dm`, then `grasshopper/DW_Design.gh`. For your own assembly start from
   `rhino/DW_Template_Assembly.3dm` and save it under your team name. To play first, open `rhino/DW_Playground.3dm`
   and save it under another name: its ten logs L21 … L30 are placed already.
2. **Place logs.** Set the layer `ASM::Logs` current, `Insert` a block (L01 … L20) and move and turn it with `Move`,
   `Rotate`, `Rotate3D` or the Gumball. **Never scale or mirror a log**: 04 lists it and refuses to push it. A log
   may also lie on a sublayer of `ASM::Logs`, as in the playground (`ASM::Logs::L21` …). **A log that is off is not
   in the assembly:** switch its layer off with the light bulb, or `Hide` the block, and 03 no longer lists it, it
   takes no joints and it cannot be pushed. Switch it on again and it is back. A joint that carries its log's name
   waits for it; an unnamed curve goes to the nearest log that is on (see [Limits](#limits)).
3. **Draw the joints** on the placed logs:

   | Joint | Draw | Layer | Becomes |
   |---|---|---|---|
   | screw, bolt | a line along its axis, through all the logs it holds | `ASM::Drill` | a pilot hole in each log |
   | lap, mortise | a closed flat outline at the wood's highest point | `ASM::Pocket::depth 30` | a pocket that deep |
   | groove | its centre line on the log | `ASM::Slot::depth 20` | a slot that deep |
   | angled cut | a flat surface facing the waste, **named after its log** (L03) | `ASM::Saw` | a chainsaw cut |

   Add sublayers for other depths, for example `ASM::Pocket::depth 15`. A curve belongs to the placed log nearest
   to its middle (within 30 mm, set in *04 CURVE INPUT*); a drill line goes into every log it passes. Give an object
   a log's name (Properties, Name) to decide yourself. A saw surface without a name is not pushed.
4. **Choose the log to cut** in *00 INPUT*, at the top left of the canvas: type its name into *Active log* (L01).
   The group *04 OPERATION -> LOG* shows which log each drill line, curve and saw surface goes to. *04 STATUS* writes
   its status top left in every viewport (the first line, every STOP and `!` line, and a count of any other OK
   lines): a STOP line (red) holds the push, a `!` line (orange) warns, a tag marks the drill line or curve a line is
   about, and the OK line (green) says what goes out.
5. In the same group type your team name and press **Push the active log to the DW layers**; it works only while no
   line says STOP. Then in `DW_Master.gh`: **F5**, check that Valid in 11 STATUS reads `True`, and type team and log
   into **12 SHARE**, for example `Team A L01`: one team file per log.
6. **Next log:** change *Active log* and push again. A push replaces everything the last one wrote, the scan on
   `DW::Stock` too.

### What the push does

- **Frames.** Each log keeps the frame it was scanned in on the jig (the log frame, log along X). Its block instance
  in the assembly says where it stands; 04 takes the joints back through the inverse of that placement and then onto
  the jig. Measured: drawn and pushed geometry agree to better than 0.000001 mm, wherever the log stands.
- **Clamping**, chosen in *04 CLAMPING INPUT*. *placeholder position on the jig*: the log lies where the template's
  jig holds it. *three probed points*: type the three reference points as touched with the spike at the robot (robot
  frame, one `x,y,z` per line); the log is fitted onto them, and the push only works when they agree with the block's
  reference points within 5 mm.
- **What lands where.** Pilot holes on `DW::Drill`; pocket and slot curves exactly as drawn on their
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
  keep `DW_Design.gh` in `grasshopper/`. A line too steep for 10 mm of pilot hole is left out; 04 STATUS counts it
  and tags it.
- **Checks before the push**, one STOP line each in *04 STATUS*: the active log is a block of this file, is placed
  exactly once (a log that is off does not count), is not scaled or mirrored, its clamping fits, its fine scan was
  found, it has something to push, and each of its curves lies on the scan as the master tests it: at least one
  point at every eighth of the curve's length within 5 mm, or the master would leave the curve out and stop
  (04 STATUS tags such a curve). The master's own rules still apply: a pocket outline must be flat. A block that
  feeds 04 STATUS and is switched off or in error adds its own STOP line.
- It uses Rhino 8's **Content Cache** (name `dw_design`): a new push replaces the objects of the last one and leaves
  everything else on those layers alone. Rhino must be idle: if a command runs, press Esc and push again.

### Adding logs to the library (teachers)

1. Put each cloud on `DW::Scan`, registered in the jig frame (log along +X, resting on the cradles), and name it after
   the tag on the log: L21, L22 … Log names have no spaces and none of `* ? #`.
2. In `DW_Design.gh` select the 01 groups and enable them (**Ctrl+E**; they are disabled so the file costs nothing
   for students). Set *Source of the clouds* in *01 SOURCE INPUT* to *scan*.
3. Press **Store the logs as blocks** at the end of row 01. Each centre line runs from the thick end of the log to
   the thin end, however the cloud lies. The rings stand where the log is whole: at least 10 mm inside the sawn
   ends, and further in where an end is tilted or stepped (*01 SAWN ENDS*). Each log becomes three blocks: `L21`
   (curves, reference points, User Text `id`, `length_mm`, `diameter_max_mm`, `diameter_min_mm`, `volume_m3`,
   `source`) with `L21 scan` (the cloud) and `L21 mesh` (the fine mesh) inside, on hidden layers. A log is stored
   once; to redo one, delete its three blocks first.
4. Disable the 01 groups again (**Ctrl+D**), then delete the clouds on `DW::Scan`: they live on in the blocks.
5. Mark the three reference points on the log right after the scan (two on the top line, one 45° round the log),
   so they can be probed at the robot.

### Limits

- **Synthetic logs only so far:** L01 – L20 and the playground's L21 – L30 are generated test logs, not scans (User
  Text `source = synthetic`). L21 – L30 are made to behave more like a scan: bark with furrows, sawn branch stubs,
  oval and slightly bent, sawn ends with checks.
- Grasshopper's query does not notice a layer's light bulb by itself. A Geometry Pipeline beside it in
  *03 PLACED LOGS* makes it look again; its wire carries no data and shows orange. *Count hidden logs* in the same
  group (`False`) decides whether a log that is off still counts.
- **An unnamed curve belongs to the nearest log that is on.** Switch a log off, and an unnamed curve drawn on it can
  go to a log that touches it there and be pushed with that log; the OK line then counts one curve more. A joint
  that carries its log's name (Properties, Name) stays with its log. So name the joints where logs touch before you
  switch logs off, and read *04 OPERATION -> LOG* before you push.
- A master that was open in another Grasshopper tab during the push can miss a cut of a kind its layer did not hold
  before, the first saw surface for example. So press **F5** in the master after every push, as step 5 says.
- A real scan with a million points makes big files: every log block carries its cloud.
- Joints are mapped onto the master's operations one to one; nothing checks whether two logs really fit.
- The reference points are computed, not picked; the probed clamping has not met a real log yet.
- The jig frame is a placeholder until the cell is measured.
- Native Rhino 8 components and no plugins; the only script components are two *Tool Value* blocks and the
  *Viewport Status* block, the same as in the master (C#, `scripts/tool_value.cs`, `scripts/viewport_status.cs`).
  Tested in Rhino 8.

The earlier single-log proposal is kept as `grasshopper/DW_Design_SingleLog.gh` with `rhino/DW_Example_Design.3dm`;
[this picture](docs/img/design_cloud_to_cuts.png) shows what it does. Its log can land the other way round on the
jig from one push to the next: in one of twelve test pushes a saw cut of the example then failed the master's saw
check (the bar tip ends in the wood). The master stops such a program; push again.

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
- **CNC:** six sheets of 21 mm birch plywood and one Ø8 end mill: G-code for the CNC-STEP Raptor X-SL and the same
  programs for a ShopBot, in `jig/system/nesting/`. LJ1 alone can still be cut from its two sheets in `jig/DXF/`.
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
- **Tool 1, spindle:** IAAC Small Spindle, Suhner UAL 23-RF, 1.8 kW, 2,500–23,500 rpm, collets 3–12 mm (so the
  tool set accepts cutters from 3 to 12 mm). TCP placeholder: 300 mm along the flange axis; cutter placeholder: ball
  nose 10 mm, 40 mm flutes, 100 mm stickout.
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
  once their names are known. Until then both lines start with `!` and the tool check shows a `!` line: fill them in
  before the first run.

![Chainsaw in its cut](docs/img/sim_chainsaw.png)

*The chainsaw in its cut, with the log and the saw surface drawn see-through: the bar runs through the log and its tip
stays past the far side.*

## What is in here

| Path | What it is |
|---|---|
| `STUDENTS.md` | The student sheet: the five steps of the first sessions, on one page |
| `SETUP.md` | What to install before the first session: Rhino 8 and PRC, the course files, a test, a GitHub account per team |
| `AGENTS.md`, `CLAUDE.md` | The guide for AI assistants; `CLAUDE.md` is one line that imports it for Claude Code |
| `docs/agents-checks.md`, `docs/agents-reference.md`, `docs/agents-problems.md` | The guide's details: what each check means, names and files, common problems |
| `docs/live_demo.md` | The live demo step by step, split over the two sessions |
| `docs/examples.md` | Eight example joints for the design script: what you draw, what the robot cuts, how they go together |
| `grasshopper/DW_Master.gh` | The script each team uses: one row per operation, program order, simulation, check, save |
| `grasshopper/DW_Robot_Operator.gh` | For the one person at the robot: loads a team file, checks tools and cell, shows the team's operations, runs it live over RWS or writes it as a RAPID file |
| `grasshopper/DW_Design.gh` | Optional design script (a proposal): an assembly of log blocks, pushed log by log |
| `grasshopper/DW_Joint_Blocks.gh` | Draws a saw cut, a pocket, a groove and a screw on two log blocks (native components only) |
| `grasshopper/DW_Design_SingleLog.gh` | The earlier one-log design script: point cloud → drill lines, slot, saw cuts |
| `rhino/DW_Template.3dm` | Start file for a team: the `DW::` layers, the robot table and the jig (placeholders) |
| `rhino/DW_Example.3dm` | Example log with one feature per layer |
| `rhino/DW_Template_Assembly.3dm` | Start file for `DW_Design.gh`: 20 **synthetic** log blocks, `ASM::` layers |
| `rhino/DW_Example_Assembly.3dm` | Example for `DW_Design.gh`: three **synthetic** logs placed, with joints |
| `rhino/DW_Playground.3dm` | Playground for `DW_Design.gh`: ten more realistic **synthetic** logs, L21 – L30, placed as a log yard, each on its own sublayer of `ASM::Logs` |
| `rhino/DW_Example_Joints.3dm` | The eight example joints on **synthetic** log blocks, and two spare logs for the joint blocks |
| `rhino/DW_Example_Design.3dm` | Example for `DW_Design_SingleLog.gh`: a **synthetic** test cloud on `DW::Scan` |
| `nc/example_pocket.nc` | Example 3-axis G-code (a pocket in the example log) |
| `tools/tool_set.json` | Course tools: cutter, spindle, chainsaw, feeds, speeds, TCPs, meshes (`tools/README.md`) |
| `scripts/tool_value.cs`, `scripts/tool_pull.cs`, `scripts/tool_lines.cs`, `scripts/tool_tcp.cs`, `scripts/tool_save.cs` | Source of the tool blocks: Tool Value, Pull Tool Set, Tool Lines, Spindle TCP and Chainsaw TCP, Save Tool Set (`tools/README.md`) |
| `scripts/safe_moves.cs`, `scripts/motion_check.cs`, `scripts/viewport_status.cs` | Source of the master's travel moves (Safe Moves), the tool clearance test (Motion Check) and the status in the viewport (Viewport Status, also 04 STATUS of `DW_Design.gh`) |
| `scripts/tool_check.cs`, `scripts/nc_reader.cs`, `scripts/cell_parts.cs`, `scripts/save_team_file.cs`, `scripts/pull_team_file.cs`, `scripts/team_cell.cs`, `scripts/team_operations.cs` | Source of the other C# components (tool check, NC import, the cell for the team file, team file save, pull and upload check, team file check, the team's drawn operations) |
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
| Valid | The master's result in 11 STATUS: `True` only without a STOP. Only then can a team file be saved. |
| OK, !, STOP, BLOCKED | Status words: fine; look at it; the program stops here; the operator file keeps the robot off. |
| Live, Cell Ok | The operator file's gates: the tool check's Live (nothing BLOCKED, a measured tool set, tool loads filled in) and Cell Ok (the team's cell matches this one within 5 mm, a stock lies on `DW::Stock`). The live Run needs both; the RAPID file needs Cell Ok and the tool check's Ok. |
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
| Release | A fixed version of the repo, named like `v0.16.7`, on the repo's Releases page. The course uses one, so that everyone runs the same scripts. |

---

Shared for the IAAC MAA01 seminar Digital Woodcraft. PRC is made by Robots in Architecture.
