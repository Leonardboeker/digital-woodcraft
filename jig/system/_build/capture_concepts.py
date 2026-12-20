# Rhino 8 (CPython): real viewport captures (Rendered mode) of the log jig system concepts: one system module
# (LJ1's base), inserts (LJ1 V-cradles, lobed disc stands, V-supports, optional posts), two modules for long logs.
# Optional globals: OUT (image folder, default ../images), ONLY (list of image names to redo). Some views move
# objects and move them back. Build all scenes first (order in README.md next to this script).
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
OUT = globals().get("OUT") or os.path.join(os.path.dirname(HERE), "images")

doc = J.doc
R1, R2, R3, R4, RK = ("LJ1 V-cradles on the system base (concept)", "LJ2 Lobed disc dock (concept)",
                      "LJ3 Scan and mounting dock (concept)", "LJ2 on two modules, long log (concept)",
                      "System kit (view only)")
H = 340.0
X_A = -455.0
only = set(globals().get("ONLY") or [])


def sub(root, *names):
    return [root + "::" + n for n in names]


def ids_under(prefix, pred=None):
    s = Rhino.DocObjects.ObjectEnumeratorSettings()
    s.HiddenObjects, s.LockedObjects = True, True
    out = []
    for o in doc.Objects.GetObjectList(s):
        p = doc.Layers[o.Attributes.LayerIndex].FullPath
        if (p == prefix or p.startswith(prefix + "::")) and (pred is None or pred(o.Geometry.GetBoundingBox(True).Center)):
            out.append(o.Id)
    return out


def move(prefix, xf, pred=None):
    ids = ids_under(prefix, pred)
    for i in ids:
        doc.Objects.Transform(i, xf, True)
    return ids


def move_ids(ids, xf):
    return [doc.Objects.Transform(i, xf, True) for i in ids]


def shot(name, shown, **kw):
    if only and name not in only:
        return None
    return J.capture(os.path.join(OUT, name + ".png"), shown, **kw)


def want(name):
    return not only or name in only


def named(prefix, word, pred=lambda c: True):
    st = Rhino.DocObjects.ObjectEnumeratorSettings()
    st.HiddenObjects, st.LockedObjects = True, True
    return [o.Id for o in doc.Objects.GetObjectList(st)
            if doc.Layers[o.Attributes.LayerIndex].FullPath.startswith(prefix) and word in (o.Attributes.Name or "")
            and pred(o.Geometry.GetBoundingBox(True).Center)]


S1 = sub(R1, "base", "markers", "V-cradles (LJ1 parts)", "straps", "hardware", "sample log (LJ1)")
T1 = sub(R1, "context table placeholder")
S2 = sub(R2, "base", "markers", "stand A", "stand B", "hardware", "cartridge (log + discs)")
T2 = sub(R2, "context table placeholder")
PM2 = sub(R2, "marker post modules (optional)", "post locating dowels (in the base)")
S3 = sub(R3, "base", "rib frame (loose, on the trestles)", "markers", "stand A", "stand B", "hardware",
         "cartridge (log + discs)")      # same layer names as LJ2
C3 = sub(R3, "context trestles")
S4 = sub(R4, "base", "markers", "splice plate (screwed)", "stand A", "stand B", "hardware", "cartridge (log + discs)",
         "V-supports", "wedges (LJ1)")
T4 = sub(R4, "context table placeholder")
done = []
axis = rg.Line(J.P(-1000, 0, H), J.P(1000, 0, H))

# ---- the system: one module, its inserts, LJ1's cradles as one insert, the optional posts, two modules
done.append(shot("SYS_01_base_and_inserts", [RK], direction=(-0.2, -1.3, 0.8), zoom=[RK], inflate=40.0))
done.append(shot("SYS_02_cradles_on_system_base", S1 + T1, direction=(1.0, -1.3, 0.9), zoom=S1, inflate=40.0))
if want("SYS_03_removable_marker_post"):
    post = lambda c: c.X < -700 and c.Y < 0
    moved = move(PM2[0], rg.Transform.Translation(-220.0, 0, 0), post)   # slid off its dowels: they show in the end face
    try:
        done.append(shot("SYS_03_removable_marker_post", S2 + T2 + PM2, direction=(-0.9, -1.0, 0.45),
                         zoom=((-1100.0, -350.0, -42.0), (-640.0, -180.0, 520.0)), inflate=40.0, lens=50))
    finally:
        move_ids(moved, rg.Transform.Translation(220.0, 0, 0))
