# Guide for AI assistants: common problems

This file belongs to [AGENTS.md](../AGENTS.md), the guide for AI assistants in this repo. Read that first: its
section 2 holds the safety rules, and they hold for everything here. Names are written as there: code font for a
file, a layer, a key, a command or a message, italics for a name on a Grasshopper canvas, bold for a button. This file
describes **version 0.16.4**.

A status line starts with OK, `!` or STOP. The table quotes the words that follow. What each line tests:
[the checks](agents-checks.md#what-the-checks-cover-in-this-version). Words such as stickout or TCP: the
[glossary](agents-reference.md#glossary).

| What the student sees | Why | What to do |
|---|---|---|
| A *Tool Value* block is red or shows `no value`. Message: `No tools/tool_set.json next to this file's folder` or `Save this .gh file inside your copy of the repo first.` | The `.gh` file was opened outside the repo folder. The blocks look for `tools/` next to `grasshopper/` | Open the `.gh` files from the unpacked repo folder, with `tools/` next to `grasshopper/`. `DW_Design.gh` has no Pull button |
| After a design push the master shows many orange warnings: `failed to collect data` | Rows with nothing to do have no data. That is expected | Read *Valid* and the list in *11 STATUS*. They are what count. Then look at the viewport: every cut that was drawn must show its path, in the colour of its layer |
| An orange warning on a path block: `No Cartesian motions were collected; no motion group is output.` | A row has no paths. That is expected when nothing was drawn for that row. Row 09 has none until an NC file is picked | Nothing. If something was drawn for that row, it was left out: read the list in *11 STATUS* |
| In `DW_Design.gh` the wires of row 01 are orange | Row 01 is switched off | Nothing |
| The operator's *Team file check* says `! Cell differs.` | The open Rhino file holds another cell than the one the team planned on. Example: `exchange/example.json` was made on `rhino/DW_Example.3dm`, so it differs on the assembly file | Open the Rhino file of the real cell. If the cell really differs, the operator decides |
| *Valid* reads `False` | One line of the list in *11 STATUS* starts with STOP | Find that line, then fix the drawing (the rows below) |
| STOP: `Cutting paths: 0 with the spindle, 0 with the chainsaw` | Nothing is drawn on the operation layers, or everything was left out | Draw a cut, or read the next row |
| STOP: `Curves not on the stock, left out (magenta)` | No tested point of the curve lies within 5 mm of the wood: the 5 mm rule in [AGENTS.md, section 6](../AGENTS.md#6-the-layers). Or a leftover lies somewhere | Move the curve onto the wood, or delete the leftover |
| `!`: `Curves cut deeper or shallower than their layer says, more than 5 mm off the stock (orange)` | The curve is kept, but somewhere it runs more than 5 mm off the wood. A flat outline on a round log does this | Look at the orange curve. If the depth there is not what the team wants, draw the curve closer to the surface |
| STOP: `Saw cuts that cannot run (red, see 08 SAW CHECK)` | See the panel *Saw check, one line per cut* | Draw the surface again: across the whole log, past the far side, clear of the table and the jig |
| STOP: `Cuts deeper than the cutter reaches (red, see 11 DEPTH CHECK)` | A cut is deeper than the cutter allows. A curve off the surface counts as deeper, and a tilted drill line needs more room: [limits](agents-checks.md#limits-of-the-machine-and-the-tools) | Make the cut shallower: another depth sublayer, or the depth slider. Or draw the curve on the surface. A drill hole is as deep as its line: draw it shorter. Never the check |
| STOP: `Objects on unknown DW layers, with unreadable depth names or saw lines` | A typo in a layer name, a sublayer such as `depth 5mm`, or a line on `DW::Saw` | Fix the layer name, or draw the saw cut as a surface |
| STOP: `Robot positions colliding` or `Robot positions out of reach` | The robot cannot make that move in this cell | Move or turn the feature. If the cell is the reason, ask the instructor |
| `!`: `Robot positions near a singularity (PRC)` | PRC marks poses where the axes cannot keep the programmed speed. It only warns | Scrub the *Simulation* slider through those moves and watch the wrist. In doubt ask the instructor |
| A line about the wrist: `Wrist A5 comes down to`, `comes within … deg of its end stop` or `Wrist winding` | The wrist is almost straight, A4 or A6 is near its end stop, or one of them winds up within a tool block. STOP or `!` by [the fixed limits](agents-checks.md#the-limits-are-fixed) | A STOP for A5 or an end stop says `Turn the cut or the log.` Turning the cut means drawing it at another angle. Turning the log is another clamping: ask the instructor. A STOP for the winding names no fix: tell the instructor, with the text of the line. A `!` line says to watch that move on the robot: pass it on to the instructor |
| STOP: `touches the table or the jig` | A tool would touch the table or the jig at the poses with red tags | Move the cut away from the jig. Never move the table or the jig in the file |
| STOP: `comes closer than … mm to the wood` | The collet nut or a tool body would come within 10 mm of the wood. The line says why: `the cut is deeper than the cutter reaches, or the tool passes the log` | Make the cut shallower, or move it away from the wood the tool passes |
| STOP: `the cut lies on a side the tool cannot reach` | The cutter would have to go through wood to reach the cut | The line says `Draw it on the upper side or turn the log.` Turning the log is another clamping: ask the instructor |
| `!`: `The stock mesh is not closed` | The stock is a mesh with holes, such as a raw scan. The two wood tests may miss cuts | The line names `ShrinkWrap`. Close the mesh together with the instructor: it must still be the real log, in the same place |
| `!`: `NC file` and `capped at` | Moves in the NC file ask for more than the feed the master uses. They are capped | Nothing blocks. The team sets its feeds in its CAM: the README's note on row 09 says how |
| STOP: `NC file` and `rapid move (G0)` | A rapid move of the NC file ends below the NC zero, or passes through the log | The line says `change the file.` The team does that in its CAM: rapid moves stay above the log. An assistant does not rewrite the file ([AGENTS.md, section 8](../AGENTS.md#8-what-never-to-touch-and-why)) |
| STOP: a line that names *Safe Moves Spindle* or *Safe Moves Chainsaw* | The block cannot read a path, or an input is missing. Another PRC build can cause it | Nothing to fix in the drawing. Tell the instructor, with the text of the line |
| A pocket gives no path, or a wrong one | A pocket outline must be closed and flat | Draw a closed flat outline |
| A STOP line in *04 STATUS* | The line says why: [all seven](agents-checks.md#the-design-script-04-status) are listed | Fix that in Rhino, then read the status again |
| `!` in *04 STATUS*: `drill line(s) too steep for the nut, left out` | The line is tilted so far that the nut leaves less than 10 mm of pilot hole: [limits](agents-checks.md#limits-of-the-machine-and-the-tools) | Draw the line less tilted against the surface. If the hole is left out on purpose, say so: it is not pushed |
| The OK line of *04 STATUS* counts fewer curves than were drawn for the log | A curve on a layer the design script does not read is not read at all, and no line names it: a typo, or a sublayer that is not `depth` and a number. Or the curve went to another log | Check the layer name in Rhino, then read *04 OPERATION -> LOG* |
| A saw surface shows `no log name, not pushed` | It has no name | Properties, Name: the log it belongs to, for example `L03` |
| A curve shows `none` in *04 OPERATION -> LOG* | It is further from every placed log than the *Assignment distance (mm)* | Move it onto its log, or give it the log's name |
| The push does nothing | A STOP line holds it, or a Rhino command is still running | Read the status. Press Esc, then push again |
| *Save info* says `Not saved: Valid in 11 STATUS must read True first.` | *Valid* reads `False` | Fix the drawing first |
| The operator's *Tool check* shows `BLOCKED` with a feed or a speed | The team planned with a faster feed or speed than the cell's tool set allows: its copy of the tool set is not the cell's | The team presses **Pull tool set** in the master, checks again and saves a new team file |
| The operator's *Tool check* shows another `BLOCKED` line | The cutter, the tool numbers, the chainsaw bar or a TCP differ from the team's tool set, or the cuts need more stickout or flute than the mounted cutter has | The operator mounts the cutter the team planned with, or the team pulls the tool set and plans again |
| The viewer shows nothing when `index.html` is opened from the folder | A browser loads its modules only from a server | In the repo folder run `python -m http.server 8000`, then open `http://localhost:8000/viewer/?team=example` |
