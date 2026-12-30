# Student sheet – Digital Woodcraft

You design with ten logs, draw your cuts on them, and two Grasshopper scripts turn the cuts into a robot path and check
it. Steps 1–5 are the first session; step 6, sharing it, comes in the second. **How to draw each cut is on the
[other side](#drawing-the-cuts).**

**You need** Rhino 8, PRC with a licence, and the course files, unpacked: [SETUP.md](SETUP.md) says how, before the
first session. For step 6 one person per team also needs a GitHub account that has been added to the repo.

### 1. Open the start file

In your course folder open `rhino/DW_Start.3dm` and save it under your team name (such as `team01`). Your design is only
in this file: keep one per team and save it often. Ten logs, L21 to L30, lie there with their names. Beside them stands
the table with the jig, which holds one log for the robot. The circle on the floor is the robot's place: build your
design outside it.

### 2. Design with the logs

Move and turn the logs and put them together: `Move`, `Rotate`, `Rotate3D` or the Gumball. Each log is a real piece of
wood that exists once, so never copy, scale or mirror it. The **orange line** marks the side the robot can reach: turn
it to where you want to cut. Sketch as much as you like on the layer `SKETCH`; the scripts do not read it.

### 3. Draw the cuts

One layer per kind of cut. Make that layer the current one (the check mark in the Layers panel) and draw over the log
in the Top view, from the side of its orange line. The height does not matter: the script lays your curve on the bark.

| Layer | Draw | Becomes |
|---|---|---|
| `ASM::Drill` | a line through the log | a hole in every log it passes, up to 60 mm deep |
| `ASM::Pocket` | a closed outline: circle, rectangle, polyline | a pocket, 8 mm deep |
| `ASM::Slot` | a line or a curve | a slot as wide as the cutter (10 mm), 15 mm deep |
| `ASM::Saw` | a flat surface across the log | a chainsaw cut |

For another depth draw on a sublayer: `depth 30` and `depth 20` are there. For your own, right-click `ASM::Pocket` →
New Sublayer and name it `depth 15`. A pocket or slot can be at most 38 mm deep.

### 4. Put a log on the jig

In Rhino type `Grasshopper` and open `grasshopper/DW_Design.gh` (File → Open Document). At its top left, in 00 INPUT,
double-click *Active log*, type the name of the log you want to cut (such as `L24`) and press OK. Below it type your
team name. In Rhino every cut now has a tag with the name of its log (no tag: it lies on a layer the script does not
read), and the status is at the top left of each view: green is fine, orange (`!`) means look at it, red (STOP) must be
solved. When it says **Ready to push**, press **Push the active log to the DW layers**. The log lies on the jig, with its
cuts.

### 5. Check: Valid = True

Start *Parametric Robot Control* and leave its window open. Open `grasshopper/DW_Master.gh` as well. It reads the log on
the jig by itself. **Valid** in 11 STATUS reads `True` only without a STOP and once PRC has simulated your cuts. A STOP
line names the problem, and a tag in the drawing shows where. Then scrub the Simulation slider in 10 ROBOT INPUT and
watch the robot follow your cuts. *Time (s)* in 11 STATUS is the time on the robot: a large, deep pocket can take an hour.

Something to change, or the next log? Change your design, go back to `DW_Design.gh`, push again, then press **F5** in
the master.

### 6. Share it (second session)

In **12 SHARE** of the master double-click the Team name panel, type your team and the log (such as `team01 L24`),
press OK and then **Save team file**. It writes `exchange/team01_l24.json` in your course folder, only while Valid
reads `True`. **Change the log in this name for every log**: the same name replaces the last file. On the repo's
GitHub page open `exchange/`, then **Add file → Upload files**, drop the file, keep **Commit directly to the main
branch** and press **Commit changes**. Then press **Check upload** in 12 SHARE: it says whether GitHub has exactly
your file. Use only your own team name: an upload under another name replaces that team's file.

**Keep in mind:** work in your Rhino file. In the scripts leave the wires alone, and every slider but *Simulation*. The
repo is public: no personal details in team or layer names, and never a password. Everything here has run in simulation
only, and the tool values are placeholders until the cell is measured: the operator checks every file again.

## Drawing the cuts

Draw while the log lies flat, as in the start file. To move or turn it later, select the log **with** its cuts.

| Cut | In Rhino |
|---|---|
| Hole | Top view, `Line`: choose *BothSides*, click on the log, type `r0,0,300`, press Enter. That is a line straight through the log. To tilt it, up to 35 degrees, `Rotate` it in the Front or Right view, around the point where it enters the log |
| Pocket | Top view, `Circle`: click the middle, type the radius. Or `Rectangle`, or a closed `Polyline` |
| Slot | Top view, `Line`: two clicks |
| Saw cut | Right view: the logs show their round ends. `Plane`: click above the log and 50 mm beside it, then 50 mm beside its other side at the depth of the cut. In the Top view `Move` it along the log |

- **On a log you have turned or lifted** first set the drawing plane: `CPlane`, option *3Point*, and click three
  corners of the log's name plate with the object snap *End*. `CPlane`, option *World*, *Top* sets it back.
- **Two logs meet.** Where two logs touch, a curve goes to the log whose orange line is nearer; its tag says which. To
  decide yourself, type the log's name into Name in Properties. For a lap joint draw the outline twice, once for each log.
- **Depth** counts down from where the curve touches the log. A round log falls away beside its orange line, so the cut
  is less deep there. The master marks such a curve orange: a hint, not an error.
- **Saw cut.** Its bottom edge is the depth of the cut. In the master a red arrow shows its direction: it must point to
  the waste. `Flip` turns the surface in your design; then push again. Keep it 50 mm away from the blocks of the jig.

### What the status says

| You see | It means |
|---|---|
| `has no cut yet` | No cut belongs to the active log. Draw one over it on an `ASM` layer, not on `SKETCH`, or change *Active log* |
| `cut(s) belong to no log` | The tag `! no log` marks it: too far from every log, a hole that is not a line through a log, or a hole with the name of a log it does not pass |
| `curve(s) miss the log` | Seen from above the log, the curve lies beside it. Move it over the log |
| `drill line(s) left out` | The robot drills from the side of the orange line. Draw a straight line from there, outside the wood, and more upright. A hole into the end of a log is drilled by hand |
| `on a layer that is not read` | Its layer has a name the script does not know: a depth layer is named `depth 15`, with the space. Or it lies among the logs, on `ASM::Logs` |
| `is placed 2x` | The log was copied. Delete one of the two |
| `Data conversion failed` | An object of the wrong kind lies on a layer, such as a curve on `ASM::Logs` or a point on `ASM::Drill`. Delete it or move it to `SKETCH` |
| Master: `Curves left out` (magenta) | The tag says why: not flat, not closed, crosses itself, or too narrow for the cutter |
| Master: `Cuts deeper than the cutter reaches` (red) | Make the cut less deep |
| Master: `PRC has not simulated this program yet` or `Server connection lost` | PRC is still calculating, or its window was closed. Wait a moment, then press F5. If it stays, start *Parametric Robot Control* and press F5 again |

More lines and what to do: [common problems](docs/agents-problems.md). Still stuck? Ask your teacher.
