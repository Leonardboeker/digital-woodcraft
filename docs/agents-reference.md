# Guide for AI assistants: reference

This file belongs to [AGENTS.md](../AGENTS.md), the guide for AI assistants in this repo. Read that first: its
section 2 holds the safety rules, and they hold for everything here. Names are written as there: code font for a
file, a layer, a key, a command or a message, italics for a name on a Grasshopper canvas, bold for a button. This file
describes **version 0.17.0**.

- [The scripts](#the-scripts): `DW_Design.gh`, `DW_Master.gh`, `DW_Robot_Operator.gh` and the viewer, row by row.
- [Inputs: start values and ranges](#inputs-start-values-and-ranges): every input a team sets.
- [The design script and its `ASM::` layers](#the-design-script-and-its-asm-layers): what to draw, and the steps.
- [Joints](#joints): the example that exists.
- [MCP servers for a live Rhino](#mcp-servers-for-a-live-rhino): three projects, and how to install each.
- [Glossary](#glossary): the words this guide uses on top of the README's.

## The scripts

### `DW_Design.gh`

*00 START HERE* at the top left, then four blocks, one row each, read top to bottom. Blue groups hold what a team
sets, in Rhino or on the canvas. Grey groups are the steps. Red groups write into the Rhino file. Yellow groups only
preview.

A student needs very little of it: place and draw in Rhino, type the log and the team name into *00 INPUT* and press
its button. The three blue groups of block 04 hold the clamping, the assignment distance and the pilot hole depth,
each with a start value. Everything else runs by itself and stays as it is.

| Block | What it does | A team |
|---|---|---|
| 00 START HERE | *00 INPUT*: the log to cut next, the team name and the push | types two names, presses one button ([inputs](#inputs-start-values-and-ranges)) |
| 01 REDUCE | Teachers only, switched off in the file. Turns each scan on `DW::Scan` into a log block | leaves it off |
| 02 LIBRARY | Lists the log blocks of the file in *02 TABLE*: length, diameters, volume and source | reads |
| 03 FREE BLOCK | Reads what was placed and drawn in Rhino: *03 PLACED LOGS* (log blocks on `ASM::Logs` and its sublayers; a log that is off is left out), *03 DRILL LINES AND SAW SURFACES*, *03 POCKETS AND SLOTS* | draws in Rhino; nothing to wire |
| 04 TO THE LAYERS | Takes the active log and its joints onto the jig, checks them and pushes them | may set its three blue groups ([inputs](#inputs-start-values-and-ranges)) |

What a push does:

- It takes the joints of **one** log, the active log, back into that log's own frame and onto the jig.
- It writes:
  - pilot holes on `DW::Drill`;
  - pocket and slot curves, laid on the bark, on their `DW::Pocket::depth …` and `DW::Slot::depth …` layers;
  - saw surfaces on `DW::Saw`;
  - the log's fine scan mesh on `DW::Stock`;
  - a copy of the log block on `ASM::Jig`.
- A new push replaces everything the last one wrote, the stock too. So: one log, one check, one team file, then the
  next log.
- It leaves alone what a team drew by hand on the `DW::` layers. That stays for the next log too, so delete it when
  its log is done.
- It goes ahead only while *04 STATUS* shows no STOP line. That needs all of this:
  - the active log is a log block of this file;
  - it is placed exactly once, and a log that is off (its layer's light bulb, or hidden) does not count;
  - it is not scaled or mirrored;
  - its clamping fits;
  - its fine scan was found;
  - it has something to push;
  - none of its curves lies beside it, seen from above the log;
  - no block that feeds *04 STATUS* is switched off or in error.
- Rhino must be idle: if a command runs, press Esc and push again.

### `DW_Master.gh`

One row per operation, read from left to right. Every operation has one colour: its Rhino layer, its input group
and its path in the viewport all have it. The stock's group is brown. The input groups that belong to no operation
(rows 01, 10, 11 and 12) are blue. The steps are grey.

| Row | Title on the canvas | Reads | What it does |
|---|---|---|---|
| 01 | 01 TOOL SET + STRATEGY | `tools/tool_set.json` | **Pull tool set** fetches the newest tool set; *01 STRATEGY* sets how the rows cut |
| 02 | 02 STOCK + SAFE PLANE | `DW::Stock` | The log, the safe plane above it, and which way the spindle is turned about its own axis (*02 SPIN DIRECTION*) |
| 03 | 03 DRILL | `DW::Drill` | One line per hole, drilled in short steps (pecks) |
| 04 | 04 POCKET | `DW::Pocket` | Closed flat outlines, milled in rings |
| 05 | 05 CONTOUR | `DW::Contour` | Along a curve; *Tool side* picks the side |
| 06 | 06 SLOT | `DW::Slot` | Centre lines; the slot is as wide as the cutter |
| 07 | 07 INCLINED SLOT | `DW::Slot_Inclined` | Straight centre lines, cut with a tilted tool |
| 08 | 08 CHAINSAW | `DW::Saw` | One flat surface per cut; *08 SAW CHECK* tests each cut |
| 09 | 09 NC FILE | a file from `nc/` | 3-axis G-code; empty by default |
| 10 | 10 ROBOT | `DW::Table`, `DW::Jig` | The cell, *10 PROGRAM ORDER*, the safe moves and the travel moves, the program and the simulation |
| 11 | 11 CHECK | all of the above | *11 DEPTH CHECK*, *11 REAL DEPTH* and *11 TOOL CLEARANCE*, then *11 STATUS* with *Valid* and the *Report* |
| 12 | 12 SHARE | the program | Writes `exchange/<team>.json`, only while *Valid* reads `True` |

- Millimetres. All speeds are mm/s.
- Tool numbers: 1 = spindle, 2 = chainsaw.
- The program starts at home. Then one block per tool: a stop to switch the tool on, a joint move to the tool's
  travel height, its rows, up again, home. The spindle rows come first, in the order of *10 PROGRAM ORDER*, then the
  chainsaw rows. A tool without paths has no block. The stops are prompts on the pendant: nothing switches the
  spindle or the saw by itself.
- Every path enters and leaves through the safe plane, and the tool turns only at its travel height:
  [The moves between the cuts](agents-checks.md#the-moves-between-the-cuts).
- The gate for saving is the panel *Valid* in *11 STATUS*. The canvas says `Valid in 11 STATUS must read True; the
  viewport shows what needs a look.` (HOW TO USE, item 4), and *Save info* says
  `Not saved: Valid in 11 STATUS must read True first.` while it reads `False`.

### `DW_Robot_Operator.gh`

For the one person at the robot. Its rows: 01 TEAM FILE, 02 TOOL SET + TOOLS, 03 CELL + CHECKS, 04 CONTROLLER TOOLS,
05 ROBOT · LIVE OVER RWS, 06 ROBOT · RAPID FILE. It pulls a team file, compares the team's tools, feeds, speeds and
cell with its own, simulates the program, and runs it live or writes a RAPID file. The live Run needs the tool check's
*Live* (a measured tool set and the loads of both tools), *Cell Ok* (the cell matches within 5 mm) and *Valid*; the
RAPID file needs the tool check's *Ok* and *Cell Ok*. You may explain what its checks say. You change nothing in it.

### The viewer

`viewer/` shows a team file in the browser: the log, the table and the jig, the drawn operations and the robot
paths. It shows what was uploaded, not the robot: no reach, no collisions. The simulation in PRC, at the operator's
laptop, is the one that counts.

## Inputs: start values and ranges

As shipped in 0.17.0: the start value, with the slider's range in brackets.

**`DW_Design.gh`**: *00 INPUT* at the top left, then block 04

| Group | Input | Start value | What it is |
|---|---|---|---|
| *00 INPUT* | *Active log* | `L21` | The name of the log to cut next |
| | *Team name* | `team01` | The team name, for the last line of the status |
| | **Push the active log to the DW layers** | – | The push |
| *04 CLAMPING INPUT* | *Clamping* | *placeholder position on the jig* | How the log is clamped. The other choice, *three probed points*, needs three points touched at the robot, typed into the panel *Probed R1 R2 R3 (robot frame, x,y,z)*: ask the instructor |
| *04 ASSIGNMENT INPUT* | *Assignment distance (mm)* | 300 (20 to 500) | How far from a log a curve or a saw surface may lie and still belong to it |
| *04 PILOT HOLE INPUT* | *Pilot hole depth (mm)* | 60 (10 to 90) | How deep a pilot hole may go at most |

**`DW_Master.gh`**

| Group | Input | Start value | What it is |
|---|---|---|---|
| *01 TOOL SET INPUT* | **Pull tool set** | – | Fetches the newest `tools/tool_set.json` from GitHub. Press it when the course announces new tool values |
| *01 STRATEGY* | *Step down (mm), at most the cutter radius* | 5 (1 to 20) | Depth per pass. A value above the cutter radius is cut back to the radius |
| | *Stepover (% of the cutter diameter)* | 40 (10 to 50) | Distance between the rings of a pocket |
| | *Feed (% of the cutter's feed)* | 100 (30 to 100) | Lowers feed and plunge together |
| | *Safe height above stock (mm)* | 50 (10 to 200) | Raise it when the jig stands above the safe plane. It also adds to each tool's travel height. Lowering it: the instructor first |
| | *Approach distance (mm)* | 20 (5 to 50) | How far before a cut the fast move stops. Raising it is fine. Lowering it: the instructor first |
| *04 POCKET INPUT* | *Pocket depth (mm)* | 8 (1 to 60) | For curves on `DW::Pocket` itself |
| *05 CONTOUR INPUT* | *Contour depth (mm)* | 10 (1 to 60) | For curves on `DW::Contour` itself |
| | *Tool side* | *Outside* | *Outside*, *On the line* or *Inside* |
| *06 SLOT INPUT* | *Slot depth (mm)* | 15 (1 to 60) | For curves on `DW::Slot` itself |
| *07 INCLINED SLOT INPUT* | *Depth along the tool (mm)*, *Tilt angle (deg)* | 20 (1 to 60), 20 (−45 to 45) | Depth and tilt of an inclined slot |
| *08 CHAINSAW INPUT* | *Saw passes*, *Saw stroke: pull back per pass (mm)* | 3 (1 to 8), 20 (0 to 60) | How the saw goes down through the cut |
| *09 NC INPUT* | *NC file*, *NC zero in Rhino* | empty, world origin | An optional G-code file from the team's own CAM work, and where its zero sits. It gets fewer tests than a drawn cut: [An NC file (row 09)](agents-checks.md#an-nc-file-row-09) |
| *10 ROBOT INPUT* | *Simulation* | – | Scrub it to watch the program |
| *10 PROGRAM ORDER* | the numbered slots | – | The order of the rows. Move a wire only when the order has to change. For the free slots see [A team's own Grasshopper](../AGENTS.md#a-teams-own-grasshopper) |
| *12 SHARE INPUT* | *Team name* | empty | The name the teacher gave and the log, such as `team01 L24`: one file per log |
| | **Save team file**, **Check upload** | – | Step 6 of the [six steps](../AGENTS.md#7-what-a-team-does-six-steps) |

What else is in these groups, and stays as it is: [AGENTS.md, section 7](../AGENTS.md#what-a-team-sets).

## The design script and its `ASM::` layers

The design script pushes **one log at a time** of a design onto the `DW::` layers, and the master then reads it like
any drawing. The steps: [AGENTS.md, section 7](../AGENTS.md#7-what-a-team-does-six-steps). A push replaces everything
the last one wrote. What a team drew by hand on the `DW::` layers stays, so delete it when its log is done.

| Layer | Colour (RGB) | Draw | The push makes |
|---|---|---|---|
| `ASM::Logs` | brown 120,85,50 | The log blocks. `Move`, `Rotate`, `Rotate3D` or the Gumball; never copy, scale or mirror. In `rhino/DW_Start.3dm` each lies on a sublayer of its own (`ASM::Logs::L21`). A log that is off, by its layer's light bulb or hidden, is not in the assembly | the active log's scan on `DW::Stock` |
| `ASM::Drill` | red 214,39,40 | A screw or a bolt: a line along its axis, through all the logs it holds | a pilot hole in each log, on `DW::Drill` |
| `ASM::Pocket` | orange 255,127,14 | A lap or a mortise: a closed flat outline over the log, at any height. On the sublayer `depth 30` it is 30 mm deep | a pocket, on `DW::Pocket` or `DW::Pocket::depth 30` |
| `ASM::Slot` | pink 227,119,194 | A groove: its centre line over the log, at any height. On the sublayer `depth 20` it is 20 mm deep | a slot, on the matching `DW::Slot` layer |
| `ASM::Saw` | olive 188,189,34 | A saw cut: a flat surface across the log, facing the waste | a chainsaw cut, on `DW::Saw` |
| `ASM::Jig` | dark grey 90,90,90 | Nothing: the push puts a copy of the active log block here | – |

- Other depths: add a sublayer, for example `ASM::Pocket::depth 15`, with the space. A curve on `ASM::Pocket` itself gets
  the depth of the master's slider. An object on any other layer under `ASM::` is not pushed; *04 STATUS* counts it and
  tags it.
- `SKETCH`, in the start file, is for free lines. No script reads it.
- There is no `ASM::` layer for contours or inclined slots. A team draws those straight on `DW::Contour` and
  `DW::Slot_Inclined`, on the log as it lies on the jig.
- **Which log a cut belongs to.** A drill line goes into every log it passes. A curve belongs to the log whose top line
  (orange in the start file) is nearest to its middle, a saw surface to the log whose middle line is nearest, both
  within *Assignment distance (mm)*. A log's name decides instead: give the object that name (Properties, Name), for
  example `L24`. A hole still needs a line that passes through that log. Any other name is ignored. A grey tag in Rhino
  shows the log of every cut.
- **Where logs touch**, look at the tags. For a lap joint a team draws the outline twice, once with the name of each log.
- A log that is off is not a placed log: an unnamed cut drawn on it goes to the nearest log that is on, if one lies
  within that distance, and is pushed with it. A named cut stays with its log.
- **On the bark.** A pocket or slot curve is moved straight up or down, seen from above its log, until it touches the
  bark, and its depth counts from there. It is never bent or tilted: an outline has to lie flat, parallel to the log's
  own top view. On a turned log the name plate beside the log gives that plane (`CPlane`, option *3Point*).
- A cut that is hidden, or whose layer is off, is not read. A locked one is.
- The `LOG::` layers hold what is inside the log blocks: `LOG::Curves`, `LOG::Scan`, `LOG::Mesh`, and, except for L01 to
  L20, `LOG::Top line` and `LOG::Name`. `NOTES` holds a note. Nobody draws on them.
- A log block is three block definitions: `L01`, `L01 scan` and `L01 mesh`. The scan and the mesh travel inside every
  placed copy.

## Joints

`rhino/DW_Example_Assembly.3dm` shows three logs with a pocket, two bolts and an angled cut, drawn on the layers
above.

Eight example joints are drawn in `rhino/DW_Example_Joints.3dm` and explained in [examples.md](examples.md).
`grasshopper/DW_Joint_Blocks.gh` draws a saw cut, a pocket, a groove and a screw on two log blocks. Offer them to a
team that has its first cut *Valid*.

## MCP servers for a live Rhino

What an assistant may do with a live Rhino, and what it does not:
[AGENTS.md, section 9](../AGENTS.md#9-with-a-live-rhino-mcp). Read that first.

Three open-source projects, all under the MIT licence. They are other people's software: not part of this course
and not tested with it. They change fast: their own pages count, not this table, which was read there on
20 December 2026. Say what a project is and let the student install it. Do not install anything yourself.

| Project | What it is | Runs on | Install, in short |
|---|---|---|---|
| [Phenome Link](https://github.com/theObjectCo/Phenome) | Reads and edits the live Grasshopper canvas | Rhino 8, Windows | Claude Desktop: open the `.mcpb` file from its release. Restart a Rhino that was open |
| [RhinoAI](https://github.com/mcneel/RhinoAI) | McNeel's own, package `Rhino-MCP-Platform` | Rhino 8 | Claude Desktop: its connector `.mcpb`. Claude Code: Rhino `PackageManager`, install the package, then `MCPConnect`. All steps: its [docs](https://mcneel.github.io/RhinoAI/docs/getting-started/) |
| [RhinoMCP](https://github.com/jingcheng-chen/rhinomcp) | A community project, package `rhinomcp` | Rhino 8.20 or newer, Windows and Mac | Rhino `PackageManager`: install the package, restart Rhino, then `mcpstart`. Claude Code: `claude mcp add rhino -- uvx rhinomcp@latest` |

## Glossary

The README explains the words both files use, under [Words used here](../README.md#words-used-here): among them PRC,
RAPID, RWS, TCP, the axes A1 to A6, singularity, winding, override, tool set, team file, stand-in shape, *Valid*,
the status words, collet and collet nut, stickout, flute length, kerf, G-code, jig, point cloud, registration,
block and release. These words are used on top:

- **Log, stock:** the piece of wood. On `DW::Stock` it is the log as it lies on the jig.
- **Log block, active log, push:** a log as a Rhino block with its scan inside (L21 to L30 in the start file, L01 to
  L20 in the example files); the one log the next push takes; the design script writing one log and its joints onto the `DW::`
  layers.
- **Cell:** the robot's surroundings: the table, the jig and the log.
- **Clamping:** where the log lies at the robot: the *placeholder position on the jig*, or *three probed points*.
- **Pilot hole:** a drilled hole for a screw or a bolt.
- **Pocket, contour, slot, inclined slot:** the four milling operations.
- **Safe plane:** a flat plane above the log. Every path enters and leaves through it.
- **Travel height:** the height at which a tool turns: above the stock and the jig by the tool's reach and the safe
  height.
- **User Text:** keys and values stored on a Rhino object.
- ***Valid*** does not mean safe. The operator's file has panels of the same name in rows 05 and 06: the simulation in
  the operator's cell.
- **Operator:** the one person who runs the robot. **Faculty, teachers:** the people who teach the course.
  **Instructor:** the teacher a student asks.
- **Pendant:** the robot's hand-held control unit. **Enabling device:** the switch on it that must be held while the
  robot moves.
