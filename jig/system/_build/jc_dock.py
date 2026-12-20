# Rhino 8 (CPython): the system module (LJ1's base, 1400 x 700, unchanged) and the disc stand insert with the
# lobed carrier disc, the V-support and the wedges; used by every concept builder (LJ2, LJ2 on two modules, LJ2H,
# LJ3, the kit) and, for the 2D part outlines, by nest_sheets.py.
# Jig frame: origin at the top face of module 1 at its centre, +X from pin A to pin B, +Z up. Units mm.
# Only 21 mm birch plywood (CNC) and standard hardware: no bearings, no turned parts.
import math

try:
    import Rhino.Geometry as rg
except ImportError:                       # plain Python: the 2D part outlines still work (nest_sheets.py)
    rg = None

import jc_lib as J
from jc_lib import P, V, add, box, cyl, plate, rect, rrect, rrect4, stadium

T = 21.0
H = 340.0                         # turning axis: y = 0, z = 340 above the base top

# Lobed carrier disc: the rim is a 25-pin cycloid (24 round lobes = 15 deg steps). It drops into a toothed seat
# in the middle layer of the stand; a lock pin through cheek, lobe and cheek keeps it from lifting or turning.
N_LOBES = 24
CYC_R, CYC_RR, CYC_E = 289.0, 14.0, 4.0     # pin circle, pin radius, eccentricity: lobe tips R279, roots R271
R_TIP, R_ROOT = 279.0, 271.0                # checked against the curve in checks()
R_LOCK = 258.0                              # lock pin hole in every lobe
D_HOLE_DISC, D_HOLE_CHEEK = 12.5, 13.0      # bought M12 bolt (shank 11.7-12.0): play so it enters after glue-up
R_NUMBER = 236.0                            # engraved numbers (13 high) between the hand slots and the lock holes
HAND_R, HAND_ARC = (187.0, 222.0), 36.0     # four hand slots, 35 wide, 36 deg long: the grips for turning by hand
R_RING = 226.0                              # rim ring: a second 21 mm layer glued on the outboard face, R226 out to the
DISC_T = 2 * T                              # lobes, so lobes, lock holes and seat contact are 42 thick (hub 21)
SEAT_BETA, SEAT_C = 30.0, 0.5               # seat teeth reach +-30 deg from the bottom (5 lobes); 0.5 clearance
LOCK_Z = H - R_LOCK - SEAT_C                # lock holes in the cheeks: the seated disc rests SEAT_C below the axis
RELIEF, R_RELIEF = 5.0, 285.0               # relief pocket on each cheek's inner face out to R285: 52 mm slot, the
                                            # disc may tilt about 1 deg (the hybrid needs it) and slide +-5 mm
FOOT_SCREWS = [(-T / 2, -185.0), (T / 2, -100.0), (-T / 2, 100.0), (T / 2, 185.0)]   # 6 x 60 countersunk from
                                            # below, two into each seat layer: inside the foot, 20 below the seat
R_SEAT_OUT = R_TIP + 20.0                   # beyond the teeth the saddle plate stays 20 mm clear of the lobes
CHEEK_W, CHEEK_TOP = 520.0, 280.0
R_SCALLOP = 240.0                           # the cheeks cover the disc face outside R240 (lobes, lock holes)
FOOT_X, FOOT_Y = 280.0, 400.0               # 400 wide: a foot never covers a marker tile
DADO, DADO_GAP = 5.0, 0.5                   # the 84 mm block sits in a 5 mm dado across the foot, cut 0.5 wider
SADDLE_T = 2 * T                            # the toothed seat: two glued 21 mm layers, as wide as the disc rim
SANDWICH = 2 * T + SADDLE_T                 # cheek + seat (two layers) + cheek, one 84 mm block: faces at xc +- 42
KNOB_R = 20.0                               # LJ1's star knob, dia 40
BOLT_SLOT, BOLT_Y = (SANDWICH / 2 + KNOB_R + 1.0, 125.0), 150.0   # foot bolt slots along x at |x - xc| 63..125 (a
                                            # knob anywhere in them clears the block), on LJ1's slot lines
STAND_XC = (100.0 + BOLT_SLOT[0], 520.0 - BOLT_SLOT[0])   # four knobs on one half (LJ1's bolt travel x 100..520):
                                            # a stand sits anywhere at |xc| 163..457
WEB_Y, WEB_L, WEB_H = 189.5, 108.0, 200.0

# System module = LJ1's base: same outline, T-slots, pins, clamps, probes and marker pockets. Marker IDs per module.
BASE_L, BASE_W, BASE_R = 1400.0, 700.0, 15.0
MODULE_PITCH = 1400.0                       # module 2 at +1400 in x, end to end, a splice plate screwed on top
SPLICE = (160.0, 300.0)                     # splice plate size: clears pin B, pin A and the tiles
TSLOT_Y, TSLOT_W, CHANNEL_W, CHANNEL_EXTRA = 150.0, 11.0, 18.5, 22.0
SLOTS = ((-520.0, -100.0), (100.0, 520.0))  # as LJ1: bolt travel per half, channels 78..542
PIN_A, PIN_A_D = (-600.0, 0.0), 20.0
PIN_B, PIN_B_D, PIN_B_PLAY = (600.0, 0.0), 16.0, 3.0
CLAMP_HOLES, CLAMP_D = [(sx * 450.0, sy * 315.0) for sx in (-1, 1) for sy in (-1, 1)], 13.0
HANDLE_X, HANDLE_W, HANDLE_L = 670.0, 32.0, 90.0   # hand holds (slot 32 x 122)
PROBES, PROBE_D = [("P1", -520.0, -330.0), ("P2", 520.0, -330.0), ("P3", -520.0, 330.0)], 4.0
TILE, POCKET, POCKET_DEPTH = 128.0, 128.6, 5.0
TILE_XS, TILE_Y = (-620.0, 0.0, 620.0), 272.0      # as LJ1: IDs id0..id0+5
# Removable marker posts (optional): an L-bracket on the table against a module end face, tile facing out in a 5 mm
# pocket (as in the base): tile centre at z 370, its top edge 24 mm below the post top (z 458)
POST_Y, POST_L, POST_H, POST_TILE_Z = 340.0, 160.0, 500.0, 370.0
POST_CLAMP_Y, POST_KNOB_Y, POST_DOWEL_Y, POST_PIN_Z = (220.0, 319.0), 270.0, (240.0, 300.0), -21.0

