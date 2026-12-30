# Guide for AI assistants: the checks

This file belongs to [AGENTS.md](../AGENTS.md), the guide for AI assistants in this repo. Read that first: its
section 2 holds the safety rules, and they hold for everything here. Names are written as there: code font for a
file, a layer, a key, a command or a message, italics for a name on a Grasshopper canvas, bold for a button. This file
describes **version 0.17.0**.

- [What the checks cover in this version](#what-the-checks-cover-in-this-version): the lines of both status
  lists, the moves between the cuts, the fixed limits, NC files, the operator's checks.
- [How to check a result](#how-to-check-a-result): what to read where, with the lines of the example.
- [Limits of the machine and the tools](#limits-of-the-machine-and-the-tools): how deep, what shape, and what
  follows for joints.

## What the checks cover in this version

In the master and in the design script every check writes lines that start with OK, `!` or STOP. OK is green. `!`
is orange: look at it; it does not block. STOP is red, and it blocks. A team reads them in two places. The
operator's file has its own words, further down: a line that starts with `BLOCKED` keeps Run and the RAPID file
off.

### The master: *11 STATUS*

One line per check in the panel *Report*. Top left in the Rhino viewport stand the first line, every `!` and STOP
line, and one green line that counts the other OK lines (`OK 16 more checks`). *Valid* reads `True` only without a
STOP and once PRC has answered for the program as it is now, and only then can *12 SHARE* save. Tags in the viewport
mark where a line applies.

| Line in *11 STATUS* (shortened, as in the README) | `!` when | STOP when |
|---|---|---|
| Cutting paths | – | there is none |
| Curves left out, magenta (not on the stock, not flat, not closed, crossing themselves or too narrow for the cutter) | – | one or more |
| Curves cut deeper or shallower than their layer says, more than 5 mm off the stock (orange, *11 REAL DEPTH*) | one or more | – |
| Saw cuts that cannot run (*08 SAW CHECK*) | – | one or more |
| Cuts deeper than the cutter reaches (*11 DEPTH CHECK*) | – | one or more |
| Objects on unknown DW layers, with unreadable depth names or of the wrong kind | – | one or more |
| Robot positions colliding; robot positions out of reach (PRC) | – | one or more |
| Robot positions near a singularity (PRC) | one or more | – |
| NC file (*09 NC READER*, only when one is picked) | moves faster than the master's feed: capped and counted; words it skips (G41, G92 and others) | a rapid move (G0) ends below the NC zero or passes through the log; a canned cycle (G73–G89), an arc in G18 or G19, an arc without I, J or R, a decimal comma; no such file; no cutter feed in the tool set |
| Wrist A5 | closer than 20° to straight | closer than 10° |
| A4 or A6 near its end stop | – | within 5° |
| Wrist winding: A4 or A6 within a tool block | beyond 90° | beyond 180° |
| No tool touches the table or the jig | nothing lies on `DW::Table` or `DW::Jig` | any part of a tool touches them: cutter or bar, collet nut, spindle body, saw motor or holder |
| The stock mesh is not closed | it has holes (a scan): the two wood tests below may miss cuts | – |
| Only the cutter and the bar go into the wood | – | the rest of a tool comes closer than 10 mm |
| The cutter reaches every cut from its own side | – | the tool axis would pass more than 5 mm of wood beyond its cut |
| Safe Moves Spindle, Safe Moves Chainsaw | – | a path it cannot read, or an input missing |
| PRC has simulated this program | no answer from PRC yet for the program as it is now: Valid stays `False` | – |
| Motion check | – | it cannot read PRC's simulation |
| *name* failed or is switched off | – | a block the status depends on is locked or in error, however far back it sits |

The first eight rows are the nine counts of *11 CHECK*: colliding and out of reach are two lines. The rows from "Wrist
A5" to "The cutter reaches", and "Motion check", come from *11 TOOL CLEARANCE*: it goes through PRC's simulation pose
by pose and tests what PRC does not test. "PRC has simulated this program" comes from the block *Simulation State*:
PRC calculates in the background, and a result counts only for the program it was made from. PRC itself checks reach
and collisions for the robot and each tool's stand-in body, not for the cutter or the bar. The Safe Moves row comes
from *10 TRAVEL MOVES*.

Five rows give a line only when there is something to say: the NC file when one is picked, the end stops, the motion
check and a failed block as a STOP, the stock mesh as a `!`. In the example none of them applies, so its list has 17
lines: the nine counts, the line on PRC's answer, five lines of *11 TOOL CLEARANCE* and the two Safe Moves lines.

### The design script: *04 STATUS*

The same kind of list before a push, in the panel *Status*; top left in every viewport stand the first line, every
`!` and STOP line and a count of any other OK lines. The push works only while no line says STOP. The seven STOP
lines, here with L24 as the active log:

- `STOP No active log: type the name of a log (such as L21) into Active log`
- `STOP L24 is placed 2x on ASM::Logs (off logs do not count): place it once`
- `STOP L24 is scaled or mirrored: move and turn it only`
- `STOP Clamping does not fit: probed points over 5 mm off the reference points of L24`
- `STOP No fine scan for L24: a teacher stores it with 01 REDUCE`
- `STOP L24 has no cut yet: draw one over it on ASM::Drill, Pocket, Slot or Saw, or change Active log`
- `STOP 1 curve(s) miss the log: move them over it or delete them`

A block that the status depends on, however far back it sits, adds a STOP line of its own and holds the push when it
is switched off (locked) or in error. The line names the block, for example
`STOP Check: log placed once failed or is switched off: it is locked`. Never switch a block off to get a push
through.

Three lines only warn. What they name is not pushed, and a tag in Rhino marks it:

- `! 1 drill line(s) left out: draw a straight line from outside the wood, on the side of the top line, and tilt it less`
- `! 1 cut(s) belong to no log, left out: move them to a log or type its name in Properties (a hole is a line that begins outside the log)`
- `! 1 object(s) on a layer that is not read: use Drill, Pocket, Slot, Saw or a sublayer such as depth 30`

The OK line says what goes out, and the last line names the next steps in the master
([How to check a result](#how-to-check-a-result)).

### The moves between the cuts

They are made in one place, *10 SAFE MOVES* and *10 TRAVEL MOVES*, not row by row.

- Every path enters and leaves through the safe plane: the top of all stock objects plus the safe height.
- The tool turns only at its travel height: the top of the stock and jig + the reach of the tool (the farthest point
  of its shape from the TCP) + the safe height. Up there no part of the tool's stand-in shape can touch the stock or
  the jig, whichever way it points.
- Between two paths that point the same way (within 1°) the tool crosses at safe height. Between two paths that
  point different ways the tool goes straight up to the travel height, across, turns on the spot above the next
  path and goes straight down into it.
- Each tool block starts with a joint move from home to its travel height above its first path, already turned that
  way. It ends straight up before the tool goes home.
- In the example the spindle travels at 1,360 mm (1,007 + 303 + 50) and the chainsaw at 1,825 mm (1,007 + 768 + 50).
  Each of the two Safe Moves lines in *11 STATUS* shows its sum.
- The spindle's tool X axis is level and points from the middle of the stock toward the robot base, in every
  spindle row and in the NC file (*02 SPIN DIRECTION*). One direction for all cuts keeps the wrist from turning
  between them.

### The limits are fixed

They are named constants, not sliders, so nobody can loosen a safety check by dragging
one. The motion limits sit at the top of `scripts/motion_check.cs` and `scripts/safe_moves.cs`. The depth limits
are fixed numbers in *11 DEPTH CHECK* and in the groups *03 ON THE STOCK* to *08 ON THE STOCK*. A change is a change
to the course's safety rules: it is made in the repo, with its reason, not in a team's copy. The operator's file
cannot tell whether a team changed its copy. Say what a limit is and why it is there. Do not say how to change
one: rule 1 in [AGENTS.md, section 2](../AGENTS.md#2-safety).

| Limit | Value | Why |
|---|---|---|
| `A5Warn`, `A5Stop` | 20°, 10° | At A5 = 0 the wrist is straight (singular): A4 and A6 can spin half a turn for a tiny move |
| `WindWarn`, `WindStop` | 90°, 180° | The cable and hoses along the wrist wind up when A4 or A6 keeps turning one way. Counted from where each tool block starts |
| `LimitGap` | 5° | At its end stop A4 or A6 stops the robot in the middle of a cut |
| `WoodMargin` | 10 mm | Bark and scan noise: the collet nut and the tool bodies keep this distance from the wood |
| `WoodGap` | 5 mm | The cutter's axis may pass this much wood beyond its cut, no more |
| `Step` | 10 mm | No point of a tool moves more than this between two tested poses |
| `SameAngle` | 1° | Paths that point the same way within it cross on the safe plane |
| depth + 10 mm ≤ stickout | 10 mm | Room for the collet nut above the deepest cut |
| milled depth ≤ flute − 2 mm | 2 mm | The flutes run out toward the shank and do not cut cleanly there |
| on the stock, real depth | 5 mm | Curves pushed from a scan sit 1 to 2 mm off the surface; a curve at Z 0 is far beyond it |

### An NC file (row 09)

It gets fewer tests than a drawn cut. What is tested:

- No cut runs faster than the feed the master uses: `cutter.feed` from the tool set, lowered by
  *Feed (% of the cutter's feed)*. A faster F is capped and counted with a `!` line. A slower F stays.
- Plunges run at the file's F too. They are capped at that feed, not at the plunge speed of the tool set.
- A rapid move (G0) is a STOP when it ends below the NC zero or passes through the log. A straight retract up the NC
  Z axis is not tested.
- The master knows only the uncut log. So a rapid move down into a pocket the file has already cleared gets this
  STOP too.
- *11 DEPTH CHECK* does not read the NC path. *11 TOOL CLEARANCE* tests the cutter against the wood pose by pose
  there, like every other move.

### The operator's tool check: *03 TOOL CHECK*

It compares the tools in the team file with the cell's tool set. A
line that starts with `BLOCKED` keeps Run (row 05) and the RAPID file (row 06) off:

- `BLOCKED`: another cutter diameter or cutter end, too little stickout or flute for the team's cuts, a larger collet
  nut than the team planned with, other tool numbers, a shorter chainsaw bar or cutting length, a TCP more than
  20 mm off, or a feed or speed faster than the cell's tool set allows (cutter feed and plunge, chainsaw feed and
  retract, approach). The operator mounts the cutter the team planned with, or the team pulls the tool set and plans
  again.
- `!`: a slower feed or speed, or another spindle rpm (the program's first stop asks for the team's), a TCP 0.5 to
  20 mm off, another kerf, a longer bar, a tool set that still reads `placeholder`, or a missing tool load in row 04.
- A team file saved before 0.16 names no approach speed: the check says so and does not compare it.
- *Live*, the tool check's second output, is `True` only without a `BLOCKED` line, with the tool set reading
  `measured`, the loads of both tools filled in in row 04, and a team file that names its tool set. The live Run
  (row 05) needs *Live* and *Cell Ok*. The RAPID file (row 06) needs *Ok* and *Cell Ok*: with placeholder tools it is
  for RobotStudio only, not for the robot. The simulation always runs.

### The operator's cell check: *Cell Ok*

In *03 TEAM FILE CHECK*, *Cell Ok* is the Team Cell script once more, without the RAPID moves. It reads `True` when
the team's stock, table and jig match this cell within 5 mm, a stock lies on `DW::Stock` and every object in the team
file was read. It compares the outer box of each, not its shape. Its caption shows `Cell Ok: True` or `Cell Ok:
False`. Run (row 05) and the RAPID file (row 06) stay off while it reads `False`. A team file saved before 0.11
carries no cell, so it stays `False`: the team saves it again.

The live Run needs all four: the *Run* toggle, the tool check's *Live*, *Cell Ok* and the program's *Valid*. The
panel *Run allowed* in row 05 shows `1` when they are all open. The block *Run Latch* switches the toggle off when one
of the other three is closed, or when another team file or tool set is loaded: a run never starts again on its own.

### What the operator's file checks again, and what it takes from the team file

- Checked again in the operator's cell: reach and collisions (PRC simulates the program with that cell's tools
  against that cell's stock, table and jig), the tools (*03 TOOL CHECK*), and the cell to 5 mm
  (*03 TEAM FILE CHECK*).
- Taken from the team file, not tested again: the depth checks, the wrist and wood tests of *11 TOOL CLEARANCE*,
  and the saw checks of *08 SAW CHECK*. Only a master whose list has no STOP saves a team file. But nothing in a
  team file proves that the team used an unchanged master: these checks are trusted, not checked again.

## How to check a result

Read what the canvas says and repeat it in its words. Never report a result you have not read. A list without a
STOP says that the checks passed. It does not say that the program is safe: name what no check covers
([AGENTS.md, section 2, rule 4](../AGENTS.md#what-the-rules-mean-in-this-version)).

**In `DW_Design.gh`, before the push**

- *02 TABLE*, panel *Logs in the library*: one line per log block.
- *04 OPERATION -> LOG*, three panels: which log each drill line, curve and saw surface goes to. `none` means no log,
  so it is not pushed. In Rhino a grey tag at every cut says the same: `L24`, or `! no log`.
- *04 MOVED AND ROTATED ONLY*, panel *Scaled or mirrored (not allowed)*: it lists every log that was scaled or
  mirrored.
- *04 STATUS*, panel *Status*, and top left in every viewport the first line, every `!` and STOP line and a count of
  any other OK lines. For `rhino/DW_Example_Assembly.3dm`, with L01 as the active log, it reads:
  - `OK Ready to push L01: 2 drill line(s), 1 curve(s), 0 saw surface(s)`
  - `Next in DW_Master: F5, 11 CHECK, 12 SHARE: team01 L01`
- A STOP line holds the push: [all seven](#the-design-script-04-status) stand above. A `!` line warns that something
  is left out.
- Tags in the viewport mark what a line is about, at the cut where it was drawn: `! hole left out` at a drill line that
  is left out, `! layer not read` at an object on a layer the script does not know (or on `ASM::Logs`, if it is no
  log), `STOP misses the log` at a curve.
- The counts in the OK line must be what the team drew for that log.
- *04 PREVIEW ON THE JIG* shows the active log on the jig before the push.

**In `DW_Master.gh`**

- *11 STATUS*, panel *Valid*: `True` or `False`. It reads `True` only while no line of the list starts with STOP and
  PRC has answered for the program as it is now.
- Panel *Report*: the list, one line per check. The viewport shows the first line, every `!` and STOP line (orange
  and red) and one green line, `OK 16 more checks`, for the other OK lines; with all 17 OK it shows two lines. For
  `rhino/DW_Example.3dm` without an NC file *Report* has 17 lines, all OK:
  - `OK Cutting paths: 18 with the spindle, 1 with the chainsaw`
  - `OK Curves left out, magenta (not on the stock, not flat, not closed, crossing themselves or too narrow for the
    cutter): 0`
  - `OK Curves cut deeper or shallower than their layer says, more than 5 mm off the stock (orange): 0`
  - `OK Saw cuts that cannot run (red, see 08 SAW CHECK): 0`
  - `OK Cuts deeper than the cutter reaches (red, see 11 DEPTH CHECK): 0`
  - `OK Objects on unknown DW layers, with unreadable depth names or of the wrong kind (red tags): 0`
  - `OK Robot positions colliding: 0`
  - `OK Robot positions out of reach: 0`
  - `OK Robot positions near a singularity (PRC): 0`
  - `OK PRC has simulated this program`
  - `OK Wrist A5 stays at least 51 deg from straight (! below 20, STOP below 10 deg)`
  - `OK Wrist winding: within each tool block A4 turns at most 30 deg, A6 at most 30 deg (! beyond 90, STOP beyond
    180 deg)`
  - `OK No tool touches the table or the jig`
  - `OK Only the cutter and the bar go into the wood; the rest of each tool stays 10 mm clear`
  - `OK The cutter reaches every cut from its own side and goes at most 80 mm into the wood`
  - `OK Safe Moves Spindle: travel height 1360 mm = top of the stock and jig 1007 + tool reach 303 + safe height 50;
    18 paths, 3 turns up there`
  - `OK Safe Moves Chainsaw: travel height 1825 mm = top of the stock and jig 1007 + tool reach 768 + safe height 50;
    1 path, 0 turns up there`
- With an NC file picked, its line follows the counts, for example
  `OK NC file: no move faster than the tool set's cutter feed (20 mm/s)`.
- After a push of L01 from the example assembly the first line reads
  `OK Cutting paths: 5 with the spindle, 0 with the chainsaw`, and one line warns:
  `! Curves cut deeper or shallower than their layer says, more than 5 mm off the stock (orange): 1`. That is the
  flat pocket outline on the round log. *Valid* still reads `True`: a `!` line does not block.
- The first line counts robot paths, not drawn objects. A drill hole or a saw cut is one path. A pocket, a contour
  or a slot is one path for every depth pass. In the example assembly: 2 pilot holes, and a pocket 15 mm deep in
  passes of 5 mm, give 2 + 3 = 5.
- In the viewport, magenta is a curve that was left out. Red is a saw cut that cannot run, or a cut that is too deep.
  Orange is a curve that runs more than 5 mm off the stock. Each of these cuts is drawn thick and carries a tag with
  the reason: `left out:` and then `not on the stock`, `not a straight line` (a hole), `not flat`, `not closed`,
  `crosses itself` or `too narrow for the cutter`; `STOP saw cut cannot run`; `STOP too deep for the cutter`; `!
  uneven depth`. Red tags mark the poses a STOP line of *11 TOOL CLEARANCE* is about.
- *08 SAW CHECK*, panel *Saw check, one line per cut*. Each line counts: `bar hits table or jig`,
  `wood before the surface`, `bar too short`, `bar tip in the wood`, `deep cut between two supports (pinch, warning)`
  and `no wood in the plane of the bar` (the surface lies flat, or closer to the log's end than half the kerf). The
  pinch only warns, and only in this panel: no line of *11 STATUS* shows it. The caption's advice for it: cut through
  in the overhang, outside the cradles.
- *11 WHAT THE CUTS NEED*, panel *The cuts need*, for example `cuts need stickout 96.8 mm, flute 24.6 mm`. An NC
  path does not count in this line.
- Panels *Time (s)* and *RAPID*, also in *11 STATUS*: the program time and the RAPID code.
- *10 ROBOT INPUT*, slider *Simulation*: scrub it and watch the whole program.
- After **Save team file** read the panel *Save info*. After the upload and **Check upload** read the panel
  *Upload check*.

**In `DW_Robot_Operator.gh`** (the operator reads these)

- *03 TOOL CHECK*, panel *Tool check*. A line that starts with `BLOCKED` keeps Run (row 05) and the RAPID file
  (row 06) off. A line that starts with `!` needs a look. `Tools fit: Run (row 05) and the RAPID file (row 06) are
  free.` says the tools fit. `Tools fit: the simulation and the RAPID file (row 06) are free. The live Run (row 05)
  stays off until the tool set reads measured and the loads in row 04 are filled in.` says the same while the tool
  set is a placeholder or the loads are missing. Neither says the program is safe. Two lines from the feed and speed
  comparison:
  - `BLOCKED: cutter feed 30 mm/s in the team file, 20 mm/s here: the program would run faster than this tool set
    allows. Let the team pull the tool set and plan again.`
  - `! spindle 15000 rpm in the team file, 18000 rpm here: the program's first stop asks for 15000 rpm. Set that
    only if this cutter takes it.`
- *03 TEAM FILE CHECK*, panel *Team file check*: a line that starts with `Cell: stock, table and jig match this cell`
  when the cell fits within 5 mm, or a line that starts with `! Cell differs.` While the cell differs, no stock is on
  `DW::Stock` or an object could not be read, it adds `Run (row 05) and the RAPID file (row 06) stay off until the
  cell matches, a stock is on DW::Stock and every object in the file is read.`, and the caption under *Cell Ok*
  reads `Cell Ok: False`.
- Panel *Run allowed* in *05 LIVE OVER RWS*: `1` only while the *Run* toggle, the tool check's *Live*, *Cell Ok* and
  the program's *Valid* are all open.
- Panel *Valid* in *05 LIVE OVER RWS* and in *06 RAPID FILE*: the simulation in this cell.
- *05 ROBOT INPUT*, slider *Override speed (%)*: 10 at the start, 1 to 25. It scales the live run only.

**In the viewer:** what was uploaded, and nothing about reach or collisions.

## Limits of the machine and the tools

Work the numbers out from `tools/tool_set.json` each time. They are placeholders until the tools are measured
(`"status": "placeholder"`). If you cannot open the file, ask the student to paste it. Do not answer with a number
from memory.

- **Pockets, contours and slots are cut straight down, from above.** Only the side of the log that faces up on the
  jig can be milled in one clamping. A cut on another side needs another clamping: ask the instructor. With the
  design script, *04 PREVIEW ON THE JIG* shows the log as it will lie: the way it was scanned, whatever its block
  is turned to in the assembly.
  *11 TOOL CLEARANCE* tests this: a cut that the cutter could reach only through wood gives a STOP line.
- **Depth of a cut.** *11 DEPTH CHECK* tests these rules for rows 03 to 07, against `cutter.stickout`,
  `cutter.flute_length` and `cutter.nut_radius` in the tool set:
  - every cut: its depth plus 10 mm is at most the stickout. Otherwise the collet nut, the nut that clamps the
    cutter in the spindle, hits the wood;
  - pockets, contours and slots, inclined ones too: the depth alone is at most the flute length minus 2 mm;
  - a tilted drill line and an inclined slot: tilting brings the nut closer to the wood, so the depth along the
    tool is at most stickout − 10 / cos(tilt) − nut radius × tan(tilt), because the 10 mm are a true distance
    from the wood. A drill line's tilt is measured from the surface where it goes in;
  - a drill hole is as deep as its line is long;
  - a pocket, a contour or a slot is as deep as its layer says, plus the height of the wood that stands above its
    curve, measured straight up at 24 points of the curve. Where the curve hangs in the air beside a round log,
    nothing is added. A knot in the middle of a large pocket is not seen: only the outline is measured. For an
    inclined slot the distance to the wood counts on both sides.
- **Worked example, with the placeholder values of this version** (stickout 100, flute length 40, nut radius 40):
  a drill hole straight into the surface may be 100 − 10 = 90 mm deep. A pocket, a contour or a slot drawn on the
  surface may be 40 − 2 = 38 mm deep. A hole on a line tilted by 20 degrees may be
  100 − 10 / cos(20°) − 40 × tan(20°) = 74.8 mm deep. Read the file again before you answer: the values change
  when the tools are measured.
- **The cut follows the drawn curve, not the wood.** A flat outline on a bent log cuts deeper where the wood stands
  higher, and less deep, or only air, where it lies lower. So an outline belongs at the wood's highest point. The
  design script puts it there: before the push it moves every curve straight up or down until the first of its eighth
  points touches the bark. The checks count the rest: *11 DEPTH CHECK* adds the wood that stands above the curve, *11
  REAL DEPTH* warns from 5 mm, and *11 TOOL CLEARANCE* tests the collet nut against the wood at every pose. Still
  never promise a depth in the wood: the number on the layer is the depth below the drawn curve.
- **Shape of a cut:** a pocket outline is closed and flat, does not cross itself and is wider than the cutter. Any
  such shape is cleared, an L, a U or a cross too. Inside corners keep the cutter's radius, and in a neck narrower
  than the cutter the wood stays, without a message. A slot is exactly as wide as the cutter. An inclined slot is a
  straight line, tilted by at most 45 degrees. A contour is flat, and may be open or closed: *Tool side* puts the
  cutter outside, on the line or inside. On an open curve, outside is the right-hand side of the drawing direction,
  seen from above.
- **Drill lines:** the drill follows the line, and the higher end is the entry. A level line has no higher end: tilt
  it a little. Tilt a line by up to 35 degrees from upright. In a test on L24 with a 60 mm hole that worked in every
  direction; at 45 degrees, with its upper end leaning away from the robot, the hole was a STOP (`Robot positions
  colliding`).
- **Pilot holes from the design script:** the line may stick out of the wood at both ends. The hole starts where the
  line first meets the log, and goes as deep as the wood, the *Pilot hole depth (mm)* and the nut allow. A tilted
  line brings the nut closer to the wood, so its hole is shorter: at most stickout − 10 / cos(tilt) − nut radius ×
  tan(tilt), in millimetres, rounded down to 0.1 mm. The tilt is measured from the surface where the line goes in (the
  angle between the line and the scan's surface normal there), as in the master; on sloping wood this differs from the
  tilt from the vertical. A line too tilted for 10 mm of pilot hole, flatter than 30 degrees on the jig, or begun
  more than 10 mm inside the wood is left out: *04 STATUS* counts it and tags it. So a screw into the end of a log gets
  no hole, and neither does a line that starts in the middle of the log.
- **Chainsaw:** one flat surface per cut, drawn across the whole log and at least 50 mm past the far side. Its
  bottom edge is the depth. A tilted surface gives a bevel. The bar must reach across the log, and its tip must stay
  out of the wood.
- **What follows for joints.** This is worked out from the rules above, not tried:
  - the inside corners of a pocket come out round, with the cutter's radius: a part with square corners will not
    go in;
  - with a ball end cutter (`cutter.end` in the tool set) the floor of a pocket has fine ridges, and its edge to
    the wall is round;
  - no pocket in an end face: a log lies along the jig, and the cutter comes from above;
  - no saw cut along a log: the bar would have to reach across the log's whole length;
  - a tenon on the end of a log needs cuts from several sides, so several clampings. Nothing in this repo shows
    that. A mortise with a loose tenon needs one pocket per log.
- **One log at a time.** Nothing checks whether two logs fit together.
- **A log** can be moved and rotated, never scaled or mirrored.
- **NC files:** 3-axis only. What is tested in one: [An NC file (row 09)](#an-nc-file-row-09). What is not:
  [AGENTS.md, section 2, rule 4](../AGENTS.md#what-the-rules-mean-in-this-version).
- **The cell:** no tool changer (the tool change is by hand), no linear track, no turntable.
- **Placeholders today:** everything in `tools/tool_set.json` (the tool sizes, the TCPs, the feeds and the speeds),
  the tool shapes (stand-ins), the table and the jig, the jig frame. The jig is designed, not built. The logs are
  generated test logs, not scans.
