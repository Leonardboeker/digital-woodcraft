# Rhino 8 (CPython): exploded views for the assembly guide, real viewport captures (Rendered) in ../images/GUIDE_*.png:
# the module glue-up, a marker tile, a disc stand, a disc, a V-support, the station rib frame and the splice plate,
# and sheet 06 as its programs leave it (from cnc_preview_sheet06.json: run cnc_preview.py first).
# Builds its own view-only layer tree ROOT from the jc_dock part builders each run (not exported), then moves the parts
# apart. Optional globals: OUT (image folder), ONLY (list of image names to redo).
# Writes guide_labels.json: for the numbered parts of each exploded view, a point the camera sees on that part, in
# capture pixels (crop_images.py moves them with its crop; build_guide.py draws the numbers there).
import importlib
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
importlib.reload(J)
import jc_dock as D
importlib.reload(D)
from jc_lib import P, add, box, cyl

OUT = globals().get("OUT") or os.path.join(os.path.dirname(HERE), "images")
only = set(globals().get("ONLY") or [])
doc = J.doc
ROOT = "Assembly guide (view only)"
NOTCH_W, DOGBONE_R = D.T + 0.3, 4.1      # station rib half-laps and dog-bones, as nest_sheets.py (8 mm end mill)
DOWEL = "wooden dowel"


def objs(prefix):
    """(id, layer path, name, bounding box centre) of every object on prefix and its sublayers."""
    s = Rhino.DocObjects.ObjectEnumeratorSettings()
    s.HiddenObjects, s.LockedObjects = True, True
    out = []
    for o in doc.Objects.GetObjectList(s):
        path = doc.Layers[o.Attributes.LayerIndex].FullPath
        if path == prefix or path.startswith(prefix + "::"):
            out.append((o.Id, path, o.Attributes.Name or "", o.Geometry.GetBoundingBox(True).Center))
    return out


def explode(prefix, rule):
    """Move each object under prefix by rule(layer path, name, centre) -> (dx, dy, dz); "delete" removes it."""
    moved = 0
    for i, path, name, c in objs(prefix):
        d = rule(path, name, c)
        if d == "delete":
            doc.Objects.Delete(i, True)
        elif d and any(abs(v) > 1e-9 for v in d):
            doc.Objects.Transform(i, rg.Transform.Translation(*d), True)
            moved += 1
    return moved


LABEL_FILE = os.path.join(HERE, "guide_labels.json")
LABELS = json.load(open(LABEL_FILE, encoding="utf-8")) if os.path.exists(LABEL_FILE) else {}
VP_W, VP_ASPECT = 1000, 381.0 / 750.0   # the viewport gets the capture's aspect, so no re-framing; earlier default


def mesh_of(geo):
    if isinstance(geo, rg.Extrusion):
        geo = geo.ToBrep()
    if isinstance(geo, rg.Brep):
        m = rg.Mesh()
        for x in rg.Mesh.CreateFromBrep(geo, rg.MeshingParameters.FastRenderMesh) or []:
            m.Append(x)
        return m
    return geo if isinstance(geo, rg.Mesh) else None