KEEP_OUT = 130.0                  # no cutting this close to a disc face
VS_A, VS_DEPTH, VS_HALF = 35.0, 150.0, 150.0   # V-support plate: apex 35 above its lower edge, 90 deg V 150 deep
VS_LIFT = (20.0, 172.0)           # V-support: foot lift on the height nuts (clamp nut below; rod length above)
VS_ROD_L, VS_GAP = 250.0, 6.0     # M10 rods 250 (four cut from one 1 m threaded rod); the V clears the bark by >= 6 (vertical, 4 across the
                                  # flank: the wedge's thin end) at every index of one setting; wedges fill the rest
assert VS_ROD_L - 29.0 <= VS_LIFT[0] + T - DADO + VS_A + VS_HALF, "rod tops must stay below the V flanks at y +-150"
assert VS_LIFT[1] + 2 * T + 3.0 <= VS_ROD_L - 29.0 - 5.0 + T, "the knob needs thread at the highest lift"
WEDGE_MAX = 40.0                  # LJ1's wedge (200 long, 40 to 4 wide, 21 thick) fills gaps 4..40
X_A = -455.0                      # stand A in the one-module setups (any |xc| 163..457 works)
SAMPLE_L = 860.0                  # sample log length between the discs on one module (stand B at x 447)
SCREW_CIRCLES = {45.0: 30.0, 80.0: 30.0, 110.0: 0.0}   # radius: first angle; 6 screws 8 x 120 per circle
LOG = dict(r0=140.0, r1=118.0, bow_y=26.0, bow_z=-6.0, s_y=7.0, phase=0.4)


def screw_circle(r_end_min):
    """Largest screw circle with at least 30 mm of wood outside it."""
    return max([r for r in SCREW_CIRCLES if r_end_min - r >= 30.0] or [45.0])


def yz_plane(x):
    """Plane at x whose XY is the jig YZ: a part drawn in it is extruded along +X."""
    return rg.Plane(P(x, 0, 0), V(0, 1, 0), V(0, 0, 1))


def xy_plane(z):
    return rg.Plane(P(0, 0, z), V(1, 0, 0), V(0, 1, 0))


def lobe_angle(j):
    """Lobe j at index 0, angle in the YZ plane from +Y toward +Z: lobe 0 at 6 o'clock, turning by +15 deg about +X
    (right hand) brings lobe j+1 to 6 o'clock."""
    return math.radians(-90.0 - 15.0 * j)



def _shift(item, dx):
    if isinstance(item, tuple) and item and item[0] == "c":
        return ("c", item[1] + dx, item[2], item[3])
    return [(x + dx, y) for x, y in item]


def _cx(item):
    if isinstance(item, tuple) and item and item[0] == "c":
        return item[1]
    return sum(p[0] for p in item) / len(item)


def tile_spots(id0, x0=0.0):
    spots = [(id0 + k, x0 + x, -TILE_Y) for k, x in enumerate(TILE_XS)]
    return spots + [(id0 + 3 + k, x0 + x, TILE_Y) for k, x in enumerate(reversed(TILE_XS))]


def post_spots(id0, x0=0.0):
    """(id, x of the end face, s = outward along x, sy) for the four optional posts of a module."""
    e = BASE_L / 2
    return [(id0 + 6, x0 - e, -1, -1), (id0 + 7, x0 - e, -1, 1), (id0 + 8, x0 + e, 1, 1), (id0 + 9, x0 + e, 1, -1)]


# ----------------------------------------------------------------------------------------- lobed rim
_RIM = []


def _cycloid(n):
    N = N_LOBES + 1
    out = []
    for i in range(n):
        t = 2.0 * math.pi * i / n
        psi = math.atan2(math.sin((1 - N) * t), CYC_R / (CYC_E * N) - math.cos((1 - N) * t))
        out.append((CYC_R * math.cos(t) - CYC_RR * math.cos(t + psi) - CYC_E * math.cos(N * t),
                    -CYC_R * math.sin(t) + CYC_RR * math.sin(t + psi) + CYC_E * math.sin(N * t)))
    return out


def rim_points(per_lobe=60):
    """Rim of the lobed disc around its centre, (u, v) = (y, z - H), lobe 0 tip at 6 o'clock, counter-clockwise."""
    if not _RIM:
        pts = _cycloid(N_LOBES * per_lobe)
        n = len(pts)
        rs = [math.hypot(x, y) for x, y in pts]
        i = max(range(n), key=lambda k: rs[k])
        r0, r1, r2 = rs[i - 1], rs[i], rs[(i + 1) % n]
        den = r0 - 2.0 * r1 + r2
        frac = 0.5 * (r0 - r2) / den if den else 0.0          # parabolic refinement of the tip
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
        step = math.atan2(ax * by - ay * bx, ax * bx + ay * by)
        a_tip = math.atan2(ay, ax) + frac * step
        rot = -math.pi / 2.0 - a_tip
        c, s = math.cos(rot), math.sin(rot)
        pts = [(x * c - y * s, x * s + y * c) for x, y in pts]
        area = sum(pts[k - 1][0] * pts[k][1] - pts[k][0] * pts[k - 1][1] for k in range(n))
        _RIM.extend(pts if area > 0 else pts[::-1])
    return _RIM


def seat_points():
    """The rim offset outward by the seat clearance (normal offset), same order."""
    r = rim_points()
    n = len(r)
    out = []
    for k in range(n):
        (x0, y0), (x1, y1) = r[k - 1], r[(k + 1) % n]
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy)
        out.append((r[k][0] + SEAT_C * dy / ln, r[k][1] - SEAT_C * dx / ln))
    return out


def arc_slot(rm, w, a0, a1, n=24):
    """Curved slot on radius rm around (0, H) from angle a0 to a1 (radians, a1 > a0), width w, round ends."""
    ri, ro, h = rm - w / 2, rm + w / 2, w / 2
    pts = [(ro * math.cos(a), H + ro * math.sin(a)) for a in [a0 + (a1 - a0) * k / n for k in range(n + 1)]]
    pts += [(rm * math.cos(a1) + h * math.cos(a1 + math.pi * k / 12), H + rm * math.sin(a1) + h * math.sin(a1 + math.pi * k / 12))
            for k in range(1, 12)]
    pts += [(ri * math.cos(a), H + ri * math.sin(a)) for a in [a1 + (a0 - a1) * k / n for k in range(n + 1)]]
    pts += [(rm * math.cos(a0) + h * math.cos(a0 + math.pi + math.pi * k / 12),
             H + rm * math.sin(a0) + h * math.sin(a0 + math.pi + math.pi * k / 12)) for k in range(1, 12)]
    return pts


def hand_slot_angles(k=0):
    """Centres of the four hand slots at index k (they turn with the disc), radians."""
    return [math.radians(45.0 + 90.0 * m + 15.0 * k) for m in range(4)]


