# Changelog

## 0.17.0 – 30 December 2026

**The course starts with the design**
- One start file, `rhino/DW_Start.3dm`: ten practice logs with bark, name and an orange top line, the layers to draw
  on, the table and the jig, and a circle on the floor where the robot stands. A team opens it, designs with the logs,
  draws its cuts on them, puts one log on the jig and checks it. Before, a team imported one log and drew on it;
  designing with several logs was an optional extra. The heading of `DW_Master.gh` names this file as the first step.
- `STUDENTS.md` has six steps in this order, and its second side shows how to draw each cut in the design.
  `docs/live_demo.md` and the guide for AI assistants follow the same path.
- `rhino/DW_Playground.3dm` is gone: the start file replaces it. `rhino/DW_Template.3dm` and `rhino/practice_logs/` are
  for the operator now, and for drawing straight on the jig.

**`DW_Design.gh` takes what a team draws**
- A pocket or slot curve can be drawn at any height over its log. The script moves it straight up or down onto the
  bark. Before, a curve more than 5 mm off the scan was a STOP.
- Every cut finds its log. A curve or a saw surface goes to the nearest one within 300 mm; before, curves only within
  30 mm, and a saw surface without a name was not pushed. A log's name in Properties still decides, and any other name
  is ignored.
- A tag in Rhino shows the log of every cut. The tags `! hole left out` and `STOP misses the log` stand at the cut in the
  design; before, they stood on the jig.
- Nothing is left out without a word. A cut that belongs to no log and an object on a layer the script does not know,
  such as `depth30` without the space, get a `!` line and a tag. So does a hole named after a log its line does not
  pass; before, it was lost.
- A drill line flatter than 30 degrees on the jig, such as a screw into the end of a post, one that begins inside the
  wood, or a bent one is left out with a `!` line and a tag. Before, the first two were pushed and the master stopped
  at them, and a bent line became a straight hole from its first end toward its last one. A line that begins on the
  bark still counts: up to 10 mm under it.
- A cut that is hidden, or whose layer is off, is not read, as in the master. Before, it was pushed.
- An object of the wrong kind on a layer, such as a point on `ASM::Drill`, no longer leaves the green OK line beside its
  STOP.
- A space or an Enter after the name in *Active log* or *Team name* does no harm.
- The STOP lines say what to do next.

**Real logs in the start file**
- A log stored from a scan (01 REDUCE, for teachers) gets the orange line and the name plate too. Storing it leaves the
  layer `LOG::Mesh` as it is; before, it switched the bark of all logs off. The README says how the scans get into
  `rhino/DW_Start.3dm`, and how the operator gets the file of a real log.
- The centre line of a scanned log always runs through its seven sections. Before, one or two of them were lost now and
  then (about 1 log in 100), and the rings ended 20 or 40 cm before the end of the log.

**`DW_Master.gh` stops cuts that it lost or put in the wrong place**
- A saw surface that lies flat, or closer to the log's end than half the kerf (3.5 mm), is red now and a STOP: the
  plane of the bar meets no wood there. Before, *Valid* read `True`: the flat one was dropped without a word as soon as
  the file held another cut, and the one at the end was sawn from a wrong start point.
- An outline with two points in the same place is milled like any other. Before, the rings of such a pocket lay outside
  its outline, and *Valid* read `True`.

**Tilted holes**
- PRC tests collisions against a simplified shape of the log that encloses all of its wood. On the practice logs that
  shape stood up to 26 mm outside the bark, so a hole tilted by 20 degrees along the log was a STOP, although the tool
  passed the wood. Now it stands at most 7 mm outside: one value, *Tolerance*, in *10 CELL* of `DW_Master.gh` and in
  *03 CELL* of `DW_Robot_Operator.gh`. Holes tilted by up to 35 degrees now work in every direction on the test log.

## 0.16.8 – 28 December 2026

**Logs that look like logs**
- `rhino/DW_Example.3dm` shows one of the round test logs with bark, knots and sawn ends (L29 of the playground) in
  place of the squared beam-like log, with one cut per layer on its upper side. `exchange/example.json` and the viewer
  show the same log. The pictures in the README, in `docs/examples.md` and of the jig show logs with bark too.
- `rhino/practice_logs/`: ten practice logs, L21 – L30, one file each, already placed in the template's jig. A teacher
  hands out one per team, and File > Import puts it on `DW::Stock`. They are generated, not scanned.

**Drawing on a round log**
- `STUDENTS.md` is now a sheet with two sides. The second side says how to draw each cut on a round log, command by
  command: `SelMesh` and `SnapToMeshObject` hold every click on the bark. Before, the sheet left that open, and a
  curve drawn in the Top view landed at height 0. It also explains the status lines a team meets first.
- All Rhino files open with the Perspective view active. Before, it was the Right view: a circle typed right after
  opening stood upright, and a typed move went sideways.