done.append(shot("SYS_04_two_modules_long_log", S4 + T4, direction=(-0.55, -1.35, 0.75), zoom=S4, inflate=30.0))
if want("SYS_05_V_support_section"):
    XS = 300.0                                     # V-support 1 of the long log: its section, seen from -X
    pl = rg.Plane(J.P(XS, 0, 0), rg.Vector3d(1, 0, 0))
    crvs = []
    for i in named(R4 + "::cartridge (log + discs)", "sample log bark"):
        g = doc.Objects.FindId(i).Geometry
        if isinstance(g, rg.Mesh):
            crvs += [rg.PolylineCurve(q) for q in (rg.Intersect.Intersection.MeshPlane(g, pl) or [])]
        else:
            ok, cs, pts = rg.Intersect.Intersection.BrepPlane(g if isinstance(g, rg.Brep) else g.ToBrep(), pl, 0.01)
            crvs += list(cs or [])
    SEC = R4 + "::log section at V-support 1 (view only)"
    sec = [J.add(b, SEC, "log section at V-support 1", "log end grain")
           for b in rg.Brep.CreatePlanarBreps(rg.Curve.JoinCurves(crvs, 0.1), 0.01)]
    far = ids_under(R4 + "::V-supports", lambda c: c.X > 700.0) + ids_under(R4 + "::wedges (LJ1)", lambda c: c.X > 700.0)
    move_ids(far, rg.Transform.Translation(0, 0, -20000.0))        # V-support 2 out of the end view
    try:
        done.append(shot("SYS_05_V_support_section", sub(R4, "base", "V-supports", "wedges (LJ1)") + [SEC], projection="end",
                         zoom=((XS - 50.0, -330.0, -42.0), (XS + 50.0, 330.0, 520.0)), inflate=20.0))
    finally:
        move_ids(far, rg.Transform.Translation(0, 0, 20000.0))
        for i in sec:
            doc.Objects.Delete(i, True)

# ---- LJ2: turning in the robot cell
done.append(shot("LJ2_01_dock_perspective", S2 + T2, direction=(-1.0, -1.35, 0.85), zoom=S2))
done.append(shot("LJ2_02_stand_A_outboard", S2 + T2, direction=(-1.0, -0.62, 0.42), target=(X_A, 0.0, 300.0),
                 zoom=sub(R2, "stand A"), inflate=170.0, lens=50))
cart = R2 + "::cartridge (log + discs)"
if want("LJ2_03_index2_pin_pulled"):
    turn = rg.Transform.Rotation(math.radians(30.0), axis.Direction, axis.From)          # index 2, turned by hand
    move(cart, turn)
    near_a = lambda c: -560 < c.X < -350 and abs(c.Y) < 30 and c.Z < 140
    pin = move_ids(named(R2 + "::hardware", "lock pin", near_a), rg.Transform.Translation(-110.0, 0, 0))   # pulled out of the lobe
    nut = move_ids(named(R2 + "::hardware", "wing nut", near_a), rg.Transform.Translation(-20000.0, 0, 0))  # taken off first
    try:
        done.append(shot("LJ2_03_index2_pin_pulled", S2 + T2, direction=(-1.0, -0.36, 0.3),
                         zoom=((X_A - 40.0, -300.0, 0.0), (X_A + 40.0, 300.0, 630.0)), inflate=30.0, lens=60))
    finally:
        move_ids(pin, rg.Transform.Translation(110.0, 0, 0))
        move_ids(nut, rg.Transform.Translation(20000.0, 0, 0))
        move(cart, rg.Transform.Rotation(math.radians(-30.0), axis.Direction, axis.From))
