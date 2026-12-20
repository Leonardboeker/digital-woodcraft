# Rhino 8 (CPython): top-view captures of the nested sheets (real viewport captures, Rendered mode). Reads
# nesting/nesting.json from nest_sheets.py and lays the sheets out flat, two per row: the parts as 21 mm plates
# (light) with their pockets (dark floor) on the grey sheet, the fixing screws as dark dots, the ring numbers as
# dark grooves. Optional global: OUT (image folder, default ../images).
import importlib
import json
import os
import sys

import Rhino.Geometry as rg

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import jc_lib as J
importlib.reload(J)
from jc_lib import P, add, plate, rect
OUT = globals().get("OUT") or os.path.join(os.path.dirname(HERE), "images")

ROOT = "Nesting overview (view only)"
PITCH_X, PITCH_Y = 2700.0, 1600.0

with open(os.path.join(os.path.dirname(HERE), "nesting", "nesting.json"), encoding="utf-8") as f:
    data = json.load(f)
J.setup_doc()
J.clear_layer_tree(ROOT)
W, HS = data["sheet"]
flat = lambda z: rg.Plane(P(0, 0, z), rg.Vector3d(1, 0, 0), rg.Vector3d(0, 1, 0))
frames = {}
n_sheets = len(data["sheets"])
for k, sh in enumerate(data["sheets"]):
    ox, oy = (k % 2) * PITCH_X, -(k // 2) * PITCH_Y
    lay = "%s::%s" % (ROOT, sh["name"])
    mv = lambda ring: [(x + ox, y + oy) for x, y in ring]
    add(plate(rect(ox, oy, ox + W, oy + HS), (), 3.0, flat(-3.0)), lay, "sheet 2500 x 1250", "table")
    for p in sh["parts"]:
        for ext, holes in p["lower"]:
            add(plate(mv(ext), [mv(h) for h in holes], 16.0, flat(0.0)), lay, p["code"], "birch plywood dark")
        for ext, holes in p["upper"]:
            add(plate(mv(ext), [mv(h) for h in holes], 5.0, flat(16.0)), lay, p["code"], "birch plywood light")
    for x, y in sh["screws"]:
        add(rg.Cylinder(rg.Circle(rg.Plane(P(x + ox, y + oy, 0.0), rg.Vector3d.ZAxis), 6.0), 3.0).ToBrep(True, True),
            lay, "fixing screw", "steel dark")
    for name, kind, g in sh["items"]:
        if name.startswith("09_ENGRAVE"):     # V-bit strokes as 2 mm grooves standing 1 mm proud (seen from the top)
            crv = J.bulge_curve(g, kind == "poly", ox, oy, 21.0)
            for seg in crv.DuplicateSegments() or [crv]:      # one pipe per segment: a pipe through a kink spikes
                for pipe in rg.Brep.CreatePipe(seg, 1.0, False, rg.PipeCapMode.Round, True, 0.01, 0.01):
                    box = seg.GetBoundingBox(True)
                    box.Inflate(2.0)
                    if not box.Contains(pipe.GetBoundingBox(True)):
                        raise Exception("ring number pipe left its stroke on %s" % sh["name"])
                    add(pipe, lay, "ring number", "engraving")
    n = len(sh["parts"])
    J.text_inlay("Sheet %d of %d: %d parts, fill %d %%%s" % (k + 1, n_sheets, n, round(100 * sh["fill"]),
                                                            ", ring numbers (V-bit, last)" if sh["engrave"] else ""),
                 (ox + W / 2, oy + HS + 110.0, 0.0), (1, 0, 0), (0, 1, 0), 80.0, lay, "sheet label", "steel dark")
    frames[k] = ((ox - 200.0, oy - 30.0, -3.0), (ox + W + 200.0, oy + HS + 200.0, 21.0))   # label may overhang


def framed(fn, box, layers, width, inflate):
    """Top view of exactly this box: the image takes the box's aspect, so nothing beside it shows."""
    (x0, y0, _), (x1, y1, _) = box
    return J.capture(os.path.join(OUT, fn), layers, projection="top", zoom=box, inflate=inflate, width=width,
                     aspect=(y1 - y0 + 2 * inflate) / (x1 - x0 + 2 * inflate))


eng = [k for k, sh in enumerate(data["sheets"]) if sh["engrave"]] or [0]
whole = ((min(b[0][0] for b in frames.values()), min(b[0][1] for b in frames.values()), -3.0),
         (max(b[1][0] for b in frames.values()), max(b[1][1] for b in frames.values()), 21.0))
result = [framed("NEST_00_all_sheets.png", whole, [ROOT], 2600, 60.0),
          framed("NEST_01_ring_number_sheet.png", frames[eng[0]], ["%s::%s" % (ROOT, data["sheets"][eng[0]]["name"])],
                 2400, 10.0)]
