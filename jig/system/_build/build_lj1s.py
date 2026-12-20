# Rhino 8 (CPython): LJ1's V-cradles as one insert of the system base (concept). The cradles, their bolts,
# straps and sample log are copied unchanged from the LJ1 model; the system module is LJ1's base itself (markers
# 0-5 at LJ1's positions). Needs the LJ1 model imported into the open document (layer tree "LJ1 Log Jig v1").
# Rebuilds ROOT.
import importlib
import os
import sys

import Rhino

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import jc_lib as J
importlib.reload(J)
import jc_dock as D
importlib.reload(D)

ROOT = "LJ1 V-cradles on the system base (concept)"
LJ1 = "LJ1 Log Jig v1"
ID0 = 0                                   # system base 1: the same markers 0-5 as LJ1

doc = J.doc
J.setup_doc()
J.clear_layer_tree(ROOT)
assert doc.Layers.FindByFullPath(LJ1, -1) >= 0, "import the LJ1 model first"
D.build_base(ROOT, ID0)

copy = {"CF cradle foot plate": "V-cradles (LJ1 parts)", "CV cradle V-plate": "V-cradles (LJ1 parts)",
        "CE cradle end web": "V-cradles (LJ1 parts)", "Hardware::rods": "V-cradles (LJ1 parts)",
        "Hardware::strap": "straps", "Hardware::knobs": "hardware", "Hardware::bolts": "hardware",
        "Hardware::pins": "hardware", "Sample log": "sample log (LJ1)"}
s = Rhino.DocObjects.ObjectEnumeratorSettings()
s.HiddenObjects, s.LockedObjects = True, True
n_copied, feet, bolts = 0, [], []
for o in list(doc.Objects.GetObjectList(s)):
    path = doc.Layers[o.Attributes.LayerIndex].FullPath
    sub = path[len(LJ1) + 2:] if path.startswith(LJ1 + "::") else None
    if sub in copy:
        a = o.Attributes.Duplicate()
        a.LayerIndex = J.layer(ROOT + "::" + copy[sub])
        a.Visible = True
        doc.Objects.Add(o.Geometry.Duplicate(), a)
        n_copied += 1
        bb = o.Geometry.GetBoundingBox(True)
        if sub == "CF cradle foot plate":
            feet.append((bb.Min.X, bb.Min.Y, bb.Max.X, bb.Max.Y))
        if sub == "Hardware::bolts" and "head" in (o.Attributes.Name or "").lower():
            bolts.append((bb.Center.X, bb.Center.Y))
D.build_table(ROOT)
doc.Views.Redraw()

# checks: the LJ1 cradles on the system base: feet clear of the tiles and probes, bolts in the T-slots
tiles = [(x - D.TILE / 2, y - D.TILE / 2, x + D.TILE / 2, y + D.TILE / 2) for _, x, y in D.tile_spots(ID0)]
chk = {"cradle feet found": len(feet), "bolt heads found": len(bolts)}
chk["a cradle foot covers a tile"] = any(D.rect_overlap(f, t) for f in feet for t in tiles)
chk["probe to cradle foot (>= 60)"] = round(min(D.rect_dist(f, x, y) for f in feet for _, x, y in D.PROBES), 1)
chk["bolts on the T-slot lines, inside the slots"] = all(
    abs(abs(y) - D.TSLOT_Y) < 0.5 and any(x0 <= x <= x1 for x0, x1 in D.SLOTS) for x, y in bolts)
result = {"copied from LJ1": n_copied, "checks": chk}
