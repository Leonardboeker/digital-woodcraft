#!/usr/bin/env python
"""Log Jig v1 (Digital Woodcraft, IAAC MAA01, 2026/27): one generator for all fabrication data.

Writes (paths relative to the folder above _build):
  DXF/parts/*.dxf            one DXF per part type, layers by CNC operation
  DXF/sheets/*.dxf           nested 2500 x 1250 sheets
  markers/*.pdf              ArUco marker sheet, exact scale (print at 100 %)
  markers/*.csv, *.json      marker centres and corners in the jig frame
  markers/3d_print/*.stl     5 mm marker tiles for the pockets: white tile + black inlay, face down
  _build/jig_model.json      everything rhino_build_model.py needs for the 3dm

Run:  python build_log_jig.py
Needs: numpy, ezdxf, shapely, scipy, opencv-contrib-python (< 5), reportlab, pypdfium2.

Units mm. Jig frame: origin on the top face of the base, in its centre; X along the log
axis (from pin A towards pin B), Y across, Z up. Every coordinate here is in that frame.
"""
import csv
import json
import math
import os

import cv2
import ezdxf
import numpy as np
import shapely
from ezdxf.enums import TextEntityAlignment
from scipy.spatial import ConvexHull
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import polylabel, unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
VERSION = "v1 (2026-12-15)"

# ----------------------------------------------------------------------------------------------
# Parameters (change here, run again: DXF, markers and the Rhino data follow)
# ----------------------------------------------------------------------------------------------
T = 21.0          # plywood thickness. Measure the real sheet and put the measured value here.
FIT = 0.3         # total clearance of a slot or mortise over the plate/tab it takes
R_DB = 3.1        # dog-bone radius: inside cutter diameter 6 mm (plus 0.1)
SHEET = (2500.0, 1250.0)
SHEET_MARGIN, PART_GAP = 15.0, 15.0

LOG_D = (150.0, 350.0)      # design range of log diameters (open question)
LOG_L = (600.0, 1500.0)     # design range of log lengths   (open question)

# Base: two glued layers (top BT, bottom BB) -> 2T thick, T-slot channels for the cradle bolts
BASE_L, BASE_W, BASE_R = 1400.0, 700.0, 15.0
TSLOT_Y = 150.0                 # the two T-slot lines (y = +-150)
TSLOT_X = (100.0, 520.0)        # bolt travel along x on each half (centre line of the 11 mm slot)
TSLOT_W = 11.0                  # top layer: M10 shank
CHANNEL_W = 18.5                # bottom layer: M10 hex head (17 AF) cannot turn, slot plate 40x18
CHANNEL_X = (78.0, 542.0)       # straight part of the channel (slot plate 40 long at either end)
PIN_A, PIN_A_D = (-600.0, 0.0), 20.0    # round hole, pin A (dia 20)
PIN_B, PIN_B_D = (600.0, 0.0), 16.0     # slot along X, pin B (dia 16): the jig fits one way only
PIN_CLEAR, PIN_B_PLAY = 0.2, 3.0        # hole clearance; slot B allows +-3 mm along X
HANDLE_X, HANDLE_W, HANDLE_L = 670.0, 32.0, 90.0   # hand holds at both ends (slot 32 x 122)
CLAMP_HOLES = [(sx * 450.0, sy * 315.0) for sx in (-1, 1) for sy in (-1, 1)]
CLAMP_D = 13.0                          # M12 bolts or clamp hooks into the table / sub-plate
PROBES = [("P1", -520.0, -330.0), ("P2", 520.0, -330.0), ("P3", -520.0, 330.0)]
PROBE_D, PROBE_DEPTH = 4.0, 5.0

# ArUco markers on the top face of the base, in pockets
ARUCO_DICT_NAME = "DICT_4X4_50"
CELL = 16.0                       # one bit cell
MARKER = 6 * CELL                 # 4x4 data bits + 1 border bit each side = 96 mm black square
QUIET = CELL                      # white quiet zone around the black square = 16 mm
TILE = MARKER + 2 * QUIET         # marker tile 128 x 128 mm
TILE_R, TILE_KEY_R = 4.0, 13.0    # tile corners; the bigger top-left corner keys the orientation
POCKET = TILE + 0.6               # pocket 128.6 x 128.6 (cutter dia 6 or smaller)
POCKET_R, POCKET_KEY_R = 3.0, 12.0
POCKET_DEPTH = 5.0                # markers sit in a 5 mm pocket (decision 15.12.2026)
INSERT = 5.0                      # 5 mm tile: 3D print (STL here) or paper on a 5 mm board
MARKER_Z = -POCKET_DEPTH + INSERT  # marker face flush with the top of the base
BLACK_DEPTH = 0.8                 # 3D print: black inlay thickness (face down on the plate)
MX, MY = 620.0, 272.0
MARKERS = [  # id, centre x, centre y; all read upright when viewed from above (+Y = marker up)
    (0, -MX, -MY), (1, 0.0, -MY), (2, MX, -MY),
    (3, MX, MY), (4, 0.0, MY), (5, -MX, MY),
]

# Cradle (two per jig): foot plate CF + two V-plates CV + two end webs CE
FOOT_X, FOOT_Y, FOOT_R = 280.0, 450.0, 5.0
VP_GAP = 100.0                    # clear gap between the two V-plates (strap runs in it)
VP_X = VP_GAP / 2 + T / 2         # V-plate mid-planes at x = xc +- 60.5
VP_W, VP_H = 450.0, 215.0         # V-plate width, height above the foot plate
APEX_H, APEX_R = 50.0, 10.0       # V apex above the foot plate, apex rounding
V_HALF = VP_H - APEX_H            # 90 deg V: flank top at y = +-165
VP_TABS = [(-190.0, -130.0), (-30.0, 30.0), (130.0, 190.0)]   # bottom tabs into the foot plate
EW_Y = 199.5                      # end web mid-planes at y = yc +- 199.5
EW_TABS_Z = [(61.0, 101.0), (151.0, 191.0)]                   # end web tabs through the V-plates
EW_FOOT_TAB = (-30.0, 30.0)
ROD_Y, ROD_Z, ROD_D, ROD_HOLE = 170.0, 45.0, 16.0, 17.0     # M16 tie rods = strap hook bars, 11 mm hook room to the end web
ROD_L, WASHER16, NUT16 = 180.0, 3.0, 13.0      # rod length (3 mm past a DIN 934 nut); M16 washer and nut
KNOB_D = 40.0                                  # star knob M10 (through thread), washer 30 x 3
BOLT_X = 115.0                                  # foot bolts at x = xc +- 115: knobs clear the rod nuts
BOLT_Y_TRAVEL = 60.0                            # cradle can shift +-60 mm across (crooked logs)
CRADLE_X_RANGE = (215.0, 405.0)                 # |xc| range: bolts on the T-slots, feet clear of markers

# Sample assembly shown in the 3dm: cradle positions for the sample log
CRADLES = [(-400.0, 20.0), (400.0, -15.0)]      # (xc, yc): the right one shifted for a crooked log

