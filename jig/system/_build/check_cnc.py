"""Independent check of the machine files against nesting.json (no CAM software involved):
nesting/cnc_raptor_xsl/*.nc (CNC-STEP Raptor X-SL) and nesting/cnc_shopbot/*.sbp (ShopBot), each file on its own, and
every .sbp against its .nc (the same moves in the same order).

  dialect  .nc: only the words the IAAC CNC-STEP post writes, decimal points, spindle on before cutting, M5 M30 at the
           end, feeds inside the CNC-STEP range;  .sbp: only the commands of the IAAC ShopBot_MTC post (SA, CN, C6,
           C7, PAUSE, TR, MS, JZ, J2, M3, END), units check first, router on (C6) before cutting, C7 and END at the end,
           MS speeds inside 1.3-300 mm/s, TR at most 18000 rpm;  both: vertical drops into material at the plunge
           feed (on the ShopBot the Z speed of MS);
  safety   no rapid below the transfer height except straight down to 1-2 mm above the top, deepest Z -22,
           the tool stays on the sheet, 13 mm or more from every fixing screw while below Z 6 (P2, P3);
  shape    the swept 8 mm disc never enters part material deeper than 0.05 mm (pockets and probe holes may go 5 deep),
           every hole is plunged at its centre to its depth, every pocket is cleared, every inside profile frees its
           slug, every inside cut-out that would leave a loose piece wider than 1.5 mm is cleared through (the table has
           no vacuum), every outside profile and ring opening is cut through except its tabs (count, 10 mm wide where the
           cutter centre passes = the narrowest point, 18 at the part edge; 3 mm of wood; open space of 30 mm in
           front of every tab of an outside profile, so none sits in a slot or notch), the V-bit traces every ring
           number 0.5 deep and nothing else;
  order    operations in the planned order;  time  estimate (rapids 15 m/min, no acceleration).
Run: python check_cnc.py   (writes cnc_check.txt into both folders, exit code 1 on any failure)"""
import json
import math
import os
import re
import sys

from shapely import prepared
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import nest_sheets as NS                                   # noqa: E402

CNC = os.path.join(ROOT, "nesting", "cnc_raptor_xsl")
SBP = os.path.join(ROOT, "nesting", "cnc_shopbot")
SBP_SPEED, SBP_RPM = (1.3, 300.0), 18000.0                  # mm/s and rpm limits of the IAAC ShopBot_MTC post
SLUG_MIN = 1.5                                             # a wider loose piece must be cleared, not profiled
R, THRU, SHALLOW, SAFE = 4.0, 22.0, 5.0, 15.0
TAB_W, TAB_TOP = 10.0, -18.0
PLUNGE, FEED_RANGE, RPM_RANGE = 1000.0, (10.0, 12000.0), (18000.0, 24000.0)
SCREW_CLEAR, SCREW_H = R + 8.0 + 1.0, 6.0                  # washer head r 8 + 1 mm, checked below Z 6
TOL, RAPID = 0.05, 15000.0
WORDS = {"G0", "G1", "G21", "G64", "G90", "M3", "M5", "M7", "M8", "M9", "M30"}
EXPECT_ORDER = ["Fixing holes", "Holes 8 through", "Probe holes", "Pockets", "Inside profiles", "Inside cut-outs",
                "Parts inside ring openings", "Ring openings", "Outside profiles", "Ring numbers"]


def fine(item):
    """Exact-enough shape of a nesting item: circles at 0.001 mm chord error, arcs in 0.25 degree steps."""
    layer, kind, g = item
    if kind == "circle":
        n = max(48, math.ceil(math.pi / math.acos(1.0 - 0.001 / g[2])))
        return Polygon([(g[0] + g[2] * math.cos(2 * math.pi * k / n), g[1] + g[2] * math.sin(2 * math.pi * k / n))
                        for k in range(n)])
    if kind == "poly":
        return Polygon(NS.flatten(g, closed=True, step=0.25)).buffer(0)
    return LineString(NS.flatten(g, closed=False, step=0.25))


