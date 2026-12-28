# exchange

One robot program per team, written by row **12 SHARE** of `grasshopper/DW_Master.gh`: type your team name and press
**Save team file**. The script writes `exchange/<team>.json`, and only while Valid in 11 STATUS reads `True`. The file
holds the PRC commands, the tool set the team planned with, what its cuts need from the cutter, the PRC build, the cell
(stock, table and jig) the team planned on and the operations it drew.

- Upload only your own team file: on the repo's GitHub page open this folder, then **Add file → Upload files**.
  Then press **Check upload** in 12 SHARE: it says whether GitHub has exactly the file you saved. Nobody edits these
  files by hand.
- The robot operator types the team's name in row 01 of `grasshopper/DW_Robot_Operator.gh` and presses **Pull from
  GitHub**: it fetches the file into this folder. A different copy that was here is first copied to `_kept/` (git
  leaves that folder out). Its row 03 checks the file against the tool set and the cell at the robot (the Tool check
  keeps the robot off when the tools do not fit, Cell Ok when the cell does not) and draws the team's operations over
  the cell.
- Anybody can look at a team file in the browser, without Rhino: `viewer/` (see the main README).
- `example.json` is the full example program (all rows of the master script on `rhino/DW_Example.3dm`, with
  `nc/example_pocket.nc` picked in row 09). Its time is the master's with that file picked; without it the master
  shows a shorter time.

## What is in a team file

The file is the JSON of PRC's Serialize Commands. Its optional data block (`data.data`) holds text lines:

| Line | What it is |
|---|---|
| `team example` | The team name, as typed in 12 SHARE |
| `tools IAAC 2027-02 #0eec6960 (placeholder)` | The tool set the team planned with: its name, checksum and status, from Tool Lines in 12 SHARE (`tools/README.md`) |
| `cutter diameter 10 mm, flute 40 mm, stickout 100 mm, …` | The cutter of that tool set, then one line each starting `spindle tool 1, TCP …` and `chainsaw tool 2, TCP …` |
| `step down 5 mm, stepover 4 mm, feed 100 %` | The team's strategy from 01 STRATEGY |
| `cuts need stickout 96.8 mm, flute 24.6 mm` | What the team's deepest cuts need from the cutter (11 DEPTH CHECK); the Tool check blocks a cutter with less |
| `valid True, time 801 s` | Valid from 11 STATUS and the program time in the master |
| `PRC 1.825.0.0` | The PRC build the team planned with |
| `cell {"part": "Stock", "geometry": …, "view": …}` | One line per object on `DW::Stock`, `DW::Table` and `DW::Jig` |
| `op {"layer": "DW::Pocket::depth 15", "color": [255, 127, 14], "geometry": …, "view": …}` | One line per drawn curve or saw surface that the rows cut |
| `task {"id": "59927f4e", "op": "Pocket", "color": […]}` | Which row made the program tasks with this id |

`geometry` is the Rhino object (RhinoCommon `ToJSON`, without user data, file paths or user names); the operator reads
it. `view` is the same object for the browser, in millimetres to 0.1 mm: `p` lists the points of a curve, `v` and `t`
the vertices and triangles of a solid, a mesh or a saw surface. Files saved with 0.11 have no `op` and `task`
lines and the older form `cell Stock {geometry}`; files from before 0.11 have no cell either. Files saved before 0.14
carry the master's older tool lines instead of the tool set (`cutter 10 mm, step down 5 mm, stepover 4 mm`,
`spindle TCP 300 mm, cutter length 100 mm`, `chainsaw bar 450 mm, holder 350 mm, kerf 7 mm`): the Tool check quotes
them and asks for a look, and blocks another cutter diameter. Files saved before 0.16 have no approach speed on the
spindle line: the Tool check says so and does not compare it. The operator and the viewer read all of these.