# ----------------------------------------------------------------------------------------- base
def base_holes():
    h = [("c", PIN_A[0], PIN_A[1], (PIN_A_D + 0.2) / 2),
         stadium((PIN_B[0] - PIN_B_PLAY, 0.0), (PIN_B[0] + PIN_B_PLAY, 0.0), PIN_B_D + 0.2)]
    h += [stadium((sx * HANDLE_X, -HANDLE_L / 2), (sx * HANDLE_X, HANDLE_L / 2), HANDLE_W) for sx in (-1, 1)]
    return h + [("c", x, y, CLAMP_D / 2) for x, y in CLAMP_HOLES]


def tslots(width, extra=0.0):
    return [stadium((x0 - extra, sy * TSLOT_Y), (x1 + extra, sy * TSLOT_Y), width)
            for sy in (-1, 1) for x0, x1 in SLOTS]


SPLIT_BB = True   # the bottom layer in two halves 700 x 700 (6 sheets instead of 7), butt joint at x 0 under the top layer
MODULE_DOWELS = [(x, y) for x in (-450.0, -150.0, 150.0, 450.0) for y in (-250.0, 0.0, 250.0)]   # both layers
DOWEL_L = 40.0                    # fluted beech dowel 8 x 40 in a 42 mm stack; 8 x 80 cut from a beech rod in 84


def build_dowels(lay, starts, axis, stack):
    """One wooden dowel per dia 8 through hole of a glued stack `stack` mm thick, 2 mm shorter and centred, so it
    pins every joint of the stack (two 40s end to end would leave the middle joint of an 84 mm block free).
    starts: the hole centres on the stack's first face; axis: unit vector through the stack."""
    L = DOWEL_L * int(stack // DOWEL_L)
    name = "wooden dowel 8 x 40, fluted (glued in)" if L == DOWEL_L else "wooden dowel 8 x %d, cut from a beech rod (glued in)" % L
    for p in starts:
        a = P(*p) + axis * ((stack - L) / 2)
        add(cyl(a, a + axis * L, 3.95), lay, name, "beech dowel")


def _dedup(pts):
    """Drop repeated points (rrect4 with a zero radius repeats its corner)."""
    out = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 1e-9]
    return out[:-1] if math.dist(out[0], out[-1]) < 1e-9 else out


def build_base(root, id0, x0=0.0, layers=2, mat_top="birch plywood", mat_bottom="birch plywood dark"):
    """One system module (= LJ1's base) centred at x0: top layer z -21..0 (marker pockets and probe holes in its
    upper 5 mm) and, for layers=2, the bottom layer with the T-slot channels, z -42..-21 (two halves with SPLIT_BB),
    lined up by 12 wooden dowels. Tiles flush in the pockets."""
    lay = root + "::base"
    out = _shift(rrect(-BASE_L / 2, -BASE_W / 2, BASE_L / 2, BASE_W / 2, BASE_R), x0)
    dowels = [("c", x0 + x, y, 4.0) for x, y in MODULE_DOWELS]
    thru = [_shift(h, x0) for h in base_holes() + tslots(TSLOT_W)] + dowels
    pockets = [rrect4(x - POCKET / 2, y - POCKET / 2, x + POCKET / 2, y + POCKET / 2, (3.0, 3.0, 3.0, 12.0))
               for _, x, y in tile_spots(id0, x0)]
    probes = [("c", x0 + x, y, PROBE_D / 2) for _, x, y in PROBES]
    add(plate(out, thru, T - POCKET_DEPTH, xy_plane(-T)), lay, "base top layer", mat_top)
    add(plate(out, thru + pockets + probes, POCKET_DEPTH, xy_plane(-POCKET_DEPTH)), lay, "base top layer, upper 5 mm", mat_top)
    if layers == 2:
        holes = [_shift(h, x0) for h in base_holes() + tslots(CHANNEL_W, CHANNEL_EXTRA)] + dowels
        r = BASE_R
        halves = ([(x0 - BASE_L / 2, x0, (r, 0.0, 0.0, r), " half L"), (x0, x0 + BASE_L / 2, (0.0, r, r, 0.0), " half R")]
                  if SPLIT_BB else [(x0 - BASE_L / 2, x0 + BASE_L / 2, (r, r, r, r), "")])
        assert all(sum(xa < _cx(h) < xb for xa, xb, _, _ in halves) == 1 for h in holes), "a hole on the joint at x 0"
        for xa, xb, radii, tag in halves:
            add(plate(_dedup(rrect4(xa, -BASE_W / 2, xb, BASE_W / 2, radii, 6)), [h for h in holes if xa < _cx(h) < xb], T,
                      xy_plane(-2 * T)), lay, "base bottom layer (T-slot channels)" + tag, mat_bottom)
        build_dowels(lay, [(x, y, -2 * T) for _, x, y, _ in dowels], V(0, 0, 1), 2 * T)
    for mid, x, y in tile_spots(id0, x0):
        J.marker_tile(mid, rg.Plane(P(x, y, 0), V(1, 0, 0), V(0, 1, 0)), root + "::markers")


def build_splice_plate(root, x_joint):
    """Two modules end to end: a 21 mm plate screwed on top across the joint, 8 screws 5 x 40. It stays clear of
    module 1's pin B (x 600), module 2's pin A (x 800) and the marker tiles. Line up the T-slots with a straight
    edge before screwing."""
    lay = root + "::splice plate (screwed)"
    lx, ly = SPLICE
    add(plate(rrect(x_joint - lx / 2, -ly / 2, x_joint + lx / 2, ly / 2, 8.0), (), T, xy_plane(0.0)), lay,
        "splice plate 160 x 300 (screwed across the joint)", "birch plywood light")
    for dx in (-40.0, 40.0):
        for y in (-130.0, -95.0, 95.0, 130.0):
            p = P(x_joint + dx, y, T)
            add(cyl(p, p + V(0, 0, 1.5), 5.0), lay, "screw 5 x 40 (head)", "steel")


def build_posts(root, id0, x0=0.0, ends=(-1, 1)):
    """Optional, removable marker posts at the module end faces (only if a scan shows a scale or tilt error)."""
    for mid, xe, s, sy in post_spots(id0, x0):
        if s in ends:
            build_post_module(root, mid, xe, s, sy)


