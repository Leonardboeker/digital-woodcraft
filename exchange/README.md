# exchange

One robot program per team, written by row **12 SHARE** of `grasshopper/DW_Master.gh`: type your team name and press
Save. The script writes `exchange/<team>.json`, and only while 11 CHECK reads `True`. The file holds the PRC commands,
the tool values, the PRC build and the cell (stock, table and jig) the team planned on.

- Upload only your own team file: on the repo's GitHub page open this folder, then **Add file → Upload files**.
  Nobody edits these files by hand.
- The robot operator pulls the repo and opens the file in `grasshopper/DW_Robot_Operator.gh`. Its row 03 compares the
  file with the tools and the cell at the robot.
- `example.json` is the full example program (all rows of the master script on `rhino/DW_Example.3dm`, with
  `nc/example_pocket.nc` picked in row 09).