LAYERS = [  # name, ACI colour
    ("0_INFO_NO_CUT", 8),
    ("1_DRILL_DIA4_DEPTH5", 6),
    ("2_POCKET_DEPTH5.0", 3),
    ("3_INSIDE_THRU", 5),
    ("4_OUTSIDE_THRU", 1),
]
L_INFO, L_DRILL, L_POCKET, L_IN, L_OUT = (n for n, _ in LAYERS)


# ----------------------------------------------------------------------------------------------
# 2D contour helpers: a contour is a list of (x, y, bulge) for a closed LWPOLYLINE.
# Orientation: part material on the left (outer contours CCW, holes CW).
# ----------------------------------------------------------------------------------------------
def contour(verts, auto_db=True):
    """verts: (x, y) or (x, y, opt), opt = 'db' | 'n' (keep sharp) | ('r', radius) fillet.
    With auto_db every 90 deg turn to the right (an inside corner of the part) gets a dog-bone."""
    pts = [np.array(v[:2], float) for v in verts]
    opts = [v[2] if len(v) > 2 else None for v in verts]
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        d1 = (p1 - p0) / np.linalg.norm(p1 - p0)
        d2 = (p2 - p1) / np.linalg.norm(p2 - p1)
        delta = math.atan2(d1[0] * d2[1] - d1[1] * d2[0], float(d1 @ d2))  # + = left turn
        opt = opts[i]
        if opt is None and auto_db and abs(delta + math.pi / 2) < 1e-3:
            opt = "db"
        if opt == "db":   # semicircle through the corner, cutter centre on the bisector
            a, b = p1 - math.sqrt(2) * R_DB * d1, p1 + math.sqrt(2) * R_DB * d2
            out += [(a[0], a[1], -1.0), (b[0], b[1], 0.0)]
        elif isinstance(opt, tuple) and opt[0] == "r":
            t = opt[1] * math.tan(abs(delta) / 2)
            a, b = p1 - t * d1, p1 + t * d2
            out += [(a[0], a[1], math.tan(delta / 4)), (b[0], b[1], 0.0)]
        else:
            out.append((p1[0], p1[1], 0.0))
    return out


def reverse(c):
    n = len(c)
    return [(c[n - 1 - j][0], c[n - 1 - j][1], -c[(n - 2 - j) % n][2]) for j in range(n)]


def circle(cx, cy, d, hole=True):
    r, s = d / 2, (-1.0 if hole else 1.0)
    return [(cx + r, cy, s), (cx - r, cy, s)]


def stadium(a, b, w, hole=True):
    a, b = np.array(a, float), np.array(b, float)
    u = (b - a) / np.linalg.norm(b - a)
    nv, h = np.array([-u[1], u[0]]), w / 2
    c = [(*(a - nv * h), 0.0), (*(b - nv * h), 1.0), (*(b + nv * h), 0.0), (*(a + nv * h), 1.0)]
    return reverse(c) if hole else c


def rect_hole(x0, y0, x1, y1, db=True):
    return contour([(x0, y0), (x0, y1), (x1, y1), (x1, y0)], auto_db=db)


def round_rect(x0, y0, x1, y1, r, hole=False):
    """r: one radius or (bottom-left, bottom-right, top-right, top-left)."""
    bl, br, tr, tl = r if isinstance(r, tuple) else (r, r, r, r)
    if hole:
        return contour([(x0, y0, ("r", bl)), (x0, y1, ("r", tl)), (x1, y1, ("r", tr)), (x1, y0, ("r", br))])
    return contour([(x0, y0, ("r", bl)), (x1, y0, ("r", br)), (x1, y1, ("r", tr)), (x0, y1, ("r", tl))])


TILE_OUTLINE = round_rect(-TILE / 2, -TILE / 2, TILE / 2, TILE / 2, (TILE_R, TILE_R, TILE_R, TILE_KEY_R))


def sample(c, seg=0.5):
    """Contour -> dense point list (arcs as chords of about seg mm)."""
    pts = []
    n = len(c)
    for i in range(n):
        x0, y0, b = c[i]
        x1, y1, _ = c[(i + 1) % n]
        if abs(b) < 1e-12:
            pts.append((x0, y0))
            continue
        th = 4 * math.atan(b)
        chord = math.hypot(x1 - x0, y1 - y0)
        r = chord / (2 * math.sin(abs(th) / 2))
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        dx, dy = (x1 - x0) / chord, (y1 - y0) / chord
        h = r * math.cos(th / 2)            # centre lies left of the chord for a CCW arc
        sgn = 1 if b > 0 else -1
        cx, cy = mx - sgn * dy * h, my + sgn * dx * h
        a0 = math.atan2(y0 - cy, x0 - cx)
        k = max(2, int(abs(th) * r / seg))
        for j in range(k):
            a = a0 + th * j / k
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def area(c):
    p = sample(c)
    return 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1]
                     for i in range(len(p)))


# ----------------------------------------------------------------------------------------------
# Parts (2D, own local coordinates)
# ----------------------------------------------------------------------------------------------
def holes_common():
    """Holes through both base layers."""
    h = [circle(*PIN_A, PIN_A_D + PIN_CLEAR),
         stadium((PIN_B[0] - PIN_B_PLAY, PIN_B[1]), (PIN_B[0] + PIN_B_PLAY, PIN_B[1]), PIN_B_D + PIN_CLEAR)]
    for sx in (-1, 1):
        h.append(stadium((sx * HANDLE_X, -HANDLE_L / 2), (sx * HANDLE_X, HANDLE_L / 2), HANDLE_W))
    h += [circle(x, y, CLAMP_D) for x, y in CLAMP_HOLES]
    return h


def part_base_top():
    c = [(L_OUT, round_rect(-BASE_L / 2, -BASE_W / 2, BASE_L / 2, BASE_W / 2, BASE_R))]
    c += [(L_IN, h) for h in holes_common()]
    for sy in (-1, 1):
        for x0, x1 in ((TSLOT_X[0], TSLOT_X[1]), (-TSLOT_X[1], -TSLOT_X[0])):
            c.append((L_IN, stadium((x0, sy * TSLOT_Y), (x1, sy * TSLOT_Y), TSLOT_W)))
    for _, mx, my in MARKERS:
        c.append((L_POCKET, round_rect(mx - POCKET / 2, my - POCKET / 2, mx + POCKET / 2, my + POCKET / 2,
                                       (POCKET_R, POCKET_R, POCKET_R, POCKET_KEY_R), hole=True)))
    c += [(L_DRILL, circle(x, y, PROBE_D)) for _, x, y in PROBES]
    return c


def part_base_bottom():
    c = [(L_OUT, round_rect(-BASE_L / 2, -BASE_W / 2, BASE_L / 2, BASE_W / 2, BASE_R))]
    c += [(L_IN, h) for h in holes_common()]
    for sy in (-1, 1):
        for x0, x1 in ((CHANNEL_X[0], CHANNEL_X[1]), (-CHANNEL_X[1], -CHANNEL_X[0])):
            c.append((L_IN, stadium((x0, sy * TSLOT_Y), (x1, sy * TSLOT_Y), CHANNEL_W)))
    return c


