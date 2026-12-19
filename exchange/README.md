# exchange

One robot program per team, written by row **12 SHARE** of `grasshopper/DW_Master.gh`: type your team name and press
Save. The script writes `exchange/<team>.json`, and only while 11 CHECK reads `True`. The file holds the PRC commands,
the tool values, the PRC build, the cell (stock, table and jig) the team planned on and the operations it drew.

- Upload only your own team file: on the repo's GitHub page open this folder, then **Add file → Upload files**.
  Then press **Check upload** in 12 SHARE: it says whether GitHub has exactly the file you saved. Nobody edits these
  files by hand.
- The robot operator types the team's name in row 01 of `grasshopper/DW_Robot_Operator.gh` and presses **Pull from
  GitHub**: it fetches the file into this folder. A different copy that was here is first copied to `_kept/` (git
  leaves that folder out). Its row 03 compares the file with the tools and the cell at the robot and draws the team's
  operations over the cell.
- Anybody can look at a team file in the browser, without Rhino: `viewer/` (see the main README).
- `example.json` is the full example program (all rows of the master script on `rhino/DW_Example.3dm`, with
  `nc/example_pocket.nc` picked in row 09).

## What is in a team file

The file is the JSON of PRC's Serialize Commands. Its optional data block (`data.data`) holds text lines:

| Line | What it is |
|---|---|
| `team …` and the lines after it | Team name, tool values (cutter, step down, stepover, TCPs, bar, holder, kerf) and the result of 11 CHECK |
| `PRC 1.817.0.0` | The PRC build the team planned with |
| `cell {"part": "Stock", "geometry": …, "view": …}` | One line per object on `DW::Stock`, `DW::Table` and `DW::Jig` |
| `op {"layer": "DW::Pocket::depth 15", "color": [255, 127, 14], "geometry": …, "view": …}` | One line per drawn curve or saw surface that the rows cut |
| `task {"id": "59927f4e", "op": "Pocket", "color": […]}` | Which row made the program tasks with this id |

`geometry` is the Rhino object (RhinoCommon `ToJSON`, without user data, file paths or user names); the operator reads
it. `view` is the same object for the browser, in millimetres to 0.1 mm: `p` lists the points of a curve, `v` and `t`
the vertices and triangles of a solid, a mesh or a saw surface. Files saved with 0.11 have no `op` and `task`
lines and the older form `cell Stock {geometry}`; files from before 0.11 have no cell either. The operator reads both.
