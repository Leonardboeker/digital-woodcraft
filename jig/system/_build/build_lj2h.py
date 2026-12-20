# Rhino 8 (CPython): LJ2H Hybrid (concept). One log end is screwed to a lobed disc in a disc stand (turning and
# index, as LJ2); the other end lies in LJ1's V-cradle, raised on 21 mm risers, held by a ratchet strap (as LJ1).
# To turn, the four cradle knobs are loosened: the cradle slides across in its +-60 slots with the log, because
# the bark is not round. One module, markers 0-5. Needs the LJ1 model imported (layer tree "LJ1 Log Jig v1").
# Rebuilds ROOT and returns the checks.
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
from jc_lib import add, cyl, plate, rrect

ROOT = "LJ2H Hybrid: disc and V-cradle (concept)"
LJ1 = "LJ1 Log Jig v1"
ID0 = 0
X_A = -455.0                       # stand A as in LJ2
XC = 400.0                         # the V-cradle at LJ1's right cradle position (|xc| 215..405)
LOG_END = 640.0                    # the log ends rough, beyond the cradle
LJ1_YC = -15.0                     # LJ1's right cradle sits at yc -15 in the LJ1 model
APEX_Z0 = D.T + 50.0               # LJ1: V apex 50 above its 21 mm foot plate
RISER_X, RISER_Y = 280.0, 450.0    # risers: LJ1's cradle foot outline with four round holes
SLOT_X, SLOT_TRAVEL = 115.0, 60.0  # LJ1: foot bolts at xc +- 115 on the T-slot lines, cradle shifts +-60 in y
V_HALF = 165.0                     # LJ1: V flanks reach y = +-165 at the plate top
STEP_LIFT = 8.5                    # lobe_study, eccentricity 4: the disc rises 8.5 mm at half a step
WITNESS = ((-0.32, 75.0), (0.0, 110.0), (0.16, 60.0))   # all clear of the cradle and the strap

doc = J.doc
J.setup_doc()
J.clear_layer_tree(ROOT)
assert doc.Layers.FindByFullPath(LJ1, -1) >= 0, "import the LJ1 model first"

D.build_base(ROOT, ID0)
D.build_stand(ROOT, X_A, -1, "stand A")
D.build_lock_pin(ROOT, X_A, -1)
xl = XC - (X_A + D.DISC_T / 2 + LOG_END) / 2.0     # log-local x of the cradle
# the log goes into the V first, then disc A is screwed to its end: the axis runs through the section in the V
info = D.build_cartridge(ROOT, X_A, LOG_END, log_kw=dict(through=xl), witness=WITNESS, disc_b=False)
ra = info["end_r"]["A"][1] + 30.0                  # only end A has a disc: one keep-out
add(cyl((X_A + D.DISC_T / 2, 0, D.H), (X_A + D.DISC_T / 2 + D.KEEP_OUT, 0, D.H), ra), ROOT + "::keep-out",
    "keep-out 130 mm, end A", "keep-out red")


def seat(points):
    """A convex section (points around its centre) at rest in a 90 deg V: (centre y, centre z) above the apex."""
    a = max(py - pz for py, pz in points)
    b = max(-py - pz for py, pz in points)
    return (b - a) / 2.0, (a + b) / 2.0


