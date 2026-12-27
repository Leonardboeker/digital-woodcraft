# Example joints

Eight ways to join logs, from a pair of rafters to a cove as in a log cabin. Each one is drawn the way the design
script reads it (log blocks on `ASM::Logs`, your lines and surfaces on the `ASM::` layers), pushed log by log with
`grasshopper/DW_Design.gh` and checked with `grasshopper/DW_Master.gh`.

- **Simulation only.** Every log that is cut reads Valid in 11 STATUS with the placeholder tool set. Nothing was cut
  on the robot. Times are simulated program times and will differ with the real tools.
- **Not for the first sessions.** The design script is [a proposal](../README.md#dw_designgh--a-proposal), not a fixed
  part of the seminar. The first sessions use the [student sheet](../STUDENTS.md).

![The eight joints, put together](img/examples/overview.jpg)

Open `rhino/DW_Example_Joints.3dm` to see how every joint is drawn (zoom extents if they are out of view).

| | Joint | You draw, per log | The robot uses | Simulated time per log | Level |
|---|---|---|---|---|---|
| A | [Rafter pair](#a-rafter-pair) | 2 saw surfaces | chainsaw | 4 min | core |
| B | [Mortise with a loose tenon](#b-mortise-with-a-loose-tenon) | 1 pocket outline | spindle | 4 min | core |
| C | [Slot and boards](#c-slot-and-boards) | 2 saw surfaces, 1 slot line | chainsaw, spindle | 11 min | advanced |
| D | [Mitre corner](#d-mitre-corner) | 1 saw surface, 1 drill line | chainsaw, spindle | 3 min | advanced |
| E | [Cross lap, sawn](#e-cross-lap-sawn) | 10 saw surfaces | chainsaw, then a chisel by hand | 8–9 min | core |
| F | [Saddle notch](#f-saddle-notch) | 2 saw surfaces, upper log only | chainsaw | 3 min | core |
| G | [Cove, as in a log cabin](#g-cove-as-in-a-log-cabin) | 14 slot lines (upper log), 2 drill lines (both) | spindle | 2 h upper log, 1.5 min lower | advanced, long |
| H | [Hollow](#h-hollow) | 1 pocket outline | spindle | 17 min | core |

## A log is a block

- A log is stored once, as a block (L01 … L20) with its axis and its scan. Insert it on `ASM::Logs`, then move and
  turn it. Never scale or mirror it.
- What you draw stays in the assembly next to the log. The push takes each line and surface back into the log's own
  frame and lays both on the jig. So move a log together with its drawing.
- One block is one real log. `DW_Design.gh` refuses to push a log that is placed twice: for several equal parts, use
  several logs.

## The workflow

1. **Place** log blocks on `ASM::Logs`: `Insert` one of L01 … L20, then `Move` and `Rotate` it.
2. **Draw** on the `ASM::` layers (the table in the [README](../README.md#quick-start)), or let
   [the joint blocks](#draw-with-grasshopper-dw_joint_blocksgh) draw for you.
3. **Push** one log with `DW_Design.gh`: type its name into *Active log* and your team name into *Team name*, both in
   *00 INPUT* at the top left of the canvas, then press *Push the active log to the DW layers*.
4. **Check** in `DW_Master.gh`: F5, then Valid in 11 STATUS must read `True`.
5. **Share** in 12 SHARE: type team and log, for example `Team A L03`, and press *Save team file*. One team file per
   log.

## Draw with Grasshopper: DW_Joint_Blocks.gh

`grasshopper/DW_Joint_Blocks.gh` uses only Grasshopper's own components. It reads two log blocks, finds where the
logs cross and draws four operations there. The blocks are meant to be copied and changed; double-click a cluster to
see how it reads a log. The small named boxes at the left edge of a group (*crossing*, *along A*, *mesh B* …) carry
values from groups 2 and 3. Most of their wires are hidden, so that none runs across a heading: select a box to see
where its value comes from.

![The joint blocks in Grasshopper](img/canvas_joint_blocks.png)

**To try it,** open `rhino/DW_Example_Joints.3dm`, then the blocks file: it is set to the two spare logs that cross at
the left (*Try the joint blocks here*). With your own logs:

1. Place two crossing log blocks on `ASM::Logs`. Turn log B over: its scanned side must face log A.
2. In Grasshopper, right-click **Log A** → *Set one Block Instance* and click the first log. Same for **Log B**.
3. Move the sliders. The preview shows the saw surface (yellow), the pocket outlines (orange), the groove (pink) and
   the screw line (red). The panel says whether log B is the right way round.
4. In the red group of the operation you want, right-click **Bake me** → *Bake…*. It lands on its `ASM::` layer with
   the log's name. Delete an old result before you bake a new one.
5. Push each log and check it.

| Block | What it draws | Log |
|---|---|---|
| A Saw cut | a flat surface across the log, at a distance from the crossing, turned by the mitre angle | A |
| B Pocket | the same outline on each log, for a loose tenon | A and B |
| C Groove | a centre line along the top, for boards or a tongue | A |
| D Screw | a line from outside log B into log A | A |

The pocket block sets each outline halfway into the round of the log, not on its highest point, so that the corners
stay close to the wood (under 4 mm on the two spare logs at the default size). The depth counts from the outline: at the
top of the log the pocket is a few mm deeper than the number.

## The joints

### A. Rafter pair

![Rafter pair](img/examples/joint_A.jpg)

- **Draw:** two logs leaning together, each turned so that its scanned side looks out of the gable. Per log, two saw
  surfaces on `ASM::Saw`, named after the log: an upright cut at the ridge and a level cut at the foot.
- **Robot:** both cuts stand upright on the jig, the easiest kind for the chainsaw.
- **Then:** lean them together. There is no screw in this example: on the jig it would lie flat, which the robot
  cannot drill.

### B. Mortise with a loose tenon

![Mortise with a loose tenon](img/examples/joint_B.jpg)

- **Draw:** two crossing logs, the upper one turned over. One 50 × 50 mm outline with round corners on each log, named
  after the log, on `ASM::Pocket::depth 30`, where the logs touch.
- **Robot:** one pocket per log, 30 mm deep.
- **Then:** a hardwood plug, 49 × 49 × 58 mm, holds the two logs.

### C. Slot and boards

![Slot and boards](img/examples/joint_C.jpg)

- **Draw:** two posts, each with its scanned side towards the other. Per post, a saw surface at the foot and one at the
  head, and one slot line on `ASM::Slot::depth 30` on the face that looks at the other post.
- **Robot:** the chainsaw trims the ends, the spindle cuts the slot (as wide as the cutter, 10 mm with the
  placeholder tools).
- **Then:** set six boards, 9 × 130 mm, into one slot and bring the second post in. The boards on `PARTS` carry their
  sizes in their names.

### D. Mitre corner

![Mitre corner](img/examples/joint_D.jpg)

- **Draw:** two logs on the ground at a right angle. Per log, one saw surface on the 45° plane, and one drill line
  tilted 30° that starts above the log and crosses the joint.
- **Robot:** one cut and one pilot hole per log. A screw that leans more needs a shorter pilot hole.
- **Then:** two long screws, one from each log. Only the log a screw starts in has a pilot hole.

### E. Cross lap, sawn

![Cross lap](img/examples/joint_E.jpg)

- **Draw:** two logs crossing at a right angle, the upper one turned over. Per log, ten saw surfaces on `ASM::Saw`:
  the two shoulders of a notch as wide as the other log and a comb of cuts between them, all 60 mm deep.
- **Robot:** ten chainsaw cuts per log.
- **Then:** knock out the fins with a chisel and lay the upper log into the lower one.

### F. Saddle notch

![Saddle notch](img/examples/joint_F.jpg)

- **Draw:** a V across the upper log: two saw surfaces at 90°, about 100 mm deep. The lower log is not cut.
- **Robot:** two chainsaw cuts.
- **Then:** the V sits on the round back of the log below.

### G. Cove, as in a log cabin

![Cove](img/examples/joint_G.jpg)

Long and approximate: plan it as one special piece, not as a whole wall.

- **Draw:** the upper log turned over, lying 20 mm into the lower one. Fourteen slot lines on its underside, 8 mm apart,
  each on the `ASM::Slot::depth …` sublayer that matches how far the lower log reaches there (5 to 30 mm). Two upright
  drill lines through both logs, without names, so that each log gets its pilot holes.
- **Robot:** about two hours for the upper log, in grooves, not as one smooth curve.
- **Then:** the upper log rests on the edges of the cove, two screws hold it. Expect some fitting by hand.

### H. Hollow

![Hollow](img/examples/joint_H.jpg)

- **Draw:** one outline with round ends, 280 × 52 mm, on `ASM::Pocket::depth 30`, on the most level stretch of the
  log's back.
- **Robot:** a pocket, about 17 minutes.
- **Then:** a seat or a trough.

## What to watch for

Found in simulation with the placeholder tool set.

- **Sawn bevels.** A cut 150 mm from the end of the log that leans towards that end ran up to 45° and collided at 55°
  and more; 50° ran at one end of the log and collided at the other. Leaning towards the middle, 45° and 60° ran. An
  upright cut turned 45° in plan ran.
- **Depth.** A pocket or slot goes at most 38 mm deep (flute length − 2), and on a round log the distance of the
  outline from the wood counts too. An outline more than 5 mm off the wood gets an orange line.
- **Screws** that would lie flat on the jig cannot be drilled.
- **"Curve offset failed"** (04 OFFSET LOOPS, red) can appear when a pocket's half width is exactly 5 mm plus a
  multiple of 4 mm (25 mm, for example, with the 10 mm cutter at 40 % stepover): the innermost ring is missing. Use 24
  or 26 mm.
- **Red PTP PATH and C PATH** in 10 TRAVEL MOVES ("Null item found."): a program with only one tool. Valid still reads
  True.
- **"Simulation Error"** on the red CORE ABB RAPID (10 SIMULATION), with hundreds of colliding poses: press F5 once
  more. In testing it happened once in 48 simulations, and the next solve of the same file read Valid. If it comes
  back, treat the collisions as real.
