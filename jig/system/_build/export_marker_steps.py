# Rhino 8 (CPython): one STEP file per ArUco marker tile for the two-colour print, the same bodies as LJ1's STL pairs:
# the white tile (128 x 128 x 5, corners R4, the keyed corner R13) and the black inlay (0.8 deep), both in one file,
# in the print frame: face down on the plate at z 0 (the installed tile turned 180 deg about X). Bits come from
# marker_bits.json (DICT_4X4_50). Writes ../aruco_markers/ (module and station IDs) and ../aruco_markers/optional_posts/.
import json
import os

import Rhino
import Rhino.Geometry as rg
import System

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = globals().get("OUT") or os.path.join(os.path.dirname(HERE), "aruco_markers")
TILE, CELL, THICK, BLACK, GROW, TOL = 128.0, 16.0, 5.0, 0.8, 0.02, 0.001
R, KEY_R = 4.0, 13.0
GROUPS = [(0, "M1"), (10, "M2"), (20, "ST")]       # first ID of each module: 6 base markers, then 4 post markers
BITS = json.load(open(os.path.join(HERE, "marker_bits.json")))


def rrect(h, radii):
    """Closed rounded square, radii (bottom-left, bottom-right, top-right, top-left), counter-clockwise."""
    bl, br, tr, tl = radii
    pc = rg.PolyCurve()
    arc = lambda cx, cy, r, a0: rg.ArcCurve(rg.Arc(rg.Circle(rg.Plane(rg.Point3d(cx, cy, 0), rg.Vector3d.ZAxis), r),
                                                   rg.Interval(System.Math.PI * a0 / 180.0,
                                                               System.Math.PI * (a0 + 90.0) / 180.0)))
    line = lambda x0, y0, x1, y1: rg.LineCurve(rg.Point3d(x0, y0, 0), rg.Point3d(x1, y1, 0))
    for seg in (line(-h + bl, -h, h - br, -h), arc(h - br, -h + br, br, -90.0), line(h, -h + br, h, h - tr),
                arc(h - tr, h - tr, tr, 0.0), line(h - tr, h, -h + tl, h), arc(-h + tl, h - tl, tl, 90.0),
                line(-h, h - tl, -h, -h + bl), arc(-h + bl, -h + bl, bl, 180.0)):
        assert pc.Append(seg), "rounded square does not join"
    assert pc.IsClosed
    return pc


def solid(curve, z0, z1):
    b = rg.Extrusion.Create(curve, z1 - z0, True).ToBrep()
    bb = b.GetBoundingBox(True)
    b.Translate(rg.Vector3d(0, 0, z0 - bb.Min.Z))
    return b


def cells(mid, z0, z1):
    """Black cells (border included) in the print frame, each grown 0.02 mm so corner contacts join (as LJ1)."""
    h, out = 3 * CELL, []
    for r, row in enumerate(BITS[str(mid)]):
        for c, white in enumerate(row):
            if not white:   # installed cell r (from the top), c (from the left) -> print frame y = -installed y
                out.append(rg.Box(rg.Plane.WorldXY, rg.Interval(-h + c * CELL - GROW, -h + (c + 1) * CELL + GROW),
                                  rg.Interval(-h + r * CELL - GROW, -h + (r + 1) * CELL + GROW),
                                  rg.Interval(z0, z1)).ToBrep())
    return out


def union(breps):
    u = rg.Brep.CreateBooleanUnion(breps, TOL)
    assert u, "union failed"
    out = rg.Brep()
    for b in u:
        out.Append(b)
    return out


def tile(mid):
    slab = solid(rrect(TILE / 2, (KEY_R, R, R, R)), 0.0, THICK)   # the keyed top-left corner is bottom-left face down
    black = union(cells(mid, 0.0, BLACK))
    cut = rg.Brep.CreateBooleanDifference([slab], [union(cells(mid, -1.0, BLACK))], TOL)
    assert cut and len(cut) == 1, "white tile: %s pieces" % (len(cut) if cut else 0)
    white = cut[0]
    vol = lambda b: rg.VolumeMassProperties.Compute(b).Volume
    n = sum(1 for row in BITS[str(mid)] for w in row if not w)
    assert white.IsSolid and all(s.IsSolid for s in (black.GetConnectedComponents() or [black]))
    assert abs(vol(white) + vol(black) - vol(slab)) < 0.5, (mid, vol(white), vol(black), vol(slab))
    assert abs(vol(black) / (n * CELL * CELL * BLACK) - 1.0) < 0.02, (mid, vol(black), n)
    return white, black


def write_step(path, mid, white, black):
    hd = Rhino.RhinoDoc.CreateHeadless(None)
    try:
        hd.ModelUnitSystem = Rhino.UnitSystem.Millimeters
        for b, part, c in ((white, "white tile", 245), (black, "black inlay", 25)):
            a = Rhino.DocObjects.ObjectAttributes()
            a.Name = "ArUco 4x4_50 ID %d %s" % (mid, part)
            a.ColorSource = Rhino.DocObjects.ObjectColorSource.ColorFromObject
            a.ObjectColor = System.Drawing.Color.FromArgb(c, c, c)
            hd.Objects.AddBrep(b, a)
        ok = Rhino.FileIO.FileStp.Write(path, hd, Rhino.FileIO.FileStpWriteOptions())
    finally:
        hd.Dispose()
    assert ok and os.path.getsize(path) > 1000, path
    return path


written = []
for first, tag in GROUPS:
    for k in range(10):
        mid = first + k
        d = OUT if k < 6 else os.path.join(OUT, "optional_posts")
        if not os.path.isdir(d):
            os.makedirs(d)
        w, b = tile(mid)
        written.append(write_step(os.path.join(d, "aruco_4x4_50_ID%02d_%s_face_down.step" % (mid, tag)), mid, w, b))
result = {"files": len(written), "first": written[0], "last": written[-1]}
