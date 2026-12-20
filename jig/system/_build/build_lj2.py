# Rhino 8 (CPython): LJ2 Lobed disc dock (concept): the disc stand insert on system module 1, in its jig frame.
# Machining with rotation: the log is screwed to two lobed plywood discs that drop into toothed plywood seats;
# 24 lobes = 15 deg steps, a lock pin through cheek, lobe and cheek holds each step. Rebuilds the layer tree ROOT.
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

ROOT = "LJ2 Lobed disc dock (concept)"
ID0 = 0                                   # module 1 (robot cell): markers 0-5 as LJ1, optional posts 6-9

J.setup_doc()
J.clear_layer_tree("LJ2 Disc saddle dock (concept)")     # removes an earlier draft (round disc) if the document has it
J.clear_layer_tree(ROOT)
D.build_base(ROOT, ID0)
D.build_posts(ROOT, ID0)
x_b = D.X_A + D.SAMPLE_L + D.DISC_T
D.build_stand(ROOT, D.X_A, -1, "stand A")
D.build_stand(ROOT, x_b, 1, "stand B")
D.build_lock_pin(ROOT, D.X_A, -1)
D.build_lock_pin(ROOT, x_b, 1)
info = D.build_cartridge(ROOT, D.X_A, x_b)
D.build_keepout(ROOT, D.X_A, x_b, info)
D.build_swing(ROOT, -D.BASE_L / 2 - 25.0, 310, name="largest swing radius between the keep-outs")   # past the base end
D.build_swing(ROOT, -D.BASE_L / 2 - 28.0, info["swing_r"], w=3.0, mat="steel dark", name="sample log swing radius")
D.build_frame(ROOT)
D.build_table(ROOT)
J.doc.Views.Redraw()
result = {"stand B x": x_b, "checks": D.checks(ID0, info)}
