# One live demo

For the teacher, before the teams start: the student path once, with `rhino/DW_Start.3dm`, `grasshopper/DW_Design.gh`
and `grasshopper/DW_Master.gh` from the release the course uses. No robot and no NC file. It follows the six steps of
[STUDENTS.md](../STUDENTS.md).

**Two sessions:** steps 1–10 belong to the first session. Steps 11–15, saving, the upload and the viewer, open the
second.

Every step but the upload page (13) has been tried on a laptop, but nobody has shown it to a class yet: rehearse it
once. The projector shows Rhino and Grasshopper side by side.

| # | The teacher does | The room sees |
|---|---|---|
| 1 | Starts *Parametric Robot Control* (PRC's window stays open) and opens `rhino/DW_Start.3dm` | Ten logs with bark and names, beside them the table with the jig. The orange line on each log is the side the robot reaches, the circle on the floor is the robot's place |
| 2 | Turns and moves a log with the Gumball, then undoes it (Ctrl+Z) | A log is one block: its name and its orange line go with it |
| 3 | Makes `ASM::Pocket::depth 30` the current layer and clicks into the Top view. Types `Circle`, then `200,4260`, then `60`. Makes `ASM::Drill` the current layer, types `Line`, then `BothSides`, then `-300,4260`, then `r0,0,300` | One layer is one kind of cut: a pocket and a hole in L24. Both start above the log; the height does not matter |
| 4 | Types `Grasshopper` and opens `grasshopper/DW_Design.gh` | A tag `L24` at both cuts, and top left in each view a red line: no cut yet for L21, the log the script starts with |
| 5 | In 00 INPUT double-clicks *Active log*, types `L24` and presses OK | The line turns green: "OK Ready to push L24: 1 drill line(s), 1 curve(s), 0 saw surface(s)" |
| 6 | Presses **Push the active log to the DW layers** | L24 lies on the jig, with its cuts |
| 7 | Opens `grasshopper/DW_Master.gh`, zooms to 11 STATUS | The robot beside the jig. **Valid** reads `True`; the panel Report holds every line, the viewport the first one, every orange or red line and a count of the rest. OK is green, `!` orange (look at it), STOP red |
| 8 | Scrubs the Simulation slider in 10 ROBOT INPUT | The spindle drills the hole, then clears the pocket |
| 9 | Makes a mistake on purpose: right-clicks `ASM::Pocket` → New Sublayer, names it `depth 45` and moves the circle there (Properties, Layer). Pushes again in `DW_Design.gh`, then F5 in the master | STOP "Cuts deeper than the cutter reaches"; the circle on the jig is red, and **Valid** reads `False`. Say: fix the design, never the check. Moves the circle back to `depth 30`, pushes, F5: **Valid** reads `True` again |
| 10 | Hands over to the teams: `STUDENTS.md`, open the start file, save it under the team name | The second side of the sheet shows how to draw each cut |
| 11 | Second session: with the same drawing, log and master open, types `demo L24` in 12 SHARE, presses OK and then **Save team file** | Save info reads "Saved demo_l24.json with the program, the cell (4 objects) and 2 drawn operations at …"; `exchange/demo_l24.json` appears. While Valid reads `False` it would say "Not saved: Valid in 11 STATUS must read True first." |
| 12 | Presses **Check upload** without having uploaded | "demo_l24.json is not on GitHub yet …: upload it from exchange/ on the GitHub page" |
| 13 | On GitHub opens `exchange/`, Add file, Upload files, drops `demo_l24.json`, and does **not** commit | What a team does in step 6. Nothing lands in the public repo |
| 14 | Opens the viewer from the link in the repo's About box (it shows the example team file) | What the operator gets: log, table, jig, the drawn operations in their colours, the robot paths with a timeline |
| 15 | Hands over to the teams: save, upload, Check upload | – |

**Afterwards:** close `DW_Start.3dm` and both Grasshopper files without saving, and delete the local
`exchange/demo_l24.json`. For the second session save the Rhino file under another name.