def label_points(shown, spec, vp, scale):
    """[number, x, y, dx, dy] in capture pixels for each (number, name test, badge offset in pixels): a point on the
    part whose name passes the test that the camera sees (ray test against every shown object): the most inner one
    of the face that covers the most screen (sum over its seen samples of area x cos(view angle) / distance squared)."""
    cam = vp.CameraLocation
    items = [(i, name) for pre in shown for i, path, name, c in objs(pre)]
    meshes = [(i, mesh_of(doc.Objects.FindId(i).Geometry)) for i, name in items]
    meshes = [(i, m) for i, m in meshes if m is not None]

    def seen(p, oid):
        d = p - cam
        dist = d.Length
        d.Unitize()
        ray = rg.Ray3d(cam, d)
        best, bid = 1e18, None
        for mid, m in meshes:
            t = rg.Intersect.Intersection.MeshRay(m, ray)
            if 0.0 <= t < best:
                best, bid = t, mid
        return bid == oid and abs(best - dist) < 1.0

    out = []
    for num, test, off in spec:
        best = None
        for oid, name in items:
            if not test(name):
                continue
            geo = doc.Objects.FindId(oid).Geometry
            brep = geo.ToBrep() if isinstance(geo, rg.Extrusion) else geo
            if not isinstance(brep, rg.Brep):
                continue
            faces = [(rg.AreaMassProperties.Compute(f.DuplicateFace(False)).Area, f) for f in brep.Faces]
            amax = max(a for a, f in faces)
            for a, f in faces:
                if a < 0.02 * amax:
                    continue
                du, dv, n, grid, inside, screen = f.Domain(0), f.Domain(1), 9, {}, 0, 0.0
                for iu in range(n):
                    for iv in range(n):
                        u, v = du.ParameterAt((iu + 0.5) / n), dv.ParameterAt((iv + 0.5) / n)
                        if f.IsPointOnFace(u, v) != rg.PointFaceRelation.Interior:
                            continue
                        inside += 1
                        p, nrm = f.PointAt(u, v), f.NormalAt(u, v)     # BrepFace.NormalAt points out of the solid
                        to_cam = cam - p
                        if nrm * to_cam > 0 and seen(p, oid):
                            grid[(iu, iv)] = p
                            screen += nrm * to_cam / (nrm.Length * to_cam.Length ** 3)
                if not grid:
                    continue
                cu = sum(k[0] for k in grid) / float(len(grid))
                cv = sum(k[1] for k in grid) / float(len(grid))
                k = max(grid, key=lambda k: (sum((k[0] + i, k[1] + j) in grid for i in (-1, 0, 1) for j in (-1, 0, 1)),
                                             -((k[0] - cu) ** 2 + (k[1] - cv) ** 2)))
                score = a / inside * screen
                if best is None or score > best[0]:
                    best = (score, grid[k])
        if best is None:
            raise Exception("label %d: the camera sees no point of that part" % num)
        q = vp.WorldToClient(best[1])
        out.append([num, round(q.X * scale, 1), round(q.Y * scale, 1), off[0], off[1]])
    return out


def shot(name, shown, labels=None, **kw):
    if only and name not in only:
        return None
    view = J.find_view()
    kw["aspect"] = kw.get("aspect") or VP_ASPECT
    view.ActiveViewport.Size = System.Drawing.Size(VP_W, int(round(VP_W * kw["aspect"])))
    fn = J.capture(os.path.join(OUT, name + ".png"), shown, **kw)
    w = kw.get("width", 2000)
    LABELS.pop(name, None)
    if labels and fn:
        LABELS[name] = {"size": [w, int(round(w * kw["aspect"]))],
                        "labels": label_points(shown, labels, view.ActiveViewport, w / float(VP_W))}
    return fn


def named(*parts):
    """Name test: the object name starts with one of the given texts."""
    return lambda name: any(name.startswith(x) for x in parts)


J.setup_doc()
J.clear_layer_tree(ROOT)
done = []

# ---- A: module = top layer on the two bottom halves, 12 dowels; marker tiles above their pockets
RA = ROOT + "::A module"
D.build_base(RA, 0)
G_BB, G_TILE = 260.0, 110.0


def rule_a(path, name, c):
    if name.startswith("base bottom layer") or name.startswith(DOWEL):     # dowels glued into the bottom halves first
        return (math.copysign(20.0, c.X), 0.0, -G_BB)
    if "ArUco" in name:
        return (0.0, 0.0, G_TILE)
    return None


explode(RA, rule_a)
done.append(shot("GUIDE_01_module_glue_up", [RA], direction=(-0.5, -1.25, 0.72), inflate=40.0, labels=[
    (1, named("base top layer, upper"), (0, 0)), (2, named("base bottom layer"), (0, 0)),
    (3, named(DOWEL), (-70, 55)), (4, lambda n: n.startswith("ArUco") and n.endswith(" tile"), (-80, -65))]))
