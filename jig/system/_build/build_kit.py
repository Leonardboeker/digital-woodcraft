# Rhino 8 (CPython): view-only scene for one image: the empty system module and one of each insert standing in
# front of it (LJ1 V-cradle, disc stand with a disc, V-support, removable marker post module). Not exported.
# Needs the LJ1 model imported into the open document (layer tree "LJ1 Log Jig v1"). Rebuilds ROOT.
import importlib
import math
import os
import sys

import Rhino
import Rhino.Geometry as rg

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import jc_lib as J
importlib.reload(J)
import jc_dock as D
importlib.reload(D)

ROOT = "System kit (view only)"
LJ1 = "LJ1 Log Jig v1"
Y_ROW, DZ = -760.0, -2 * D.T          # inserts stand on the floor in a row in front of the base
X_CRADLE, X_STAND, X_VS, X_POST = -760.0, -140.0, 360.0, 760.0

doc = J.doc
J.setup_doc()
J.clear_layer_tree(ROOT)
assert doc.Layers.FindByFullPath(LJ1, -1) >= 0, "import the LJ1 model first"
s = Rhino.DocObjects.ObjectEnumeratorSettings()
s.HiddenObjects, s.LockedObjects = True, True


def turned_to_row(x0, y0, x_row):
    """Turn a piece 90 deg about Z (its YZ face, with the V or the disc numbers, toward the camera at -Y) and set
    it down in the row in front of the base."""
    r = rg.Transform.Rotation(math.radians(90.0), rg.Vector3d.ZAxis, rg.Point3d(x0, y0, 0.0))
    return rg.Transform.Translation(x_row - x0, Y_ROW - y0, DZ) * r


def move_layer(prefix, xf):
    for o in list(doc.Objects.GetObjectList(s)):
        p = doc.Layers[o.Attributes.LayerIndex].FullPath
        if p == prefix or p.startswith(prefix + "::"):
            doc.Objects.Transform(o.Id, xf, True)


D.build_base(ROOT, 0)

# 1: one LJ1 V-cradle (LJ1's left cradle at xc -400, yc 20), copied unchanged
xf = turned_to_row(-400.0, 20.0, X_CRADLE)
n = 0
for o in list(doc.Objects.GetObjectList(s)):
    path = doc.Layers[o.Attributes.LayerIndex].FullPath
    sub = path[len(LJ1) + 2:] if path.startswith(LJ1 + "::") else None
    if sub in ("CF cradle foot plate", "CV cradle V-plate", "CE cradle end web", "Hardware::rods") \
            and o.Geometry.GetBoundingBox(True).Center.X < 0:
        g = o.Geometry.Duplicate()
        g.Transform(xf)
        a = o.Attributes.Duplicate()
        a.LayerIndex = J.layer(ROOT + "::insert V-cradle (LJ1)")
        a.Visible = True
        doc.Objects.Add(g, a)
        n += 1

# 2: one disc stand with its lock pin and a lobed disc in the toothed seat
st = ROOT + "::insert disc stand"
D.build_stand(st, X_STAND, -1, "stand")
D.build_lock_pin(st, X_STAND, -1)
D.build_disc(st + "::disc", X_STAND, -1, 80.0, "carrier disc")
move_layer(st, turned_to_row(X_STAND, 0.0, X_STAND))

# 3: one V-support on its four rods (lifted 60), standing on the rod ends as it would stand in the T-slots
vs = ROOT + "::insert V-support"
D.build_v_support(vs, X_VS, 60.0 + (D.T - D.DADO) + D.VS_A)
move_layer(vs, rg.Transform.Translation(0, 0, 29.0) * turned_to_row(X_VS, 0.0, X_VS))

# 4: one removable marker post (L-bracket for an end face); its dowels and threaded insert stay in the end face
D.build_post_module(ROOT, 6, -D.BASE_L / 2, -1, -1)
move_layer(ROOT + "::marker post modules (optional)",
           rg.Transform.Translation(X_POST + D.BASE_L / 2, Y_ROW + 280.0, 0.0))   # it already stands at table level
doc.Views.Redraw()
result = {"cradle parts copied": n}
