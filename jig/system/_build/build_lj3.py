# Rhino 8 (CPython): LJ3 Scan and mounting dock (concept), in its own jig frame (module top = z 0).
# Same system module, stands, discs and marker layout as LJ2, on a rib frame on trestles: the next log is mounted
# on its discs and scanned here while the robot cuts. Run it in Rhino; it rebuilds the layer tree ROOT.
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import jc_lib as J
importlib.reload(J)
import jc_dock as D
importlib.reload(D)
from jc_lib import add, box

ROOT = "LJ3 Scan and mounting dock (concept)"
ID0 = 20                                  # station module: markers 20-25, optional posts 26-29
FLOOR_Z = -700.0                          # module top 700 above the floor (on trestles)
RIB_H = 120.0

J.setup_doc()
J.clear_layer_tree(ROOT)
D.build_base(ROOT, ID0)                   # the same system module as in the cell (only the marker IDs differ)
lay = ROOT + "::rib frame (loose, on the trestles)"   # half-lapped ladder frame; the module lies on it
for y in (-280.0, 280.0):                 # two long ribs: the pin holes A, B stay open (unused on trestles)
    add(box(-690.0, y - D.T / 2, -2 * D.T - RIB_H, 690.0, y + D.T / 2, -2 * D.T), lay, "long rib", "birch plywood dark")
for x in (-600.0, -200.0, 200.0, 600.0):    # end ribs 43 mm inboard of the hand holds (finger room)
    add(box(x - D.T / 2, -340.0, -2 * D.T - RIB_H, x + D.T / 2, 340.0, -2 * D.T), lay, "cross rib", "birch plywood dark")
lay = ROOT + "::context trestles"
zt = -2 * D.T - RIB_H
for xt in (-450.0, 450.0):
    add(box(xt - 50, -400, zt - 80, xt + 50, 400, zt), lay, "workshop trestle beam (placeholder)", "steel painted")
    for dx in (-30.0, 30.0):
        for sy in (-1, 1):
            add(box(xt + dx - 20, sy * 360 - 20, FLOOR_Z, xt + dx + 20, sy * 360 + 20, zt - 80), lay,
                "workshop trestle leg (placeholder)", "steel painted")

D.build_posts(ROOT, ID0)
x_b = D.X_A + D.SAMPLE_L + D.DISC_T
D.build_stand(ROOT, D.X_A, -1, "stand A")
D.build_stand(ROOT, x_b, 1, "stand B")
D.build_lock_pin(ROOT, D.X_A, -1)
D.build_lock_pin(ROOT, x_b, 1)
info = D.build_cartridge(ROOT, D.X_A, x_b)

# mounting: the log lies on two V-supports (the same as in the cell) while the discs are screwed on; each V is
# raised until it touches the log where the discs will hold it
rests = []
for xw in (-180.0, 170.0):
    apex = D.vs_touch(info, xw, [0])[0]
    h = D.build_v_support(ROOT, xw, apex)
    rests.append({"x": xw, "apex z": round(apex, 1), "lift": round(h, 1), "rods x": [round(x) for x in D.vs_rod_x(xw)]})

J.doc.Views.Redraw()
result = {"V-supports (mounting)": rests, "checks": D.checks(ID0, info)}
