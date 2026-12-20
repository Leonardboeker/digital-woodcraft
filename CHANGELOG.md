# Changelog

## 0.15.1 – 20 December 2026

Polish only, no new features.

**Design script canvas image**
- In `docs/img/canvas_design.png` every caption sat on a grey box. The boxes were never in the file: Grasshopper draws
  one over text that gets too small on the image, and the image was drawn at zoom 0.27. It is now drawn at 0.45 (the
  smallest captions need at least 0.40), so the captions are plain text on the group colour, as on the master and
  operator canvases. `DW_Design.gh` is unchanged.
- README: a line under the image says that row 01 is switched off, so its wires show orange (no data), like every wire
  whose list is empty for the example.

**English view names in the Rhino files**
- All five files in `rhino/`: the views are now called Perspective, Top, Front and Right, and their construction planes
  Top, Front and Right (they were Perspektive, Drauf, Front and Rechts). Nothing else changed: objects and their ids,
  layers, User Text, block definitions, geometry and cameras are the same, and so is every byte outside the settings
  table, except the file length stored at the end.

**Single-log design script**
- `grasshopper/DW_Design_SingleLog.gh`: the document name stored in the file is now its own file name instead of
  `DW_Design.gh`. Nothing else in the file changed.

**Tested**
- With the renamed Rhino files, the three example logs pushed one after the other into the 0.14.3 master: valid, no
  red cut; L01 five spindle paths, L02 one, L03 one spindle path and one chainsaw cut. The pushed layers are the same
  as in 0.15, to 0.0 mm.
- Every renamed file opens in Rhino 8 without a message and shows the views Perspective, Top, Front and Right.
- The tests of 0.14.3 still pass: master 30 cases, share 8, operator 30, and the single-log design script into the
  master.

## 0.15 – 20 December 2026

**Design script: logs as blocks, many logs in one assembly (`grasshopper/DW_Design.gh`)**
- The design script is rebuilt in four blocks, one row each: 01 REDUCE, 02 LIBRARY, 03 FREE BLOCK and 04 TO THE
  LAYERS. The single-log script of 0.14 stays as `grasshopper/DW_Design_SingleLog.gh`.
- 01 REDUCE (teachers only, switched off): each scan on DW::Scan is reduced once to its rings, centre line and three
  reference points and stored as a Rhino block named after the log. The point cloud and a fine mesh go inside the block
  on the hidden layers LOG::Scan and LOG::Mesh. The block carries six User Text keys: `id`, `length_mm`,
  `diameter_max_mm`, `diameter_min_mm`, `volume_m3` and `source`. Every centre line runs from the thick end of the
  log to the thin end, however the cloud lies, so all log blocks point the same way.
- Designing never reads a point cloud. Students insert log blocks on ASM::Logs and move them with Move, Rotate or the
  Gumball; switching on LOG::Scan shows the scans of the placed logs.
- Only rigid moves count. A scaled or mirrored log block is listed in the report and nothing is pushed.
- Joints are drawn in Rhino on the master's operations: bolt and screw axes as lines on ASM::Drill, closed outlines on
  ASM::Pocket::depth N, slot curves on ASM::Slot::depth N, angled cuts as flat surfaces on ASM::Saw. A drill line
  belongs to every log it passes through, a curve to the nearest placed log, a saw surface to the log it is named after;
  a name such as `L01` on a line or curve decides instead.
- The same block stands in the assembly and on the jig (ASM::Jig). Its two placements give the way from the assembly to
  the robot, so the joints of the active log go back into the log's own frame and onto the jig.
- One button pushes the active log onto the DW layers for `DW_Master.gh`: pilot holes, curves and saw surfaces, plus the
  log's fine scan mesh on DW::Stock. A hole starts where its line meets the real surface. A tilted pilot hole is as deep
  as stickout − 10 − nut radius × tan(tilt) allows; a line too steep for 10 mm of pilot hole is left out and counted.
  Stickout and nut radius come from `tools/tool_set.json` through two Tool Value blocks, the same as in the master, so
  the design script and the master work with the same numbers. A new push replaces everything the last one wrote.