def part_foot():
    c = [(L_OUT, round_rect(-FOOT_X / 2, -FOOT_Y / 2, FOOT_X / 2, FOOT_Y / 2, FOOT_R))]
    w = (T + FIT) / 2
    for sx in (-1, 1):                                  # V-plate tabs
        for y0, y1 in VP_TABS:
            c.append((L_IN, rect_hole(sx * VP_X - w, y0 - FIT / 2, sx * VP_X + w, y1 + FIT / 2)))
    for sy in (-1, 1):                                  # end web tabs
        c.append((L_IN, rect_hole(EW_FOOT_TAB[0] - FIT / 2, sy * EW_Y - w, EW_FOOT_TAB[1] + FIT / 2, sy * EW_Y + w)))
    for sx in (-1, 1):                                  # bolt slots across: +-60 mm shift
        for sy in (-1, 1):
            a = (sx * BOLT_X, sy * (TSLOT_Y - BOLT_Y_TRAVEL))
            b = (sx * BOLT_X, sy * (TSLOT_Y + BOLT_Y_TRAVEL))
            c.append((L_IN, stadium(a, b, TSLOT_W)))
    return c


def part_vplate():
    """Local (u, v): u along Y, v along Z from the bottom of the foot plate (tabs v = 0..T)."""
    b, top, apex = T, T + VP_H, T + APEX_H
    v = [(-VP_W / 2, b)]
    for u0, u1 in VP_TABS:
        v += [(u0, b), (u0, 0.0), (u1, 0.0), (u1, b)]
    v += [(VP_W / 2, b), (VP_W / 2, top), (V_HALF, top), (0.0, apex, ("r", APEX_R)), (-V_HALF, top),
          (-VP_W / 2, top)]
    c = [(L_OUT, contour(v))]
    w = (T + FIT) / 2
    for su in (-1, 1):
        for z0, z1 in EW_TABS_Z:
            c.append((L_IN, rect_hole(su * EW_Y - w, z0 - FIT / 2, su * EW_Y + w, z1 + FIT / 2)))
        c.append((L_IN, circle(su * ROD_Y, ROD_Z, ROD_HOLE)))
    return c


def part_endweb():
    """Local (s, v): s along X (centred on the cradle), v along Z from the bottom of the foot plate."""
    b, top, xi, xo = T, T + VP_H, VP_GAP / 2 - FIT / 2, VP_GAP / 2 + T   # body slides between the plates
    (z0, z1), (z2, z3) = EW_TABS_Z
    f0, f1 = EW_FOOT_TAB
    v = [(f0, 0.0), (f1, 0.0), (f1, b), (xi, b), (xi, z0), (xo, z0), (xo, z1), (xi, z1), (xi, z2), (xo, z2),
         (xo, z3), (xi, z3), (xi, top), (-xi, top), (-xi, z3), (-xo, z3), (-xo, z2), (-xi, z2), (-xi, z1),
         (-xo, z1), (-xo, z0), (-xi, z0), (-xi, b), (f0, b)]
    return [(L_OUT, contour(v))]


def part_wedge():
    return [(L_OUT, contour([(0.0, 0.0), (200.0, 0.0), (200.0, 4.0), (0.0, 40.0)], auto_db=False)),
            (L_IN, circle(28.0, 14.0, 10.0))]


PARTS = {  # code: (name, qty, builder)
    "BT": ("base top layer", 1, part_base_top),
    "BB": ("base bottom layer", 1, part_base_bottom),
    "CF": ("cradle foot plate", 2, part_foot),
    "CV": ("cradle V-plate", 4, part_vplate),
    "CE": ("cradle end web", 4, part_endweb),
    "W": ("wedge", 8, part_wedge),
}
GEOM = {k: v[2]() for k, v in PARTS.items()}

# Nesting on 2500 x 1250 sheets: (code, tx, ty, rot_deg) = where the part's local origin goes
NEST = {
    1: [("BT", 715, 365, 0),
        ("CV", 240, 730, 0), ("CV", 705, 730, 0), ("CV", 1170, 730, 0), ("CV", 240, 981, 0),
        ("CF", 1785, 491, 0), ("CF", 2080, 491, 0),
        ("CE", 1501, 15, 0), ("CE", 1658, 15, 0), ("CE", 1815, 15, 0), ("CE", 1972, 15, 0)]
       + [("W", 1430, 266 + 55 * i, 0) for i in range(8)],
    2: [("BB", 715, 365, 0)],
}


def sheet_contents(items):
    """'BT, CV x4, ...' in the order of PARTS."""
    n = {k: sum(1 for c, *_ in items if c == k) for k in PARTS}
    return ", ".join(k if q == 1 else "%s x%d" % (k, q) for k, q in n.items() if q)


def label_spot(code):
    """Label point on the material of a part (centre of the largest empty circle) and that circle's radius."""
    mat = Polygon(sample(GEOM[code][0][1]))
    cuts = [Polygon(sample(c)) for _, c in GEOM[code][1:]]
    if cuts:
        mat = mat.difference(unary_union(cuts))
    if mat.geom_type == "MultiPolygon":
        mat = max(mat.geoms, key=lambda g: g.area)
    p = polylabel(mat, tolerance=0.5)
    return mat, (p.x, p.y), mat.boundary.distance(p)


def xform(c, tx, ty, rot):
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(tx + ca * x - sa * y, ty + sa * x + ca * y, b) for x, y, b in c]


# ----------------------------------------------------------------------------------------------
# DXF output
# ----------------------------------------------------------------------------------------------
def new_dxf():
    doc = ezdxf.new("R2010", setup=False)
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    doc.header["$MEASUREMENT"] = 1
    for name, col in LAYERS:
        doc.layers.add(name, color=col)
    return doc


def add_part(msp, code, tx=0.0, ty=0.0, rot=0.0, label=True):
    for layer, c in GEOM[code]:
        msp.add_lwpolyline(xform(c, tx, ty, rot), format="xyb", close=True, dxfattribs={"layer": layer})
    if label:      # on material: long name if its box fits, else the short code (no text over a cut-out)
        mat, (lx, ly), _ = label_spot(code)
        for txt, h in (("LJ1-%s %s" % (code, PARTS[code][0]), 8.0), ("LJ1-" + code, 8.0), ("LJ1-" + code, 5.0)):
            w = len(txt) * h * 0.9
            if box(lx - w / 2, ly - h / 2 - 1, lx + w / 2, ly + h / 2 + 1).within(mat):
                break
        (px, py, _), = xform([(lx, ly, 0.0)], tx, ty, rot)
        msp.add_text(txt, height=h, rotation=rot,
                     dxfattribs={"layer": L_INFO}).set_placement((px, py), align=TextEntityAlignment.MIDDLE_CENTER)
    if label and code == "BT":          # which marker goes into which pocket (pockets are identical)
        for mid, mx, my in MARKERS:
            (px, py, _), = xform([(mx, my, 0.0)], tx, ty, rot)
            msp.add_text("ArUco ID %d" % mid, height=8, dxfattribs={"layer": L_INFO}).set_placement(
                (px, py), align=TextEntityAlignment.MIDDLE_CENTER)