def loose_slug(item):
    """True when an 8 mm inside profile round the cut-out would leave a waste piece wider than SLUG_MIN."""
    mrr = fine(item).buffer(-2 * R).minimum_rotated_rectangle
    if mrr.is_empty or mrr.geom_type != "Polygon":
        return False
    xs = list(mrr.exterior.coords)
    return min(math.dist(xs[i], xs[i + 1]) for i in range(4)) > SLUG_MIN


def tab_count(item):
    """Same classes as the job builder, from the outline length."""
    L = fine(item).exterior.length
    return 3 if L < 600 else 4 if L < 1500 else 6 if L < 3000 else 8


def tab_in_the_open(piece, part, clear=30.0):
    """True when the outward normals at both ends and the middle of the tab's edge run `clear` mm without meeting the
    part again."""
    edge = piece.buffer(TOL + 0.02).intersection(part.exterior)
    segs = [g for g in getattr(edge, "geoms", [edge]) if g.length > 0]
    if not segs:
        return False
    seg = max(segs, key=lambda g: g.length)
    inner = part.buffer(-0.02)
    for f in (0.0, 0.5, 1.0):
        e = seg.interpolate(f, normalized=True)
        at = part.exterior.project(e)
        a, b = part.exterior.interpolate(at - 0.5), part.exterior.interpolate(at + 0.5)
        tx, ty = b.x - a.x, b.y - a.y
        L = math.hypot(tx, ty) or 1.0
        nx, ny = ty / L, -tx / L
        if part.contains(Point(e.x + 0.1 * nx, e.y + 0.1 * ny)):
            nx, ny = -nx, -ny
        if inner.intersects(LineString([(e.x + 0.05 * nx, e.y + 0.05 * ny), (e.x + clear * nx, e.y + clear * ny)])):
            return False
    return True


def parse(path):
    moves, ops, err = [], [], []
    pos, mode, feed, rpm, spindle, last = [None, None, None], None, None, None, False, []
    for no, line in enumerate(open(path, encoding="utf-8").read().splitlines(), 1):
        s = line.strip()
        if not s or s == "%":
            continue
        if s.startswith("("):
            m = re.match(r"\(Operation \d+: ([^\[]+?)(?:, \d+ tabs)? \[", s)
            if m:
                ops.append(m.group(1).strip())
            continue
        words = re.findall(r"([A-Z])([-+]?\d+(?:\.\d+)?)", s)
        if re.sub(r"[A-Z][-+]?\d+(?:\.\d+)?|\s", "", s):
            err.append("line %d: unreadable '%s'" % (no, s))
            continue
        w = {}
        for k, v in words:
            if k in "GM":
                code = "%s%d" % (k, int(float(v)))
                if code not in WORDS:
                    err.append("line %d: word %s is not in the post's set" % (no, code))
                if code in ("G0", "G1"):
                    mode = int(float(v))
                elif code == "M3":
                    if rpm is None or not RPM_RANGE[0] <= rpm <= RPM_RANGE[1]:
                        err.append("line %d: spindle on without a speed in %s" % (no, RPM_RANGE))
                    spindle = True
                elif code == "M5":
                    spindle = False
                last.append(code)
            else:
                w[k] = float(v)
        if "S" in w:
            rpm = w["S"]
        if "F" in w:
            feed = w["F"]
            if not FEED_RANGE[0] <= feed <= FEED_RANGE[1]:
                err.append("line %d: feed %g outside %s" % (no, feed, FEED_RANGE))
        if any(k in w for k in "XYZ"):
            new = [w.get("XYZ"[i], pos[i]) for i in range(3)]
            if None in pos:
                if not moves and None in pos and "Z" in w and len(w.keys() & set("XY")) == 0 and new[2] < SAFE - 1e-9:
                    err.append("line %d: the first move must lift Z to %g or more" % (no, SAFE))
            else:
                if min(pos[2], new[2]) < 0 and not spindle:
                    err.append("line %d: cutting with the spindle off" % no)
                moves.append((mode, tuple(pos), tuple(new), feed if mode == 1 else None, len(ops) - 1, no))
            pos = new
    if last[-2:] != ["M5", "M30"]:
        err.append("file does not end with M5, M30")
    return moves, ops, err