if want("LJ2_07_toothed_seat"):
    away = named(R2 + "::stand A", "cheek", lambda c: c.X < X_A - 10.0) + \
        named(R2 + "::stand A", "web", lambda c: c.X < X_A - 10.0) + \
        ids_under(R2 + "::hardware", lambda c: -560 < c.X < -350 and abs(c.Y) < 30 and c.Z < 140)
    move_ids(away, rg.Transform.Translation(-20000.0, 0, 0))   # outboard cheek, its webs and the lock pin left out
    up = move(cart, rg.Transform.Translation(0, 0, 60.0))      # cartridge lifted 60: the teeth of the seat show
    try:
        done.append(shot("LJ2_07_toothed_seat", S2 + T2, direction=(-1.0, -0.42, 0.33),
                         zoom=((X_A - 40.0, -300.0, 30.0), (X_A + 40.0, 300.0, 690.0)), inflate=15.0, lens=50))
    finally:
        move_ids(up, rg.Transform.Translation(0, 0, -60.0))
        move_ids(away, rg.Transform.Translation(20000.0, 0, 0))
done.append(shot("LJ2_04_end_view_lobes_swing", S2 + T2 + sub(R2, "swing circle"), projection="end",
                 zoom=sub(R2, "stand A", "swing circle", "base"), inflate=60.0))
done.append(shot("LJ2_05_top_view", S2 + sub(R2, "keep-out"), projection="top", zoom=sub(R2, "base"), inflate=30.0))
E2 = sub(R2, "base", "markers", "stand A", "stand B", "hardware", "jig frame")
done.append(shot("LJ2_06_empty_dock_frame", E2 + T2, direction=(0.3, -1.4, 0.8), zoom=E2, inflate=90.0))

# ---- LJ3: scan and mounting station
done.append(shot("LJ3_01_scan_dock", S3 + C3, direction=(-0.75, -1.5, 0.32), zoom=S3 + C3, inflate=40.0))
done.append(shot("LJ3_02_mounting_on_supports", S3 + C3 + sub(R3, "V-supports"), direction=(0.55, -1.0, 0.42),
                 zoom=S3 + C3, inflate=60.0))
cart3 = R3 + "::cartridge (log + discs)"
if want("LJ3_03_cartridge_lifted"):
    move(cart3, rg.Transform.Translation(0, 0, 400.0))     # the cartridge as one unit, lifted clear of the stands
    try:
        done.append(shot("LJ3_03_cartridge_lifted", S3 + C3, direction=(-0.45, -1.0, 0.5), zoom=S3, inflate=60.0))
    finally:
        move(cart3, rg.Transform.Translation(0, 0, -400.0))

# ---- LJ2H: hybrid, one disc and LJ1's V-cradle on risers with a strap
RH = "LJ2H Hybrid: disc and V-cradle (concept)"
SH = sub(RH, "base", "markers", "stand A", "hardware", "cartridge (log + discs)", "risers under the V-cradle",
         "V-cradle (LJ1 parts)", "strap")
TH = sub(RH, "context table placeholder")
done.append(shot("HYB_01_disc_and_V_cradle", SH + TH, direction=(-0.75, -1.3, 0.75), zoom=SH, inflate=40.0))
done.append(shot("HYB_02_V_end_risers_strap", SH + TH, direction=(0.95, -1.0, 0.42),
                 zoom=((250.0, -260.0, -42.0), (560.0, 260.0, 520.0)), inflate=20.0, lens=55))

# ---- overview: the same module three times; LJ3 lifted so its trestle feet stand on the same ground (z -42)
if want("SYS_00_overview"):
    offs = {R1: (-850.0, -650.0, 0.0), R2: (850.0, -650.0, 0.0), R3: (0.0, 750.0, 658.0)}
    for r, o in offs.items():
        move(r, rg.Transform.Translation(*o))
    try:
        O = S1 + S2 + S3 + C3
        done.append(shot("SYS_00_overview", O, direction=(0.2, -1.35, 0.95), zoom=O, inflate=20.0))
    finally:
        for r, o in offs.items():
            move(r, rg.Transform.Translation(-o[0], -o[1], -o[2]))
result = [d for d in done if d]