- New Rhino files: `rhino/DW_Example_Assembly.3dm` (three logs placed, with a pocket, two bolts through two logs each
  and an angled cut) and `rhino/DW_Template_Assembly.3dm` (20 log blocks to start from). All logs in both files are
  synthetic, generated test data and not scans, and both files say so.
- On the canvas every wire inside a row is drawn, long ones faint, and no wire runs between the rows. A list from a row
  above arrives at a small named input at the left edge of the group that reads it (20 in all); select one to see where
  it comes from. Blue groups hold what you set, each just before the group that uses it, and the steps are grey. No
  component has more than five inputs or outputs except three native ones with six.
- README: the overview, the layer and file tables, the jig section and the design script section describe the new
  script; `tools/README.md` names it among the scripts that read the tool set.

**Tested**
- Round trip: an operation drawn on a log, the log moved and turned at random and pushed again: the same DW layers,
  within 0.000001 mm.
- The three example logs pushed one after the other into the 0.14.3 master: valid, no red cut; L01 five spindle paths,
  L02 one, L03 one spindle path and one chainsaw cut. Changing the active log leaves nothing of the previous one,
  DW::Stock included.
- A scaled and a mirrored log block: a warning, nothing pushed.
- A bolt line through two logs gives one pilot hole in each, starting at the real surface.
- The example built by hand with Rhino commands, without touching Grasshopper, pushes the same layers as the example
  built by script.
- 20 logs placed at once: the assembly reacts in well under a second, no component holds a point cloud, and moving a
  log block moves its scan with it.
- Every one of the 20 logs against its own cloud: the points lie on average within 0.8 mm of the ring loft, 95 % within
  1.9 mm, the farthest 6.3 mm (worst log in each case).
- The tests of 0.14.3 still pass: master 30 cases, share 8, operator 30, and the single-log design script into the
  master.

## 0.14.3 – 20 December 2026

**The team file blocks: at most five inputs or outputs each**
- Master, row 12: **Cell Parts** packs this cell, the stock, table and jig from Rhino, into one item. **Save Team
  File** now has five inputs instead of seven: the team name, the program, the cell, the button and Valid. The team
  file it writes is the same as in 0.14.2, and `exchange/example.json` is unchanged.
- Operator, row 03: **Team Cell** reads the team file and checks it against this cell. It has five inputs: the file,
  its data, the RAPID code, the time and the cell from Cell Parts (the same block as in the master). **Team
  Operations** draws the operations the team drew, with their names; its inputs are the data and Show. Both write
  into the Team file check panel. Before, one Team Cell block had eight inputs and six outputs. Team files from 0.11
  and older still load.
- New sources: `scripts/cell_parts.cs` and `scripts/team_operations.cs`. None of the course's own C# blocks has more
  than five inputs or outputs now.

**Canvas and README say the same**
- Colours: every operation has one colour, the same for its Rhino layer, its input group and its path in the
  viewport; the stock's group is brown, the other input groups are blue, the steps are grey. The READMEs said "blue
  groups are inputs" and put every tool value in a blue group, the master canvas "blue groups are general settings".
- Each tool's first move is a joint move to a pose on the safe plane above the middle of the stock, as the master
  does it. The README said "above its first path".

**Tested**
- Master 30 cases, share 8, operator 30, design script to master: all pass.
- The example's RAPID code is the same as in 0.14.2, and so is the team file the master saves for it. The old and the
  new operator show the same check, cell and operations for the example, for `team_a.json` and for team files saved
  with 0.11 and 0.9.

## 0.14.2 – 20 December 2026