def parse_sbp(path):
    """ShopBot file -> the same move list as parse(): M3 = feed move (XY at the first MS value; a move in Z only runs
    at the second), J2 = rapid in XY at the current height, JZ = rapid in Z. Speeds become mm/min."""
    moves, ops, err = [], [], []
    pos, xy_f, z_f, rpm, router, last, units = [None, None, None], None, None, None, False, [], False
    for no, line in enumerate(open(path, encoding="utf-8").read().splitlines(), 1):
        s = line.split("'", 1)[0].strip() if not line.strip().startswith("'") else ""
        c = line.strip()
        if c.startswith("'"):
            m = re.match(r"'Operation \d+: (.+?)(?:, \d+ tabs)? \(", c)
            if m:
                ops.append(m.group(1).strip())
            continue
        if not s:
            continue
        if s.startswith("IF %(25)=0 THEN GOTO UNIT_ERROR"):
            units = True
            continue
        if s == "UNIT_ERROR:":
            break                                          # the units error branch after the program's END
        f = [t.strip() for t in s.split(",")]
        cmd = f[0]
        if cmd in ("SA", "PAUSE", "PAUSE 2", "&Tool = 0") or (cmd == "CN" and f[1:] == ["90"]):
            last.append(cmd)
            continue
        if cmd in ("C6", "C7"):
            router = cmd == "C6"
            last.append(cmd)
            continue
        if cmd == "END":
            last.append(cmd)
            continue
        if cmd == "TR":
            rpm = float(f[1])
            if not 0 < rpm <= SBP_RPM:
                err.append("line %d: spindle %g rpm, the ShopBot post allows up to %g" % (no, rpm, SBP_RPM))
            continue
        if cmd == "MS":
            xy_f, z_f = float(f[1]), float(f[2])
            for v in (xy_f, z_f):
                if not SBP_SPEED[0] <= v <= SBP_SPEED[1]:
                    err.append("line %d: speed %g mm/s outside %s" % (no, v, SBP_SPEED))
            continue
        if cmd not in ("M3", "J2", "JZ"):
            err.append("line %d: command '%s' is not in the post's set" % (no, cmd))
            continue
        if not units:
            err.append("line %d: a move before the units check" % no)
        vals = [float(t) if t else None for t in f[1:]]
        if cmd == "JZ":
            new, mode = [pos[0], pos[1], vals[0]], 0
        elif cmd == "J2":
            new, mode = [vals[0], vals[1], pos[2]], 0
        else:
            vals += [None] * (3 - len(vals))
            new, mode = [vals[i] if vals[i] is not None else pos[i] for i in range(3)], 1
        if None in pos:
            if not moves and cmd == "JZ" and new[2] < SAFE - 1e-9:
                err.append("line %d: the first move must lift Z to %g or more" % (no, SAFE))
        else:
            if min(pos[2], new[2]) < 0 and not router:
                err.append("line %d: cutting with the router off" % no)
            if mode == 1 and (xy_f is None or rpm is None):
                err.append("line %d: cutting before MS and TR" % no)
            z_only = abs(new[0] - pos[0]) < 1e-9 and abs(new[1] - pos[1]) < 1e-9
            feed = (z_f if z_only else xy_f) * 60.0 if mode == 1 and xy_f else None
            moves.append((mode, tuple(pos), tuple(new), feed, len(ops) - 1, no))
        pos = new
    if last[-2:] != ["C7", "END"]:
        err.append("file does not end with C7, END")
    return moves, ops, err


def same_path(nc_moves, sbp_moves):
    """The .sbp makes the same moves in the same order as the .nc (rapid or feed, end points within 0.001 mm)."""
    if len(nc_moves) != len(sbp_moves):
        return "%d moves in the .nc, %d in the .sbp" % (len(nc_moves), len(sbp_moves))
    for a, b in zip(nc_moves, sbp_moves):
        if a[0] != b[0] or max(abs(u - v) for u, v in zip(a[2], b[2])) > 1e-3:
            return ".nc line %d and .sbp line %d differ: %s %s / %s %s" % (a[5], b[5], a[0], a[2], b[0], b[2])
    return None


