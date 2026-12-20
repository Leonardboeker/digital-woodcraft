# Plain Python 3 (ezdxf, shapely, numpy, scipy): nests every 21 mm birch plywood part of the log jig system (LJ1's
# parts and all concept inserts) on as few 2500 x 1250 sheets as possible and writes the CNC data:
#   nesting/sheetNN.dxf    one DXF per sheet, one layer per operation in machining order (LAYERS)
#   nesting/nesting.json   every machining curve by sheet and layer, the fixing screws and flat outlines;
#                          build_fab_3dm.py (Rhino) turns it into the one RhinoCAM file, capture_nesting.py into images
# Rules (README, "Cutting"):
# - One cutter: an 8 mm end mill. Holes under 8 are drawn at 8 and plunged; every inside corner has R >= 4
#   (dog-bones R4.1, pocket corners R4.5); tool_problems() proves it for every part before anything is written.
# - The disc numbers (90 deg V-bit, single-stroke digits) are all on one sheet, cut last: one tool change per job.
# - 20 mm between parts, 32 mm to the sheet edge. The sheet is screwed down first: fixing holes 12 mm from the
#   edges and in the scrap, 20 mm clear of every part (screw head plus the cutter).
# - Parts nest by their true outline (raster search, every placement checked exactly), small ones also inside the
#   rim ring openings. LJ1's parts come from LJ1's own generator (read only), its cutter values set for the 8 mm.
# Run: python nest_sheets.py            (python nest_sheets.py --compare: sheet counts with the numbers on one
#                                         sheet or anywhere, nothing written)
import importlib.util
import json
import math
import os
import sys
import time

import ezdxf
import numpy as np
import shapely
from ezdxf.enums import TextEntityAlignment
from scipy import fft as sfft
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polylabel, unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import jc_dock as D           # its Rhino imports are guarded: the outline functions run in plain Python
import jc_lib as J

CONCEPT = os.path.dirname(HERE)
OUT = os.path.join(CONCEPT, "nesting")
LJ1_BUILD = next((os.path.normpath(q) for q in (
    os.path.join(CONCEPT, "..", "_build", "build_log_jig.py"),        # course repository: jig/system -> jig/_build
    os.path.join(CONCEPT, "..", "..", "06_Fertigung", "2026-12-15_Log_Jig_v1", "_build", "build_log_jig.py"))   # project
    if os.path.isfile(q)), None)
assert LJ1_BUILD, "LJ1's generator build_log_jig.py not found (jig/_build/ in the course repository)"

SHEET_W, SHEET_H, THICK = 2500.0, 1250.0, 21.0
GAP, MARGIN = 20.0, 32.0                     # between parts (8-10 mm cutter); sheet edge to parts
FIX_EDGE, FIX_CLEAR = 12.0, 20.0             # fixing screw centre: from the sheet edge; from every part
FIX_STEP, FIX_REACH, FIX_SPACE = 420.0, 350.0, 150.0   # edge screw pitch; aim: every point this near a screw; spacing
TOOL_D = 8.0                                 # the one end mill
DOGBONE_R, POCKET_R = TOOL_D / 2 + 0.1, TOOL_D / 2 + 0.5   # dog-bones; marker pocket corners (the tiles have R4)
NOTCH_W = D.T + 0.3                          # half-laps: measured sheet + 0.3
RUNOUT = TOOL_D / 2 + 1.0                    # open-ended pockets run out this far past the part edge
NUMBER_H = 13.0                              # engraved digits on the rim rings
BIG_OPENING = 40000.0                        # mm2: a through opening this big may hold parts (the ring centre)

L_INFO, L_FIX, L_DRILL, L_DRILL5 = "00_INFO_NO_CUT", "01_FIX_D8_THRU", "02_DRILL_D8_THRU", "03_DRILL_D8_DEPTH5"
L_POCKET, L_INSIDE, L_NESTED = "04_POCKET_D8_DEPTH5", "05_INSIDE_D8_THRU", "06_OUTSIDE_NESTED_D8_THRU"
L_OPENING, L_OUTSIDE, L_ENGRAVE = "07_INSIDE_OPENING_D8_THRU", "08_OUTSIDE_D8_THRU", "09_ENGRAVE_VBIT90_DEPTH0.5"
LAYERS = [  # name, ACI colour, operation: one RhinoCAM operation per layer, in this order
    (L_INFO, 8, "labels, marker IDs and the sheet outline: do not cut"),
    (L_FIX, 30, "fixing holes: plunge the 8 mm end mill through (+1 mm), then screw the sheet down"),
    (L_DRILL, 6, "holes 8: plunge the 8 mm end mill through (+1 mm)"),
    (L_DRILL5, 6, "probe holes 8: plunge 5 deep"),
    (L_POCKET, 3, "pockets 5 deep from the top face"),
    (L_INSIDE, 5, "inside profiles through (+1 mm), cutter inside the curve"),
    (L_NESTED, 4, "outside profiles of the parts inside a ring opening: before that opening is cut"),
    (L_OPENING, 5, "ring openings, inside profile through: after the parts inside them"),
    (L_OUTSIDE, 1, "outside profiles through (+1 mm), cutter outside the curve, tabs on every part"),
    (L_ENGRAVE, 2, "90 deg V-bit, 0.5 deep on the curves (ring numbers): last operation of the last sheet"),
]
assert abs(D.POCKET_DEPTH - 5.0) < 1e-9 and abs(D.RELIEF - 5.0) < 1e-9, "every pocket is 5 deep: one pocket layer"