- `rhino/DW_Template.3dm` and the example open shaded and close to the log. Before, they opened as a wireframe from
  far away. In the template the table and the jig are on locked layers, so that nobody moves them by accident; the
  checks read them all the same. `rhino/DW_Example_Assembly.3dm` opens close to its logs too.

**Valid belongs to the program as it is now**
- PRC simulates in the background. While it had no answer yet, or had lost its server, the master and the operator
  file kept the result of the drawing before: Valid could read `True`, and open the live Run, for a program PRC had
  never simulated. New block *Simulation State* (`scripts/simulation_state.cs`) in both files: until PRC has answered
  for the program as it is now, an orange line says so and Valid is `False`.

**Checks that stayed silent**
- A hole, a pocket outline or a contour that cannot be cut is left out like a curve off the log, and a magenta tag
  gives the reason: not a straight line (a hole drawn as a circle), not flat, not closed, crosses itself, too narrow
  for the cutter. The line in 11 STATUS is now `Curves left out, magenta (…)`. Before, an outline projected onto the
  bark got no path, no line said so, and Valid read `True`; one that crossed itself could make more than a thousand
  rings and fill the computer's memory. New block *Curve Check* (`scripts/curve_check.cs`).
- Layer names are read strictly: a row reads its own layer, and the milling rows also `depth <number>` below it. A
  misspelt sublayer such as `DW::Pocket::dept 15`, or a layer such as `DW::Drill_old`, is a STOP. Before, both were
  cut without a word, the first one at the slider's depth.
- A block that is switched off or in error adds its STOP line however far back it sits, also in 04 STATUS of
  `DW_Design.gh`. When PRC has lost its server, the status says so in PRC's own words. Several blocks with the same
  failure give one line.
- NC files (row 09): canned cycles, arcs in G18 or G19, decimal commas and a missing file are a STOP; words it skips
  are a `!` line. Before, these stood in the NC info panel only.
- An object of the wrong kind on a `DW::` layer is a STOP with a red tag: a point, a block or a text on a cut layer, a
  curve on `DW::Stock`, a bent line on `DW::Drill`, a curved surface on `DW::Saw`, an outline that stands upright
  because it was drawn in a side view. Before, some of these were left out without a word and the others were cut, but
  not as drawn. New block *Drawn Objects* (`scripts/drawn_objects.cs`).
- *11 DEPTH CHECK* no longer refuses good cuts on a round log. It added every distance between a curve and the bark to
  the depth, also where a flat outline hangs in the air beside the log: a pocket of 120 x 80 mm, 30 mm deep, on the
  example log was a STOP "54 mm deep". Now only wood that stands above the curve counts, and that STOP stays.
- The colours of the checks can be seen. Magenta, red and orange in *11 CHECK*, *11 DEPTH CHECK*, *11 REAL DEPTH* and
  *08 SAW CHECK* were hidden under Rhino's own line, which is drawn on top in the layer's colour: a pocket that was
  left out simply stayed orange. New block *Marked Cuts* (`scripts/marked_cuts.cs`): it draws such a cut thick, over
  everything, with a tag that says what is wrong.
- With nothing on `DW::Table` or `DW::Jig` the status warns; before, it said that no tool touches them.
- The motion check gives a STOP when it cannot read an axis value from PRC; before, the two wrist lines said OK.
- A drawing without a saw cut, or without a spindle cut, no longer shows two red blocks in 10 TRAVEL MOVES, a row
  whose only curve was left out no longer shows red blocks, and some pocket sizes, such as 50 x 100 mm, no longer a
  red *Offset* in 04 OFFSET LOOPS. The programs were right before too.

**Pockets of any flat shape**
- A pocket shaped like an L, a T, a U or a cross is cleared completely. Before, some of its inner rings were missing:
  an L could end in a red *Offset* without any path, and in a U wood stayed standing. Rhino's Offset loses such rings
  when it keeps their corners sharp, so the rings and the contour paths now go round the corners. A contour runs round
  an outside corner in an arc and leaves the corner itself sharp, as before.
- Not covered: where a pocket has a neck narrower than the cutter, the wood in the neck stays, and no line says so.

**The robot operator**
- The tool set turns to `measured` only when both TCPs are typed. Before, one TCP or a mesh alone was enough to open
  the live Run.
- The live Run needs a load line for both tools and a team file that names its tool set.
- Run switches itself off when another team file or tool set is loaded, or when one of the checks closes. Before, it
  stayed on, and the robot could start by itself as soon as the checks were open again. New block *Run Latch*
  (`scripts/run_latch.cs`).
- Save info keeps its "Saved …" line after the button is released. When the program or the cell changes later, it asks
  to save again. Before, it fell back to "Press Save team file to write …", as if nothing had been saved.
- Save team file, Check upload and Pull refuse a team name with letters that cannot be written a–z. A locked file
  gives a message in Pull and Pull tool set. Save team file writes the whole file first and then swaps it in.
- The README's part on the operator is in three steps: the preparation once, each team's file, and every run at the
  robot, with the dry run, the tool change and the RAPID file.

