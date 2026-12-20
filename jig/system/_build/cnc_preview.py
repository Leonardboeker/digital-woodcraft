"""What a sheet looks like after its programs ran, read from the G-code itself (not from the nest): the regions still at
full thickness, split into parts and waste (skeleton, loose slugs) by the nest outlines, the pocket and probe-hole
floors (5 deep), the tab bridges (3 mm) and the V-bit grooves, plus the fixing screws. capture_guide.py builds and captures it in Rhino.
Plain Python (shapely):  python cnc_preview.py [sheet numbers, default 6]  ->  cnc_preview_sheetNN.json here."""
import json
import os
import sys

from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_cnc as C                                        # noqa: E402  (the same G-code reader as the check)

CNC = os.path.join(os.path.dirname(HERE), "nesting", "cnc_raptor_xsl")
NEST = json.load(open(os.path.join(os.path.dirname(HERE), "nesting", "nesting.json"), encoding="utf-8"))
W, H = NEST["sheet"]
TAB_Z, THRU_Z = -18.0, -21.0                                  # tab top; the sheet's lower face


def swept(path, r):
    """Swept disc of radius r per cutting move, with the move's lowest z."""
    moves, _, err = C.parse(path)
    assert not err, (path, err[:3])
    out = []
    for mode, a, b, *_ in moves:
        z = min(a[2], b[2])
        if mode == 1 and z < -0.01:
            g = Point(a[:2]) if a[:2] == b[:2] else LineString([a[:2], b[:2]])
            out.append((z, g.buffer(r, quad_segs=16)))
    return out


def polys(g, tol=0.05):
    g = g.simplify(tol)
    return [[[(round(x, 2), round(y, 2)) for x, y in p.exterior.coords],
             [[(round(x, 2), round(y, 2)) for x, y in i.coords] for i in p.interiors]]
            for p in getattr(g, "geoms", [g]) if p.area > 0.5]


def preview(k):
    name = "sheet%02d" % k
    sheet = next(s for s in NEST["sheets"] if s["name"] == name)
    p2 = swept(os.path.join(CNC, name + "_P2_holes_pockets_profiles.nc"), C.R)
    fix = unary_union([g for _, g in swept(os.path.join(CNC, name + "_P1_fixing_holes.nc"), C.R)])
    cut_any = unary_union([g for _, g in p2] + [fix])
    deep = unary_union([g for z, g in p2 if z <= TAB_Z + 0.01] + [fix])
    thru = unary_union([g for z, g in p2 if z <= THRU_Z] + [fix])
    full = box(0, 0, W, H).difference(cut_any)
    outlines = [unary_union([Polygon(e, h) for e, h in p["lower"] + p["upper"]]).buffer(0.5) for p in sheet["parts"]]   # [exterior, holes]
    pieces = [g for g in getattr(full, "geoms", [full]) if g.area > 0.5]
    parts = [g for g in pieces if any(g.within(o) for o in outlines)]
    waste = [g for g in pieces if not any(g.within(o) for o in outlines)]
    assert len(parts) == len(sheet["parts"]), (name, len(parts), len(sheet["parts"]))   # one piece per part
    floors = cut_any.difference(deep)                          # pockets and probe holes, 5 deep
    tabs = MultiPolygon([g for g in getattr(deep.difference(thru), "geoms", []) if g.area > 2.0])   # 3 mm bridges
    p3 = os.path.join(CNC, name + "_P3_engrave_ring_numbers.nc")
    grooves = unary_union([g for _, g in swept(p3, 0.5)]) if os.path.exists(p3) else None   # 90 deg V at 0.5 deep
    out = {"sheet": name, "size": [W, H], "parts": polys(MultiPolygon(parts)), "waste": polys(MultiPolygon(waste)),
           "floors": polys(floors), "tabs": polys(tabs),
           "grooves": polys(grooves, 0.02) if grooves else [], "screws": sheet["screws"]}
    assert abs(full.area + cut_any.area - W * H) < 1.0
    assert tabs.geoms and all(30.0 < g.length < 70.0 for g in tabs.geoms), "tab bridges of odd size"   # about 10 x 18
    fn = os.path.join(HERE, "cnc_preview_%s.json" % name)
    json.dump(out, open(fn, "w", encoding="utf-8"), separators=(",", ":"))
    print(name, {k: len(v) for k, v in out.items() if isinstance(v, list)}, "%d tab bridges" % len(tabs.geoms))


if __name__ == "__main__":
    for k in [int(a) for a in sys.argv[1:]] or [6]:
        preview(k)