def build_post_module(root, mid, xe, s, sy, mat="birch plywood light"):
    """One L-bracket post standing on the table against the end face xe of a module (outward s, side sy):
    tile plate and clamp plate glued at 90 deg; two steel dowels in the end face locate it, one star knob into a
    threaded insert holds it. Nothing of it sits on the base top."""
    lay = root + "::marker post modules (optional)"
    zt = -2 * T
    xo = xe + s * POST_L
    out = rect(min(xe, xo), zt, max(xe, xo), zt + POST_H)
    h = POCKET / 2
    cx = xe + s * POST_L / 2                                  # keyed corner R12 at the tile's keyed corner (top, x + sy h)
    pocket = rrect4(cx - h, POST_TILE_Z - h, cx + h, POST_TILE_Z + h, (3.0, 3.0, 12.0, 3.0) if sy > 0 else (3.0, 3.0, 3.0, 12.0))
    y_out, y_in = (POST_Y, POST_Y - POCKET_DEPTH) if sy > 0 else (-(POST_Y - POCKET_DEPTH), -(POST_Y - T))
    face = lambda y: rg.Plane(P(0, y, 0), V(1, 0, 0), V(0, 0, 1))          # its normal is -Y: the layers grow toward -Y
    add(plate(out, [pocket], POCKET_DEPTH, face(y_out)), lay, "marker post plate (ID %d), outer 5 mm with the tile pocket" % mid, mat)
    add(plate(out, (), T - POCKET_DEPTH, face(y_in)), lay, "marker post plate (ID %d)" % mid, mat)
    y0, y1 = sorted((sy * POST_CLAMP_Y[0], sy * POST_CLAMP_Y[1]))
    add(box(xe, y0, zt, xe + s * T, y1, 60.0), lay, "marker post clamp plate (against the end face)", mat)
    tri = [(xe + s * T, zt + 2 * T + 60.0), (xe + s * T, zt), (xe + s * 120.0, zt)]
    gy = sy * (POST_Y - T) - (T if sy > 0 else 0.0)
    add(plate(tri, (), T, rg.Plane(P(0, gy, 0), V(1, 0, 0), V(0, 0, 1))), lay, "marker post gusset", mat)
    J.star_knob((xe + s * T, sy * POST_KNOB_Y, POST_PIN_Z), (s, 0, 0), lay=lay,
                name="star knob M8, male thread (into a threaded insert in the end face)")
    c = P(xe + s * POST_L / 2, sy * POST_Y, POST_TILE_Z)       # flush in its pocket
    J.marker_tile(mid, rg.Plane(c, V(-sy, 0, 0), V(0, 0, 1)), lay + "::tiles")
    for yd in POST_DOWEL_Y:                                  # dowels stay in the end face when the post is off
        add(cyl((xe - s * 12.0, sy * yd, POST_PIN_Z), (xe + s * 10.0, sy * yd, POST_PIN_Z), 4.0),
            root + "::post locating dowels (in the base)", "steel dowel 8 x 22 (locates the post module)", "steel")
    add(J.tube((xe + s * 0.5, sy * POST_KNOB_Y, POST_PIN_Z), (xe - s * 0.2, sy * POST_KNOB_Y, POST_PIN_Z), 6.5, 4.0),
        root + "::post locating dowels (in the base)", "threaded insert M8 (for the post module knob)", "steel dark")


# ----------------------------------------------------------------------------------------- stand
def saddle_outline():
    """Middle layer: the toothed seat (the rim plus 0.5) over +-30 deg at the bottom, beyond it 20 mm clear."""
    w = CHEEK_W / 2
    z_side = H - math.sqrt(R_SEAT_OUT ** 2 - w ** 2)
    a_side = math.atan2(z_side - H, w)
    a_hi, a_lo = math.radians(-90.0 + SEAT_BETA), math.radians(-90.0 - SEAT_BETA)
    seat = sorted(((math.atan2(v, u), u, H + v) for u, v in seat_points()), reverse=True)
    seat = [(y, z) for a, y, z in seat if a_lo <= a <= a_hi]
    out = [(-w, T - DADO), (w, T - DADO), (w, z_side)]
    out += J.arc_pts(0.0, H, R_SEAT_OUT, a_side, a_hi, 16)[1:]
    out += seat
    out += J.arc_pts(0.0, H, R_SEAT_OUT, a_lo, -math.pi - a_side, 16)
    return out


def cheek_outline():
    w = CHEEK_W / 2
    yt = math.sqrt(R_SCALLOP ** 2 - (H - CHEEK_TOP) ** 2)
    a0 = math.atan2(CHEEK_TOP - H, yt)
    return ([(-w, T - DADO), (w, T - DADO), (w, CHEEK_TOP)] + J.arc_pts(0.0, H, R_SCALLOP, a0, -math.pi - a0, 48)
            + [(-w, CHEEK_TOP)])


DOWELS = [("c", sy * 165.0, 60.0, 4.0) for sy in (-1, 1)]   # dia 8 holes: one 8 x 80 beech dowel each pins cheek, both saddle plates and cheek (clear of the webs)


def foot_holes(xc=0.0):
    """Foot: four bolt slots along x on LJ1's slot lines, four countersunk screw holes into the saddle plate."""
    slots = [stadium((xc + sx * BOLT_SLOT[0], dy), (xc + sx * BOLT_SLOT[1], dy), 11.0) for sx in (-1, 1)
             for dy in (-BOLT_Y, BOLT_Y)]
    return slots + [("c", xc + x, y, 3.25) for x, y in FOOT_SCREWS]


def cheek_holes():
    return [("c", 0.0, LOCK_Z, D_HOLE_CHEEK / 2)] + DOWELS


def web_outline(xo=0.0, s=1):
    return [(xo, T), (xo, T + WEB_H), (xo + s * WEB_L, T + 10.0), (xo + s * WEB_L, T)]


def build_stand(root, xc, s, name, mat="birch plywood light", mat_saddle="birch plywood"):
    """Disc stand at x = xc (disc mid-plane). s = -1: outboard toward -X (stand A); +1: toward +X (stand B).
    Foot, toothed saddle plate (two layers), two cheeks (glued as one 84 mm block), two outboard webs, four knobs."""
    lay = root + "::" + name
    holes = foot_holes(xc)
    add(plate(rrect(xc - FOOT_X / 2, -FOOT_Y / 2, xc + FOOT_X / 2, FOOT_Y / 2, 5.0), holes, T - DADO), lay, name + " foot", mat)
    g = DADO_GAP / 2
    for x0, x1 in ((xc - FOOT_X / 2, xc - SANDWICH / 2 - g), (xc + SANDWICH / 2 + g, xc + FOOT_X / 2)):   # beside the dado
        add(plate(rrect(x0, -FOOT_Y / 2, x1, FOOT_Y / 2, 2.0), [h for h in holes if x0 < _cx(h) < x1], DADO,
                  xy_plane(T - DADO)), lay, name + " foot", mat)
    for x0 in (xc - SADDLE_T / 2, xc):
        add(plate(saddle_outline(), DOWELS, T, yz_plane(x0)), lay, name + " saddle plate (toothed seat)", mat_saddle)
    for x0 in (xc - SANDWICH / 2, xc + SADDLE_T / 2):
        add(plate(cheek_outline(), cheek_holes(), T, yz_plane(x0)), lay, name + " cheek", mat)
    build_dowels(lay, [(xc - SANDWICH / 2, y, z) for _, y, z, _ in DOWELS], V(1, 0, 0), SANDWICH)
    xo = xc + s * SANDWICH / 2
    for sy in (-1, 1):
        add(plate(web_outline(xo, s), (), T, rg.Plane(P(0, sy * WEB_Y + T / 2, 0), V(1, 0, 0), V(0, 0, 1))), lay, name + " web", mat)
    for sx, x in zip((-1, 1), vs_rod_x(xc)):   # each knob where its bolt reaches LJ1's bolt travel, else mid-slot
        x = xc + sx * sum(BOLT_SLOT) / 2 if x is None else x
        for dy in (-BOLT_Y, BOLT_Y):
            J.star_knob((x, dy, T), (0, 0, 1), lay=root + "::hardware", name="star knob M10 (stand bolt, slides in its slot)")


