# Tool set

`tool_set.json` is the one place where the course's tools are defined: the cutter in the spindle, the spindle itself
and the chainsaw, with their tool numbers, TCPs (where the tool tip sits, seen from the robot's flange), meshes, feeds
and speeds. Three scripts read this same file:

- the master (`DW_Master.gh`) plans every path with it: each row reads the values it uses;
- the robot operator (`DW_Robot_Operator.gh`, row 02) simulates and runs the program with it;
- the design script (`DW_Design.gh`, row 04) reads the cutter's stickout and the nut radius for its pilot holes.

So a team plans with the tools the robot really has, and nobody types a cutter or a TCP into a script by hand. Teams
change nothing here: they press **Pull tool set** in row 01 of the master before they plan.

## What happens with it

1. Each row of the master reads the values it uses with **Tool Value** blocks (see [The blocks](#the-blocks)). The
   panel next to **Pull tool set** in row 01 names the tool set: name, checksum, placeholder or measured. Every value
   in the file is checked: if one is missing or out of range, every Tool Value block turns red, its message names the
   value, and nothing is planned.
2. When a team saves its team file (row 12), Tool Lines writes the tool set into it as four lines (see
   [Checksum and the team file](#checksum-and-the-team-file)), together with the stickout and flute length the team's
   cuts need (11 DEPTH CHECK).
3. The robot operator pulls the team file. The **Tool check** (operator, row 03) compares those lines with the tool
   set at the cell: the cutter and what the cuts need, the collet nut, the tool numbers, the TCPs, the chainsaw, and the
   feeds and speeds. If they do not fit, for example another cutter diameter, a cut deeper than the mounted cutter
   reaches or a feed faster than the cell's tool set allows, it writes a line starting with **BLOCKED** and keeps the
   robot off: no live run (row 05), no RAPID file (row 06). Lines starting with `!` need a look but do not block, for
   example a slower feed or another spindle rpm. A tool set that still reads `placeholder`, or a tool without a load
   line in row 04, keeps only the live run off: the check's second output, Live, needs `measured` and both loads.

## Who changes it, and how

Only the person responsible for the cell (faculty or the robot operator) changes the tool set.

**Measured TCPs and meshes, in the operator script:**

1. At the cell, measure both TCPs (spike method, see the main README, IAAC tools) and type them into row 02 of the
   operator script: three panels per tool, X, Y and Z in mm. A decimal comma is fine. To use typed values, fill all
   three panels of that tool; empty panels mean the file's values. **Spindle TCP** and **Chainsaw TCP** in 02 TOOL SET
   show which TCP counts (`typed: …` or `file: …`). A mesh of each tool can be set there too:
   right-click the Mesh input > Set one Mesh, then Internalise data. An empty mesh input means the file's mesh.
2. Press **Save tool set** in row 02. It writes the typed TCPs and the meshes into `tools/tool_set.json`. The previous
   file is kept in `tools/_kept/`, so nothing is lost. The status turns to `measured` when both TCPs are typed. While
   the file still holds placeholders, one TCP alone is refused, and a mesh alone is saved without changing the status.
   Once the set is measured, one TCP can be corrected on its own. With nothing new in row 02 it refuses
   (`Not saved: nothing in row 02 differs …`). If the file is locked or read-only (a sync client, a virus scanner), it
   says so and keeps the old file: close that program and press again.
3. Upload the file on the GitHub page: open `tools/`, Add file > Upload files, drop `tool_set.json`, keep Commit
   directly to the main branch, Commit changes.
4. Tell the teams: every team presses **Pull tool set** in row 01 of the master, plans again and saves its team file
   again. A team file saved with the old tool set is blocked at the robot where the difference matters.

**Cutter, chainsaw, tool numbers and speeds, in this file:** they are not typed in any script. Change them here with a
text editor and keep the format: the field names as below, numbers with a decimal point. Then press **F5** in
Grasshopper: a script does not notice by itself that a file changed on disk. Another cutter or another stickout also
moves the tool tip: measure the spindle's TCP again. Upload the file as in step 3. Do not press Pull before uploading:
Pull replaces the file with GitHub's (yours would wait in `tools/_kept/`).

## The blocks

Small C# blocks read and write the file, none with more than five inputs or outputs. Source in `scripts/`.

| Block | Where | In → out | What it does |
|---|---|---|---|
| Pull Tool Set (`tool_pull.cs`) | master row 01, operator row 02 | Pull → Info | Fetches the newest `tools/tool_set.json` from GitHub, no git and no login; a different local copy goes to `tools/_kept/` first (other line ends alone, as in a git clone on Windows, do not count). Then every block that reads the file solves again. Info names the tool set here. |
| Tool Value (`tool_value.cs`) | the input group of every row that uses a tool value | Key → Value | One value of the file. Key, in the yellow panel left of the block, is the field's path as in [Fields](#fields), e.g. `cutter.stickout`. The value shows below the block: a number, a tool number, a text, a TCP point or a mesh (`none (stand-in)` without one). |
| Tool Lines (`tool_lines.cs`) | master row 12, operator row 02 | SpindleTcp, ChainsawTcp → Lines | The four lines of the team file (see [Checksum and the team file](#checksum-and-the-team-file)). The master leaves both inputs empty, so the file's TCPs count; the operator wires in the TCPs of row 02 for its tool check. |
| Spindle TCP, Chainsaw TCP (`tool_tcp.cs`) | operator row 02 | X, Y, Z, File → Tcp | The TCP typed in the three panels, or the file's while all three are empty. Half a TCP or a value that is not a number turns the block red. |
| Save Tool Set (`tool_save.cs`) | operator row 02 | Save, SpindleTcp, SpindleMesh, ChainsawTcp, ChainsawMesh → Info | Writes the typed TCPs and the meshes into the file, as `measured` once both TCPs are typed; the old file goes to `tools/_kept/` first. Warns when a mesh and its TCP do not fit together. |

All blocks that read the file share one reading of it, renewed when the file changes. A block reads again only when
it solves: after Pull or Save that happens by itself, after an edit by hand press F5.

## Fields

Lengths in mm, speeds in mm/s (PRC works in mm/s: mm/min ÷ 60). The first column is the key a Tool Value block reads.

| Field | Meaning |
|---|---|
| `format` | always `1`: the layout of this file |
| `name`, `status` | name of the set; `placeholder` until both TCPs are measured at the cell and saved, then `measured`. The other sizes in this file are still yours to measure: the status says nothing about them |
| `note` | free text for people; no script reads it |
| `approach_speed` | moves through the air near the wood: to the approach point, out of a drill hole, the saw lead-in, and the travel moves between cuts (10 TRAVEL MOVES); the operator blocks a team file with a faster one |
| `spindle.tool_no` | the tool number the spindle paths use (RAPID `tool_1` for 1); spindle and chainsaw need different numbers |
| `spindle.tcp` | `[x, y, z]` from the flange centre to the cutter tip, in the flange frame |
| `spindle.rpm` | spindle speed; the pendant asks for it before the spindle rows; another rpm in a team file is a `!` line at the operator |
| `cutter.label` | what to mount, in words; the operator's Tool check names it |
| `cutter.diameter` | cutting diameter; offsets, stepover and slot width come from it |
| `cutter.flute_length` | cutting length of the flutes, at most the stickout: pocket, contour and slot depth at most this minus 2 mm |
| `cutter.stickout` | from the tip to the collet nut: every cut's depth plus 10 mm at most this |
| `cutter.nut_radius` | radius of the nut or spindle nose above the cutter: the room it needs beside an inclined slot or a tilted drill hole; the operator blocks a team file planned with a smaller one; it is also the radius of the spindle's stand-in body that PRC and 11 TOOL CLEARANCE test |
| `cutter.end` | `flat` or `ball`; inclined slots are corrected for it |
| `cutter.feed`, `cutter.plunge` | feed and plunge speed; teams can lower both in the master (Feed, 30 to 100 %); the operator blocks a team file with faster ones; no cut of an NC file (09 NC READER) runs faster than the master's feed |
| `chainsaw.tool_no` | the tool number the saw paths use (RAPID `tool_2` for 2) |
| `chainsaw.tcp` | `[x, y, z]` from the flange centre to the lower edge of the bar nose, in the flange frame |
| `chainsaw.bar_length` | the bar, from its nose back toward the robot; the master checks its sweep against table and jig |
| `chainsaw.cutting_length` | how deep the bar cuts from its nose, at most the bar length: a cut must reach the near side of the log within it |
| `chainsaw.kerf` | width of the cut; the paths keep half of it on the waste side |
| `chainsaw.feed`, `chainsaw.retract` | saw feed and the speed back up; the operator blocks a team file with faster ones |
| `spindle.mesh`, `chainsaw.mesh` | the tool as a Rhino mesh (written by Save tool set), or `null` for the stand-in shapes |

## Checksum and the team file

Tool Lines writes the tool set into every team file, for example:

    tools IAAC 2027-02 #0eec6960 (placeholder)
    cutter diameter 10 mm, flute 40 mm, stickout 100 mm, nut radius 40 mm, ball end, feed 20 mm/s, plunge 5 mm/s (Ball nose cutter 10 mm, 2 flutes)
    spindle tool 1, TCP X 0 Y 0 Z 300 mm, 18000 rpm, approach 100 mm/s
    chainsaw tool 2, TCP X 450 Y 0 Z 350 mm, bar 450 mm, cutting length 415 mm, kerf 7 mm, feed 6 mm/s, retract 15 mm/s

`#0eec6960` is the checksum of this file: the first 8 hex digits of SHA-256 over its text with LF line ends, without
a byte order mark and without white space at either end. So a git clone (which may turn line ends into CRLF) and a
downloaded zip give the same value, and any edit changes it. The Tool check compares the values line by line; a
different checksum alone is only a note ("The team planned with tool set #…"), because the values are what matters.
Team files saved before 0.16 have no `approach` on the spindle line: the Tool check says so and does not compare it.

## Meshes

A mesh is modelled in mm on a flange at the world origin, Z out of the flange, and set in the operator's row 02. Save
tool set reduces it to 20,000 faces and stores it in this file. Meshes are for the eye only: every check tests the
stand-in shapes built from the sizes above. PRC's collision check covers the robot and each tool's stand-in body, not
the cutter or the bar; the master tests those itself: every cut's depth against the cutter (11 DEPTH CHECK), the collet
nut and the tools against the wood, the table and the jig (11 TOOL CLEARANCE) and the chainsaw's sweep (08 SAW CHECK).
Without a mesh the scripts draw the stand-ins.
