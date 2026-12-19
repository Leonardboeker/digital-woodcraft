# Changelog

## 0.13 – 19 December 2026

**Pull in Grasshopper, without git or GitHub Desktop**
- Operator, row 01: type a team's name, as the team typed it in the master ("Team A" finds `team_a.json`), and press
  **Pull from GitHub**. The new C# component (`scripts/pull_team_file.cs`) fetches `exchange/<team>.json` from the
  newest version on GitHub into your `exchange/` folder. A copy there that differs is first copied to
  `exchange/_kept/`. No login: the repo is public. A full path in the Team panel opens a team file from elsewhere.
- Master, row 12: **Check upload** compares the file on GitHub with the one you saved: there, different (upload it
  again) or not there yet. It never writes into `exchange/`.

**Operator canvas**
- Tidied: the input groups of a row stack in the left column (03 SHOW INPUT under 03 CELL INPUT), the rows line up and
  the wires between rows are faint. The obstacle meshes in 03 CELL no longer stick out of their group.

**Tested**
- Pull against this repo on GitHub: a team file that is there, one that is not, and a local copy that differs (kept in
  `_kept/`, then replaced). Check upload: the same file, another file, no file. The program, the paths and the RAPID
  code of both scripts are the same as in 0.12.

## 0.12 – 19 December 2026

**Team file (`exchange/`)**
- 12 SHARE also writes the operations the team drew: one line per curve and saw surface the rows cut, with its layer,
  its colour, the Rhino object and a light copy for the browser. Hidden objects are left out, as they are not cut.
- Task lines tie each program task to the row that made it (drill, pocket, contour, slot, inclined slot, saw, NC,
  moves), so a viewer can colour the robot paths by operation.
- Cell lines carry a light mesh for the browser too. What each line holds: `exchange/README.md`.

**Operator (`grasshopper/DW_Robot_Operator.gh`)**
- 03 TEAM FILE CHECK draws the team's operations in their layer colours, each layer with its name above it, and lists
  them. 03 SHOW INPUT: untick an operation to hide it.
- Reads team files of 0.11 (older cell lines, no operations) and older.

**Viewer (`viewer/`, new)**
- A team file in the browser, without Rhino: log, table and jig, the drawn operations, the robot paths per operation,
  a timeline with a playhead and a tool stand-in. Online through GitHub Pages or on a local server.

**Tested**
- A round trip through GitHub: master from a fresh download → team file → upload → fresh clone → operator: the check
  matched the cell, both cores read `True`, and the test file was removed again.

## 0.11 – 18 December 2026

Includes the fixes of 16 December (0.10), which were not published on their own.

**Master (`grasshopper/DW_Master.gh`)**
- Cutter: the step down is at most the cutter radius and the stepover at most half the diameter.
- Stock: a closed solid or a mesh, and several objects; the safe plane lies above all of them.
- Drill: peck drilling, one step down per peck, back above the hole after each peck.
- Rows 04 to 07: depth per curve from a sublayer named `depth` and a number (`DW::Pocket::depth 15`).
- Chainsaw (row 08): a cut is a flat surface on `DW::Saw` (normal on the waste side, bottom edge at the depth, a tilt
  gives a bevel). Entry at half feed, saw-tooth passes, the last 20 mm of wood at half feed. 08 SAW CHECK: bar hits the
  table or the jig, wood before the surface, bar too short, bar tip in the wood, and a pinch warning. Saw lines of
  earlier versions are reported as unread.
- Row 10: PROGRAM ORDER slots; `DW::Jig` in the cell; a joint move to a start pose for each tool (posture 000); stops
  with a message on the pendant (start the spindle, tool change, program done); no tool change stop in a program
  without saw cuts; the last move home uses the tool that is mounted.
- 11 CHECK also counts saw cuts that cannot run and objects on `DW::` layers that no row reads.
- 12 SHARE saves only while 11 CHECK reads `True`, and the team file carries the tool values, the PRC build and the
  cell (stock, table and jig). The team name is empty by default.
- NC reader: warnings for G41/G42 and for a program that starts in G91; an arc whose end was rounded onto its start
  is a full circle; G0 to G3 end a canned cycle.
- Hidden saw surfaces are not cut, like hidden curves.
- 05 TOOL SIDE: closed curves go outside with + and inside with -, whichever way they were drawn; open curves go
  with + to the right of the drawing direction, seen from above. Before, an open arc drawn clockwise went to the
  other side.
- 10 TOOLS note: PRC's collision check covers the robot's links, not the tool shapes.
- From 0.10: collision check on programmed and interpolated positions; curves must lie on the stock; an empty
  program reads `False`; hidden objects are not cut; the higher end of a drill line is the entry; the example NC file
  is no longer part of every program.

**Operator (`grasshopper/DW_Robot_Operator.gh`)**
- 03 TEAM FILE CHECK (`scripts/team_cell.cs`): save time, moves, program time, the team's tool values against the
  mounted tools, the PRC build, and the team's cell against this cell (drawn in orange). It follows the file when the
  file changes.
- 04 CONTROLLER TOOLS copies only the load of the controller's calibrated tools.
- No robot login stored in the file.
- 06 RAPID FILE note: PRC writes a `.mod` file, RobotWare 7 loads `.modx` in UTF-8, so open and save it in
  RobotStudio first.

**Design script (`grasshopper/DW_Design.gh`)**
- Saw cuts are pushed as flat surfaces, with a margin past the log, a cut depth and a waste side.

**Files**
- New `rhino/DW_Template.3dm` for teams: the `DW::` layers, the robot table and the jig.
- `rhino/DW_Example.3dm` and `rhino/DW_Example_Design.3dm`: table plate, jig cradles on `DW::Jig`, a saw surface and
  a pocket on `DW::Pocket::depth 15`. Written through the file API, without local paths.
- README: upload on the GitHub page instead of git, the steps at the robot, `.modx` on RobotWare 7, the 2 mm offset
  of the probe spike.

## 0.9 – 15 December 2026

First version on GitHub (commit `731aa30`): master, operator and design script, examples, log jig.