def build_lock_pin(root, xc, s, pulled=0.0):
    """M12 x 120 hex bolt (plain shank) as the lock pin: through cheek, the lobe at 6 o'clock and cheek, head on
    the outboard face. The seat teeth find the position; the pin keeps the disc from lifting or turning."""
    z = LOCK_Z
    x_head = xc + s * SANDWICH / 2 + s * pulled
    J.bolt((x_head, 0.0, z), (-s, 0, 0), 120.0, lay=root + "::hardware", name="lock pin: M12 x 120 bolt, plain shank")
    J.hex_prism((x_head - s * 110.0, 0.0, z), (-s, 0, 0), 19.0, 10.0, root + "::hardware",
                "M12 wing nut on the last 10 mm of thread (6 turns off): the pin cannot fall out")



# ----------------------------------------------------------------------------------------- V-support
V_DOWELS = [(-160.0, 110.0), (160.0, 110.0)]   # (y, z above the plate's lower edge), in the V's horns


def v_plate_outline(zb=0.0):
    """V-support plate in (y, z): 400 wide as the foot, apex VS_A above the lower edge, top corners rounded, the
    apex rounded R5 (an 8 mm cutter cannot cut a sharp inside corner; the log rests on the flanks, never there)."""
    w, zt, r, ra = FOOT_Y / 2, zb + VS_A + VS_DEPTH, 12.0, 5.0
    out = [(-w, zb), (w, zb)]
    out += J.arc_pts(w - r, zt - r, r, 0.0, math.pi / 2, 6)
    out += [(VS_HALF, zt)] + J.arc_pts(0.0, zb + VS_A + ra * math.sqrt(2.0), ra, -math.pi / 4, -3 * math.pi / 4, 6)
    out += [(-VS_HALF, zt)]
    out += J.arc_pts(-w + r, zt - r, r, math.pi / 2, math.pi, 6)
    return out


def vs_rod_x(xc, x_mod=None):
    """Bolt or rod x per side for a foot at xc (stand or V-support): inside the foot slot (|x - xc| 63..125) and
    inside LJ1's bolt travel of the module at x_mod (default: the module under xc); None where it cannot reach."""
    if x_mod is None:
        x_mod = MODULE_PITCH * round(xc / MODULE_PITCH)
    out = []
    for sx in (-1, 1):
        a, b = sorted((xc + sx * BOLT_SLOT[0], xc + sx * BOLT_SLOT[1]))
        best = None
        for x0, x1 in SLOTS:
            lo, hi = max(a, x0 + x_mod), min(b, x1 + x_mod)
            if hi >= lo:
                best = (lo + hi) / 2.0
        out.append(best)
    return out


def vs_touch(info, x, k_list=range(24)):
    """Apex height at which a 90 deg V at y = 0 first touches the log section at jig x, per index k (15 deg
    steps about the turning axis): min over the section of z - |y|."""
    xl = x - info["x_mid"]
    cy, cz = info["centre"](xl)
    ths = [math.radians(a) for a in range(0, 360, 2)]
    sec = [(cy + info["radius"](xl, t) * math.cos(t), cz + info["radius"](xl, t) * math.sin(t)) for t in ths]
    out = []
    for k in k_list:
        c, s_ = math.cos(math.radians(15.0 * k)), math.sin(math.radians(15.0 * k))
        out.append(min(H + (py * s_ + pz * c) - abs(py * c - pz * s_) for py, pz in sec))
    return out


def build_v_support(root, xc, z_apex, name="V-support", x_mod=None, mat="birch plywood light", mat_v="birch plywood"):
    """Adjustable V-support (mid support in the cell, mounting support at the station): the stand foot (same part),
    a V-block of four glued V-plates in its dado, floating on four M10 rods: nut in the T-slot channel, clamp nut
    on the module top, height nut under the foot, star knob on top. z_apex: the V apex height. Returns the lift."""
    lay = root + "::V-supports"
    hw = lay + "::hardware"
    h = z_apex - (T - DADO) - VS_A
    assert VS_LIFT[0] - 1e-6 <= h <= VS_LIFT[1] + 1e-6, "V-support lift %.1f outside %s" % (h, VS_LIFT)
    rx = vs_rod_x(xc, x_mod)
    assert None not in rx, "V-support at x %.0f: a rod side misses the T-slots" % xc
    holes = foot_holes(xc)
    add(plate(rrect(xc - FOOT_X / 2, -FOOT_Y / 2, xc + FOOT_X / 2, FOOT_Y / 2, 5.0), holes, T - DADO, xy_plane(h)),
        lay, name + " foot (the stand foot)", mat)
    g = DADO_GAP / 2
    for x0, x1 in ((xc - FOOT_X / 2, xc - SANDWICH / 2 - g), (xc + SANDWICH / 2 + g, xc + FOOT_X / 2)):
        add(plate(rrect(x0, -FOOT_Y / 2, x1, FOOT_Y / 2, 2.0), [q for q in holes if x0 < _cx(q) < x1], DADO,
                  xy_plane(h + T - DADO)), lay, name + " foot", mat)
    zb = h + T - DADO
    dowels = [("c", y, zb + z, 4.0) for y, z in V_DOWELS]
    for k in range(4):
        add(plate(v_plate_outline(zb), dowels, T, yz_plane(xc - SANDWICH / 2 + k * T)), lay, name + " V-plate",
            mat_v if k % 2 else mat)
    build_dowels(lay, [(xc - SANDWICH / 2, y, z) for _, y, z, _ in dowels], V(1, 0, 0), SANDWICH)
    for x in rx:
        for y in (-BOLT_Y, BOLT_Y):
            add(cyl((x, y, -29.0), (x, y, VS_ROD_L - 29.0), 5.0), hw, "threaded rod M10 x %d (V-support)" % VS_ROD_L, "steel")
            J.hex_prism((x, y, -29.0), (0, 0, 1), 17.0, 8.0, hw, "hex nut M10 in the T-slot channel")
            add(cyl((x, y, 0.0), (x, y, 2.0), 10.0), hw, "washer M10", "steel")
            J.hex_prism((x, y, 2.0), (0, 0, 1), 17.0, 8.0, hw, "clamp nut M10 (holds the rod to the module)")
            J.hex_prism((x, y, h - 10.0), (0, 0, 1), 17.0, 8.0, hw, "height nut M10 (sets the V)", "accent red")
            add(cyl((x, y, h - 2.0), (x, y, h), 10.0), hw, "washer M10", "steel")
            J.star_knob((x, y, h + T), (0, 0, 1), lay=hw, name="star knob M10 (V-support)")
    return h