def write_dxfs():
    os.makedirs(os.path.join(OUT, "DXF", "parts"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "DXF", "sheets"), exist_ok=True)
    files = []
    for code, (name, qty, _) in PARTS.items():
        doc = new_dxf()
        add_part(doc.modelspace(), code)
        fn = os.path.join(OUT, "DXF", "parts", "LJ1-%s_%s_x%d_T%g.dxf" % (code, name.replace(" ", "-"), qty, T))
        doc.saveas(fn)
        files.append(fn)
    for s, items in NEST.items():
        doc = new_dxf()
        msp = doc.modelspace()
        msp.add_lwpolyline([(0, 0), (SHEET[0], 0), SHEET, (0, SHEET[1])], close=True,
                           dxfattribs={"layer": L_INFO})
        msp.add_text("Log Jig v1 sheet %d of %d (%s), birch plywood %g mm, %gx%g, %s" %
                     (s, len(NEST), sheet_contents(items), T, SHEET[0], SHEET[1], VERSION), height=10,
                     dxfattribs={"layer": L_INFO}).set_placement((10, -20))
        for code, tx, ty, rot in items:
            add_part(msp, code, tx, ty, rot)
        fn = os.path.join(OUT, "DXF", "sheets", "LJ1_sheet%d_of%d_%gx%g_T%g.dxf" % (s, len(NEST), SHEET[0], SHEET[1], T))
        doc.saveas(fn)
        files.append(fn)
    return files


# ----------------------------------------------------------------------------------------------
# Markers (OpenCV ArUco)
# ----------------------------------------------------------------------------------------------
ARUCO = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, ARUCO_DICT_NAME))


def marker_bits(mid):
    """6 x 6 cells (border included), row 0 = top of the marker image, True = black."""
    img = cv2.aruco.generateImageMarker(ARUCO, mid, 600, borderBits=1)
    return [[img[50 + 100 * i, 50 + 100 * j] < 128 for j in range(6)] for i in range(6)]


def marker_record(mid, cx, cy):
    h = MARKER / 2
    corners = [(cx - h, cy + h), (cx + h, cy + h), (cx + h, cy - h), (cx - h, cy - h)]  # OpenCV order
    return {"id": mid, "center": [cx, cy, MARKER_Z], "corners": [[x, y, MARKER_Z] for x, y in corners]}


# ----------------------------------------------------------------------------------------------
# 3D-print marker tiles: white tile + black inlay per marker, printed face down
# ----------------------------------------------------------------------------------------------
def _caps(polys, z, up):
    """Triangles covering polygons (holes allowed) at height z; normal +z if up."""
    out = []
    for poly in polys:
        for t in shapely.constrained_delaunay_triangles(poly).geoms:
            a, b, c = [(p[0], p[1], z) for p in t.exterior.coords[:3]]
            ccw = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0
            out.append((a, b, c) if ccw == up else (a, c, b))
    return out


def _walls(polys, z0, z1, inward=False):
    """Side faces along every ring of polygons that have their material on the left (orient())."""
    out = []
    for poly in polys:
        for ring in [poly.exterior] + list(poly.interiors):
            cs = list(ring.coords)[:-1]
            for i in range(len(cs)):
                (ax, ay), (bx, by) = cs[i], cs[(i + 1) % len(cs)]
                a0, b0, a1, b1 = (ax, ay, z0), (bx, by, z0), (ax, ay, z1), (bx, by, z1)
                out += [(a0, b1, b0), (a0, a1, b1)] if inward else [(a0, b0, b1), (a0, b1, a1)]
    return out


def _closed_volume(tris):
    """Assert a closed, consistently oriented mesh (every edge once in each direction); return volume."""
    key = lambda p: (round(p[0], 5), round(p[1], 5), round(p[2], 5))
    edges = {}
    for t in tris:
        k = [key(p) for p in t]
        for i in range(3):
            edges[(k[i], k[(i + 1) % 3])] = edges.get((k[i], k[(i + 1) % 3]), 0) + 1
    bad = [e for e, n in edges.items() if n != 1 or edges.get((e[1], e[0])) != 1]
    assert not bad, "tile mesh not closed: %d bad edges, e.g. %s" % (len(bad), bad[:2])
    t = np.asarray(tris)
    return float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6.0)


def tile_bodies(mid):
    """White tile and black inlay of one marker in the print frame: face down on the plate (z = 0),
    i.e. the installed tile turned 180 deg about X, (x, y, z) -> (x, -y, MARKER_Z - z), centre at 0."""
    h = MARKER / 2
    bits = marker_bits(mid)
    cells = [box(-h + CELL * j, h - CELL * (i + 1), -h + CELL * (j + 1), h - CELL * i)
             for i in range(6) for j in range(6) if bits[i][j]]
    flip = lambda g: affinity.scale(g, 1.0, -1.0, origin=(0, 0))
    # grown 0.02 mm: cells that touch only at a corner join, so both meshes stay manifold
    black = flip(unary_union(cells).buffer(0.02, join_style="mitre"))
    tile = flip(Polygon(sample(TILE_OUTLINE, seg=0.3)))
    face = tile.difference(black)
    blacks = [orient(p) for p in getattr(black, "geoms", [black])]
    whites = [orient(p) for p in getattr(face, "geoms", [face])]
    tile = orient(tile)
    black_tris = _caps(blacks, 0.0, False) + _caps(blacks, BLACK_DEPTH, True) + _walls(blacks, 0.0, BLACK_DEPTH)
    white_tris = (_caps(whites, 0.0, False) + _caps(blacks, BLACK_DEPTH, False) +
                  _walls(blacks, 0.0, BLACK_DEPTH, inward=True) + _walls([tile], 0.0, INSERT) +
                  _caps([tile], INSERT, True))
    vb, vw = _closed_volume(black_tris), _closed_volume(white_tris)
    assert abs(vb - black.area * BLACK_DEPTH) < 0.5, "black inlay volume %.1f" % vb
    assert abs(vw - (tile.area * INSERT - black.area * BLACK_DEPTH)) < 0.5, "white tile volume %.1f" % vw
    return white_tris, black_tris