DIGITS = {  # single-stroke digits, height 1, width 0.6; strokes of (x, y, bulge) as in a DXF polyline
    "0": [[(0.0, 0.3, 0.0), (0.0, 0.7, -1.0), (0.6, 0.7, 0.0), (0.6, 0.3, -1.0), (0.0, 0.3, 0.0)]],
    "1": [[(0.12, 0.78, 0.0), (0.34, 1.0, 0.0), (0.34, 0.0, 0.0)]],
    "2": [[(0.0, 0.7, -1.0), (0.6, 0.7, 0.0), (0.0, 0.0, 0.0), (0.6, 0.0, 0.0)]],
    "3": [[(0.0835, 0.875, -1.7321), (0.3, 0.5, -1.7321), (0.0835, 0.125, 0.0)]],
    "4": [[(0.45, 0.0, 0.0), (0.45, 1.0, 0.0), (0.0, 0.3, 0.0), (0.6, 0.3, 0.0)]],
    "5": [[(0.55, 1.0, 0.0), (0.1, 1.0, 0.0), (0.12, 0.54, -2.194), (0.088, 0.088, 0.0)]],
    "6": [[(0.5, 1.0, 0.4), (0.0, 0.3, 1.0), (0.6, 0.3, 1.0), (0.0, 0.3, 0.0)]],
    "7": [[(0.0, 1.0, 0.0), (0.6, 1.0, 0.0), (0.2, 0.0, 0.0)]],
    "8": [[(0.3, 0.54, 1.0), (0.3, 1.0, 1.0), (0.3, 0.54, -1.0), (0.3, 0.0, -1.0), (0.3, 0.54, 0.0)]],
    "9": [[(0.1, 0.0, 0.4), (0.6, 0.7, 1.0), (0.0, 0.7, 1.0), (0.6, 0.7, 0.0)]],
}


# ----------------------------------------------------------------------------------------- geometry
def poly(pts):
    return [(float(x), float(y), 0.0) for x, y in pts]


def flatten(pts, closed=True, step=4.0):
    """(x, y, bulge) polyline -> point list, arcs in steps of about `step` degrees."""
    out, n = [], len(pts)
    for i, (x0, y0, b) in enumerate(pts):
        out.append((x0, y0))
        if i == n - 1 and not closed:
            break
        x1, y1 = pts[(i + 1) % n][:2]
        if abs(b) < 1e-12:
            continue
        th = 4.0 * math.atan(b)                                # included angle, + = counter-clockwise
        c = math.hypot(x1 - x0, y1 - y0)
        r = c / (2.0 * math.sin(th / 2.0))
        hc = r * math.cos(th / 2.0)                            # chord midpoint to centre, along the left normal
        cx, cy = (x0 + x1) / 2.0 - (y1 - y0) / c * hc, (y0 + y1) / 2.0 + (x1 - x0) / c * hc
        a0, k = math.atan2(y0 - cy, x0 - cx), max(2, int(abs(math.degrees(th)) / step))
        out += [(cx + abs(r) * math.cos(a0 + th * j / k), cy + abs(r) * math.sin(a0 + th * j / k)) for j in range(1, k)]
    return out


def bulge_circle(pts):
    """A closed polyline of two half circles (as LJ1 writes holes) -> (cx, cy, r), else None."""
    if len(pts) == 2 and all(abs(abs(b) - 1.0) < 1e-9 for _, _, b in pts):
        (x0, y0, _), (x1, y1, _) = pts
        return (x0 + x1) / 2.0, (y0 + y1) / 2.0, math.hypot(x1 - x0, y1 - y0) / 2.0
    return None


def geom(item):
    """Shapely shape of an item: circle and closed polyline -> Polygon, open polyline -> LineString."""
    layer, kind, g = item
    if kind == "circle":
        return Point(g[0], g[1]).buffer(g[2], quad_segs=32)
    if kind == "poly":
        return Polygon(flatten(g)).buffer(0)
    return LineString(flatten(g, closed=False))


def outline_pts(g):
    assert g.geom_type == "Polygon" and not g.interiors, g.geom_type
    return poly(list(g.exterior.coords)[:-1])