cy, cz = info["centre"](xl)
assert abs(cy) < 0.01 and abs(cz) < 0.01, (cy, cz)
ths = [math.radians(k) for k in range(0, 360, 2)]
section = [(info["radius"](xl, t) * math.cos(t), info["radius"](xl, t) * math.sin(t)) for t in ths]
dy0, dz0 = seat(section)
z_apex = D.H + cz - dz0                              # V apex height that keeps the log centre where the disc holds it
yc = cy - dy0                                        # cradle shift across, within LJ1's +-60
h = z_apex - APEX_Z0                                 # riser stack under the cradle foot
n = int(h // D.T)
shim = h - n * D.T
assert 0 < n <= 8 and abs(yc) <= SLOT_TRAVEL, (n, yc)

# risers and the shim: LJ1's foot outline on the rods, four round holes: they stay put, only the cradle slides
lay = ROOT + "::risers under the V-cradle"
holes = [("c", XC + sx * SLOT_X, sy * D.TSLOT_Y, 5.5) for sx in (-1, 1) for sy in (-1, 1)]   # dia 11 for the M10 rods
outline = rrect(XC - RISER_X / 2, -RISER_Y / 2, XC + RISER_X / 2, RISER_Y / 2, 5.0)
for k in range(n):
    add(plate(outline, holes, D.T, D.xy_plane(k * D.T)), lay, "riser 280 x 450 (cradle foot outline)",
        "birch plywood dark" if k % 2 else "birch plywood")
if shim > 0.5:
    add(plate(outline, holes, shim, D.xy_plane(n * D.T)), lay, "shim stack %.0f mm (hardboard, thin plywood)" % shim,
        "birch plywood light")

# LJ1's right cradle, copied unchanged and lifted onto the risers; its knobs stay on the T-slot lines
copy = {"CF cradle foot plate": "V-cradle (LJ1 parts)", "CV cradle V-plate": "V-cradle (LJ1 parts)",
        "CE cradle end web": "V-cradle (LJ1 parts)", "Hardware::rods": "V-cradle (LJ1 parts)", "Hardware::knobs": "hardware"}
s = Rhino.DocObjects.ObjectEnumeratorSettings()
s.HiddenObjects, s.LockedObjects = True, True
rods, knobs, n_copied = [], [], 0
for o in list(doc.Objects.GetObjectList(s)):
    path = doc.Layers[o.Attributes.LayerIndex].FullPath
    sub = path[len(LJ1) + 2:] if path.startswith(LJ1 + "::") else None
    bb = o.Geometry.GetBoundingBox(True)
    if sub not in copy or bb.Center.X < 0:
        continue
    g = o.Geometry.Duplicate()
    g.Transform(rg.Transform.Translation(0, 0 if sub == "Hardware::knobs" else yc - LJ1_YC, h))
    a = o.Attributes.Duplicate()
    a.LayerIndex = J.layer(ROOT + "::" + copy[sub])
    a.Visible = True
    doc.Objects.Add(g, a)
    n_copied += 1
    c = g.GetBoundingBox(True).Center
    gb = g.GetBoundingBox(True)
    if sub == "Hardware::rods" and gb.Max.X - gb.Min.X > 150.0:     # the two M16 tie rods (not their nuts)
        rods.append((c.Y, c.Z))
    if sub == "Hardware::knobs":
        knobs.append((round(c.X), round(c.Y)))
knobs = sorted(set(knobs))
assert len(rods) == 2 and len(knobs) == 4, (rods, knobs)

# the four foot bolts become M10 threaded rods: hex nut in the T-slot channel, star knob on the cradle foot
for x, y in knobs:
    add(cyl((x, y, -29.0), (x, y, h + D.T + 32.0), 5.0), ROOT + "::hardware", "threaded rod M10 (through the risers)", "steel")
    J.hex_prism((x, y, -29.0), (0, 0, 1), 17.0, 8.0, ROOT + "::hardware", "hex nut M10 in the T-slot channel")

# ratchet strap over the log, hooked on LJ1's two M16 tie rods, in the gap between the V-plates
sec3 = [(cy + py, D.H + cz + pz) for py, pz in section]
hooks = sorted((y, z + 8.5) for y, z in rods)          # strap_path wants the left hook (-y) first
J.strap_band([(XC, y, z) for y, z in J.strap_path(sec3, hooks)], 35.0, ROOT + "::strap", "ratchet strap 35 mm (as LJ1)")

D.build_frame(ROOT, x1=LOG_END + 60.0)
D.build_table(ROOT)
doc.Views.Redraw()

# checks
runout = []
for k in range(24):         # per index: where the V wants the section (it is not round) against where the disc holds it
    t = math.radians(15.0 * k)
    ry, rz = cy * math.cos(t) - cz * math.sin(t), cy * math.sin(t) + cz * math.cos(t)
    rot = [(py * math.cos(t) - pz * math.sin(t), py * math.sin(t) + pz * math.cos(t)) for py, pz in section]
    dy, dz = seat(rot)
    runout.append(((ry - dy) - (cy - dy0), (rz - dz) - (cz - dz0)))   # cradle slide across, height error at the V
lever = XC - X_A
tiles = [(x - D.TILE / 2, y - D.TILE / 2, x + D.TILE / 2, y + D.TILE / 2) for _, x, y in D.tile_spots(ID0)]
foot = (XC - RISER_X / 2, min(0.0, yc) - RISER_Y / 2, XC + RISER_X / 2, max(0.0, yc) + RISER_Y / 2)   # risers + cradle foot
chk = D.checks(ID0, info)
chk.update({
    "risers (21 mm) and shim": [n, round(shim, 1)],
    "V apex z, cradle shift yc (|yc| <= 60)": [round(z_apex, 1), round(yc, 1)],
    "V contact half-width (< flank top 165)": round(max(info["radius"](xl, math.radians(a)) for a in (-45, -135)) * 0.7071
                                                   + abs(dy0), 1),
    "riser stack covers a tile": any(D.rect_overlap(foot, t) for t in tiles),
    "probe to riser stack (>= 45)": round(min(D.rect_dist(foot, x, y) for _, x, y in D.PROBES), 1),
    "threaded rods in the T-slot travel (x 100..520)": all(100.0 <= XC + sx * SLOT_X <= 520.0 for sx in (-1, 1)),
    "copied from LJ1 (cradle parts, rods, knobs)": n_copied,
    "log centre at the V: runout over 24 steps, max |dy| (cradle slides), |dz| (mm)": [
        round(max(abs(a) for a, b in runout), 1), round(max(abs(b) for a, b in runout), 1)],
    "cradle slide needed (<= 60 - |yc|)": round(max(abs(a) for a, b in runout), 1) <= SLOT_TRAVEL - abs(yc),
    "tilt at the disc: one step (8.5 mm lift) + vertical runout (deg)": round(math.degrees(
        math.atan(STEP_LIFT / lever) + math.atan(max(abs(b) for a, b in runout) / lever)), 2),
    "tilt the relief allows (deg)": round(math.degrees(math.asin(D.RELIEF / D.R_TIP)), 2),
    "disc to cradle, centre to centre (>= 800 keeps the tilt inside the relief)": lever,
    "M10 rod length: stack (risers + shim + cradle foot) + 61": round(h + D.T + 61.0),
    "log length, disc face to the rough end": round(info["L"], 0),
})
result = {"checks": chk}