def write_stl(path, tris, name):
    t = np.asarray(tris, dtype=np.float64)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    rec = np.zeros(len(t), dtype=[("n", "<f4", (3,)), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = np.divide(n, ln, out=np.zeros_like(n), where=ln > 0), t
    with open(path, "wb") as f:
        f.write(name.encode("ascii", "replace")[:80].ljust(80, b" "))   # must not start with "solid"
        f.write(np.uint32(len(t)).tobytes())
        f.write(rec.tobytes())


def write_tile_stls(markers):
    """STL pair per marker for a two-colour print; returns the same bodies, installed, for the 3dm."""
    d = os.path.join(OUT, "markers", "3d_print")
    os.makedirs(d, exist_ok=True)
    tiles = []
    for m in markers:
        cx, cy = m["center"][:2]
        rec = {"id": m["id"]}
        for tag, tris in zip(("white", "black"), tile_bodies(m["id"])):
            write_stl(os.path.join(d, "LJ1_tile_ID%d_%s.stl" % (m["id"], tag)), tris,
                      "LJ1 Log Jig v1, ArUco %s ID %d, %s body, face down, mm" % (ARUCO_DICT_NAME, m["id"], tag))
            idx, verts, faces = {}, [], []
            for t in tris:      # back to the pocket: (x, y, z) -> (cx + x, cy - y, MARKER_Z - z)
                f = []
                for x, y, z in t:
                    k = (round(cx + x, 4), round(cy - y, 4), round(MARKER_Z - z, 4))
                    if k not in idx:
                        idx[k] = len(verts)
                        verts.append(list(k))
                    f.append(idx[k])
                faces.append(f)
            rec[tag] = {"vertices": verts, "faces": faces}
        tiles.append(rec)
    return d, tiles


# ----------------------------------------------------------------------------------------------
# Sample log (a crooked, tapered, knotty log that rests on both cradles)
# ----------------------------------------------------------------------------------------------
LOG_X = np.arange(-650.0, 650.0 + 1e-6, 10.0)
LOG_TH = np.radians(np.arange(0.0, 360.0, 5.0))
KNOTS = [(-180.0, 1.9, 14.0, 34.0, 0.26), (130.0, 4.3, 10.0, 30.0, 0.22),
         (250.0, 2.5, 8.0, 26.0, 0.25), (-560.0, 5.6, 12.0, 30.0, 0.3)]


def log_r(x, th):
    """Polar radius of the log surface around its centre at station x."""
    r0 = 140.0 - 25.0 * (x + 650.0) / 1300.0
    r = r0 * (1 + 0.06 * np.cos(2 * (th - (0.4 + 0.3 * x / 650.0))))
    for x0, t0, hgt, sx, st in KNOTS:
        dth = np.angle(np.exp(1j * (th - t0)))
        r = r + hgt * np.exp(-((x - x0) / sx) ** 2 - (dth / st) ** 2)
    r = r + 1.2 * np.sin(3 * th + x / 37.0) + 0.8 * np.sin(7 * th - x / 23.0) + 0.6 * np.sin(x / 11.0 + th)
    return r


def log_bow(x):
    """Crook of the log axis relative to the straight line between the two cradle centres."""
    a = np.abs(x)
    w = np.where(a <= 400, np.cos(np.pi * x / 800.0) ** 2, 0.0)
    e = np.where(a > 400, ((a - 400) / 250.0) ** 2, 0.0)
    by = 28.0 * w + np.where(x > 0, -10.0, 8.0) * e
    bz = -5.0 * w + 6.0 * e
    return by, bz


def support(x, n):
    th = np.radians(np.arange(0.0, 360.0, 0.25))
    r = log_r(x, th)
    return float(np.max(r * (np.cos(th) * n[0] + np.sin(th) * n[1])))


def rest_log():
    """Centres (y, z) at both cradles so that each flank of each cradle touches the log once and
    nowhere is the log inside a V-plate (checked on all plate faces, with the axis slope)."""
    nR, nL = np.array([-1.0, 1.0]) / math.sqrt(2), np.array([1.0, 1.0]) / math.sqrt(2)
    across = np.linspace(-T / 2, T / 2, 15)       # every 1.5 mm through the plate thickness
    faces = np.concatenate([-VP_X + across, VP_X + across])
    cen = [np.array([yc, T + APEX_H + 140 * math.sqrt(2)]) for _, yc in CRADLES]
    for _ in range(8):
        slope = (cen[1] - cen[0]) / (CRADLES[1][0] - CRADLES[0][0])
        new = []
        for (xc, yc), c in zip(CRADLES, cen):
            apex = np.array([yc, T + APEX_H])
            g = []
            for nv in (nR, nL):   # the crook (log_bow) moves the axis across the plate thickness too
                g.append(max(support(xc + f, -nv) - float(nv @ slope) * f - float(nv @ np.array(log_bow(xc + f)))
                             for f in faces))
            gR, gL = g
            new.append(np.array([apex[0] + (gL - gR) / math.sqrt(2), apex[1] + (gR + gL) / math.sqrt(2)]))
        cen = new
    return cen


def log_centre(x, cen):
    (x1, _), (x2, _) = CRADLES
    t = (x - x1) / (x2 - x1)
    by, bz = log_bow(x)
    return cen[0][0] + t * (cen[1][0] - cen[0][0]) + by, cen[0][1] + t * (cen[1][1] - cen[0][1]) + bz


def log_mesh(cen):
    verts, cols, faces = [], [], []
    nt = len(LOG_TH)
    for x in LOG_X:
        cy, cz = log_centre(x, cen)
        r = log_r(x, LOG_TH)
        for k, th in enumerate(LOG_TH):
            verts.append([float(x), float(cy + r[k] * math.cos(th)), float(cz + r[k] * math.sin(th))])
            shade = 0.85 + 0.15 * math.sin(3 * th + x / 29.0) * math.cos(x / 61.0)
            cols.append([int(110 * shade), int(78 * shade), int(52 * shade)])
    for i in range(len(LOG_X) - 1):
        for k in range(nt):
            a, b = i * nt + k, i * nt + (k + 1) % nt
            faces.append([a, b, b + nt, a + nt])     # outward normals, like the end caps
    for i, x in ((0, LOG_X[0]), (len(LOG_X) - 1, LOG_X[-1])):   # end faces: light wood centre
        cy, cz = log_centre(x, cen)
        verts.append([float(x), float(cy), float(cz)])
        cols.append([214, 182, 136])
        c = len(verts) - 1
        for k in range(nt):
            a, b = i * nt + k, i * nt + (k + 1) % nt
            faces.append([c, b, a] if i == 0 else [c, a, b])
    return {"vertices": verts, "colors": cols, "faces": faces}


def strap(xc, yc, cen):
    """Ratchet strap path at x = xc in the (y, z) plane: hook on the left rod, over the log,
    hook on the right rod. Convex hull of the log section (1.5 mm out) and the two hook points."""
    cy, cz = log_centre(xc, cen)
    th = np.radians(np.arange(0.0, 360.0, 2.0))
    r = log_r(xc, th) + 1.5
    pts = np.column_stack([cy + r * np.cos(th), cz + r * np.sin(th)])
    hz = ROD_Z + ROD_HOLE / 2 - 0.5
    hooks = np.array([[yc - ROD_Y, hz], [yc + ROD_Y, hz]])
    allp = np.vstack([pts, hooks])
    hull = list(ConvexHull(allp).vertices)            # counter-clockwise in (y, z)
    iL, iR = len(allp) - 2, len(allp) - 1
    k = hull.index(iR)
    path = []
    while True:
        path.append([float(allp[hull[k]][0]), float(allp[hull[k]][1])])
        if hull[k] == iL:
            break
        k = (k + 1) % len(hull)
    return path


# ----------------------------------------------------------------------------------------------
# Assembly (3D placement of every part, hardware) -> JSON for Rhino
# ----------------------------------------------------------------------------------------------
X, Y, Z = [1, 0, 0], [0, 1, 0], [0, 0, 1]


def instances():
    inst = [{"code": "BT", "name": "BT", "origin": [0, 0, 0], "A": X, "B": Y, "N": Z, "t": [-T, 0]},
            {"code": "BB", "name": "BB", "origin": [0, 0, 0], "A": X, "B": Y, "N": Z, "t": [-2 * T, -T]}]
    for k, (xc, yc) in enumerate(CRADLES, 1):
        o = [xc, yc, 0]
        inst.append({"code": "CF", "name": "C%d-CF" % k, "origin": o, "A": X, "B": Y, "N": Z, "t": [0, T]})
        for s, tag in ((-1, "a"), (1, "b")):
            inst.append({"code": "CV", "name": "C%d-CV%s" % (k, tag), "origin": o, "A": Y, "B": Z, "N": X,
                         "t": sorted([s * (VP_GAP / 2), s * (VP_GAP / 2 + T)])})
            inst.append({"code": "CE", "name": "C%d-CE%s" % (k, tag), "origin": o, "A": X, "B": Z, "N": Y,
                         "t": [s * EW_Y - T / 2, s * EW_Y + T / 2]})
    return inst


def hardware():
    hw = []

    def cyl(name, p0, p1, d, layer):
        hw.append({"type": "cyl", "name": name, "p0": p0, "p1": p1, "r": d / 2, "layer": layer})

    cyl("pin A dia 20 (steel dowel, in the table)", [*PIN_A, -2 * T - 30], [*PIN_A, -12], PIN_A_D, "pins")
    cyl("pin B dia 16 (steel dowel, in the table)", [*PIN_B, -2 * T - 30], [*PIN_B, -12], PIN_B_D, "pins")
    for k, (xc, yc) in enumerate(CRADLES, 1):
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = xc + sx * BOLT_X, sy * TSLOT_Y
                cyl("C%d bolt M10x70" % k, [x, y, -25], [x, y, -25 + 70], 10, "bolts")
                cyl("C%d bolt head" % k, [x, y, -31.4], [x, y, -25], 17, "bolts")
                hw.append({"type": "box", "name": "C%d slot plate 40x18x4" % k,
                           "min": [x - 20, y - 9, -25], "max": [x + 20, y + 9, -T], "layer": "bolts"})
                cyl("C%d washer" % k, [x, y, T], [x, y, T + 3], 30, "bolts")
                cyl("C%d star knob M10" % k, [x, y, T + 3], [x, y, T + 23], KNOB_D, "knobs")
        for sy in (-1, 1):
            y = yc + sy * ROD_Y
            cyl("C%d tie rod M16x%g (strap hook bar)" % (k, ROD_L), [xc - ROD_L / 2, y, ROD_Z],
                [xc + ROD_L / 2, y, ROD_Z], 16, "rods")
            for sx in (-1, 1):
                x0 = xc + sx * (VP_GAP / 2 + T)
                cyl("C%d washer M16" % k, [x0, y, ROD_Z], [x0 + sx * WASHER16, y, ROD_Z], 30, "rods")
                cyl("C%d nut M16" % k, [x0 + sx * WASHER16, y, ROD_Z], [x0 + sx * (WASHER16 + NUT16), y, ROD_Z], 24,
                    "rods")
    return hw


def write_rhino_json(markers, cen, tiles):
    sheets = []
    for s, items in NEST.items():
        sheets.append({"name": "Sheet %d" % s, "size": list(SHEET), "contents": sheet_contents(items),
                       "origin": [-1250.0 + (s - 1) * 2700.0, -2300.0],
                       "parts": [{"code": c, "tx": tx, "ty": ty, "rot": r} for c, tx, ty, r in items]})
    data = {
        "version": VERSION, "T": T,
        "parts": {k: {"name": v[0], "qty": v[1], "label": list(label_spot(k)[1]), "label_r": label_spot(k)[2],
                      "contours": [{"layer": l, "pts": [list(p) for p in c]} for l, c in GEOM[k]]}
                  for k, v in PARTS.items()},
        "instances": instances(),
        "hardware": hardware(),
        "markers": markers,
        "tiles": tiles,
        "pocket": {"size": POCKET, "r": POCKET_R, "key_r": POCKET_KEY_R, "depth": POCKET_DEPTH},
        "tile": {"contour": [list(p) for p in TILE_OUTLINE], "thickness": INSERT, "black_depth": BLACK_DEPTH},
        "cnc_layers": LAYERS,
        "probes": [{"name": n, "xyz": [x, y, 0.0]} for n, x, y in PROBES],
        "log": log_mesh(cen),
        "straps": [{"x": xc, "yc": yc, "width": 35.0, "path": strap(xc, yc, cen)} for xc, yc in CRADLES],
        "table": {"min": [-1000, -600, -2 * T - 50], "max": [1000, 600, -2 * T]},
        "frame": {"origin": [0, 0, 0], "x": X, "y": Y, "z": Z, "len": 100},
        "cradle_top_z": T + VP_H,
        "sheets": sheets,
        "cradles": [{"xc": xc, "yc": yc} for xc, yc in CRADLES],
    }
    fn = os.path.join(HERE, "jig_model.json")
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return fn


# ----------------------------------------------------------------------------------------------
# Marker coordinates (CSV + JSON) and marker sheet (PDF)
# ----------------------------------------------------------------------------------------------
def write_marker_files(markers):
    d = os.path.join(OUT, "markers")
    os.makedirs(d, exist_ok=True)
    head = ["id", "dictionary", "marker_edge_mm", "cx", "cy", "cz"] + \
           ["c%d%s" % (i, a) for i in range(4) for a in "xyz"]
    with open(os.path.join(d, "LJ1_markers_jig_frame.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        for m in markers:
            w.writerow([m["id"], ARUCO_DICT_NAME, MARKER] + ["%.2f" % v for v in m["center"]] +
                       ["%.2f" % v for c in m["corners"] for v in c])
    meta = {
        "jig": "Log Jig v1, Digital Woodcraft (IAAC MAA01)", "version": VERSION, "units": "mm",
        "frame": "Jig frame: origin on the top face of the base at its centre (midway between pin A and "
                 "pin B, 2*T above the table); +X from pin A to pin B (along the log axis); +Z up; "
                 "+Y = Z x X.",
        "dictionary": "cv2.aruco." + ARUCO_DICT_NAME, "marker_edge_mm": MARKER, "cell_mm": CELL,
        "quiet_zone_mm": QUIET, "tile_mm": TILE, "tile_thickness_mm": INSERT,
        "pocket_mm": POCKET, "pocket_depth_mm": POCKET_DEPTH,
        "print_files": "3d_print/LJ1_tile_ID<n>_white.stl + _black.stl: one object, two parts, face down "
                       "(black inlay %.1f mm)" % BLACK_DEPTH,
        "corner_order": "OpenCV: 0 top-left, 1 top-right, 2 bottom-right, 3 bottom-left of the upright "
                        "marker; every marker is glued with its top towards jig +Y",
        "marker_plane_z_mm": MARKER_Z,
        "note_z": "pocket %.1f mm deep with a %.1f mm tile (3D print, or paper on a 5 mm board): marker face "
                  "flush with the top of the base. Paper glued straight onto the pocket floor would be at "
                  "z = %.1f instead." % (POCKET_DEPTH, INSERT, -POCKET_DEPTH + 0.2),
        "orientation_key": "tile and pocket have one bigger corner radius (top-left = -X/+Y side of each marker), "
                           "so a tile fits upright only",
        "markers": [{"id": m["id"], "center": m["center"], "corners": m["corners"]} for m in markers],
        "probe_points": [{"name": n, "xyz": [x, y, 0.0], "hole": "dia %g x %g deep" % (PROBE_D, PROBE_DEPTH)}
                         for n, x, y in PROBES],
        "pins": {"A": {"xy": list(PIN_A), "dia": PIN_A_D, "hole": "round"},
                 "B": {"xy": list(PIN_B), "dia": PIN_B_D, "hole": "slot along X, +-%g" % PIN_B_PLAY},
                 "pin_top_z": -12.0},
    }
    with open(os.path.join(d, "LJ1_markers_jig_frame.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    return d


def write_marker_pdf(markers, path):
    from reportlab.lib.colors import Color, black, white
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas
    from shapely.ops import unary_union

    # no copyright line and no personal name: workshop files carry no personal branding (decision 15.12.2026)
    grey = Color(0.45, 0.45, 0.45)
    W, H = 210.0, 297.0
    c = canvas.Canvas(path, pagesize=(W * mm, H * mm))
    c.setAuthor("Digital Woodcraft, IAAC MAA01 2026/27")
    c.setTitle("Log Jig v1 - ArUco markers %s" % ARUCO_DICT_NAME)
    c.setSubject("ArUco markers for the LJ1 log jig, print at 100 %")
    pages = [markers[i:i + 2] for i in range(0, len(markers), 2)]
    x0 = (W - TILE) / 2
    for pn, page in enumerate(pages, 1):
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawString(15 * mm, 290 * mm, "Log Jig v1 · ArUco markers · OpenCV %s · sheet %d of %d · %s" %
                     (ARUCO_DICT_NAME, pn, len(pages), VERSION))
        c.setFont("Helvetica", 7)
        c.drawString(15 * mm, 286 * mm, "PRINT AT 100 %% (actual size, no fit to page), check the 100 mm bar. "
                     "Marker %.0f mm (outer edge of the black square), cell %.0f mm, white quiet zone %.0f mm." %
                     (MARKER, CELL, QUIET))
        c.drawString(15 * mm, 282.5 * mm, "Paper: matte, cut on the grey line (%.0f x %.0f mm tile, big corner = key), "
                     "glue onto a 5 mm board of the same shape." % (TILE, TILE))
        c.drawString(15 * mm, 279 * mm, "3D print: STL pairs in 3d_print/ (white + black, face down). Tile face flush "
                     "with the base (z = 0); the triangle points to jig +Y.")
        for k, m in enumerate(page):
            ty = 275.0 - TILE - k * (TILE + 8.0)              # bottom edge of the tile (11 mm margin)
            cx, cy = x0 + TILE / 2, ty + TILE / 2
            bits = marker_bits(m["id"])
            sq = [Polygon([(x0 + QUIET + CELL * j, ty + TILE - QUIET - CELL * (i + 1)),
                           (x0 + QUIET + CELL * (j + 1), ty + TILE - QUIET - CELL * (i + 1)),
                           (x0 + QUIET + CELL * (j + 1), ty + TILE - QUIET - CELL * i),
                           (x0 + QUIET + CELL * j, ty + TILE - QUIET - CELL * i)])
                  for i in range(6) for j in range(6) if bits[i][j]]
            u = unary_union(sq)
            p = c.beginPath()
            for poly in getattr(u, "geoms", [u]):
                for ring in [poly.exterior] + list(poly.interiors):
                    cs = list(ring.coords)
                    p.moveTo(cs[0][0] * mm, cs[0][1] * mm)
                    for q in cs[1:]:
                        p.lineTo(q[0] * mm, q[1] * mm)
                    p.close()
            c.setFillColor(black)
            c.drawPath(p, stroke=0, fill=1, fillMode=0)        # even-odd: holes stay white
            c.setStrokeColor(grey)
            c.setLineWidth(0.25)
            cut = sample(xform(TILE_OUTLINE, cx, cy, 0), seg=0.2)
            p3 = c.beginPath()
            p3.moveTo(cut[0][0] * mm, cut[0][1] * mm)
            for q in cut[1:]:
                p3.lineTo(q[0] * mm, q[1] * mm)
            p3.close()
            c.drawPath(p3, stroke=1, fill=0)
            c.setFillColor(grey)                               # orientation mark inside the quiet zone
            tri_y = ty + 4.0
            p2 = c.beginPath()
            p2.moveTo((cx - 30) * mm, tri_y * mm)
            p2.lineTo((cx - 26) * mm, tri_y * mm)
            p2.lineTo((cx - 28) * mm, (tri_y + 3.5) * mm)
            p2.close()
            c.drawPath(p2, stroke=0, fill=1)
            c.setFont("Helvetica", 7)
            c.drawString((cx - 24) * mm, tri_y * mm, "+Y   ID %d   %s" % (m["id"], ARUCO_DICT_NAME))
            c.setFillColor(black)
            c.setFont("Helvetica-Bold", 16)
            c.drawString(8 * mm, (ty + TILE - 8) * mm, "ID %d" % m["id"])
            c.setFont("Helvetica", 7)
            c.drawString(8 * mm, (ty + TILE - 14) * mm, "centre in jig frame:")
            c.drawString(8 * mm, (ty + TILE - 18) * mm, "x = %+.1f mm" % m["center"][0])
            c.drawString(8 * mm, (ty + TILE - 22) * mm, "y = %+.1f mm" % m["center"][1])
            c.drawString(8 * mm, (ty + TILE - 26) * mm, "z = %+.1f mm" % m["center"][2])
        # 100 mm check bar, vertical, right of the tiles (clear of the ID texts on the left)
        bx, by0 = 179.0, 27.0
        c.setStrokeColor(black)
        c.setLineWidth(0.6)
        c.line(bx * mm, by0 * mm, bx * mm, (by0 + 100) * mm)
        for t in range(0, 101, 10):
            ln = 3.0 if t % 50 == 0 else 1.8
            c.line(bx * mm, (by0 + t) * mm, (bx + ln) * mm, (by0 + t) * mm)
        c.saveState()
        c.translate((bx + 7.0) * mm, (by0 + 50) * mm)
        c.rotate(90)
        c.setFont("Helvetica", 7)
        c.drawCentredString(0, 0, "check: 100.0 mm")
        c.restoreState()
        c.showPage()
    c.save()
    return path


def check_marker_pdf(path, markers):
    """Self-check: render the sheet at 300 dpi, detect every marker, check id, orientation, size."""
    import pypdfium2 as pdfium
    det = cv2.aruco.ArucoDetector(ARUCO, cv2.aruco.DetectorParameters())
    pdf = pdfium.PdfDocument(path)
    found = {}
    px_per_mm = 300 / 25.4
    for i in range(len(pdf)):
        img = np.array(pdf[i].render(scale=300 / 72).to_pil().convert("L"))
        corners, ids, _ = det.detectMarkers(img)
        assert ids is not None, "no marker found on page %d" % (i + 1)
        for cs, mid in zip(corners, ids.flatten()):
            q = cs[0]
            edge = np.mean([np.linalg.norm(q[j] - q[(j + 1) % 4]) for j in range(4)]) / px_per_mm
            upright = q[0][1] < q[3][1] and q[0][0] < q[1][0]   # corner 0 top-left in the image
            found[int(mid)] = (edge, upright)
    want = sorted(m["id"] for m in markers)
    assert sorted(found) == want, "ids on sheet %s != %s" % (sorted(found), want)
    for mid, (edge, upright) in found.items():
        assert abs(edge - MARKER) < 0.4, "marker %d edge %.2f mm" % (mid, edge)
        assert upright, "marker %d not upright" % mid
    return found


# ----------------------------------------------------------------------------------------------
# Self-checks on the geometry
# ----------------------------------------------------------------------------------------------
def check_geometry():
    for code, cs in GEOM.items():
        outer = cs[0][1]
        assert area(outer) > 0, "%s outer contour must be CCW" % code
        po = Polygon(sample(outer))
        assert po.is_valid, "%s outer contour invalid" % code
        inner = []
        for layer, c in cs[1:]:
            assert area(c) < 0, "%s inner contour must be CW (%s)" % (code, layer)
            pi = Polygon(sample(c))
            assert pi.is_valid and po.buffer(-2.0).contains(pi), "%s: hole outside part or too close" % code
            inner.append(pi)
        for i in range(len(inner)):
            for j in range(i + 1, len(inner)):
                assert inner[i].distance(inner[j]) > 2.0, "%s: features %d and %d too close" % (code, i, j)
    for s, items in NEST.items():
        polys = []
        for code, tx, ty, rot in items:
            p = Polygon(sample(xform(GEOM[code][0][1], tx, ty, rot)))
            minx, miny, maxx, maxy = p.bounds
            assert minx >= SHEET_MARGIN - 0.5 and miny >= SHEET_MARGIN - 0.5, "sheet %d: %s off the sheet" % (s, code)
            assert maxx <= SHEET[0] - SHEET_MARGIN + 0.5 and maxy <= SHEET[1] - SHEET_MARGIN + 0.5, \
                "sheet %d: %s off the sheet" % (s, code)
            for q, qc in polys:
                assert p.distance(q) >= PART_GAP - 0.5, "sheet %d: %s too close to %s" % (s, code, qc)
            polys.append((p, code))
    counts = {}
    for items in NEST.values():
        for code, *_ in items:
            counts[code] = counts.get(code, 0) + 1
    assert counts == {k: v[1] for k, v in PARTS.items()}, "nesting counts %s" % counts
    # cradle travel stays clear of the markers, pins, clamp holes and probe holes
    feet = [Polygon([(sx * x0, -FOOT_Y / 2 - BOLT_Y_TRAVEL), (sx * x1, -FOOT_Y / 2 - BOLT_Y_TRAVEL),
                     (sx * x1, FOOT_Y / 2 + BOLT_Y_TRAVEL), (sx * x0, FOOT_Y / 2 + BOLT_Y_TRAVEL)])
            for sx in (-1, 1) for x0, x1 in [(CRADLE_X_RANGE[0] - FOOT_X / 2, CRADLE_X_RANGE[1] + FOOT_X / 2)]]
    keep = [Polygon(sample(c)) for l, c in GEOM["BT"][1:] if l in (L_POCKET, L_DRILL)]
    keep += [Polygon(sample(circle(*PIN_A, 40))), Polygon(sample(circle(*PIN_B, 40)))]
    keep += [Polygon(sample(circle(x, y, 30))) for x, y in CLAMP_HOLES]
    for f in feet:
        for k in keep:
            assert not f.intersects(k), "cradle travel hits a fixed feature"
    # bolts at every cradle position land on the T-slots
    assert TSLOT_X[0] <= CRADLE_X_RANGE[0] - BOLT_X and CRADLE_X_RANGE[1] + BOLT_X <= TSLOT_X[1]
    assert CHANNEL_X[0] <= TSLOT_X[0] - 20 and TSLOT_X[1] + 20 <= CHANNEL_X[1]   # 40 mm slot plate fits
    # the V takes the whole diameter range: contact point of D_max still on the flank
    rmax = LOG_D[1] / 2
    assert rmax / math.sqrt(2) + 20 <= V_HALF, "V too small for D_max"
    assert ROD_Y + ROD_HOLE / 2 < EW_Y - T / 2 - 4, "rod hole too close to the end web mortise"
    assert EW_Y - T / 2 - (ROD_Y + ROD_D / 2) >= 10, "no room for the strap hook between rod and end web"
    # rods: long enough for washer + nut; star knobs clear the rod ends at any y (feet shift +-60)
    rod_end = VP_GAP / 2 + T + WASHER16 + NUT16
    assert ROD_L / 2 >= rod_end + 2, "tie rod too short: needs one thread pitch past the nut"
    assert BOLT_X - KNOB_D / 2 >= max(ROD_L / 2, rod_end) + 5, "star knobs too close to the tie rods"
    assert BOLT_X - KNOB_D / 2 - (VP_GAP / 2 + T) >= 15, "no finger room between knob and V-plate"
    assert BOLT_X + TSLOT_W / 2 + 15 <= FOOT_X / 2, "foot edge too thin at the bolt slot"


def main():
    check_geometry()
    files = write_dxfs()
    markers = [marker_record(*m) for m in MARKERS]
    mdir = write_marker_files(markers)
    pdf = write_marker_pdf(markers, os.path.join(mdir, "LJ1_ArUco_markers_%s_96mm_print-100pct.pdf" % ARUCO_DICT_NAME))
    found = check_marker_pdf(pdf, markers)
    tdir, tiles = write_tile_stls(markers)
    cen = rest_log()
    js = write_rhino_json(markers, cen, tiles)
    print("DXF:", *[os.path.relpath(f, OUT) for f in files], sep="\n  ")
    print("markers on sheet:", {k: "%.2f mm" % v[0] for k, v in sorted(found.items())})
    print("print tiles (closed meshes):", os.path.relpath(tdir, OUT), len(os.listdir(tdir)), "STL")
    print("sample log centre at cradles (y, z):", [tuple(round(float(v), 1) for v in c) for c in cen])
    print("rhino data:", os.path.relpath(js, OUT))


if __name__ == "__main__":
    main()