def rot_xy(x, y, rot):
    for _ in range((rot // 90) % 4):
        x, y = -y, x                                           # +90 deg about the origin
    return x, y


def placed_item(item, rot, tx, ty, layer=None):
    """The item turned about the part origin and moved: bulges keep their sign, texts turn with the part."""
    lay, kind, g = item
    lay = layer or lay
    if kind == "circle":
        x, y = rot_xy(g[0], g[1], rot)
        return lay, kind, (x + tx, y + ty, g[2])
    if kind in ("poly", "open"):
        return lay, kind, [(lambda p: (p[0] + tx, p[1] + ty, b))(rot_xy(x, y, rot)) for x, y, b in g]
    s, x, y, h, r = g
    x, y = rot_xy(x, y, rot)
    return lay, kind, (s, x + tx, y + ty, h, r + rot)


def rings(g):
    """Polygon or MultiPolygon -> [[exterior, [interiors]], ...], 0.1 mm (for the Rhino overview)."""
    r = lambda ring: [[round(x, 1), round(y, 1)] for x, y in list(ring.coords)[:-1]]
    return [[r(q.exterior), [r(i) for i in q.interiors]] for q in getattr(g, "geoms", [g]) if q.area > 1.0]


def number_strokes(s, cx, cy, h, rot_deg):
    """Single-stroke digits of string s, centred on (cx, cy), height h, reading direction turned by rot_deg."""
    adv, w = 0.85 * h, 0.6 * h
    x0 = -((len(s) - 1) * adv + w) / 2.0
    c, sn = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    out = []
    for k, ch in enumerate(s):
        for st in DIGITS[ch]:
            pts = []
            for gx, gy, b in st:
                lx, ly = x0 + k * adv + gx * h, (gy - 0.5) * h
                pts.append((cx + lx * c - ly * sn, cy + lx * sn + ly * c, b))
            out.append(pts)
    return out


# ----------------------------------------------------------------------------------------- parts
ALL_ROTS, GRAIN_ROTS = (0, 90, 180, 270), (0, 180)


class Part:
    """One part type: the outline first, then its features as (layer, kind, data) items, in part coordinates."""

    def __init__(self, code, name, outline, stage_qty, rots=ALL_ROTS, note=""):
        self.code, self.name, self.note, self.rots = code, name, note, rots
        self.stage_qty = dict(stage_qty)
        self.items = [(L_OUTSIDE, "poly", outline)]
        self.runout = set()                    # items allowed past the outline (open-ended pockets)
        self.enlarged = []                     # design sizes of holes under 8 drawn at 8
        self._mat = self._solid = None

    @property
    def qty(self):
        return sum(self.stage_qty.values())

    @property
    def engraved(self):
        return any(it[0] == L_ENGRAVE for it in self.items)

    def circle(self, x, y, d, depth=None):
        """A round hole: up to 8 it is plunged with the end mill (drawn at 8), bigger ones are profiled."""
        if d <= TOOL_D + 1e-6:
            if d < TOOL_D - 1e-6:
                self.enlarged.append(round(d, 2))
            self.items.append((L_DRILL5 if depth else L_DRILL, "circle", (x, y, TOOL_D / 2)))
        else:
            self.items.append((L_OPENING if math.pi * d * d / 4 > BIG_OPENING else L_INSIDE, "circle", (x, y, d / 2)))
        return self

    def hole(self, it, mapper=lambda x, y: (x, y)):
        """A jc_dock hole: ("c", x, y, r) -> circle(), a point list -> inside profile."""
        if isinstance(it, tuple) and it and it[0] == "c":
            x, y = mapper(it[1], it[2])
            return self.circle(x, y, 2 * it[3])
        return self.add(L_INSIDE, poly([mapper(x, y) for x, y in it]))

    def add(self, layer, pts, runout=False):
        if runout:
            self.runout.add(len(self.items))
        self.items.append((layer, "poly", pts))
        return self

    def text(self, s, x, y, h, rot):
        self.items.append((L_INFO, "text", (s, x, y, h, rot)))
        return self

    def outline(self):
        return geom(self.items[0])

    def material(self):
        """Outline minus the openings big enough to hold another part (the rim ring's centre)."""
        if self._mat is None:
            big = [geom(it) for it in self.items[1:] if it[0] == L_OPENING]
            self._mat = self.outline().difference(unary_union(big)) if big else self.outline()
        return self._mat

    def solid(self):
        """The part minus every hole and pocket (where labels and engraving may go)."""
        if self._solid is None:
            cuts = [geom(it) for it in self.items[1:] if it[1] in ("poly", "circle") and it[0] != L_INFO]
            self._solid = self.outline().difference(unary_union(cuts)) if cuts else self.outline()
        return self._solid


def stages_sum(*ds):
    out = {}
    for d in ds:
        for k, v in d.items():
            out[k] = out.get(k, 0) + v
    return out


def times(d, k):
    return {s: q * k for s, q in d.items()}


def closed_outline(pts, r=DOGBONE_R):
    """The outline as the cutter leaves it: inside corners sharper than R4 drawn rounded (closing by r)."""
    g = Polygon(pts).buffer(r, quad_segs=16).buffer(-r, quad_segs=16)
    return outline_pts(g.simplify(0.01))


def foot_part(qty):
    """The foot of a disc stand and of a V-support (jc_dock.build_stand, build_v_support)."""
    fw = (D.SANDWICH + D.DADO_GAP) / 2
    p = Part("SYS-SF", "foot (disc stand or V-support)", poly(J.rrect(-D.FOOT_X / 2, -D.FOOT_Y / 2, D.FOOT_X / 2,
                                                                     D.FOOT_Y / 2, 5.0)), qty,
             note="5 mm dado on the top face; countersink the four 8 mm holes from below (6 x 60 screws)")
    for h in D.foot_holes(0.0):
        p.hole(h)
    return p.add(L_POCKET, poly(J.rect(-fw, -D.FOOT_Y / 2 - RUNOUT, fw, D.FOOT_Y / 2 + RUNOUT)), runout=True)


DOWEL_WALL = 6.0                            # wood between a dowel hole and any other cut or the edge


def add_dowels(parts, pts):
    """Through holes for 8 mm wooden dowels at the same spots in every layer of a glued stack: they line the
    layers up in the glue-up and take shear. Plunged with the end mill like every hole up to 8."""
    for p in parts:
        cuts = unary_union([geom(it).buffer(0.5) if it[1] == "open" else geom(it) for it in p.items[1:]
                            if it[0] != L_INFO])
        inner = p.outline().buffer(-DOWEL_WALL)
        for x, y in pts:
            hole = Point(x, y).buffer(TOOL_D / 2, quad_segs=32)
            assert inner.contains(hole) and not hole.buffer(DOWEL_WALL).intersects(cuts), (p.code, x, y)
            p.circle(x, y, TOOL_D)
        p._mat = p._solid = None


def stand_parts(stands):
    """Saddle plates (two per stand), cheeks and webs of the disc stands (jc_dock.build_stand)."""
    saddle = Part("LJ2-SS", "saddle plate (toothed seat, two glued per stand)", closed_outline(D.saddle_outline()),
                  times(stands, 2))
    for h in D.DOWELS:
        saddle.hole(h)
    cheek = Part("LJ2-SC", "cheek", poly(D.cheek_outline()), times(stands, 2),
                 note="relief pocket on the inner face (runs out at the edges)")
    for h in D.cheek_holes():
        cheek.hole(h)
    relief = Point(0.0, D.H).buffer(D.R_RELIEF, quad_segs=128).intersection(
        Polygon(D.cheek_outline()).buffer(RUNOUT, quad_segs=16))
    cheek.add(L_POCKET, outline_pts(relief.simplify(0.01)), runout=True)
    web = Part("LJ2-SW", "web", poly([(x, y - D.T) for x, y in D.web_outline(0.0, 1)]), times(stands, 2))
    return [saddle, cheek, web]


def v_plate_part(qty):
    p = Part("SYS-VP", "V-support plate (four glued per support)", poly(D.v_plate_outline(0.0)), qty,
             note="two 8 mm dowels line up the four layers")
    add_dowels([p], V_DOWELS)
    return p


def disc_parts(side, qty):
    """Disc hub and rim ring as seen on their outer faces (numbers up on the machine): A faces -X (u = -y), B faces
    +X (u = y). The ring is glued on the hub's outer face, lined up by six 8 mm dowels between the lobes."""
    sg = -1.0 if side == "A" else 1.0
    m = lambda y, z: (sg * y, z - D.H)
    rim = closed_outline([(sg * u, v) for u, v in D.rim_points()])
    hub = Part("LJ2-D" + side, "disc hub " + side + (" (faces -X)" if side == "A" else " (faces +X)"), rim, qty,
               rots=(0,), note="handed: A and B are mirror images")
    for h in D.disc_holes():
        hub.hole(h, m)
    ring = Part("LJ2-R" + side, "rim ring " + side + " (glued on hub " + side + ")", rim, qty, rots=(0,),
                note="numbers on the outer face (V-bit); handed as the hubs; six 8 mm dowels into the hub")
    for h in D.ring_holes():
        ring.hole(h, m)
    for j in range(D.N_LOBES):
        a = D.lobe_angle(j)
        u, v = m(D.R_NUMBER * math.cos(a), D.H + D.R_NUMBER * math.sin(a))
        for st in number_strokes(str((j + 12) % D.N_LOBES), u, v, NUMBER_H, math.degrees(math.atan2(v, u)) - 90.0):
            ring.items.append((L_ENGRAVE, "open", st))                          # digits upright, tops outward
    add_dowels([hub, ring], [m(y, z) for _, y, z, _ in D.disc_dowels()])
    return [hub, ring]


def riser_part(qty):
    """Riser under LJ1's cradle: its foot outline, four round holes on the rods (only the cradle slides)."""
    p = Part("LJ2H-RS", "riser under the V-cradle", poly(J.rrect(-140.0, -225.0, 140.0, 225.0, 5.0)), qty)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.circle(sx * 115.0, sy * D.TSLOT_Y, 11.0)
    return p


def splice_part(qty):
    lx, ly = D.SPLICE
    p = Part("SYS-SP", "splice plate", poly(J.rrect(-lx / 2, -ly / 2, lx / 2, ly / 2, 8.0)), qty,
             note="countersink the eight 8 mm holes (6 x 40 screws)")
    for dx in (-40.0, 40.0):
        for y in (-130.0, -95.0, 95.0, 130.0):
            p.circle(dx, y, 5.5)
    return p


def rib(code, name, qty, length, notches, from_top):
    """Half-lapped rib, 120 high: notches NOTCH_W wide and 60 deep, dog-bones for the 8 mm cutter."""
    d = DOGBONE_R / math.sqrt(2.0)
    cut = []
    for x in notches:
        x0, x1 = x - NOTCH_W / 2, x + NOTCH_W / 2
        if from_top:
            cut += [box(x0, 60.0, x1, 121.0), Point(x0 + d, 60.0 + d).buffer(DOGBONE_R, 32),
                    Point(x1 - d, 60.0 + d).buffer(DOGBONE_R, 32)]
        else:
            cut += [box(x0, -1.0, x1, 60.0), Point(x0 + d, 60.0 - d).buffer(DOGBONE_R, 32),
                    Point(x1 - d, 60.0 - d).buffer(DOGBONE_R, 32)]
    g = box(-length / 2, 0.0, length / 2, 120.0).difference(unary_union(cut)).simplify(0.01)
    return Part(code, name, outline_pts(g), qty, rots=GRAIN_ROTS, note="notch = measured sheet + 0.3")


def post_parts(qty):
    """Optional marker post (jc_dock.build_post_module): tile plate with the pocket, clamp plate, gusset."""
    hp, zt = D.POCKET / 2, -2 * D.T
    cz = D.POST_TILE_Z - zt
    pt = Part("SYS-PT", "marker post tile plate (optional)", poly(J.rect(0, 0, D.POST_L, D.POST_H)), qty,
              note="pocket face out; keyed corner top-left seen from outside")
    pt.add(L_POCKET, poly(J.rrect4(D.POST_L / 2 - hp, cz - hp, D.POST_L / 2 + hp, cz + hp,
                                   (POCKET_R, POCKET_R, POCKET_R, 12.0))))
    y0, y1 = D.POST_CLAMP_Y
    pc = Part("SYS-PC", "marker post clamp plate (optional)", poly(J.rect(0, 0, y1 - y0, 60.0 - zt)), qty)
    pc.circle(D.POST_KNOB_Y - y0, D.POST_PIN_Z - zt, 9.0)                      # star knob M8, through
    for yd in D.POST_DOWEL_Y:
        pc.circle(yd - y0, D.POST_PIN_Z - zt, 8.2)                             # slides on the 8 mm dowels
    pg = Part("SYS-PG", "marker post gusset (optional)", poly([(0, 0), (120.0 - D.T, 0), (0, 2 * D.T + 60.0)]), qty)
    return [pt, pc, pg]


def lj1_generator():
    """LJ1's generator, loaded read only (no bytecode written there), with its cutter-dependent values set for the
    8 mm end mill: dog-bones R4.1, marker pocket corners R4.5, probe holes 8 (5 deep). LJ1's files stay as they are."""
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("lj1_build", LJ1_BUILD)
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    g.R_DB, g.POCKET_R, g.PROBE_D = DOGBONE_R, POCKET_R, TOOL_D
    return g


def lj1_part(g, key, code, name, qty, rots=ALL_ROTS, note=""):
    contours = g.PARTS[key][2]()
    layer, out = contours[0]
    assert layer == g.L_OUT, (key, layer)
    p = Part(code, name, [(float(x), float(y), float(b)) for x, y, b in out], qty, rots, note)
    for layer, c in contours[1:]:
        c = [(float(x), float(y), float(b)) for x, y, b in c]
        circ = bulge_circle(c)
        if layer == g.L_DRILL:
            p.circle(circ[0], circ[1], 2 * circ[2], depth=g.PROBE_DEPTH)
        elif layer == g.L_POCKET:
            p.add(L_POCKET, c)
        elif circ:
            p.circle(circ[0], circ[1], 2 * circ[2])
        else:
            p.add(L_INSIDE, c)
    return p


def module_parts(g, id0, tag, what, qty):
    """Both layers of one system module (LJ1's base); the marker IDs of this module on the info layer. With
    SPLIT_BB the bottom layer comes as two halves 700 x 700, split at x = 0 where it has no feature."""
    bt = lj1_part(g, "BT", "BT-" + tag, "base top layer, " + what, qty, GRAIN_ROTS,
                  note="pockets and probe holes on the top face: cut it good face up")
    for mid, mx, my in g.MARKERS:
        bt.text("ArUco ID %d" % (mid + id0), mx, my, 10.0, 0.0)
    bb = lj1_part(g, "BB", "BB-" + tag, "base bottom layer, " + what, qty, GRAIN_ROTS)
    add_dowels([bt, bb], MODULE_DOWELS)
    if not SPLIT_BB:
        return [bt, bb]
    out = [bt]
    for side, sx in (("L", -1), ("R", 1)):
        half = box(min(0.0, sx * 800.0), -400.0, max(0.0, sx * 800.0), 400.0)
        q = Part(bb.code + side, "%s, half %s (x %s 0)" % (bb.name, side, "<" if sx < 0 else ">"),
                 outline_pts(bb.outline().intersection(half).simplify(0.01)), qty,
                 note="glued under the whole top layer, butt joint at x 0; 8 mm dowels line up both layers")
        q.items += [it for it in bb.items[1:] if (geom(it).centroid.x < 0) == (sx < 0)]
        assert all(half.contains(geom(it)) for it in q.items[1:]), "a bottom layer feature crosses x = 0"
        out.append(q)
    return out


SPLIT_BB, MODULE_DOWELS, V_DOWELS = D.SPLIT_BB, D.MODULE_DOWELS, D.V_DOWELS   # design values: jc_dock (3D models too)


STANDS = {"S1": 2, "S2": 2}                  # disc stands per build stage
V_SUPPORTS = {"S1": 1, "S2": 2, "S3": 1}
DISC_PAIRS = {"S1": 1, "S2": 1}


def system_parts():
    """Every plywood part: LJ1 (its base is module M1, IDs 0-5), S1 robot cell (LJ2, the hybrid), S2 station (LJ3,
    module ST, IDs 20-25), S3 long logs (module M2, IDs 10-15, optional posts)."""
    g = lj1_generator()
    parts = module_parts(g, 0, "M1", "module M1 = LJ1's base (IDs 0-5)", {"LJ1": 1})
    parts += [lj1_part(g, "CF", "LJ1-CF", "LJ1 cradle foot plate", {"LJ1": 2}),
              lj1_part(g, "CV", "LJ1-CV", "LJ1 cradle V-plate", {"LJ1": 4}),
              lj1_part(g, "CE", "LJ1-CE", "LJ1 cradle end web", {"LJ1": 4}),
              lj1_part(g, "W", "LJ1-W", "LJ1 wedge", {"LJ1": 8})]
    parts += [foot_part(stages_sum(STANDS, V_SUPPORTS))] + stand_parts(STANDS) + [v_plate_part(times(V_SUPPORTS, 4))]
    parts += disc_parts("A", DISC_PAIRS) + disc_parts("B", DISC_PAIRS) + [riser_part({"S1": 7})]
    parts += module_parts(g, 20, "ST", "station module ST (IDs 20-25)", {"S2": 1})
    parts += [rib("LJ3-RL", "station long rib", {"S2": 2}, 1380.0, (-600.0, -200.0, 200.0, 600.0), True),
              rib("LJ3-RC", "station cross rib", {"S2": 4}, 680.0, (-280.0, 280.0), False)]
    parts += module_parts(g, 10, "M2", "module M2 (IDs 10-15)", {"S3": 1})
    parts += [splice_part({"S3": 1})] + post_parts({"S3": 4})
    return parts


# ----------------------------------------------------------------------------------------- one cutter
def tool_problems(p):
    """What the 8 mm end mill cannot cut on part p: inside corners of the outline (closing), inside profiles and
    pockets a 4 mm disc cannot sweep (opening), plunge holes other than 8, engraving over a hole. [] = all fine."""
    r, out = TOOL_D / 2 - 0.01, []
    ol = p.outline()
    miss = ol.buffer(r, quad_segs=32).buffer(-r, quad_segs=32).difference(ol)
    out += [("outline", round(q.area, 2), q.centroid.coords[0]) for q in getattr(miss, "geoms", [miss]) if q.area > 0.3]
    for layer, kind, g in p.items[1:]:
        if layer in (L_INSIDE, L_OPENING, L_POCKET) and kind != "open":
            h = geom((layer, kind, g))
            miss = h.difference(h.buffer(-r, quad_segs=32).buffer(r, quad_segs=32)).intersection(ol)
            out += [(layer, round(q.area, 2), q.centroid.coords[0]) for q in getattr(miss, "geoms", [miss])
                    if q.area > 0.3]
        elif layer in (L_DRILL, L_DRILL5) and abs(2 * g[2] - TOOL_D) > 1e-6:
            out.append((layer, 2 * g[2]))
        elif layer == L_ENGRAVE and not p.solid().buffer(-0.5).contains(geom((layer, kind, g))):
            out.append((layer, "stroke crosses a hole or the edge", g[0][:2]))
    return out


# ----------------------------------------------------------------------------------------- nesting
RES = 2.5                                    # raster cell for the placement search; shapely checks every placement
DILATE = 0.55 * RES                          # keep-outs grow this much more before they are rasterised
GX0 = GY0 = MARGIN - GAP / 2                 # the grid starts where a keep-out may start
GW = int((SHEET_W - 2 * MARGIN + GAP) // RES)
GH = int((SHEET_H - 2 * MARGIN + GAP) // RES)
FFT_SHAPE = (sfft.next_fast_len(GH, True), sfft.next_fast_len(GW, True))   # >= the grid: the valid part is exact


class Shape:
    """A part in one rotation: its material and the raster of its keep-out (material + GAP / 2)."""

    def __init__(self, part, rot):
        self.part, self.rot = part, rot
        self.mat = affinity.rotate(part.material(), rot, origin=(0.0, 0.0))
        ko = self.mat.buffer(GAP / 2 + DILATE, quad_segs=8)
        self.x0, self.y0, x1, y1 = ko.bounds
        self.nx, self.ny = int(math.ceil((x1 - self.x0) / RES)), int(math.ceil((y1 - self.y0) / RES))
        xs = self.x0 + (np.arange(self.nx) + 0.5) * RES
        ys = self.y0 + (np.arange(self.ny) + 0.5) * RES
        shapely.prepare(ko)
        self.mask = shapely.contains_xy(ko, *np.meshgrid(xs, ys))
        self.cells = int(self.mask.sum())
        self.kf = None
        if self.nx <= GW and self.ny <= GH:
            self.kf = sfft.rfft2(self.mask[::-1, ::-1].astype(np.float64), FFT_SHAPE, workers=-1)


def unique_rots(p):
    """The rotations of p that give different shapes (a rectangle needs only 0 and 90)."""
    out, seen = [], []
    for r in p.rots:
        m = affinity.rotate(p.material(), r, origin=(0.0, 0.0))
        m = affinity.translate(m, -m.centroid.x, -m.centroid.y)
        if not any(m.symmetric_difference(q).area < 1.0 for q in seen):
            out.append(r)
            seen.append(m)
    return out


class Sheet:
    def __init__(self):
        self.occ = np.zeros((GH, GW))
        self.occ_f = None                      # FFT of occ, None after every placement
        self.placed = []                       # (part, rot, tx, ty, material on the sheet)
        self.nofit = set()                     # (code, rot) with no free spot: the sheet only fills up, never retry
        self.screws = []

    def fits_exactly(self, mat):
        x0, y0, x1, y1 = mat.bounds
        if x0 < MARGIN - 1e-6 or y0 < MARGIN - 1e-6 or x1 > SHEET_W - MARGIN + 1e-6 or y1 > SHEET_H - MARGIN + 1e-6:
            return False
        for *_, m in self.placed:
            a = m.bounds
            if a[0] > x1 + GAP or a[2] < x0 - GAP or a[1] > y1 + GAP or a[3] < y0 - GAP:
                continue
            if m.distance(mat) < GAP - 1e-6:
                return False
        return True

    def place(self, shapes, score):
        """Best verified spot over the rotations. score 'left': smallest right edge, then lowest top edge;
        'bottom': the other way round. True if the part went on this sheet."""
        free = GH * GW - int(self.occ.sum())
        cands = []
        for sh in shapes:
            if (sh.part.code, sh.rot) in self.nofit or sh.kf is None or sh.cells > free:
                continue
            if self.occ_f is None:
                self.occ_f = sfft.rfft2(self.occ, FFT_SHAPE, workers=-1)
            conv = sfft.irfft2(self.occ_f * sh.kf, FFT_SHAPE, workers=-1)[sh.ny - 1:GH, sh.nx - 1:GW]
            ii, jj = np.nonzero(conv < 0.5)
            if not len(ii):
                self.nofit.add((sh.part.code, sh.rot))
                continue
            a, b = (jj + sh.nx, ii + sh.ny) if score == "left" else (ii + sh.ny, jj + sh.nx)
            key = a.astype(np.int64) * 4096 + b
            k = min(40, len(key))
            for s in np.argpartition(key, k - 1)[:k]:
                cands.append((int(key[s]), sh, int(ii[s]), int(jj[s])))
        for _, sh, i, j in sorted(cands, key=lambda c: c[0])[:120]:
            tx, ty = GX0 + j * RES - sh.x0, GY0 + i * RES - sh.y0
            mat = affinity.translate(sh.mat, tx, ty)
            if self.fits_exactly(mat):
                self.occ[i:i + sh.ny, j:j + sh.nx] = np.maximum(self.occ[i:i + sh.ny, j:j + sh.nx], sh.mask)
                self.occ_f = None
                self.placed.append((sh.part, sh.rot, tx, ty, mat))
                return True
        return False


ORDERS = {"area": lambda p: p.material().area,
          "box": lambda p: (lambda b: (b[2] - b[0]) * (b[3] - b[1]))(p.outline().bounds),
          "side": lambda p: (lambda b: max(b[2] - b[0], b[3] - b[1]))(p.outline().bounds)}


def nest(parts, order, score, engrave_one_sheet, shapes):
    """First fit: the engraved parts first on a sheet of their own (if asked), then the rest, biggest first."""
    inst = [p for p in parts for _ in range(p.qty)]
    first = [p for p in inst if engrave_one_sheet and p.engraved]
    rest = sorted((p for p in inst if not (engrave_one_sheet and p.engraved)), key=ORDERS[order], reverse=True)
    sheets = [Sheet()] if first else []
    for p in first:
        if not sheets[0].place(shapes[p.code], score):
            raise ValueError("the engraved parts do not fit on one sheet")
    for p in rest:
        if not any(s.place(shapes[p.code], score) for s in sheets):
            sheets.append(Sheet())
            if not sheets[-1].place(shapes[p.code], score):
                raise ValueError("%s does not fit on an empty sheet" % p.code)
    return sheets


def best_nest(parts, engrave_one_sheet):
    """All orders and scores; the best has the fewest sheets, then the least on its emptiest sheet."""
    shapes = {p.code: [Shape(p, r) for r in unique_rots(p)] for p in parts}
    runs = []
    for order in ORDERS:
        for score in ("left", "bottom"):
            sh = nest(parts, order, score, engrave_one_sheet, shapes)
            low = min(sum(m.area for *_, m in s.placed) for s in sh)
            runs.append((len(sh), low, order, score, sh))
            print("  order %-4s score %-6s: %d sheets, emptiest %.2f m2" % (order, score, len(sh), low / 1e6))
    runs.sort(key=lambda r: r[:2])
    return runs[0]


# ----------------------------------------------------------------------------------------- fixing screws
def fixing_screws(sheet):
    """Edge screws 12 mm in, about every 420 mm; then screws in the scrap (20 mm clear of every part) until every
    point of the sheet is within 350 mm of a screw, or no free spot helps any more. Returns the farthest distance."""
    pts = []
    for y in (FIX_EDGE, SHEET_H - FIX_EDGE):
        n = int(math.ceil((SHEET_W - 2 * FIX_EDGE) / FIX_STEP))
        pts += [(FIX_EDGE + k * (SHEET_W - 2 * FIX_EDGE) / n, y) for k in range(n + 1)]
    for x in (FIX_EDGE, SHEET_W - FIX_EDGE):
        n = int(math.ceil((SHEET_H - 2 * FIX_EDGE) / FIX_STEP))
        pts += [(x, FIX_EDGE + k * (SHEET_H - 2 * FIX_EDGE) / n) for k in range(1, n)]
    allm = unary_union([m for *_, m in sheet.placed])
    gx, gy = np.meshgrid(np.arange(MARGIN, SHEET_W - MARGIN + 1, 10.0), np.arange(MARGIN, SHEET_H - MARGIN + 1, 10.0))
    cand = np.column_stack([gx.ravel(), gy.ravel()])
    cand = cand[shapely.distance(allm, shapely.points(cand)) >= FIX_CLEAR + 0.01]
    nx, ny = np.meshgrid(np.arange(25.0, SHEET_W, 50.0), np.arange(25.0, SHEET_H, 50.0))
    need = np.column_stack([nx.ravel(), ny.ravel()])
    near = lambda a, b: np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(-1))
    chosen = np.array(pts)
    while len(cand):
        open_ = need[near(need, chosen).min(1) > FIX_REACH]
        cand = cand[near(cand, chosen).min(1) >= FIX_SPACE]
        if not len(open_) or not len(cand):
            break
        gain = (near(cand, open_) <= FIX_REACH).sum(1)
        if gain.max() == 0:
            break
        chosen = np.vstack([chosen, cand[int(gain.argmax())]])
    sheet.screws = [(round(float(x), 1), round(float(y), 1)) for x, y in chosen]
    return float(near(need, chosen).min(1).max())


# ----------------------------------------------------------------------------------------- output and checks
def label(p, rot, tx, ty):
    """Part code and name on the info layer, on solid material (the pole of the part minus its holes and pockets)."""
    mat = p.solid()
    if mat.geom_type != "Polygon":
        mat = max(mat.geoms, key=lambda g: g.area)
    c = polylabel(mat, 0.5)
    for s, hgt in (("%s %s" % (p.code, p.name), 8.0), (p.code, 8.0), (p.code, 5.0)):
        w = len(s) * hgt * 0.8
        for ang in (0.0, 90.0):
            bx = box(c.x - w / 2, c.y - hgt / 2 - 1, c.x + w / 2, c.y + hgt / 2 + 1)
            if ang:
                bx = box(c.x - hgt / 2 - 1, c.y - w / 2, c.x + hgt / 2 + 1, c.y + w / 2)
            if bx.within(mat):
                return placed_item((L_INFO, "text", (s, c.x, c.y, hgt, ang)), rot, tx, ty)
    return None


def sheet_items(sheet):
    """All machining items and labels of a sheet in sheet coordinates (the sheet's lower left corner at 0, 0).
    A part inside another part's ring opening gets its outline on the nested layer (cut before that opening)."""
    items = [(L_INFO, "poly", poly([(0, 0), (SHEET_W, 0), (SHEET_W, SHEET_H), (0, SHEET_H)]))]
    items += [(L_FIX, "circle", (x, y, TOOL_D / 2)) for x, y in sheet.screws]
    openings = [geom(placed_item(it, rot, tx, ty)) for p, rot, tx, ty, _ in sheet.placed
                for it in p.items if it[0] == L_OPENING]
    nested = []
    for p, rot, tx, ty, mat in sheet.placed:
        inside = any(o.contains(mat) for o in openings)
        nested.append(inside)
        items.append(placed_item(p.items[0], rot, tx, ty, L_NESTED if inside else L_OUTSIDE))
        items += [placed_item(it, rot, tx, ty) for it in p.items[1:]]
        lab = label(p, rot, tx, ty)
        if lab:
            items.append(lab)
    return items, nested


def check_sheet(sheet, items, name):
    """Margins, 20 mm between parts, every feature on its part, screws clear of every part; returns the fill."""
    mats = []
    for p, rot, tx, ty, mat in sheet.placed:
        x0, y0, x1, y1 = mat.bounds
        assert x0 >= MARGIN - 1e-6 and y0 >= MARGIN - 1e-6 and x1 <= SHEET_W - MARGIN + 1e-6 and \
            y1 <= SHEET_H - MARGIN + 1e-6, (name, p.code, mat.bounds)
        ol = geom(placed_item(p.items[0], rot, tx, ty))
        for i, it in enumerate(p.items[1:], 1):
            q = placed_item(it, rot, tx, ty)
            if q[1] == "text":
                assert ol.contains(Point(q[2][1], q[2][2])), (name, p.code, "text outside the part")
            elif i in p.runout:
                assert ol.buffer(RUNOUT + 0.1).contains(geom(q)), (name, p.code, "run-out too long")
            else:
                assert ol.buffer(0.05).contains(geom(q)), (name, p.code, q[0], "feature leaves the part")
        mats.append((p.code, mat))
    for i in range(len(mats)):
        for j in range(i + 1, len(mats)):
            d = mats[i][1].distance(mats[j][1])
            assert d >= GAP - 0.05, (name, mats[i][0], mats[j][0], round(d, 2))
    allm = unary_union([m for c, m in mats])
    for x, y in sheet.screws:
        assert FIX_EDGE - 0.01 <= x <= SHEET_W - FIX_EDGE + 0.01 and FIX_EDGE - 0.01 <= y <= SHEET_H - FIX_EDGE + 0.01
        assert allm.distance(Point(x, y)) >= FIX_CLEAR - 0.05, (name, "screw too close to a part", x, y)
    assert {it[0] for it in items} <= {l[0] for l in LAYERS}, (name, "unknown layer")
    return sum(m.area for c, m in mats) / ((SHEET_W - 2 * MARGIN) * (SHEET_H - 2 * MARGIN))


def write_dxf(fn, items, title):
    doc = ezdxf.new("R2010", setup=False)
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"], doc.header["$MEASUREMENT"] = 4, 1
    for n, col, _ in LAYERS:
        doc.layers.add(n, color=col)
    msp = doc.modelspace()
    msp.add_text(title, height=12.0, dxfattribs={"layer": L_INFO}).set_placement((0.0, SHEET_H + 15.0))
    for layer, kind, g in items:
        if kind == "circle":
            msp.add_circle((g[0], g[1]), g[2], dxfattribs={"layer": layer})
        elif kind in ("poly", "open"):
            msp.add_lwpolyline(g, format="xyb", close=kind == "poly", dxfattribs={"layer": layer})
        else:
            s, x, y, h, r = g
            msp.add_text(s, height=h, rotation=r, dxfattribs={"layer": layer}).set_placement(
                (x, y), align=TextEntityAlignment.MIDDLE_CENTER)
    doc.saveas(fn)


def flat_outline(p, rot, tx, ty):
    """Through-cut part (lower, 16 mm) and the part minus its pockets (upper, 5 mm) for the Rhino overview."""
    its = [placed_item(it, rot, tx, ty) for it in p.items]
    cut = lambda layers: unary_union([geom(q) for q in its[1:] if q[0] in layers and q[1] in ("poly", "circle")]
                                     or [Polygon()])
    lower = geom(its[0]).difference(cut((L_INSIDE, L_OPENING, L_DRILL)))
    return rings(lower), rings(lower.difference(cut((L_POCKET, L_DRILL5))))


def rnd(item):
    layer, kind, g = item
    if kind == "circle":
        return [layer, kind, [round(v, 3) for v in g]]
    if kind in ("poly", "open"):
        return [layer, kind, [[round(x, 3), round(y, 3), round(b, 6)] for x, y, b in g]]
    s, x, y, h, r = g
    return [layer, kind, [s, round(x, 3), round(y, 3), h, round(r % 360.0, 3)]]


def main(engrave_one_sheet=True, write=True):
    t0 = time.time()
    parts = system_parts()
    bad = {p.code: tool_problems(p) for p in parts}
    bad = {k: v for k, v in bad.items() if v}
    assert not bad, "the 8 mm end mill cannot cut: %s" % bad
    n, _, order, score, sheets = best_nest(parts, engrave_one_sheet)
    eng = [s for s in sheets if any(p.engraved for p, *_ in s.placed)]
    sheets = [s for s in sheets if s not in eng] + eng                # engraved sheets last: the V-bit goes in once
    report = {"sheet": [SHEET_W, SHEET_H], "thickness": THICK, "margin": MARGIN, "gap": GAP, "tool_d": TOOL_D,
              "fix": {"edge": FIX_EDGE, "clear": FIX_CLEAR, "reach": FIX_REACH}, "order": order, "score": score,
              "material": "birch plywood 21 mm", "layers": [list(l) for l in LAYERS], "parts": [], "sheets": []}
    for p in parts:
        b = p.outline().bounds
        report["parts"].append({"code": p.code, "name": p.name, "qty": p.qty, "stages": p.stage_qty, "note": p.note,
                                "size": [round(b[2] - b[0], 1), round(b[3] - b[1], 1)],
                                "enlarged": sorted(set(p.enlarged))})
    for k, s in enumerate(sheets):
        reach = fixing_screws(s)
        name = "sheet%02d" % (k + 1)
        items, nested = sheet_items(s)
        fill = check_sheet(s, items, name)
        has_eng = any(it[0] == L_ENGRAVE for it in items)
        title = "Log jig system | sheet %d of %d | birch plywood 21 mm, %d x %d | 8 mm end mill%s" % (
            k + 1, len(sheets), SHEET_W, SHEET_H, " + 90 deg V-bit (numbers, last)" if has_eng else "")
        flat = []
        for (p, rot, tx, ty, mat), inside in zip(s.placed, nested):
            lo, up = flat_outline(p, rot, tx, ty)
            flat.append({"code": p.code, "rot": rot, "x": round(tx, 2), "y": round(ty, 2), "nested": inside,
                         "lower": lo, "upper": up})
        report["sheets"].append({"name": name, "title": title, "fill": round(fill, 3), "engrave": has_eng,
                                 "screws": s.screws, "screw_reach": round(reach), "parts": flat,
                                 "items": [rnd(it) for it in items]})
        print("%s  %2d parts (%d nested)  fill %4.1f %%  %2d screws (every point within %3.0f mm)%s" % (
            name, len(s.placed), sum(nested), 100 * fill, len(s.screws), reach, "  V-bit" if has_eng else ""))
        if write:
            os.makedirs(OUT, exist_ok=True)
            write_dxf(os.path.join(OUT, name + ".dxf"), items, title)
    if write:
        with open(os.path.join(OUT, "nesting.json"), "w", encoding="utf-8") as f:
            json.dump(report, f, separators=(",", ":"))
    print("%d sheets, %d with engraving (order %s, score %s), %.0f s" % (n, len(eng), order, score, time.time() - t0))
    return report


if __name__ == "__main__":
    if "--compare" in sys.argv:
        for one in (True, False):
            print("numbers on one sheet:" if one else "numbers on any sheet:")
            main(one, write=False)
    else:
        r = main()
        for p in r["parts"]:
            print("  %-8s x%-2d %s%s" % (p["code"], p["qty"], p["name"],
                                        "  (holes %s drawn at 8)" % p["enlarged"] if p["enlarged"] else ""))