x_t, y_t = -620.0, -272.0                      # tile 0 (ID 0) over its pocket: keyed corner R13 / pocket corner R12
done.append(shot("GUIDE_02_marker_tile_pocket", [RA], direction=(-0.45, -0.95, 1.15), lens=50,
                 zoom=((x_t - 120.0, y_t - 110.0, -21.0), (x_t + 120.0, y_t + 110.0, G_TILE + 5.0)), inflate=10.0))

# ---- B: disc stand = foot, block (cheek, two saddle plates, cheek) on two 80 mm dowels, webs, lock pin, knobs
RB = ROOT + "::B stand"
D.build_stand(RB, 0.0, -1, "stand")             # s = -1: webs and lock pin head outboard toward -X
D.build_lock_pin(RB, 0.0, -1)
LIFT, SPREAD = 240.0, 64.0
PULL = 1.5 * SPREAD + D.T / 2 + 25.0 + D.DOWEL_L   # 80 mm dowels drawn 25 mm beyond the spread block, on its axis


def rule_b(path, name, c):
    if name.startswith(DOWEL):
        return (PULL, 0.0, LIFT)
    if "saddle plate" in name or name.endswith(" cheek"):
        return (c.X / D.T * SPREAD, 0.0, LIFT)       # each plate by its x
    if name.endswith(" web"):
        return (-1.5 * SPREAD - 80.0, 0.0, LIFT * 0.45)
    if name.startswith("lock pin"):
        return (-1.5 * SPREAD - 170.0, 0.0, LIFT)
    if name.startswith("M12 wing nut"):
        return (1.5 * SPREAD + 70.0, 0.0, LIFT)
    if name.startswith("star knob"):
        return (0.0, 0.0, 70.0)
    return None


explode(RB, rule_b)
done.append(shot("GUIDE_03_disc_stand", [RB], direction=(0.8, -1.25, 0.6), inflate=40.0, aspect=0.8, labels=[
    (1, named("stand foot"), (0, 0)), (2, named("stand cheek"), (0, 0)), (3, named("stand saddle plate"), (0, 0)),
    (4, named("stand web"), (0, 0)), (5, named(DOWEL), (70, 75)), (6, named("lock pin"), (0, -70)),
    (6, named("M12 wing nut"), (75, 40)),
    (7, lambda n: n.startswith("star knob") and not n.endswith("washer"), (-85, 35))]))

# ---- C: disc = hub with six dowels, rim ring (numbers) above them; the screws and push bolts come later
RC = ROOT + "::C disc"
D.build_disc(RC + "::disc", 0.0, 1, 110.0, "disc B")      # hub x -21..0, ring x 0..21 (outboard, +X)


def rule_c(path, name, c):
    if name.startswith("wood screw") or name.startswith("push bolt"):
        return "delete"
    if "rim ring" in name or "index number" in name:
        return (120.0, 0.0, 0.0)
    return None                                            # hub and dowels stay: the dowels stand 20 mm proud of it


explode(RC, rule_c)
done.append(shot("GUIDE_04_disc_glue_up", [RC], direction=(1.0, -0.95, 0.42), inflate=30.0, labels=[
    (1, lambda n: n == "disc B", (0, 0)), (2, named("disc B rim ring"), (-45, 100)), (3, named(DOWEL), (-60, -60))]))

# ---- D: V-support on its rods in a module's T-slots; the V-block (four plates, four dowels) lifted off the foot
RD = ROOT + "::D V-support"
XS = 300.0
D.build_base(RD, 0)
h_vs = D.build_v_support(RD, XS, 126.0)


def rule_d(path, name, c):
    if "::V-supports" not in path:
        return None
    if name.startswith(DOWEL):
        return (1.5 * 56.0 + D.T / 2 + 25.0 + D.DOWEL_L, 0.0, 190.0)
    if "V-plate" in name:
        return ((c.X - XS) / D.T * 56.0, 0.0, 190.0)
    if name.startswith("star knob M10 (V-support)"):
        return (0.0, 0.0, 95.0)
    return None


explode(RD, rule_d)
done.append(shot("GUIDE_05_V_support", [RD], direction=(-0.9, -1.25, 0.5), lens=55,
                 zoom=((XS - 165.0, -260.0, -42.0), (XS + 260.0, 260.0, 500.0)), inflate=20.0, labels=[
    (1, named("V-support foot"), (0, 0)), (2, named("V-support V-plate"), (0, 0)), (3, named(DOWEL + " 8 x 80"), (60, -60)),
    (4, named("threaded rod M10"), (80, 60))]))