def vs_settings(touch, gap=VS_GAP, band=WEDGE_MAX * math.sqrt(2.0)):
    """Fewest V heights that cover every index with a vertical gap in gap..band (a wedge across the flank fills
    4..40, i.e. 5.7..56.6 vertical): greedy over the sorted touch heights."""
    out = []
    for t in sorted(touch):
        if not out or t - out[-1] > band:
            out.append(t - gap)
    return out


def build_wedges(root, xc, z_apex, info, k=0):
    """LJ1's wedges at index k, one per flank, pushed down the flank (thin end first) until they touch the bark;
    a flank whose gap is outside 4..40 gets none. Returns the normal gaps (left, right)."""
    xl = xc - info["x_mid"]
    cy, cz = info["centre"](xl)
    c, s_ = math.cos(math.radians(15.0 * k)), math.sin(math.radians(15.0 * k))
    pts = []
    for a in range(0, 360, 1):
        t = math.radians(a)
        py, pz = cy + info["radius"](xl, t) * math.cos(t), cz + info["radius"](xl, t) * math.sin(t)
        pts.append((py * c - pz * s_, H + py * s_ + pz * c))
    gaps = []
    for sg in (-1, 1):                      # left flank (y < 0), right flank (y > 0)
        u, n = (sg / math.sqrt(2.0), 1 / math.sqrt(2.0)), (-sg / math.sqrt(2.0), 1 / math.sqrt(2.0))
        best = None
        for y, z in pts:
            s_c, d = (y - 0.0) * u[0] + (z - z_apex) * u[1], (y - 0.0) * n[0] + (z - z_apex) * n[1]
            if 0.0 <= s_c <= VS_DEPTH * math.sqrt(2.0) and (best is None or d < best[1]):
                best = (s_c, d)
        gaps.append(round(best[1], 1) if best else None)
        if not best or not 4.0 <= best[1] <= WEDGE_MAX:
            continue
        s_top = best[0] + (40.0 - best[1]) / 0.18          # thickness 40 - 0.18 u along the wedge
        loc = [(0.0, 0.0), (200.0, 0.0), (200.0, 4.0), (0.0, 40.0)]
        to = lambda uu, vv: (u[0] * (s_top - uu) + n[0] * vv, z_apex + u[1] * (s_top - uu) + n[1] * vv)
        hy, hz = to(28.0, 14.0)
        add(plate([to(a, b) for a, b in loc], [("c", hy, hz, 5.0)], T, yz_plane(xc - T / 2)), root + "::wedges (LJ1)",
            "wedge (LJ1 W, 200 x 40-4), pushed down the flank", "birch plywood dark")
    return gaps


# ----------------------------------------------------------------------------------------- disc and log
DISC_DOWELS, R_DOWEL = 6, 240.0       # hub and rim ring: 10 mm inside the ring's opening edge (R226)


