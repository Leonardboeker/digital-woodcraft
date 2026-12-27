# Student sheet – Digital Woodcraft

Steps 1–3 are the first session: you draw your cuts in Rhino, and the master turns them into a robot path and checks
it. Steps 4–5, sharing it, come in a second session. The rest is for the operator and the teacher.

**You need** Rhino 8 with Grasshopper, PRC 1.825 with a licence, and for step 5 a GitHub account that has been added
to the repo (ask your teacher). [SETUP.md](SETUP.md) says how to install them and test your laptop: do it before
the first session.

**Get the course version.** On the repo's GitHub page open **Releases**, pick the version your teacher names, download
**Source code (zip)** and unpack it. Not the green Code button: that copy changes during the course.

### 1. Start from the template

Open `rhino/DW_Template.3dm` and save it under your team name (such as `team01`). Import the log file your teacher
gives you (File → Import): the log lands on `DW::Stock`, already in the template's jig. Do not move it: the robot
works in these coordinates. `rhino/DW_Example.3dm` shows how a log lies.

### 2. Draw on the layers

One layer per kind of cut. Draw every cut on the log's surface: a curve that lies away from the log is left out and
drawn magenta. `rhino/DW_Example.3dm` shows one cut on each layer.

| Layer | Draw | Becomes |
|---|---|---|
| `DW::Drill` | a line from the entry down to the bottom of the hole; tilt a level one a little | a hole |
| `DW::Pocket` | a closed, flat outline on the surface | a pocket |
| `DW::Contour` | a curve on the surface | a cut beside it, see below |
| `DW::Slot` | a centre line | a slot as wide as the cutter |
| `DW::Saw` | a flat surface across the log and 50 mm past it: the face you keep, its normal toward the waste, its bottom edge at the depth of the cut | a chainsaw cut |

A contour is cut beside its curve: outside a closed one, right of an open one seen from above in its drawing direction
(`Dir` shows and flips it). A saw surface's normal shows as a red arrow (`Flip` turns it). The saw cuts down to the
surface's bottom edge, so draw it no deeper than you want to cut. Keep every cut at least 10 mm from the table and
the jig: near them the checks stop a tool only when it touches.

Depth: a curve on the sublayer `DW::Pocket::depth 15` is cut 15 mm deep, and the same works for contours and slots;
without one the master's default counts: 8 mm for pockets, 10 for contours, 15 for slots.

### 3. Check: Valid = True

In Rhino type `Grasshopper` and open `grasshopper/DW_Master.gh`; keep it in its folder. It reads your layers by
itself. Press **Pull tool set** in row 01 when the course announces new tool values. Top left in the viewport it
shows the first check, every `!` (orange: look at it) and STOP (red) line, and a green count of the other OK checks.
**Valid** in 11 STATUS reads `True` only without a STOP. A STOP line names the problem; a tag shows where. Most
often a curve is not on the log: move it onto the surface or delete it. Also check that every cut shows its path: a
pocket narrower than the cutter gets none, and no line says so. Then scrub the Simulation slider in 10 ROBOT INPUT
and watch the robot follow your cuts.

### 4. Save the team file (second session)

In **12 SHARE** type the team name your teacher gave you (such as `team01`) and press **Save team file**. It writes
`exchange/<team>.json`, and only while Valid reads `True`. Use only your own team name: an upload with another
team's name replaces that team's file.

### 5. Upload it (second session)

On the repo's GitHub page open `exchange/`, then **Add file → Upload files**, drop your team file, keep **Commit
directly to the main branch** and press **Commit changes**. Then press **Check upload** in 12 SHARE: it says whether
GitHub has exactly your file. The operator at the robot takes it from there.

**Keep in mind:** work in your Rhino file; in the master change nothing but the team name. The repo is public: no
personal details in team or layer names, and never a password. Everything here has run in simulation only, and the
tool values are placeholders until the cell is measured: the operator checks every file again before it runs.
Stuck? Ask your teacher or read the [README](README.md).