# ---- E: station = module on the half-lapped rib frame (long ribs notched from the top, cross ribs from below)
RE = ROOT + "::E station"
D.build_base(RE, 20)
RIB_H, Z_TOP = 120.0, -2 * D.T
ZB = Z_TOP - RIB_H
d = DOGBONE_R / math.sqrt(2.0)
lay = RE + "::rib frame"


def cut(solid, cutters):
    res = rg.Brep.CreateBooleanDifference([solid], cutters, J.TOL)
    if not res or len(res) != 1:
        raise Exception("rib boolean failed")
    return res[0]


for y in (-280.0, 280.0):                      # long ribs 1380 x 120: half-laps from the top at the cross ribs
    cutters = []
    for xn in (-600.0, -200.0, 200.0, 600.0):
        x0, x1, zn = xn - NOTCH_W / 2, xn + NOTCH_W / 2, ZB + 60.0
        cutters += [box(x0, y - D.T, zn, x1, y + D.T, Z_TOP + 1.0),
                    cyl(P(x0 + d, y - D.T, zn + d), P(x0 + d, y + D.T, zn + d), DOGBONE_R),
                    cyl(P(x1 - d, y - D.T, zn + d), P(x1 - d, y + D.T, zn + d), DOGBONE_R)]
    add(cut(box(-690.0, y - D.T / 2, ZB, 690.0, y + D.T / 2, Z_TOP), cutters), lay, "station long rib", "birch plywood dark")
for x in (-600.0, -200.0, 200.0, 600.0):        # cross ribs 680 x 120: half-laps from below at the long ribs
    cutters = []
    for yn in (-280.0, 280.0):
        y0, y1, zn = yn - NOTCH_W / 2, yn + NOTCH_W / 2, ZB + 60.0
        cutters += [box(x - D.T, y0, ZB - 1.0, x + D.T, y1, zn),
                    cyl(P(x - D.T, y0 + d, zn - d), P(x + D.T, y0 + d, zn - d), DOGBONE_R),
                    cyl(P(x - D.T, y1 - d, zn - d), P(x + D.T, y1 - d, zn - d), DOGBONE_R)]
    add(cut(box(x - D.T / 2, -340.0, ZB, x + D.T / 2, 340.0, Z_TOP), cutters), lay, "station cross rib", "birch plywood")


def rule_e(path, name, c):
    if name == "station cross rib":
        return (0.0, 0.0, 200.0)
    if "::rib frame" not in path:
        return (0.0, 0.0, 440.0)                   # module, markers and dowels
    return None


explode(RE, rule_e)
done.append(shot("GUIDE_06_station_rib_frame", [RE], direction=(-0.7, -1.3, 0.62), inflate=40.0, labels=[
    (1, named("base top layer, upper"), (0, 0)), (2, named("station long rib"), (0, 0)),
    (3, named("station cross rib"), (0, 0))]))

# ---- F: two modules end to end, the splice plate lifted off the joint
RF = ROOT + "::F splice"
D.build_base(RF, 0, 0.0)
D.build_base(RF, 10, D.MODULE_PITCH)
xj = D.MODULE_PITCH / 2
D.build_splice_plate(RF, xj)


def rule_f(path, name, c):
    return (0.0, 0.0, 130.0) if "::splice plate" in path else None


explode(RF, rule_f)
done.append(shot("GUIDE_07_splice_plate", [RF], direction=(-0.45, -1.2, 0.95), lens=55, aspect=0.62,
                 zoom=((xj - 230.0, -200.0, -42.0), (xj + 230.0, 230.0, 175.0)), inflate=10.0, labels=[
    (1, named("splice plate"), (0, 0)), (2, named("screw 5 x 40"), (60, -55))]))

