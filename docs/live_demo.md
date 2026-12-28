# One live demo

For the teacher, before the teams start: the student path once, with `rhino/DW_Example.3dm` and
`grasshopper/DW_Master.gh` from the release the course uses. No robot, no `DW_Design.gh`, no NC file. It follows the
five steps of [STUDENTS.md](../STUDENTS.md).

**Two sessions:** steps 1–8 belong to the first session. Steps 9–13, saving, the upload and the viewer, open the
second.

Every step but the upload page (11) has been tried on a laptop, but nobody has shown it to a class yet: rehearse it
once. The projector shows Rhino and Grasshopper side by side.

| # | The teacher does | The room sees |
|---|---|---|
| 1 | Starts *Parametric Robot Control* (PRC's window stays open), opens `rhino/DW_Example.3dm`, types `Grasshopper`, opens `grasshopper/DW_Master.gh` | The log on the jig, the drawn cuts in their layer colours, the robot beside it. Top left in the viewport two lines: the first check, "Cutting paths: 18 with the spindle, 1 with the chainsaw", and "OK 16 more checks" |
| 2 | In Rhino's Layers panel switches `DW::Drill` off, then on again (F5 if nothing changes) | The holes leave the program and come back; the spindle count in that line drops meanwhile. A layer is one kind of cut |
| 3 | Zooms to 11 STATUS | **Valid** reads `True`; the panel Report holds every line; the viewport shows the first, every orange or red line and a count of the rest. OK is green, `!` orange (look at it), STOP red |
| 4 | Scrubs the Simulation slider in 10 ROBOT INPUT | The spindle's cuts first, then the chainsaw's cut |
| 5 | Selects the pocket outline on `DW::Pocket`, types `Move`, then `0`, then `0,0,100`: 100 mm up, off the log | The outline turns magenta with the tag "left out: not on the stock", a STOP line starts with "Curves left out", **Valid** reads `False` |
| 6 | Undoes the move (Ctrl+Z) | **Valid** reads `True` again |
| 7 | Right-clicks `DW::Pocket` → New Sublayer, names it `depth 45` and makes it the current layer. Types `Circle`, then `1773,60,971.3` (a free spot on the log), then `15` | STOP "Cuts deeper than the cutter reaches"; the circle is red, and 11 WHAT THE CUTS NEED asks for more flute than the cutter has. Say: fix the drawing, never the check. Deletes the circle, makes `DW::Pocket` the current layer again, then deletes the sublayer |
| 8 | Hands over to the teams: `STUDENTS.md`, open the template, save it under the team name, import the log | The second side of the sheet shows how to draw on a round log |
| 9 | Second session: opens the example and the master again, types the team name `demo` in 12 SHARE and presses **Save team file** | Save info reads "Saved demo.json with the program, the cell (4 objects) and 10 drawn operations at …"; `exchange/demo.json` appears. While Valid reads `False` it would say "Not saved: Valid in 11 STATUS must read True first." |
| 10 | Presses **Check upload** without having uploaded | "demo.json is not on GitHub yet …: upload it from exchange/ on the GitHub page" |
| 11 | On GitHub opens `exchange/`, Add file, Upload files, drops `demo.json`, and does **not** commit | What a team does in step 5. Nothing lands in the public repo |
| 12 | Opens the viewer from the link in the repo's About box (it shows the example team file) | What the operator gets: log, table, jig, the drawn operations in their colours, the robot paths with a timeline |
| 13 | Hands over to the teams: save, upload, Check upload | – |

**Afterwards:** close `DW_Example.3dm` and `DW_Master.gh` without saving, and delete the local `exchange/demo.json`.