**Setup and teaching**
- `SETUP.md` says what a new laptop needs, step by step: Rhino 8 (not 9: PRC runs in Grasshopper 1 only up to Rhino
  8), PRC, its licence, the course files, a test with a clear result, and the GitHub invitation.
- `README.md`, *Teaching with this repo*: what to prepare a week before, both sessions with suggested times, what to
  do when a laptop fails or a team is stuck, and how long programs run. `docs/live_demo.md` follows the new example.
- `docs/agents-problems.md` is now a page for students and teachers too, in three tables.

**The earlier single-log script**
- `grasshopper/DW_Design_SingleLog.gh`: the log always lands the same way round on the jig. Before, the axis fitted to
  the scan could point either way, and about every fifth push turned the log round.

**Viewer**
- Play starts again at the end, a time in the address that is not a number no longer breaks the page, and another team
  can be picked when a file cannot be shown.

## 0.16.7 – 27 December 2026

**A playground for the design script**
- `rhino/DW_Playground.3dm`: ten new **synthetic** test logs, L21 – L30, placed as a log yard. They are generated,
  not scanned, but made to look and behave more like scans than L01 – L20: bark with furrows, two to six sawn
  branches per log (stubs, flush knots or a whorl), oval and slightly bent, tapered, sawn ends with checks. Each lies
  on its own sublayer, `ASM::Logs::L21` to `ASM::Logs::L30`.
- `DW_Design.gh` reads log blocks on `ASM::Logs` and on its sublayers. A log that is off, by its layer's light bulb
  or hidden, is not in the assembly: 03 does not list it, it takes no joints and it cannot be pushed. An unnamed curve
  drawn on it then belongs to the nearest log that is still on, so name the joints where logs touch (README, Limits).
- What you touch while you work stands first: the block *00 START HERE* at the top left holds *Active log*, *Team
  name* and the push button in one blue group, *00 INPUT*. The other inputs stay where they were.
- Wires are drawn inside a group only. What a group reads from another group arrives at a small named box at its
  left edge, with a hidden wire.
- Row 01: the rings of a log stand at least 10 mm inside its sawn ends, and further in where an end is tilted or
  stepped (new group *01 SAWN ENDS*). Before, a ring could cut through a tilted end, and for one of the new logs the
  end could then not be closed. For L01 – L20 the rings stand where they stood.
- The pushes of the example are unchanged: L01 and L02 of `rhino/DW_Example_Assembly.3dm` land on the `DW::` layers
  as in 0.16.6, to 0.0 mm. The tilted pilot hole of L03 is 5.5 mm shorter, by the depth rule further down.
- The README, `AGENTS.md`, `docs/agents-reference.md`, `docs/agents-checks.md`, `docs/agents-problems.md` and
  `docs/examples.md` name the new group and the playground; `docs/img/canvas_design.png` shows the new canvas. The
  guide for AI assistants now describes 0.16.7.

**A shorter status in the viewport**
- The *Viewport Status* block (`scripts/viewport_status.cs`, in `DW_Master.gh` and in 04 STATUS of `DW_Design.gh`)
  shows the first line, every `!` and STOP line and one green line that counts the other OK lines (`OK 15 more
  checks`); the panel *Report* keeps every line. With all 16 checks OK the master's viewport shows two lines, not
  sixteen. The text is 12 px, the tags are smaller.
- The design script's status lines are worded shorter and keep every instruction; its *Status* panel is only as big
  as its text. `README.md`, `AGENTS.md`, `STUDENTS.md`, `docs/live_demo.md`, `docs/agents-reference.md` and
  `docs/agents-checks.md` say what the viewport shows. `DW_Master.gh` is rebuilt with the new block.

**The robot operator's gates**
- Run (row 05) needs four things at once: the Run toggle, the tool check's new output *Live* (nothing BLOCKED, the
  tool set reads `measured`, the tool loads in row 04 filled in), *Cell Ok* and the program's *Valid*. The panel
  *Run allowed* shows the result. The RAPID file (row 06) needs the tool check's *Ok* and *Cell Ok*, so the
  simulation and the RAPID file keep working with a placeholder tool set.
- *Cell Ok*, new in 03 TEAM FILE CHECK: the Team Cell script once more, without the RAPID moves (one block would
  be a cycle). It is `True` when the team's stock, table and jig match this cell within 5 mm, a stock lies on
  `DW::Stock` and every object in the file was read. A team file saved before 0.11 carries no cell and stays
  blocked.
- Save tool set refuses when nothing in row 02 differs from `tools/tool_set.json`, so `measured` stands only for
  values really set.
