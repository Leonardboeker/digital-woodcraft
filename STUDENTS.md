# Student sheet – Digital Woodcraft

Steps 1–3 are the first session: you draw your cuts in Rhino, and the master turns them into a robot path and checks
it. Steps 4–5, sharing it, come in the second session. **How to draw each cut on a round log is on the
[other side](#drawing-on-a-round-log).**

**You need** Rhino 8, PRC with a licence, and the course files, unpacked: [SETUP.md](SETUP.md) says how, before the
first session. For step 5 one person per team also needs a GitHub account that has been added to the repo.

### 1. Start from the template

In your course folder open `rhino/DW_Template.3dm` and save it under your team name (such as `team01`). Import the
log file your teacher gives you (File → Import): it lands on `DW::Stock`, already in its place on the jig. Then save
again. Do not move the log: the robot works in these coordinates. The table and the jig are locked.

### 2. Draw on the layers

One layer per kind of cut. Make that layer the current one (the check mark in the Layers panel) and draw on the log's
surface: a curve that lies away from the log is left out and drawn magenta. `rhino/DW_Example.3dm` shows one cut on
each layer. Leave the other `DW::` layers as they are.

| Layer | Draw | Becomes |
|---|---|---|
| `DW::Drill` | a line (no circle) from the entry down to the bottom of the hole | a hole |
| `DW::Pocket` | a closed, flat outline on the surface | a pocket |
| `DW::Contour` | a flat curve on the surface | a cut beside it: outside a closed curve, right of an open one |
| `DW::Slot` | a centre line | a slot as wide as the cutter |
| `DW::Saw` | a flat surface across the log and 50 mm past it: the face you keep | a chainsaw cut |

Pockets, contours and slots are cut from straight above; the cutter is 10 mm wide. **Depth** counts down from your
curve: 8 mm for pockets, 10 for contours, 15 for slots. For another depth put the curve on a sublayer: right-click
`DW::Pocket` → New Sublayer and name it `depth 15`. With this cutter a milled cut can be 38 mm deep and a hole 90 mm.
Keep every cut at least 10 mm from the table and the jig: near them the checks stop a tool only when it touches.

### 3. Check: Valid = True

Start *Parametric Robot Control* and leave its window open. In Rhino type `Grasshopper` and open
`grasshopper/DW_Master.gh` (File → Open Document). It reads your layers by itself. The status is at the top left of
the Rhino viewport: green is fine, orange (`!`) means look at it, red (STOP) must be solved. **Valid** in 11 STATUS
reads `True` only without a STOP and once PRC has simulated your cuts. A STOP line names the problem, and a tag in the
drawing shows where. Then look for the path of every cut, scrub the Simulation slider in 10 ROBOT INPUT and watch the
robot follow your cuts. The panel *Time (s)* in 11 STATUS is the time on the robot: a large, deep pocket can take an
hour. Press **Pull tool set** in row 01 when your teacher announces new tool values.

### 4. Save the team file (second session)

In **12 SHARE** double-click the Team name panel, type the name your teacher gave you (such as `team01`) and press
**Save team file**. Save info must read "Saved …": it writes `exchange/team01.json` in your course folder, and only
while Valid reads `True`. Change the drawing later, and Save info asks you to save again. Use only your own team name:
an upload under another name replaces that team's file.

### 5. Upload it (second session)

On the repo's GitHub page open `exchange/`, then **Add file → Upload files**, drop your team file, keep **Commit
directly to the main branch** and press **Commit changes**. Then press **Check upload** in 12 SHARE: it says whether
GitHub has exactly your file. The operator at the robot takes it from there.

**Keep in mind:** work in your Rhino file. In the master leave the wires and every slider but *Simulation* alone. The
repo is public: no personal details in team or layer names, and never a password. Everything here has run in
simulation only, and the tool values are placeholders until the cell is measured: the operator checks every file again
before it runs.

## Drawing on a round log

A curve drawn in the Top view lies at height 0, far below the log. So first let Rhino hold your clicks on the log:

1. Type `SelMesh`: it selects the log.
2. Type `SnapToMeshObject` and press Enter once more when it asks for an offset.

From now on every point you **click** lies on the log (a point you type does not). To switch it off again, press Esc,
type `SnapToMeshObject` and press Enter once more.

Draw in the **Top** view and click on the log's highest line, along its middle.

| Cut | In Rhino |
|---|---|
| Hole | `Line`: click where it starts, type `r0,0,-60`, press Enter. That is 60 mm straight down. `r30,0,-52` tilts it by 30° |
| Pocket | `Circle`: click the middle, type the radius. Or `Rectangle`, option *Center*: click the middle, type the size across the log, then along it. The outline is flat, at the height of your click |
| Contour | the same as a pocket. For an open one `Line`: two clicks along the log. `Dir` shows its direction and flips it; the cut is on its right |
| Slot | `Line`: two clicks along the log |
| Saw cut | Switch the snap off. In the **Front** view `Plane`: click one corner above the log and 50 mm beside it, then the opposite corner 50 mm beside its other side, at the depth of the cut. It stands at the middle of the table: in the Top view `Move` it along the log |

- **Orange curve.** A round log falls away beside its highest line. Where a curve lies more than 5 mm above or below
  the bark it turns orange: the cut is that much shallower or deeper there. That is a hint, not an error. A flat
  pocket on a thin log nearly always shows it.
- **Not flat.** Do not use `Project` for a pocket or a contour: the outline then follows the bark, so it is no longer
  flat. `Project` also draws a second curve on the underside.
- **Saw cut.** Its bottom edge is the depth of the cut, so draw it no deeper than you want. With the master open, a
  red arrow shows its normal: it must point toward the waste. `Flip` turns it.
- **A side of the log** that faces down or sideways cannot be reached. The log would have to be turned on the jig.

### What the status says

| You see | It means |
|---|---|
| `Cutting paths: 0` | Nothing is drawn on the cut layers yet, or the curves were left out |
| `Curves left out` (magenta) | The tag on the curve says why: it is not on the log, not flat, not closed, crosses itself, is too narrow for the cutter, or is a hole but no straight line. Draw it again with the snap on, or delete it |
| `Objects on unknown DW layers` | A red tag marks the object. It lies on a wrong or misspelt layer, or it is the wrong kind: a hole is a straight line, a saw cut one flat surface, the other cuts are curves drawn in the Top view |
| `Cuts deeper than the cutter reaches` (red) | Make the cut less deep |
| `PRC has not simulated this program yet` or `Server connection lost` | PRC is still calculating, or its window was closed. Wait a moment, then press F5 in Grasshopper. If the line stays, or no status shows at all, start *Parametric Robot Control* and press F5 again |

More lines and what to do: [common problems](docs/agents-problems.md). Still stuck? Ask your teacher.