**Small tool blocks instead of one large Tool Set component**
- The Tool Set component with its 10 inputs and 22 outputs is gone, and with it the long wires from row 01 across the
  canvas. Each row reads the tool values it uses in its own blue input group: a yellow panel holds the key, the value's
  path in `tools/tool_set.json` (`cutter.diameter`, `chainsaw.bar_length`, `spindle.tcp`), and a **Tool Value** block
  beside it shows the value. The master has 31 of them, the operator 8.
- Every value in the file is still checked, as in 0.14: one missing or impossible value turns every Tool Value block
  red, and nothing is planned. All blocks share one reading of the file, renewed when the file changes.
- **Pull tool set** is its own block (master row 01, operator row 02): a button in, a report out. After a pull it
  solves every block that reads the file again.
- **Tool Lines** writes the four tool lines into the team file (master, row 12); in the operator it gives the tool
  check the tool set with the TCPs of row 02. The lines are the same as in 0.14.1.
- Operator, row 02: **Spindle TCP** and **Chainsaw TCP** show which TCP counts, the typed one or the file's.
  **Save tool set** is its own block with five inputs: the button, both TCPs and both meshes. It still warns when a
  mesh and its TCP do not fit together.
- No tool block has more than five inputs or outputs. New sources: `scripts/tool_value.cs`, `tool_pull.cs`,
  `tool_lines.cs`, `tool_tcp.cs` and `tool_save.cs`; `scripts/tool_set.cs` is gone. `tools/README.md` lists the blocks.

**Canvas**
- Master, row 01: Pull tool set and the panel that names the tool set sit in 01 TOOL SET INPUT, and the slider wires
  no longer cross the 01 STRATEGY note.
- Operator, row 02: the TCP blocks sit level with their panels, and no visible wire crosses a heading or a note.

**Tested**
- Master 30 cases, share 8, operator 30, design script to master: all pass. The new operator case changes the
  local tool set, presses Pull tool set and checks that GitHub's file comes back, the changed one is kept, and the
  TCP block and the program follow.
- The example's RAPID code is the same as in 0.14.1.
- The test battery also checks that the four scripts that read the file share the same code for it.

## 0.14.1 – 19 December 2026

**Fixed**
- The direction a slot was drawn in no longer matters. Rows 06 and 07 mill every slot line away from the robot or to its
  left (new groups 06 SLOT DIRECTION and 07 SLOT DIRECTION), so a line drawn the other way round no longer turns the
  spindle half a turn, and the inclined slot after it stays within reach. The material removed is the same.
- An inclined slot still leans to the side its drawing direction and its tilt give: a turned line gets the negative
  tilt. A positive tilt points the cutter down and to the left of the drawing direction, seen from above.

**Tested**
- Master, 30 cases. The new case draws both example slots the other way round and negates the tilt: the tool frames and
  the RAPID code are the same as before.
- The example's RAPID code is the same as in 0.14.
- Design script to master ten times in a row, one push each: all valid. All ten pushes happened to draw the slot
  towards +Y, so each push was checked again with its slot turned round: all valid too.

## 0.14 – 19 December 2026

**One tool set for master and operator: `tools/tool_set.json`**
- The cutter, the spindle and the chainsaw are defined once, in `tools/tool_set.json`: tool numbers, TCPs, cutter
  diameter, flute length, stickout, nut radius and end, bar, cutting length and kerf, all feeds and speeds, and a mesh
  of each tool. A new C# component (`scripts/tool_set.cs`) reads the file in the master (row 01) and in the operator
  (row 02); `tools/README.md` explains every field and who changes the file. A missing or impossible value turns the
  component red, and nothing is planned with it.
- **Pull tool set**, in both scripts, fetches the newest file from GitHub; a different local copy goes to
  `tools/_kept/` first.