- The master's status fails closed: a block that feeds it and is switched off or in error adds `STOP <name> failed
  or is switched off: <reason>`, and Valid reads `False`. Before, a switched-off check simply wrote no line. Blocks
  further back are not covered.
- One rule for team file names in Save team file, Check upload and Pull: ä, ö, ü and ß become ae, oe, ue and ss,
  other accents are dropped and a trailing `.json` is removed. Before, Save and Check upload could ask for
  different files.
- Pull accepts a path in quotes (Windows' Copy as path). Pull, Save team file, Pull tool set and Save tool set say
  so when a file is locked or read-only, and keep the old file. The file times in Team Cell no longer depend on the
  language of Windows.
- PRC 1.825: `DW_Master.gh` and `DW_Robot_Operator.gh` are saved under it, and `exchange/example.json` is saved
  again (valid True, 998 s, 2120 moves). The chainsaw's collision box starts 40 mm in front of the flange: at the
  flange, PRC 1.825 counted it as colliding with the robot's own wrist, at 70 poses of the leaning log L03. With
  it, a sawn bevel near the end of a log may lean towards that end by up to 45°; 35° collided before. The eight
  example joints were simulated again: every cut log reads Valid, the times in `docs/examples.md` hold (E is
  8–9 min), and the page gives the new bevel limit and a note on a passing "Simulation Error".
- Known: the Run toggle stays True across a new Pull; set it back to False after every run.
- Known: `DW_Design_SingleLog.gh` (unchanged) can lay its log the other way round on the jig from one push to the
  next; in one of twelve test pushes a saw cut of its example then failed the master's saw check. Push again.

**Tilted cuts, and the design script's status**
- One depth rule for a tilted drill line, in the design script and in the master's 11 DEPTH CHECK (there for an
  inclined slot too): depth ≤ stickout − 10 / cos(tilt) − nut radius × tan(tilt), with the tilt measured from the
  surface where the line goes in. The 10 mm for the collet nut are a true distance from the wood now, as in the
  master's motion check; before, they counted along the tool. The design script took the tilt from the vertical
  before: it now measures it as the master does and rounds its limit down to 0.1 mm, so a hole it pushes is never
  deeper than the master allows. The leaning log L03 of the example assembly now reads Valid in the master: before,
  its pilot hole, tilted by 50 degrees, brought the nut within 10 mm of the wood at two poses; it is 5.5 mm shorter
  now. The cuts of `exchange/example.json` need a stickout of 94.6 mm, not 93.1 mm.
- 04 STATUS fails closed too: a block that feeds it and is switched off or in error adds its own STOP line and
  holds the push. Its blocks are named for what they are (*Line: ready to push*, *Check: log placed once*,
  *Checks that stop* …), so the STOP line says which one failed.

**Setup and the student sheet**
- New `SETUP.md`: what a student installs before the first session, and a test of the laptop on the example. PRC
  comes from the installer on PRC's portal, because the package in Rhino's Package Manager has no server. It covers
  the Mac, the licence and one GitHub account per team. The README's tables and `AGENTS.md` point to it.
- The course names PRC 1.825, the build PRC's portal recommends now. Before, the docs named 1.817.
- `STUDENTS.md`: the saw surface's bottom edge is the depth of the cut; cuts keep 10 mm from the table and the jig;
  the log comes as a file already placed in the jig; the teacher gives the team names (`team01`, …); everything has
  run in simulation only. The README's quick start and `AGENTS.md` say the same.
- Small fixes: one weight for the same log in the jig READMEs, `--bind 127.0.0.1` for the local viewer, "keep
  Commit directly to the main branch" wherever an upload is described, `v0.16.7` as the example release, and the
  jig work plan no longer gives a date that has passed.

## 0.16.6 – 22 December 2026

**Safety wording in the guide for AI assistants**
- `AGENTS.md`, section 2: the opening line reads "The team draws and checks. The operator checks again, then
  cuts." Before, it read as if the assistant did the checking.
- Rule 1: an assistant never changes the cell, the tool set, speeds, safe planes, the thresholds of the checks or
  the operator's file, and never explains how; who may change them is in the README.
- Section 9, with a live Rhino: an assistant builds Grasshopper of its own only when the student asks for it, and
  draws on the `ASM::` layers only when the student works with the design script.
- Rule 4 names the ninth limit of the README's "Limits of the checks", pockets narrower than the cutter; the
  guide had listed eight since that limit was added in 0.16.4.
- The guide now describes 0.16.6. No script, layer or Rhino file changed.

## 0.16.5 – 22 December 2026

**Example joints for the design script**
- `docs/examples.md`: eight joints, from a rafter pair to a cove as in a log cabin: what you draw on the `ASM::`
  layers, what the robot cuts and how the parts go together, and what to watch for. Simulated with the placeholder
  tool set, every cut log reads Valid; nothing was cut on the robot.
- `rhino/DW_Example_Joints.3dm`: the eight joints on **synthetic** log blocks, and two spare logs to try the joint
  blocks on.
- `grasshopper/DW_Joint_Blocks.gh`: Grasshopper's own components only. It reads two log blocks, draws a saw cut, a
  pocket, a groove and a screw where they cross and bakes each onto its `ASM::` layer.
- The README, `AGENTS.md` and `docs/agents-reference.md` point to them, and the assistant guide now describes 0.16.5.
  The README's file list now says that the live demo is split over the two sessions.

## 0.16.4 – 21 December 2026

**A student path, and the docs split by role** (after a faculty review: what students do is learnable, but the
documentation read as far harder than the student job)
- `STUDENTS.md`: one page for the first sessions: the template, drawing on the layers, Valid = True, Save team file,
  upload. The README now opens with a table that sends students there, the operator to the robot sections and the
  teacher to a new section, Teaching with this repo.
- Teaching with this repo: teach only the student path first, and leave `DW_Design.gh` and the NC import for later;
  one live demo with `rhino/DW_Example.3dm`; the course uses one release instead of main. From this version on, each
  version is a release on the repo's Releases page, and the Quick start and the student sheet download that.
- `docs/live_demo.md`: the live demo step by step, with what the room sees (not rehearsed yet).
- Two sessions, as the faculty suggested: the first teaches steps 1–3 of the student sheet (draw, check, the robot path
  in the simulation), the second steps 4–5 (save, upload) with the push and pull between the teams and the robot.
- `AGENTS.md`, a guide for AI assistants (Claude, ChatGPT, Copilot, Cursor and others): it asks who is asking, keeps a
  student to the five steps of `STUDENTS.md` and says what an assistant must not touch. The details are in
  `docs/agents-checks.md`, `docs/agents-reference.md` and `docs/agents-problems.md`; `CLAUDE.md` imports it for Claude
  Code. The README's new section Working with an AI assistant says how to use it.
- The master names its save gate as it is: "Not saved: Valid in 11 STATUS must read True first." and "Press Save team
  file to write …" (`scripts/save_team_file.cs`), the same in the 12 SHARE caption and in HOW TO USE. Nothing else in
  the master changed.

**Log jig**
- The log jig system, added on 20 December in `jig/system/`: LJ2 turns a log between two lobed discs in 15° steps,
  LJ2H has one disc and one V-cradle, LJ3 is the station for mounting and scanning, a V-support carries long logs, and
  two modules take logs up to about 2.25 m. Six sheets of 21 mm birch plywood with machine files for the CNC-STEP
  Raptor X-SL and a ShopBot, an assembly guide and a hardware list. Designed and ready to cut, not built or tested.
- `jig/README.md` is now the overview of that system and says what to cut: the six sheets, which hold LJ1's parts with
  module M1 (probe holes Ø8, so the spike stops 4.0 mm deep). LJ1's own guide moved to `jig/LJ1_README.md`; the LJ1
  v1 DXFs stay for a jig on its own.
- The README's Log jig section describes the whole system.

**Viewer**
- **Download STL** saves what the view shows as one binary STL in mm, in the robot base frame: the log, table and
  jig, and the ticked curves, saw surfaces and robot paths (as thin tubes). The log is the uncut one: the viewer
  computes no material removal. three.js's STLExporter (MIT) sits with the other three.js files in `viewer/vendor/`.

**Checks**
- Limits of the checks names a gap: a pocket outline narrower than the cutter gets no path, and 11 STATUS does not
  report it yet. The student sheet says to compare the paths with the outlines.

## 0.16.3 – 20 December 2026

**README for readers new to the course** (no change to the scripts)
- A table at the end, Words used here, explains the words the README uses without saying what they are: PRC, RAPID,
  RWS, TCP, work object, the axes A1 to A6, singularity, winding, override, FINE and z1, tool set, team file,
  stand-in shape, Valid and the status words, collet and collet nut, stickout, flute length, step down and
  stepover, chip load, kerf, G-code, jig, point cloud and registration, ArUco marker and block. The intro links to it.
- Quick start says before step 1 that the upload needs a GitHub account the repo owner has added, and step 7 how the
  team name becomes the file name ("Team A" becomes `team_a.json`).
- Many laptops, one robot: the repo is public, so anyone can read the team files.
- Layers are the interface: a picture of the example cell from above (`docs/img/cell_top_view.png`) and a short
  paragraph show where things are: the robot base at the world origin, the log along Y, its far side toward +X.

## 0.16.2 – 20 December 2026

**Master and operator: fixes after review**
- The spindle's stand-in body, the shape PRC and 11 TOOL CLEARANCE test, takes its radius from the collet nut in the
  tool set (`cutter.nut_radius`; 10 TOOLS, and row 02 of the operator) instead of a fixed 40 mm, so it follows a
  changed tool set.
- The wood tests of 11 TOOL CLEARANCE need the stock as a closed mesh. The Motion Check (`scripts/motion_check.cs`)
  turns a closed mesh whose normals point inward (with one it read 0 mm of wood instead of 80 mm) and gives a `!` line
  for an open one, such as a scan with holes: close it first, for example with ShrinkWrap.
- 11 CHECK also counts the poses PRC marks as near a singularity, where the axes cannot keep the programmed speed: a
  `!` line, as PRC itself only warns. The Motion Check tests A5 only at PRC's poses, and a turn on the spot gets few of
  them: 8 in the example's 30° turn.
- NC files cut no faster than the master: the NC Reader (`scripts/nc_reader.cs`) caps every G1/G2/G3 at the feed the
  master uses (`cutter.feed` × Feed in 01 STRATEGY); a slower F stays. Before, a file with F6000 cut at 100 mm/s while
  the tool set allows 20, and nothing warned. 11 STATUS counts the capped moves with a `!` line, which names the share
  when Feed is below 100 %. A Merge in 09 NC INPUT brings the feed used (01 DERIVED) and the tool set's cutter feed to
  the reader's Feed input.
- A rapid move (G0) in an NC file is a STOP when it ends below the NC zero or passes through the log. With the zero on
  the world origin, as in the example, a rapid through the top of the log got past every check, as long as the collet
  nut stayed 10 mm out of the wood. The reader takes the stock mesh as a fifth input (Stock) and tests each rapid's tip
  line; a straight retract up the NC Z axis is not tested, as the cutter has just cut its way down there. The lines
  come from the reader's new output Status (5 inputs and 5 outputs: its unused `out` pin is hidden); the report panel
  in 11 STATUS holds 18 lines now. `nc/example_pocket.nc` stays as it was: its F1200 is the cutter feed (20 mm/s), its
  F300 the plunge (5 mm/s).

**README**
- Row 09 says how NC files are capped and checked, and that plunges run at the file's F: set them in the CAM, for
  example F300 = 5 mm/s for the course cutter. The stand-in sentence and three rows of "What 11 CHECK tests" describe
  the fixes; `tools/README.md` says what `cutter.nut_radius` and `cutter.feed` now also drive.
- The table of 11 TOOL CLEARANCE says that any part of a tool touching the table or the jig is a STOP, the cutter
  and the bar included, as the Motion Check tests them. Where a curve left out, an unread object or a red saw cut
  stops the program, the README now names what shows it: Valid reads `False`. In the `DW_Design.gh` notes the
  clamping choices carry their names from the canvas (*placeholder position on the jig*, *three probed points*),
  and the joint table lists a lap or a mortise, not a tenon, as a pocket.
- A new section, Limits of the checks, says what the checks do not cover: the cell as drawn with stand-in tool shapes,
  no margin to the table and the jig, the real log, trusted team files, placeholder tools, the chainsaw, the poses
  between tests, and that nothing has run on the robot yet. The intro, the fixed limits and the operator's table point
  to it. The save gate is called Valid in 11 STATUS throughout (also in `exchange/README.md`), the button by its name,
  **Save team file**, and the version line reads 0.16.2.
- Row 09 asks for rapid moves above the log, as a CAM file that rapids down into a pocket it has already cleared gets
  the STOP too. "Open questions" asks how wide the spindle housing is, as the checks test the spindle with the
  collet nut's radius.
- The winding row says the turn is counted from where each tool block starts, on purpose: the robot goes home between
  the blocks, and the absolute angle of A4 and A6 is checked only against the end stops.

**Tested**
- The test battery: master 47 cases (39 before), share 9, operator 38, the single-log design script into the
  master, and the privacy and word scans. All cases passed, and the scans found nothing.
- New master cases: a collet nut radius of 60 mm in the tool set makes the spindle body 120 mm wide; the stock as a
  mesh turned inside out gives the same lines as the closed mesh, and without its underside the `!` line for an open
  mesh, Valid stays True; an NC file at F6000 runs its cutting moves at 20 mm/s (`v20` in the RAPID) with the `!` line;
  the shipped example gives the OK line and no rapid line, and at Feed 50 % its 50 F1200 moves run at 10 mm/s (`v10`)
  while its plunges stay at 5 mm/s (`v5`); a copy of it with one rapid 5 mm deep through the log is a STOP, Valid
  False, and so is a G0 5 mm into the log in a file zeroed on its top. Without an NC file 11 STATUS has 16 lines, all
  OK, with 0 poses near a singularity.

## 0.16.1 – 20 December 2026

**Design script: status lines in the viewport (`grasshopper/DW_Design.gh`)**
- *04 REPORT* is now *04 STATUS*. It writes the checks before the push as lines, top left in every Rhino viewport and
  in a panel, with the same Viewport Status block as the master (`scripts/viewport_status.cs`).
- A STOP line holds the push: no active log, or a name that is not a log block of this file; the log is not placed
  exactly once on `ASM::Logs`; it is scaled or mirrored; the probed points are more than 5 mm off its reference
  points; no fine scan is stored for it; it has nothing to push; one of its curves is off the scan. The push button
  works only while no line says STOP.
- *04 CURVES ON THE JIG* tests a curve as the 0.16 master does: at every eighth of its length, and one point within
  5 mm of the scan keeps it. The master would leave any other curve out and stop, so the design stops first (0.15
  tested only the middle and only counted such curves).
- A `!` line warns and does not block: drill lines too steep for the collet nut, which are left out. Tags in the
  viewport show what the lines are about: a drill line left out where it starts, a curve off the scan at its middle.
- The OK line counts what goes out, and the last line names the next steps in the master.
- *04 CURVES OF THE ACTIVE LOG*: a curve with no name and no placed log within the assignment distance is `none`
  wherever it is in the list. Before, only the first curve got `none`; a later one got no value at all and a warning,
  though it still stayed out of the push.
- Otherwise the checks are those of 0.15; the master's other checks (11 CHECK, 11 STATUS) are not repeated. *04 CHECKS
  BEFORE THE PUSH* gives one number per check, 0 when its chain finds nothing.
- `docs/img/canvas_design.png` shows the new canvas. `DW_Design_SingleLog.gh` is unchanged.

**Repository**
- `.gitattributes` marks PDF files as binary: git took the marker sheet in `jig/markers/` for text, and a Windows clone
  (`core.autocrlf`) changed its line ends and broke it.

**Tested**
- The three example logs push as in 0.15, to 0.0 mm. L01 pushed into the 0.16 master: valid, five spindle paths, no
  red cut; its 11 STATUS has one `!` line, the master's own depth warning for the flat pocket circle on the round log.
- The curve test against the 0.16 master: a straight line across L01 whose ends sit on the scan and whose middle lies
  7 mm inside the log gives no STOP line, and the master keeps it (nine spindle paths, 11 REAL DEPTH counts it). A
  circle 50 mm above the log gives a STOP line and a tag, and the push is refused; given such a curve, the master
  leaves it out and stops (magenta).
- Each STOP line forced on a copy of the example assembly: it shows, the push is refused and the DW layers stay as
  they were. Several STOP lines show in order. With only the `!` line for a steep drill line the push goes, and its
  tag sits where the line starts.
- A second curve without a name, at least 2,000 mm from every log, is `none` and stays out of the push, which is the
  same as without it. A far curve named L01 follows its name and gets the STOP line. With the example assembly loaded,
  the whole canvas shows no error, warning or remark.
- The 0.16 test battery in this tree: master 39 cases, share 9, operator 38, the single-log design script into the
  master, and the privacy and word scans. All cases passed, and the scans found nothing.
- `.gitattributes` in a fresh clone with `core.autocrlf=true`: the marker PDF checks out byte for byte (17,932 bytes,
  no CR) and opens, 3 pages. Without it the file had 112 CR bytes and a broken cross-reference table.

## 0.16 – 20 December 2026

**Travel moves: each tool turns only where it cannot touch anything (master, 10 TRAVEL MOVES)**
- The tool turns only at its travel height: the top of the stock and jig + the reach of the tool (the farthest point of
  its shape from its TCP) + the safe height. In the example the spindle travels at 1,333 mm (980 + 303 + 50) and the
  chainsaw at 1,815 mm (980 + 785 + 50). Before, the tool turned on the safe plane, 50 mm above the stock, where a long
  tool could swing into the wood or the jig.
- Between two paths that point the same way (within 1°) the tool still crosses on the safe plane. Otherwise it goes
  straight up to the travel height, across, turns on the spot above the next path and goes straight down into it.
  These straight moves run at the approach speed.
- Each tool block starts with a joint move from home to its travel height above its first path, already turned that
  way, and ends straight up before it goes home. The start poses above the middle of the stock (10 START POSES) are
  gone.
- New C# blocks Safe Moves Spindle and Safe Moves Chainsaw (`scripts/safe_moves.cs`), five inputs and five outputs
  each. They read the first and last target of each path from PRC's path object, read only, because PRC has no
  component that gives them. If a PRC update changes that object, their Status line names what is missing and the PRC
  build, and Valid stays `False`.
- The example program takes 928 s instead of 907 s (+2.4 %), and 999 s instead of 971 s with `nc/example_pocket.nc`.

**One spin direction for the spindle (02 SPIN DIRECTION)**
- Every spindle row and the NC file turn the tool's X axis level and toward the robot base, from the middle of the
  stock. Within each tool block of the example A4 now turns at most 12° and A6 at most 33°. The Tool X axis input of
  01 STRATEGY is gone.

**Row 11: tool clearance and one list of every check (11 TOOL CLEARANCE, 11 STATUS)**
- Motion Check (`scripts/motion_check.cs`) goes through PRC's simulation pose by pose and tests what PRC does not: the
  wrist A5 (`!` closer than 20° to straight, STOP closer than 10°), the winding of A4 and A6 within a tool block (`!`
  beyond 90°, STOP beyond 180° or within 5° of an end stop), the collet nut and the tool bodies against the table and
  the jig, the tools against the wood (only the cutter and the bar go in, the rest stays 10 mm clear) and that the
  cutter reaches each cut from its own side. Where the tool turns it adds poses, so no point of a tool jumps more than
  10 mm between two tested poses.
- The limits are named constants at the top of the script, not sliders, so no slider can loosen a safety check. The
  README section "What 11 CHECK tests" lists each with its reason.
- Viewport Status (`scripts/viewport_status.cs`) writes every line, OK, `!` or STOP, into a panel and top left in the
  Rhino viewport, with tags where a line applies. Valid reads `True` only without a STOP.
- The checks run with every solution, no button: from disk the master opens in 0.98 s instead of 0.83 s and solves a
  new program in 0.59 s instead of 0.52 s; the Motion Check itself takes about 0.1 s.

**Depth check (11 DEPTH CHECK, 11 REAL DEPTH)**
- A tilted drill hole leaves room for the collet nut like an inclined slot: its length + 10 mm + nut radius × tan(tilt)
  at most the stickout, with the tilt measured from the surface where the drill goes in. The example's 30° hole raises
  what the cuts need from 90 mm to 93.1 mm of stickout.
- The depth of a pocket, contour or slot is its layer's depth plus how far its point farthest from the stock lies off
  the surface. Above or below the surface, both count as deeper.
- A curve that runs more than 5 mm off the stock somewhere turns orange in 11 REAL DEPTH: a warning.
- On the stock: a curve is kept when one of its points at every eighth of its length lies within 5 mm of the stock
  (before: its middle). A drill line still counts by its entry.

**Operator: the tool check compares the feeds and speeds (03 TOOL CHECK)**
- A team file with a faster cutter feed or plunge, chainsaw feed or retract, or approach speed than the cell's tool set
  is BLOCKED; a slower one is a `!` line. Another spindle rpm is a `!` line; a collet nut larger than the team planned
  with is BLOCKED. The spindle line of the team file now names the approach speed; files saved before 0.16 have none,
  and the check says it did not compare it.
- While every line of 04 CONTROLLER TOOLS is a comment, the tool check shows a `!` line: the robot would move the tools
  as if they weighed 0.001 kg. The README lists filling them in under "before the first run".
- The Override slider in 05 ROBOT INPUT goes up to 25 % instead of 100 %; a higher limit is the operator's decision
  after a dry run.

**Smaller fixes**
- Pull tool set and the team file pull compare the text with LF line ends. A git clone on Windows has CRLF, so Pull
  tool set used to pull the same file again every time and leave a copy in `tools/_kept/`.
- Team Cell and the Pull panel show the file's time on this computer, named so; it is when the file was unpacked or
  pulled, not when the team saved it.
- The four tool blocks share one message for a missing `tools/tool_set.json`. It no longer points the design script
  to a Pull button it does not have.
- `exchange/example.json` is saved again from this master, on `rhino/DW_Example.3dm` with `nc/example_pocket.nc`: 2120
  moves and 999 s, the same as the master shows with that file picked (998.6 s).
- PRC's collision check covers the robot and each tool's stand-in body, not only the robot's links as the README and
  the 10 TOOLS caption said. It does not cover the cutter, the bar or the collet nut: 11 DEPTH CHECK and
  11 TOOL CLEARANCE test those.

**Tested**
- The test battery: master 39 cases (30 before), share 9 (8), operator 38 (30), the single-log design script into the
  master, and the privacy and word scans, in the dev copy and again in a copy of 9e61be7 with only the 0.16 files
  changed. All cases passed in both, and the scans found nothing.
- New master cases: the 15 lines of 11 STATUS all OK on the example; the spindle turns only at its travel height; two
  saw cuts 15° apart turn the saw only at its travel height. And on purpose, each with its own STOP or `!` line: a jig
  post 30 mm beside a hole (STOP, the spindle body touches it), a pocket drawn under the log (STOP, the cutter cannot
  reach it from its side), a flat outline drawn out over the slope of the log (`!`, orange, Valid stays True), the
  pockets spun 120° against the other cuts (`!` wrist winding), a 60 mm drill line at 45° (STOP, too deep; upright it
  is fine) and an NC path 120 mm into the log (STOP from 11 TOOL CLEARANCE, none from 11 DEPTH CHECK).
- New operator cases: a faster cutter feed, a faster approach speed and a smaller collet nut in the team file are
  BLOCKED; a slower chainsaw feed and another rpm give a `!` line; a team file without approach speed gives a note; the
  `!` line while 04 holds only comments goes once a load line is filled in; the tool set with CRLF line ends is not
  pulled again and `tools/_kept/` stays as it was.
- New share case: a fresh save of the example from this master equals `exchange/example.json`: the same 2120 moves, the
  time within 1 s.
- RAPID of the example: the spindle turns twice, by 30° and by 20°, both at its travel height (z 1332.655). 0.15.1
  turned it four times (30°, 30°, 90° and 20°) at z 1030, 50 mm above the log: the first turn is now part of the joint
  move from home, and the 90° turn is gone with the one spin direction. The tool change goes up to the travel
  height, home, the stop, then a joint move to the chainsaw's travel height above its first cut.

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