def check_file(path, sheet, prog):
    moves, ops, err = parse_sbp(path) if path.endswith(".sbp") else parse(path)
    by = {}
    for it in sheet["items"]:
        by.setdefault(it[0], []).append(it)
    W, H = 2500.0, 1250.0
    zmin = min(min(a[2], b[2]) for _, a, b, _, _, _ in moves)
    t = 0.0
    plunged = {}
    for mode, a, b, f, _, no in moves:
        d = math.dist(a, b)
        t += d / (RAPID if mode == 0 else f) if d else 0.0
        xy = abs(a[0] - b[0]) > 1e-9 or abs(a[1] - b[1]) > 1e-9
        for p in (a, b):
            if not (-1e-6 <= p[0] <= W + 1e-6 and -1e-6 <= p[1] <= H + 1e-6):
                err.append("line %d: off the sheet %s" % (no, p))
        if min(a[2], b[2]) < 0 and not (R - 1e-6 <= b[0] <= W - R + 1e-6 and R - 1e-6 <= b[1] <= H - R + 1e-6):
            err.append("line %d: the cutter leaves the sheet while cutting" % no)
        if mode == 0:
            if xy and min(a[2], b[2]) < SAFE - 1e-6:
                err.append("line %d: rapid across at Z %g, below the transfer height %g" % (no, min(a[2], b[2]), SAFE))
            if b[2] < 0.5 - 1e-9:
                err.append("line %d: rapid down to Z %g" % (no, b[2]))
        elif not xy and b[2] < a[2] - 1e-9 and b[2] < 0:
            key = (round(a[0], 3), round(a[1], 3))
            fresh = b[2] < plunged.get(key, 0.0) - 1e-9
            if fresh and f > PLUNGE + 0.05:                # the ShopBot post rounds 1000 mm/min to 16.667 mm/s
                err.append("line %d: drop into material at F%g, above the plunge feed %g" % (no, f, PLUNGE))
            plunged[key] = min(plunged.get(key, 0.0), b[2])
    if zmin < -THRU - 1e-6:
        err.append("deepest Z %g is below -%g" % (zmin, THRU))
    # swept 8 mm disc per depth (inclined moves count at their lowest point)
    chains, singles, cur = {}, {}, None
    low_moves = []
    for mode, a, b, f, _, no in moves:
        if min(a[2], b[2]) < SCREW_H:
            low_moves.append(LineString([a[:2], b[:2]]) if math.dist(a[:2], b[:2]) > 1e-9 else Point(a[:2]))
        if min(a[2], b[2]) >= 0:
            cur = None
            continue
        if abs(a[2] - b[2]) < 1e-9 and math.dist(a[:2], b[:2]) > 1e-9:
            z = round(a[2], 4)
            if cur is not None and cur[0] == z and cur[1][-1] == a[:2]:
                cur[1].append(b[:2])
            else:
                cur = (z, [a[:2], b[:2]])
                chains.setdefault(z, []).append(cur[1])
        else:
            cur = None
            z = round(min(a[2], b[2]), 4)
            g = LineString([a[:2], b[:2]]) if math.dist(a[:2], b[:2]) > 1e-9 else Point(a[:2])
            singles.setdefault(z, []).append(g)
    swept = {}
    for z in set(chains) | set(singles):
        geoms = [LineString(c) for c in chains.get(z, [])] + singles.get(z, [])
        swept[z] = unary_union([g.buffer(R, quad_segs=32) for g in geoms])

    def swept_le(z0):
        return unary_union([g for z, g in swept.items() if z <= z0 + 1e-6])

    res = {"moves": len(moves), "ops": ops, "zmin": round(zmin, 4), "minutes": round(t / 1.0, 1)}
    # order
    want = [o for o in EXPECT_ORDER if any(op.startswith(o) for op in ops)]
    got = []
    for op in ops:
        k = next(o for o in EXPECT_ORDER if op.startswith(o))
        if not got or got[-1] != k:
            got.append(k)
    if got != want:
        err.append("operation order %s, expected %s" % (got, want))
    # fixing screws (in place after P1)
    screws = MultiPoint([tuple(s) for s in sheet["screws"]])
    if prog != "P1" and low_moves:
        dmin = min(g.distance(screws) for g in low_moves)
        res["screw_clearance"] = round(dmin, 2)
        if dmin < SCREW_CLEAR - 1e-6:
            err.append("tool centre %.2f mm from a fixing screw below Z %g (needs %g)" % (dmin, SCREW_H, SCREW_CLEAR))
    if prog == "P3":
        curves = [fine(it) for it in by.get("09_ENGRAVE_VBIT90_DEPTH0.5", [])]
        cut = [LineString(c) for c in chains.get(-0.5, [])]
        if set(swept) != {-0.5}:
            err.append("V-bit depths %s, expected only -0.5" % sorted(swept))
        allc, allp = unary_union(curves), unary_union(cut)
        off = max((Point(p).distance(allc) for ls in cut for p in ls.coords), default=0.0)
        miss = max((allp.distance(c.interpolate(s)) for c in curves for s in [k * 0.5 for k in range(int(c.length / 0.5) + 1)]),
                   default=0.0)
        res["vbit_off_curve"], res["vbit_missed"] = round(off, 4), round(miss, 4)
        if off > 0.02 or miss > 0.02:
            err.append("V-bit path off the numbers by %.4f / numbers missed by %.4f mm" % (off, miss))
        return res, err
    # part material, depth aware
    outer = unary_union([fine(it) for it in by.get("08_OUTSIDE_D8_THRU", [])])
    nested = unary_union([fine(it) for it in by.get("06_OUTSIDE_NESTED_D8_THRU", [])])
    thru = unary_union([fine(it) for k in ("05_INSIDE_D8_THRU", "02_DRILL_D8_THRU", "07_INSIDE_OPENING_D8_THRU")
                        for it in by.get(k, [])])
    solid = outer.union(nested).difference(thru)
    shallow = unary_union([fine(it) for k in ("04_POCKET_D8_DEPTH5", "03_DRILL_D8_DEPTH5") for it in by.get(k, [])])
    deep_p = prepared.prep(solid.buffer(-TOL))
    flat_p = prepared.prep(solid.difference(shallow).buffer(-TOL))
    worst = 0.0
    for z, g in swept.items():
        pr = deep_p if z < -SHALLOW - 1e-6 else flat_p
        if pr.intersects(g):
            inter = g.intersection((solid if z < -SHALLOW - 1e-6 else solid.difference(shallow)).buffer(-TOL))
            worst = max(worst, inter.area)
            err.append("Z %g: the cutter enters part material (%.3f mm2 beyond %g mm), near %s" % (
                z, inter.area, TOL, tuple(round(v) for v in inter.representative_point().coords[0])))
    res["gouge_area_mm2"] = round(worst, 4)
    # holes
    if prog == "P1":
        want_holes = [(it, -THRU) for it in by["01_FIX_D8_THRU"]]
    else:
        want_holes = [(it, -THRU) for it in by.get("02_DRILL_D8_THRU", [])] + \
                     [(it, -SHALLOW) for it in by.get("03_DRILL_D8_DEPTH5", [])]
    for it, zd in want_holes:
        key = (round(it[2][0], 3), round(it[2][1], 3))
        if abs(plunged.get(key, 1.0) - zd) > 1e-6:
            err.append("hole at %s: deepest plunge %s, expected %g" % (key, plunged.get(key), zd))
    res["holes"] = len(want_holes)
    if prog == "P1":
        return res, err
    full = swept_le(-THRU)
    # pockets cleared to -5
    if by.get("04_POCKET_D8_DEPTH5"):
        s5 = swept_le(-SHALLOW)
        left = max(fine(it).buffer(-TOL).difference(s5).area for it in by["04_POCKET_D8_DEPTH5"])
        res["pocket_left_mm2"] = round(left, 4)
        if left > 0.01:
            err.append("a pocket keeps %.3f mm2 above -5" % left)
    # inside profiles free their slugs; cut-outs with a loose piece wider than SLUG_MIN are cleared through
    left, cleared_left, n_cleared = 0.0, 0.0, 0
    for it in by.get("05_INSIDE_D8_THRU", []):
        h = fine(it)
        if loose_slug(it):
            n_cleared += 1
            cleared_left = max(cleared_left, h.buffer(-TOL).difference(full).area)
            continue
        band = h.difference(h.buffer(-(2 * R - 0.1)))
        left = max(left, band.buffer(-TOL).difference(full).area)
    res["inside_band_left_mm2"] = round(left, 4)
    res["cut_outs_cleared"] = n_cleared
    if left > 0.01:
        err.append("an inside profile is not cut through all round (%.3f mm2 left)" % left)
    if cleared_left > 0.01:
        err.append("a cut-out keeps a loose piece (%.3f mm2 not cleared through)" % cleared_left)
    # outside profiles and ring openings: through except the tabs
    tabs_ok = 0
    tabbed = [(it, False) for k in ("06_OUTSIDE_NESTED_D8_THRU", "08_OUTSIDE_D8_THRU") for it in by.get(k, [])] + \
             [(it, True) for it in by.get("07_INSIDE_OPENING_D8_THRU", [])]
    at_tab = swept_le(TAB_TOP)
    for it, inside in tabbed:
        p = fine(it)
        band = p.difference(p.buffer(-(2 * R - 0.1))) if inside else p.buffer(2 * R - 0.1).difference(p)
        rest = band.buffer(-TOL).difference(full)
        pieces = [g for g in getattr(rest, "geoms", [rest]) if g.area > 0.5]
        n = tab_count(it)
        centre = (p.buffer(-R, quad_segs=64) if inside else p.buffer(R, quad_segs=64)).exterior   # cutter centre line
        widths = [g.buffer(TOL + 0.02).intersection(centre).length for g in pieces]
        thick = max((g.difference(at_tab).area for g in pieces), default=0.0)
        closed_in = 0 if inside else sum(not tab_in_the_open(g, p) for g in pieces)
        if closed_in:
            err.append("%s at %s: %d tab(s) without open space in front (slot or notch)" % (
                it[0][:2], tuple(round(v) for v in p.representative_point().coords[0]), closed_in))
        if len(pieces) != n or any(abs(wd - TAB_W) > 1.0 for wd in widths) or thick > 0.01:
            err.append("%s at %s: %d tab(s) of %s mm (expected %d of %g), %.3f mm2 thicker than 3 mm" % (
                it[0][:2], tuple(round(v) for v in p.representative_point().coords[0]), len(pieces),
                [round(wd, 2) for wd in widths], n, TAB_W, thick))
        else:
            tabs_ok += n
    res["tabs"] = tabs_ok
    res["parts_cut_free"] = len(tabbed)
    return res, err