- Master: the sliders for the cutter diameter, the cutter end and the approach, plunge and feed speeds (rows 01 and 07),
  the chainsaw bar, kerf, saw feed and retract (row 08), and the spindle TCP, cutter length and holder (row 10) are
  gone: the rows take these values from the tool set. Row 01 keeps the strategy: step down, stepover, a new Feed slider
  (30 to 100 % of the tool set's feed and plunge), safe height and approach distance. The pendant's first stop names
  the spindle's rpm.
- The team file carries the tool set (name, checksum, status, one line per tool), the strategy, and what the team's
  cuts need from the cutter. What each line holds: `exchange/README.md`.

**Master, 11 DEPTH CHECK: no cut deeper than the cutter reaches**
- PRC checks the robot, not the tools. Every cut's depth plus 10 mm must stay within the cutter's stickout, or the
  collet nut hits the wood. Pockets, contours and slots, inclined slots included, also stay within the flute length
  − 2 mm, and inclined slots leave room for the nut on their tilted side. A cut too deep turns red, and 11 CHECK reads
  `False`.

**Operator: measured TCPs, tool meshes and the tool check**
- Row 02: each tool has three panels for its measured TCP offset, X, Y and Z in mm, in place of the TCP sliders. A
  decimal comma counts as a point (Grasshopper alone reads "287,35" as 289.13, without a warning), and anything that
  is not one number in mm turns the Tool Set red and stops the tools. Each tool has a Mesh input, drawn instead of the
  stand-in shape; the cutter now stands on the TCP, so it follows a measured X and Y. **Save tool set** writes the
  TCPs and meshes into `tools/tool_set.json` with the status `measured`, ready to upload for the teams.
- Row 03, **Tool check** (`scripts/tool_check.cs`): compares the team file's tools with the cell's tool set and names
  the cutter to mount. Another cutter diameter or end, too little stickout or flute for the team's cuts, other tool
  numbers, a shorter bar or cutting length, or a TCP more than 20 mm off is BLOCKED: Run (row 05) and the RAPID file
  (row 06) stay off, and row 06 shows no program. Smaller TCP differences, another kerf, placeholder values and team
  files saved before 0.14 get a `!` line to look at.
- 03 TEAM FILE CHECK leaves the tools to the tool check; it says so when the RAPID program is empty.

**Viewer**
- Reads the tool lines of a 0.14 team file (cutter, TCPs, bar, kerf and the tool numbers) as well as the older ones.

**README**
- New section Tool set; the quick start, the row notes and the operator's steps follow the tool set and the tool check.
- The heading names the current version again (it still said 0.11), and the viewer idea is credited to the same
  workshop as the pull idea.

**Tested**
- Master, 29 cases: the strategy (step down at most the cutter radius, stepover, the Feed share for plunge, feed and
  approach), peck drilling, the saw moves, depth sublayers, contours, unread objects, the four saw checks, a
  collision, hidden objects, the NC cases, and the depth check: a hole too deep for the stickout, a pocket too deep for
  the flutes, an inclined slot too deep only when tilted, and a short stickout turning every deep cut red. The
  example's RAPID code is the same as in 0.13 apart from the pendant's first message, which now names the rpm.
- Operator, 29 cases: the example passes the tool check with the placeholder noted; another cutter diameter, a cutter
  shorter than the cuts need, swapped tool numbers and a TCP 25 mm off are blocked, and Run, the RAPID file and row 06
  then stay empty; another tool set with the same values is only a note. The TCP panels with a decimal comma, with
  text that is not a number, and empty; a set mesh; Save tool set (the typed TCP goes into the file as measured, the
  old file into `tools/_kept/`, and the example, planned with the placeholder values, still runs); a tool set changed
  on disk; Pull by team name; team files from 0.11 and older.
- Share, 8 cases, with the upload check. The viewer reads the old and the new tool lines (9 cases in Node) and was
  looked at in the browser.
- The design script's push into the master: 5 drill holes, 1 slot and 6 saw cuts, the master valid.
- No local paths, names or private words in any file.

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
