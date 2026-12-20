# Rhino 8 (CPython): writes the one RhinoCAM file from ../nesting/nesting.json (nest_sheets.py). Every sheet is a
# parent layer ("Sheet 01" ...) with one sublayer per operation in machining order (as the DXF layers), all curves
# at Z 0 = the top of the stock, a stock box per sheet (Z -21 to 0, its layer hidden) and a point at the sheet's
# machining origin (lower left corner, top of the stock). The sheets lie one under the other, 1500 apart in Y.
# Afterwards (plain Python): scrub_3dm.py on the file, so it carries no account name either.
import json
import math
import os
import sys

import Rhino
import Rhino.Geometry as rg
import System

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import jc_lib as J
CONCEPT = os.path.dirname(HERE)
DST = globals().get("DST") or os.path.join(CONCEPT, "nesting", "LJ_system_sheets_RhinoCAM.3dm")
PITCH = 1500.0
STOCK = "10_STOCK_BOX_21MM"

data = json.load(open(os.path.join(CONCEPT, "nesting", "nesting.json"), encoding="utf-8"))
W, H = data["sheet"]
T = data["thickness"]
f = Rhino.FileIO.File3dm()
f.Settings.ModelUnitSystem = Rhino.UnitSystem.Millimeters
f.Settings.ModelAbsoluteTolerance = 0.01
f.Settings.ModelAngleToleranceDegrees = 1.0
ACI = {8: (128, 128, 128), 30: (255, 127, 0), 6: (255, 0, 255), 3: (0, 160, 0), 5: (0, 0, 255), 4: (0, 170, 200),
       1: (230, 0, 0), 2: (200, 170, 0)}


def layer(name, color, parent=None, visible=True):
    lay = Rhino.DocObjects.Layer()
    lay.Name = name
    lay.Color = System.Drawing.Color.FromArgb(*color)
    lay.IsVisible = visible
    if parent is not None:
        lay.ParentLayerId = parent.Id
    f.AllLayers.Add(lay)
    found = f.AllLayers.FindName(name, parent.Id if parent is not None else System.Guid.Empty)
    assert found is not None, name
    return found


def attr(lay, name=None):
    a = Rhino.DocObjects.ObjectAttributes()
    a.LayerIndex = lay.Index
    if name:
        a.Name = name
    return a


counts = {}
for k, sh in enumerate(data["sheets"]):
    oy = -k * PITCH
    top = layer("Sheet %02d" % (k + 1), (60, 60, 60))
    lays = {name: layer(name, ACI[aci], top) for name, aci, _ in data["layers"]}
    stock = layer(STOCK, (200, 200, 200), top, visible=False)
    f.Objects.AddBrep(rg.Box(rg.Plane.WorldXY, rg.Interval(0, W), rg.Interval(oy, oy + H), rg.Interval(-T, 0)).ToBrep(),
                      attr(stock, "stock %d x %d x %d, top at Z 0" % (W, H, T)))
    info = lays["00_INFO_NO_CUT"]
    f.Objects.AddPoint(rg.Point3d(0, oy, 0), attr(info, "machining origin sheet %02d: lower left corner, top of stock"
                                                  % (k + 1)))
    f.Objects.AddText(sh["title"], rg.Plane(rg.Point3d(0, oy + H + 40.0, 0), rg.Vector3d.ZAxis), 30.0, "Arial",
                      False, False, rg.TextJustification.BottomLeft, attr(info, "sheet title"))
    for name, kind, g in sh["items"]:
        a = attr(lays[name])
        if kind == "circle":
            f.Objects.AddCurve(rg.ArcCurve(rg.Circle(rg.Point3d(g[0], g[1] + oy, 0), g[2])), a)
        elif kind in ("poly", "open"):
            f.Objects.AddCurve(J.bulge_curve(g, kind == "poly", 0.0, oy), a)
        else:
            s, x, y, h, r = g
            pl = rg.Plane(rg.Point3d(x, y + oy, 0), rg.Vector3d.ZAxis)
            pl.Rotate(math.radians(r), rg.Vector3d.ZAxis)
            f.Objects.AddText(s, pl, h, "Arial", False, False, rg.TextJustification.MiddleCenter, a)
        counts[name] = counts.get(name, 0) + 1

notes = layer("NOTES (no cut)", (128, 128, 128))
lines = ["Log jig system: %d sheets, birch plywood %d mm, %d x %d. Units mm." % (len(data["sheets"]), T, W, H),
         "Every sheet: its own parent layer, one sublayer per operation, run them in this order:"]
lines += ["  %s: %s" % (n, op) for n, _, op in data["layers"]]
lines += ["  %s: the stock box (hidden): Z -%d to 0. All curves lie at Z 0 = top of the stock." % (STOCK, T),
          "Machining origin of each sheet: its lower left corner, top of the stock (the point on 00_INFO).",
          "One 8 mm end mill for everything; the 90 deg V-bit only for the ring numbers on the last sheet.",
          "Gap between parts 20, margin 32; fixing holes 12 from the edges and 20 clear of every part."]
f.Objects.AddText("\n".join(lines), rg.Plane(rg.Point3d(W + 300.0, 0, 0), rg.Vector3d.ZAxis), 25.0, "Arial", False,
                  False, rg.TextJustification.TopLeft, attr(notes, "notes"))
opts = Rhino.FileIO.File3dmWriteOptions()
opts.Version = 8
System.IO.File.WriteAllBytes(DST, f.ToByteArray(opts))   # through memory: a 3dm written by path stores that path
result = {"file": DST, "sheets": len(data["sheets"]), "objects": f.Objects.Count, "per_layer": counts}
