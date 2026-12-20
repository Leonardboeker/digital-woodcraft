# Rhino 8 (CPython): LJ2 on two system modules (concept): logs up to about 2.3 m between the discs. Module 2 sits
# at +1400, end to end with module 1, joined by a splice plate screwed on top; stand B moves to module 2. Two
# V-supports at the third points carry the middle: set once per log to clear the bark at every index by >= 6,
# wedged at each index before cutting. Rebuilds the layer tree ROOT.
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

ROOT = "LJ2 on two modules, long log (concept)"
LONG_L = 2200.0                           # sample log length between the discs

J.setup_doc()
J.clear_layer_tree(ROOT)
D.build_base(ROOT, 0)                     # module 1: markers 0-5
D.build_base(ROOT, 10, x0=D.MODULE_PITCH)  # module 2: markers 10-15
D.build_splice_plate(ROOT, D.BASE_L / 2)
x_b = D.X_A + LONG_L + D.DISC_T
D.build_stand(ROOT, D.X_A, -1, "stand A")
D.build_stand(ROOT, x_b, 1, "stand B")
D.build_lock_pin(ROOT, D.X_A, -1)
D.build_lock_pin(ROOT, x_b, 1)
info = D.build_cartridge(ROOT, D.X_A, x_b, log_kw=dict(r0=150.0, r1=112.0, bow_y=40.0))
D.build_keepout(ROOT, D.X_A, x_b, info)
supports = []
for k in (1, 2):                          # third points of the log, on module 1 and on module 2
    xs = D.X_A + D.DISC_T / 2 + info["L"] * k / 3.0
    xs = round(xs / 10.0) * 10.0
    touch = D.vs_touch(info, xs)
    sets = D.vs_settings(touch)               # V apex heights for a full turn; set 1 is built
    use = [max(i for i, s in enumerate(sets) if s + D.VS_GAP <= t + 1e-6) for t in touch]   # setting per index
    apex = min(touch) - D.VS_GAP
    h = D.build_v_support(ROOT, xs, apex, "V-support %d" % k)
    gaps = [t - apex for t in touch]
    supports.append({"x": xs, "lift": round(h, 1), "apex z": round(apex, 1), "rods x": [round(x) for x in D.vs_rod_x(xs)],
                     "gap at index 0 (vertical)": round(gaps[0], 1), "wedge gaps at index 0 (left, right flank)":
                         D.build_wedges(ROOT, xs, apex, info),
                     "gap min, max over 24 indices": [round(min(gaps), 1), round(max(gaps), 1)],
                     "V heights for a full turn (wedges 4..40)": len(sets),
                     "V settings (apex z, lift, indices)": [(round(s, 1), round(s - (D.T - D.DADO) - D.VS_A, 1),
                                                             [j for j, u in enumerate(use) if u == n])
                                                            for n, s in enumerate(sets)]})
D.build_frame(ROOT, x0=-760.0, x1=D.MODULE_PITCH + 760.0)
D.build_table(ROOT, lx=3400.0, x_c=D.MODULE_PITCH / 2)
J.doc.Views.Redraw()
c = D.checks(0, info)
result = {"stand B x": x_b, "on module 2 right half": D.MODULE_PITCH + D.STAND_XC[0] <= x_b <= D.MODULE_PITCH + D.STAND_XC[1],
          "log L": round(info["L"]), "end radii": c.get("log end radii A, B (min, max)"),
          "swing": c.get("swing radius between the keep-outs (<= H - 30 = 310)"),
          "swing keep": c.get("swing radius inside the keep-outs (<= 175: cheeks, webs, knobs; also lets the cartridge drop in)"),
          "lengths 2 modules": c["log lengths between the discs, 2 modules"], "V-supports": supports}