# ---- G: the channel parts from below: a stand's four bolts on slot plates (left half) and a V-support's four nuts
# (right half; its rods come from above later), pulled down out of the channels along their axes
RG = ROOT + "::G channels"
D.build_base(RG, 0)
hw_g = RG + "::channel parts"
for x in D.vs_rod_x(-300.0):
    for y in (-D.BOLT_Y, D.BOLT_Y):
        add(box(x - 20.0, y - 9.0, -25.0, x + 20.0, y + 9.0, -21.0), hw_g, "slot plate 40 x 18 x 4", "steel")
        J.hex_prism((x, y, -25.0), (0, 0, -1), 17.0, 6.4, hw_g, "hex bolt M10 x 70: head epoxied to its plate")
        add(cyl(P(x, y, -21.0), P(x, y, 45.0), 5.0), hw_g, "hex bolt M10 x 70: shank", "steel")
for x in D.vs_rod_x(300.0):
    for y in (-D.BOLT_Y, D.BOLT_Y):
        J.hex_prism((x, y, -29.0), (0, 0, 1), 17.0, 8.0, hw_g, "hex nut M10 for a V-support rod")


def rule_g(path, name, c):
    return (0.0, 0.0, -60.0) if path.endswith("::channel parts") else None      # bolt shanks still in their slots


explode(RG, rule_g)
done.append(shot("GUIDE_10_channels_from_below", [RG], direction=(-0.35, -1.1, -0.75), lens=50, aspect=0.5,
                 zoom=((-560.0, -360.0, -150.0), (560.0, 360.0, 0.0)), inflate=10.0, labels=[(1, named("slot plate"), (-20, -95)), (2, named("hex nut M10 for a V-support"), (-40, -95))]))

# ---- H: sheet 06 after P1, P2 and P3, rebuilt from its G-code: parts on their tabs, pocket floors, V-bit grooves, screws
pv = json.load(open(os.path.join(HERE, "cnc_preview_sheet06.json"), encoding="utf-8"))
RH = ROOT + "::H sheet 06 after the programs"
SW, SH = pv["size"]


RH_CUT, RH_WASTE = RH + "::parts and tabs", RH + "::waste"


def slab(polys, z0, t, mat, name, lay):
    for ext, holes in polys:
        add(J.plate(ext[:-1], [h[:-1] for h in holes], t, D.xy_plane(z0)), lay, name, mat)


slab(pv["parts"], -D.T, D.T, "birch plywood", "part, full thickness", RH_CUT)
slab(pv["floors"], -D.T, D.T - 5.0, "birch plywood", "pocket floor (5 deep)", RH_CUT)
slab(pv["tabs"], -D.T, 3.0, "birch plywood", "tab bridge (3 mm)", RH_CUT)
slab(pv["grooves"], -0.45, 0.5, "engraving", "V-bit groove (0.5 deep)", RH_CUT)
slab(pv["waste"], -D.T, D.T, "birch plywood", "waste: skeleton and loose slugs", RH_WASTE)
for x, y in pv["screws"]:
    add(cyl(P(x, y, 0.0), P(x, y, 2.5), 8.0), RH_WASTE, "fixing screw 5 x 50, washer head", "steel")
add(box(-60.0, -60.0, -D.T - 19.0, SW + 60.0, SH + 60.0, -D.T), RH_CUT, "spoilboard", "spoilboard")
done.append(shot("GUIDE_08_sheet06_after_cutting", [RH], direction=(0.0, -1.0, 2.0), lens=50,
                 zoom=((0.0, 0.0, -D.T), (SW, SH, 0.0)), inflate=70.0))
done.append(shot("GUIDE_09_tabs_close_up", [RH_CUT], direction=(0.45, -1.0, 0.75), lens=50,   # waste hidden: parts on tabs
                 zoom=((20.0, 20.0, -D.T), (610.0, 610.0, 0.0)), inflate=5.0))

J.find_view().ActiveViewport.Size = System.Drawing.Size(750, 381)      # back to the default of the other captures
json.dump(LABELS, open(LABEL_FILE, "w", encoding="utf-8"), indent=1)
result = {"images": [os.path.basename(x) for x in done if x], "V-support lift": round(h_vs, 1),
          "labels": {k: len(v["labels"]) for k, v in LABELS.items()}}