def main():
    d = json.load(open(os.path.join(ROOT, "nesting", "nesting.json"), encoding="utf-8"))
    assert d["sheet"] == [2500.0, 1250.0] and d["thickness"] == 21.0
    bad_all = 0
    for folder, ext, machine in ((CNC, ".nc", "CNC-STEP Raptor X-SL"), (SBP, ".sbp", "ShopBot")):
        files = sorted(f for f in os.listdir(folder) if f.endswith(ext))
        out, bad, total = [], 0, 0.0
        for f in files:
            k = int(f[5:7])
            prog = f.split("_")[1]
            res, err = check_file(os.path.join(folder, f), d["sheets"][k - 1], prog)
            if ext == ".sbp":
                twin = os.path.join(CNC, f[:-4] + ".nc")
                diff = same_path(parse(twin)[0], parse_sbp(os.path.join(folder, f))[0]) if os.path.exists(twin) \
                    else "no .nc file to compare with"
                res["same_moves_as_nc"] = diff is None
                if diff:
                    err.append("not the same moves as the .nc: " + diff)
            total += res["minutes"]
            extra = {k2: v for k2, v in res.items() if k2 not in ("ops", "moves", "minutes")}
            out.append("%-41s %s  %6.1f min  %s" % (f, "ok  " if not err else "FAIL", res["minutes"], extra))
            out += ["    " + e for e in err[:12]] + (["    ... %d more" % (len(err) - 12)] if len(err) > 12 else [])
            bad += bool(err)
        out.append("%d files, %d failing, machining time about %.0f min (feeds as written, rapids 15 m/min, "
                   "no acceleration)" % (len(files), bad, total))
        txt = "\n".join(out)
        print(machine + "\n" + txt + "\n")
        open(os.path.join(folder, "cnc_check.txt"), "w", encoding="utf-8").write(
            "Check of the %s files against nesting.json (_build/check_cnc.py)\n\n%s\n" % (machine, txt))
        bad_all += bad
    sys.exit(1 if bad_all else 0)


if __name__ == "__main__":
    main()
