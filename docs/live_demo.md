# One live demo

For the teacher, before the teams start: the student path once, with `rhino/DW_Example.3dm` and
`grasshopper/DW_Master.gh` from the release the course uses. No robot, no `DW_Design.gh`, no NC file. It follows the
five steps of [STUDENTS.md](../STUDENTS.md).

**Two sessions:** steps 1–7 and 12 belong to the first session. Steps 8–11, saving, the upload and the viewer, open
the second.

Written from the README, the 0.16.4 test results, the scripts and the canvas file. Nobody has run it in this order
yet: rehearse it once.

| # | The teacher does | The room sees |
|---|---|---|
| 1 | Opens `rhino/DW_Example.3dm`, types `Grasshopper`, opens `grasshopper/DW_Master.gh` | The log on the jig, the drawn cuts in their layer colours, the robot beside it. Top left in the viewport two lines: the first check, "Cutting paths: 18 with the spindle, 1 with the chainsaw", and "OK 15 more checks" |
| 2 | In Rhino's Layers panel switches `DW::Drill` off, then on again (F5 if nothing changes) | The holes leave the program and come back; the spindle count in that line drops meanwhile. A layer is one kind of cut |
| 3 | Zooms to 11 STATUS | **Valid** reads `True`; the panel Report holds every line; the viewport shows the first, every orange or red line and a count of the rest. OK is green, `!` orange (look at it), STOP red |
| 4 | Scrubs the Simulation slider in 10 ROBOT INPUT | The spindle's cuts first, then the chainsaw's cut |
| 5 | In 12 SHARE types the team name `demo`, then moves the pocket outline on `DW::Pocket` 100 mm up, off the log | The outline turns magenta, a STOP line "Curves not on the stock, left out (magenta)", **Valid** reads `False`, Save info reads "Not saved: Valid in 11 STATUS must read True first." |
| 6 | Undoes the move (Ctrl+Z) | **Valid** reads `True` again |
| 7 | Adds a sublayer `depth 45` under `DW::Pocket` and draws a circle, 30 mm across, on the log on it | STOP "Cuts deeper than the cutter reaches"; the circle is red, and 11 WHAT THE CUTS NEED asks for more flute than the cutter has. Say: fix the drawing, never the check. Deletes the circle and the sublayer |
| 8 | Presses **Save team file** in 12 SHARE | Save info reads "Saved demo.json with the program, the cell (4 objects) and 10 drawn operations at …"; `exchange/demo.json` appears |
| 9 | Presses **Check upload** without having uploaded | "demo.json is not on GitHub yet …: upload it from exchange/ on the GitHub page" |
| 10 | On GitHub opens `exchange/`, Add file, Upload files, drops `demo.json`, and does **not** commit | What a team does in step 5. Nothing lands in the public repo |
| 11 | Opens the viewer from the link in the repo's About box (it shows the example team file) | What the operator gets: log, table, jig, the drawn operations in their colours, the robot paths with a timeline |
| 12 | Hands over to the teams: `STUDENTS.md`, save the template under the team name | – |

**Afterwards:** close `DW_Master.gh` without saving (step 5 typed a team name), and delete the local
`exchange/demo.json`.