def disc_dowels():
    """Six dia 8 dowel holes (y, z) through hub and rim ring, half way between two lobes: clear of the numbers and
    the lock holes."""
    angles = [lobe_angle(N_LOBES // DISC_DOWELS * k) - math.pi / N_LOBES for k in range(DISC_DOWELS)]
    return [("c", R_DOWEL * math.cos(a), H + R_DOWEL * math.sin(a), 4.0) for a in angles]


def disc_holes():
    """Disc holes in (y, z) around the axis at z = H: a lock hole in every lobe, three screw circles (8.5), three
    T-nut holes for the push bolts (12), the centre hole (4) and the four hand slots."""
    holes = [("c", R_LOCK * math.cos(lobe_angle(j)), H + R_LOCK * math.sin(lobe_angle(j)), D_HOLE_DISC / 2)
             for j in range(N_LOBES)]
    for r, a0 in SCREW_CIRCLES.items():
        holes += [("c", r * math.cos(math.radians(a0 + 60 * k)), H + r * math.sin(math.radians(a0 + 60 * k)), 4.25)
                  for k in range(6)]
    holes += [("c", 60 * math.cos(math.radians(120 * k)), H + 60 * math.sin(math.radians(120 * k)), 6.0) for k in range(3)]
    holes.append(("c", 0.0, H, 2.0))
    ha = math.radians(HAND_ARC / 2)
    return holes + [arc_slot(sum(HAND_R) / 2, HAND_R[1] - HAND_R[0], a - ha, a + ha) for a in hand_slot_angles()]


def ring_holes():
    """Rim ring: the inner circle R226 and the 24 lock holes (as in the disc)."""
    return [("c", 0.0, H, R_RING)] + [("c", R_LOCK * math.cos(lobe_angle(j)), H + R_LOCK * math.sin(lobe_angle(j)),
                                       D_HOLE_DISC / 2) for j in range(N_LOBES)]


def build_disc(lay, xc, s, screw_r, name, mat="birch plywood dark"):
    """Lobed carrier disc (tips R279) at x = xc, outer face toward s: the disc (hub layer, 21) on the inboard side
    and a rim ring (21, R226 out to the lobes) glued on the outboard side, so lobes, lock holes and the seat contact
    are 42 thick. 24 lobes with a lock hole each, four hand slots, three screw circles, three T-nut holes for push
    bolts (R60), numbers on the ring: the number at 12 o'clock is the index."""
    rim = [(u, H + v) for u, v in rim_points()]
    x_hub, x_ring = (xc - T, xc) if s > 0 else (xc, xc - T)
    dowels = disc_dowels()
    add(plate(("s", rim[::4]), disc_holes() + dowels, T, yz_plane(x_hub)), lay, name, mat)   # one smooth rim face, not 1440 facets
    add(plate(("s", rim[::4]), ring_holes() + dowels, T, yz_plane(x_ring)), lay, name + " rim ring (glued on)", mat)
    build_dowels(lay, [(xc - T, y, z) for _, y, z, _ in dowels], V(1, 0, 0), DISC_T)
    face, hub_face = xc + s * T, xc               # ring outer face (numbers); hub outer face (screw heads, bolts)
    n = V(s, 0, 0)
    for j in range(N_LOBES):
        a = lobe_angle(j)
        r_hat = V(0, math.cos(a), math.sin(a))
        J.text_inlay(str((j + 12) % N_LOBES), P(face + s * 0.3, R_NUMBER * math.cos(a), H + R_NUMBER * math.sin(a)),
                     rg.Vector3d.CrossProduct(r_hat, n), r_hat, 13.0, lay, name + " index number")
    a0 = SCREW_CIRCLES[screw_r]
    for k in range(6):
        a = math.radians(a0 + 60 * k)
        p = P(hub_face, screw_r * math.cos(a), H + screw_r * math.sin(a))
        add(cyl(p, p + n * 4.0, 10.0), lay, "wood screw 8 x 120, washer head", "steel")
    for k in range(3):
        a = math.radians(120 * k)
        J.hex_prism(P(hub_face, 60 * math.cos(a), H + 60 * math.sin(a)), (s, 0, 0), 17.0, 6.4, lay,
                    "push bolt M10 (T-nut in the disc)")


WITNESS = ((-0.30, 75.0), (0.05, 110.0), (0.33, 60.0))   # (x / L, angle): cup washers for the spike check


def build_cartridge(root, x_a, x_b, log_kw=None, witness=WITNESS, disc_b=True):
    """Log plus two discs: one unit that moves between docks. disc_b=False: only disc A, the log ends rough at x_b
    (the hybrid). Returns sizes for the checks."""
    log_kw = dict(LOG, **(log_kw or {}))
    lay = root + "::cartridge (log + discs)"
    xa_in, xb_in = x_a + DISC_T / 2, (x_b - DISC_T / 2 if disc_b else x_b)
    L = xb_in - xa_in
    xm = (xa_in + xb_in) / 2
    closed, centre, radius = J.add_log(lay, rg.Transform.Translation(xm, 0, H), "sample log", L=L, **log_kw)
    ths = [math.radians(k) for k in range(0, 360, 5)]
    ends = {}
    for key, x in (("A", -L / 2), ("B", L / 2)):
        rs = [radius(x, th) for th in ths]
        ends[key] = (min(rs), max(rs))
    sr = {k: screw_circle(v[0]) for k, v in ends.items()}
    build_disc(lay, x_a, -1, sr["A"], "carrier disc A")
    if disc_b:
        build_disc(lay, x_b, 1, sr["B"], "carrier disc B")
    swing, swing_keep = 0.0, 0.0              # whole log, and inside the keep-outs (next to cheeks, webs, knobs)
    for i in range(241):
        x = -L / 2 + L * i / 240.0
        cy, cz = centre(x)
        r = max(math.hypot(cy + radius(x, th) * math.cos(th), cz + radius(x, th) * math.sin(th)) for th in ths)
        swing = max(swing, r)
        if abs(x) >= L / 2 - KEEP_OUT:
            swing_keep = max(swing_keep, r)
    if witness:
        for xr, deg in witness:
            x, th = xr * L, math.radians(deg)
            cy, cz = centre(x)
            r = radius(x, th)
            nrm = V(0, math.cos(th), math.sin(th))
            p = P(xm + x, cy + r * math.cos(th), H + cz + r * math.sin(th))
            add(cyl(p - nrm * 1.0, p + nrm * 3.0, 10.0), lay, "witness point (cup washer, spike check)", "steel")
    return {"L": L, "x_mid": xm, "end_r": ends, "screw_r": sr, "swing_r": swing, "swing_keep": swing_keep,
            "centre": centre, "radius": radius}


def build_keepout(root, x_a, x_b, info):
    lay = root + "::keep-out"
    ra, rb = info["end_r"]["A"][1] + 30.0, info["end_r"]["B"][1] + 30.0
    xa, xb = x_a + DISC_T / 2, x_b - DISC_T / 2
    add(cyl((xa, 0, H), (xa + KEEP_OUT, 0, H), ra), lay, "keep-out 130 mm, end A", "keep-out red")
    add(cyl((xb - KEEP_OUT, 0, H), (xb, 0, H), rb), lay, "keep-out 130 mm, end B", "keep-out red")


def build_swing(root, x, r, w=7.0, mat="accent red", name="largest allowed swing radius"):
    add(J.tube((x, 0, H), (x - 2.0, 0, H), r + w, r - w), root + "::swing circle", "%s R%d" % (name, r), mat)


def build_frame(root, z0=4.5, x0=-760.0, x1=760.0):
    """Axes at the jig frame origin, letters facing -Y, and the turning axis from x0 to x1."""
    lay = root + "::jig frame"
    for d, m, length, letter, at in (((1, 0, 0), "accent red", 230.0, "X", (200.0, 0.0, 80.0)),
                                     ((0, 1, 0), "axis green", 140.0, "Y", (-110.0, 130.0, 60.0)),
                                     ((0, 0, 1), "axis blue", 240.0, "Z", (55.0, 0.0, 250.0))):
        o = P(0, 0, z0)
        e = o + V(*d) * length
        add(cyl(o, e, 5.0), lay, "jig frame axis " + letter, m)
        add(J.cone(e, e + V(*d) * 45.0, 12.0), lay, "jig frame arrow " + letter, m)
        J.text_inlay(letter, at, (1, 0, 0), (0, 0, 1), 55.0, lay, "jig frame letter " + letter, m)
    add(cyl((x0, 0, H), (x1, 0, H), 8.0), lay, "turning axis (y 0, z 340)", "steel dark")


def build_table(root, lx=2400.0, ly=1200.0, z_top=-2 * T, x_c=0.0):
    add(box(x_c - lx / 2, -ly / 2, z_top - 50.0, x_c + lx / 2, ly / 2, z_top), root + "::context table placeholder",
        "robot table placeholder (real size and pattern unknown)", "table")


# ----------------------------------------------------------------------------------------- checks
def footprint_stand(xc):
    """Plan rectangles of a stand above the base: foot, and cheek block with the disc (R279 reaches furthest)."""
    w = max(CHEEK_W / 2, R_TIP)
    return [(xc - FOOT_X / 2, -FOOT_Y / 2, xc + FOOT_X / 2, FOOT_Y / 2),
            (xc - SANDWICH / 2, -w, xc + SANDWICH / 2, w)]


def rect_dist(r, x, y):
    dx = max(r[0] - x, 0.0, x - r[2])
    dy = max(r[1] - y, 0.0, y - r[3])
    return math.hypot(dx, dy)


def rect_overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 0 and min(a[3], b[3]) - max(a[1], b[1]) > 0


def stand_positions(n=34):
    """Every stand position on one module: |xc| 163..457 on both halves."""
    xs = [STAND_XC[0] + (STAND_XC[1] - STAND_XC[0]) * k / float(n) for k in range(n + 1)]
    return xs + [-x for x in xs]


def log_length_ranges(modules):
    """Union of log lengths between the discs for stands on 1 or 2 modules (stand A on module 1)."""
    halves = [(o + a, o + b) for o in [MODULE_PITCH * m for m in range(modules)]
              for a, b in ((-STAND_XC[1], -STAND_XC[0]), STAND_XC)]
    spans = []
    for ha in halves[:2]:
        for hb in halves:
            lo = max(hb[0] - ha[1], FOOT_X) - DISC_T
            hi = hb[1] - ha[0] - DISC_T
            if hi > lo:
                spans.append((lo, hi))
    spans.sort()
    merged = [list(spans[0])]
    for lo, hi in spans[1:]:
        if lo <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    return [(round(a), round(b)) for a, b in merged]


def checks(id0, info=None):
    c = {}
    rim = rim_points()
    rs = [math.hypot(u, v) for u, v in rim]
    c["rim tip, root radius (R279, R271)"] = (round(max(rs), 2), round(min(rs), 2))
    c["lock hole in the cheeks to the scallop (>= 10)"] = round(H - LOCK_Z - D_HOLE_CHEEK / 2 - R_SCALLOP, 2)
    hy, hz = R_LOCK * math.cos(lobe_angle(0)), R_LOCK * math.sin(lobe_angle(0))
    c["lock hole to the rim, nearest point (>= 12)"] = round(min(math.hypot(u - hy, v - hz) for u, v in rim) - D_HOLE_DISC / 2, 2)
    c["number band to hand slot / lock hole (>= 5)"] = (round(R_NUMBER - 6.5 - HAND_R[1], 1),
                                                        round(R_LOCK - D_HOLE_DISC / 2 - (R_NUMBER + 6.5), 1))
    c["ring inner edge to hand slot, to number band (>= 3)"] = (round(R_RING - HAND_R[1], 1), round(R_NUMBER - 6.5 - R_RING, 1))
    c["ring inner edge to screw circle R110 + head (>= 90)"] = round(R_RING - max(SCREW_CIRCLES) - 10.0, 1)
    c["hand slot inside edge to a log end of R175 (>= 10)"] = round(HAND_R[0] - 175.0, 1)
    c["lobes in the seat (5)"] = sum(1 for j in range(-12, 12) if abs(15.0 * j) <= SEAT_BETA + 1e-9)
    c["saddle plate under the seat bottom (>= 30)"] = round(H - R_TIP - SEAT_C - (T - DADO), 1)
    c["lobe tip over the foot top (>= 25)"] = round(H - R_TIP - T, 1)
    c["lobes to the saddle plate beyond the teeth, lifted 8.5 (>= 8)"] = round(R_SEAT_OUT - R_TIP - 8.5, 1)
    c["saddle plate height at the block edge"] = round(H - math.sqrt(R_SEAT_OUT ** 2 - (CHEEK_W / 2) ** 2), 1)
    c["log lengths between the discs, 1 module"] = log_length_ranges(1)
    c["log lengths between the discs, 2 modules"] = log_length_ranges(2)
    tiles = [(x - TILE / 2, y - TILE / 2, x + TILE / 2, y + TILE / 2) for _, x, y in tile_spots(id0)]
    feats = [("clamp", x, y, CLAMP_D / 2) for x, y in CLAMP_HOLES] + [(n, x, y, PROBE_D / 2) for n, x, y in PROBES]
    feats += [("pin A", PIN_A[0], 0, 10.1), ("pin B", PIN_B[0], 0, 8.1)]
    c["tile to nearest hole (>= 10)"] = round(min(rect_dist(t, x, y) - r for t in tiles for _, x, y, r in feats), 1)
    worst = min(rect_dist(r, x, y) for xc in stand_positions() for r in footprint_stand(xc)[1:] for _, x, y in PROBES)
    c["probe to cheek block or disc, any stand position (>= 45)"] = round(worst, 1)
    c["a stand covers a tile in plan (foot, block or disc), any position"] = any(
        rect_overlap(r, t) for xc in stand_positions() for r in footprint_stand(xc) for t in tiles)
    def reach(a, b):                      # a foot slot (a..b along x) overlaps the bolt travel of an LJ1 slot
        return any(min(b, x1) - max(a, x0) >= 0 for x0, x1 in SLOTS)
    c["stand bolts reach LJ1's slots, any position |xc| 163..457"] = all(
        reach(xc + BOLT_SLOT[0], xc + BOLT_SLOT[1]) and reach(xc - BOLT_SLOT[1], xc - BOLT_SLOT[0])
        for xc in stand_positions())
    # index labels: after turning to index k, lobe k is at 6 o'clock (pinned) and the number at 12 o'clock reads k
    bad = []
    for k in range(N_LOBES):
        zs = [(math.sin(lobe_angle(j) + math.radians(15.0 * k)), j) for j in range(N_LOBES)]
        top, bottom = max(zs)[1], min(zs)[1]
        if (top + 12) % N_LOBES != k or bottom != k:
            bad.append(k)
    c["index k: number at 12 o'clock = k and lobe k pinned at 6 o'clock (bad list)"] = bad
    c["posts stand outside the base (end faces)"] = all(abs(xe) >= BASE_L / 2 for _, xe, _, _ in post_spots(id0))
    ax = rg.Line(P(-1000, 0, H), P(1000, 0, H))
    p = P(123.4, -56.7, 210.9)
    q = P(p.X, p.Y, p.Z)
    for k in range(24):
        q.Transform(rg.Transform.Rotation(math.radians(15.0), ax.Direction, ax.From))
    c["24 x 15 deg round trip error (< 1e-6)"] = p.DistanceTo(q)
    if info:
        c["log end radii A, B (min, max)"] = {k: (round(v[0], 1), round(v[1], 1)) for k, v in info["end_r"].items()}
        r_end = max(v[1] for v in info["end_r"].values())
        c["log end r + 20 <= scallop R240 (fits); r <= 175 keeps the hand slots free (12 mm)"] = (
            r_end + 20.0 <= R_SCALLOP, r_end <= HAND_R[0] - 12.0)
        c["swing radius between the keep-outs (<= H - 30 = 310)"] = round(info["swing_r"], 1)
        c["swing radius inside the keep-outs (<= 175: cheeks, webs, knobs; also lets the cartridge drop in)"] = \
            round(info["swing_keep"], 1)
        c["screw circle per end"] = info["screw_r"]
    return c
