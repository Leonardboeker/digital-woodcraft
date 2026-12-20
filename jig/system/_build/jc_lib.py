# Rhino 8 (CPython): shared helpers for the log jig concept models. Units mm; Rhino world = jig frame.
# Imported by the concept builders in this folder; each builder puts its own folder on sys.path first.
# Without Rhino (plain Python) only the 2D outline helpers work: nest_sheets.py uses them.
import json
import math
import os

try:
    import Rhino
    import Rhino.Geometry as rg
    import System
    import System.Drawing as sd
    import scriptcontext as sc
    doc = sc.doc
    MS = Rhino.DocObjects.ActiveSpace.ModelSpace
except ImportError:                       # plain Python (nest_sheets.py): only the 2D outline helpers work
    Rhino = rg = System = sd = sc = doc = MS = None

TOL = 0.01
HERE = os.path.dirname(os.path.abspath(__file__))
BITS = json.load(open(os.path.join(HERE, "marker_bits.json")))

PALETTE = {  # material name: diffuse colour
    "birch plywood": (226, 201, 158),
    "birch plywood dark": (204, 177, 133),
    "birch plywood light": (236, 216, 178),
    "beech dowel": (196, 140, 88),
    "steel": (150, 153, 160),
    "steel dark": (95, 98, 105),
    "steel painted": (70, 110, 150),
    "black plastic": (30, 30, 30),
    "strap": (235, 120, 20),
    "log bark": (112, 80, 54),
    "log end grain": (214, 182, 136),
    "log section": (168, 118, 72),
    "marker white": (250, 250, 250),
    "marker black": (12, 12, 12),
    "table": (178, 180, 184),
    "accent red": (200, 40, 40),
    "axis green": (40, 150, 60),
    "axis blue": (40, 80, 200),
    "engraving": (88, 64, 42),
    "spoilboard": (150, 128, 100),
    "keep-out red": (215, 45, 45),
}
TRANSPARENT = {"keep-out red": 0.45}


# ----------------------------------------------------------------------------------------- document
def setup_doc():
    doc.AdjustModelUnitSystem(Rhino.UnitSystem.Millimeters, False)
    doc.ModelAbsoluteTolerance = TOL
    doc.ModelAngleToleranceDegrees = 1.0


def clear_layer_tree(root):
    """Delete every object on root and its sublayers (hidden and locked ones too)."""
    s = Rhino.DocObjects.ObjectEnumeratorSettings()
    s.HiddenObjects, s.LockedObjects = True, True
    for o in list(doc.Objects.GetObjectList(s)):
        p = doc.Layers[o.Attributes.LayerIndex].FullPath
        if p == root or p.startswith(root + "::"):
            doc.Objects.Delete(o.Id, True)


def col(c):
    return sd.Color.FromArgb(int(c[0]), int(c[1]), int(c[2]))


def layer(path, color=None):
    """Layer by full path 'A::B::C', made if missing; returns its index."""
    i = doc.Layers.FindByFullPath(path, -1)
    if i < 0:
        parent_id, cur = System.Guid.Empty, ""
        for name in path.split("::"):
            cur = name if not cur else cur + "::" + name
            ci = doc.Layers.FindByFullPath(cur, -1)
            if ci < 0:
                L = Rhino.DocObjects.Layer()
                L.Name = name
                L.ParentLayerId = parent_id
                ci = doc.Layers.Add(L)
            parent_id = doc.Layers[ci].Id
        i = ci
    if color is not None:
        doc.Layers[i].Color = col(color)
    return i


def material(name, c=None, transparency=0.0):
    want_c = col(c if c is not None else PALETTE[name])
    want_t = transparency or TRANSPARENT.get(name, 0.0)
    i = doc.Materials.Find(name, True)
    if i < 0:
        m = Rhino.DocObjects.Material()
        m.Name = name
        m.DiffuseColor = want_c
        m.Shine = 0.0
        m.Transparency = want_t
        i = doc.Materials.Add(m)
    elif doc.Materials[i].DiffuseColor.ToArgb() != want_c.ToArgb() or abs(doc.Materials[i].Transparency - want_t) > 1e-6:
        m = doc.Materials[i]                     # palette changed since the material was made
        m.DiffuseColor = want_c
        m.Transparency = want_t
        m.CommitChanges()
    return i


def attrs(lay, name=None, mat=None, color=None):
    a = Rhino.DocObjects.ObjectAttributes()
    a.LayerIndex = layer(lay) if isinstance(lay, str) else lay
    a.Space = MS
    if name:
        a.Name = name
    if mat is not None:
        mi = material(mat) if isinstance(mat, str) else mat
        a.MaterialIndex = mi
        a.MaterialSource = Rhino.DocObjects.ObjectMaterialSource.MaterialFromObject
        a.ObjectColor = doc.Materials[mi].DiffuseColor          # shaded views show the material colour too
        a.ColorSource = Rhino.DocObjects.ObjectColorSource.ColorFromObject
    if color is not None:
        a.ObjectColor = col(color)
        a.ColorSource = Rhino.DocObjects.ObjectColorSource.ColorFromObject
    return a


def add(geom, lay, name=None, mat=None, color=None):
    a = attrs(lay, name, mat, color)
    if isinstance(geom, rg.Brep):
        return doc.Objects.AddBrep(geom, a)
    if isinstance(geom, rg.Mesh):
        return doc.Objects.AddMesh(geom, a)
    if isinstance(geom, rg.Curve):
        return doc.Objects.AddCurve(geom, a)
    if isinstance(geom, rg.TextDot):
        return doc.Objects.AddTextDot(geom, a)
    if isinstance(geom, rg.Point3d):
        return doc.Objects.AddPoint(geom, a)
    raise TypeError("cannot add %r" % type(geom))


# ----------------------------------------------------------------------------------------- geometry
def P(x, y=0.0, z=0.0):
    return rg.Point3d(x, y, z)


def _pt(p):
    return p if isinstance(p, rg.Point3d) else P(*p)


def V(x, y=0.0, z=0.0):
    return rg.Vector3d(x, y, z)


def box(x0, y0, z0, x1, y1, z1):
    return rg.Box(rg.BoundingBox(P(min(x0, x1), min(y0, y1), min(z0, z1)),
                                 P(max(x0, x1), max(y0, y1), max(z0, z1)))).ToBrep()


def cyl(p0, p1, r):
    a, b = _pt(p0), _pt(p1)
    v = b - a
    return rg.Cylinder(rg.Circle(rg.Plane(a, v), r), v.Length).ToBrep(True, True)


def tube(p0, p1, ro, ri):
    """Hollow cylinder (a ring or pipe, e.g. the swing circle) as a revolved rectangle: robust, no boolean."""
    a, b = _pt(p0), _pt(p1)
    ax = b - a
    L = ax.Length
    pl = rg.Plane(a, ax)
    pts = [pl.PointAt(ri, 0, 0), pl.PointAt(ro, 0, 0), pl.PointAt(ro, 0, L), pl.PointAt(ri, 0, L), pl.PointAt(ri, 0, 0)]
    prof = rg.PolylineCurve(pts)
    srf = rg.RevSurface.Create(prof, rg.Line(a, b))
    return srf.ToBrep().CapPlanarHoles(TOL) or srf.ToBrep()


def cone(base_pt, tip_pt, r):
    a, b = _pt(base_pt), _pt(tip_pt)
    v = b - a
    c = rg.Cone(rg.Plane(b, -v), v.Length, r)                 # apex at the plane origin, base along the normal
    if c.ApexPoint.DistanceTo(b) > 1e-6:
        c = rg.Cone(rg.Plane(a, v), v.Length, r)
    return c.ToBrep(True)


def _crv(item, pl):
    if isinstance(item, tuple) and item and item[0] == "c":      # ("c", cx, cy, r): a true circle
        _, cx, cy, r = item
        return rg.Circle(rg.Plane(pl.PointAt(cx, cy), pl.XAxis, pl.YAxis), r).ToNurbsCurve()
    if isinstance(item, tuple) and item and item[0] == "s":      # ("s", pts): smooth closed curve through the points
        pts = [pl.PointAt(x, y) for x, y in item[1]]
        if pts[0].DistanceTo(pts[-1]) > 1e-9:
            pts.append(pts[0])                                     # RhinoCommon closes the periodic curve only then
        crv = rg.Curve.CreateInterpolatedCurve(pts, 3, rg.CurveKnotStyle.ChordPeriodic)
        if crv is None or not crv.IsClosed:
            raise Exception("smooth outline did not close")
        return crv
    pts = [pl.PointAt(x, y) for x, y in item]
    pts.append(pts[0])
    return rg.PolylineCurve(pts)


def plate(outline, holes=(), t=21.0, pl=None):
    """Planar part: outline and holes in the plane's XY (polyline point lists, ("c", cx, cy, r) or ("s", points)),
    extruded by t along the plane normal."""
    pl = pl or rg.Plane.WorldXY
    curves = System.Collections.Generic.List[rg.Curve]()
    curves.Add(_crv(outline, pl))
    for h in holes:
        curves.Add(_crv(h, pl))
    breps = rg.Brep.CreatePlanarBreps(curves, TOL)
    if not breps:
        raise Exception("planar region failed")
    face = breps[0].Faces[0]
    solid = face.CreateExtrusion(rg.LineCurve(pl.Origin, pl.Origin + pl.ZAxis * t), True)
    if solid.SolidOrientation == rg.BrepSolidOrientation.Inward:
        solid.Flip()
    return solid


def bulge_curve(pts, closed, ox=0.0, oy=0.0, z=0.0):
    """(x, y, bulge) polyline as in a DXF -> one curve: a polyline if it has no arcs, else lines and arcs joined."""
    P_ = [rg.Point3d(x + ox, y + oy, z) for x, y, _ in pts]
    n = len(pts)
    if not any(abs(b) > 1e-9 for _, _, b in (pts if closed else pts[:-1])):
        return rg.PolylineCurve(P_ + [P_[0]] if closed else P_)
    pc = rg.PolyCurve()
    for i in range(n if closed else n - 1):
        p0, p1, b = P_[i], P_[(i + 1) % n], pts[i][2]
        c = p0.DistanceTo(p1)
        if c < 1e-6:
            continue
        if abs(b) < 1e-9:
            seg = rg.LineCurve(p0, p1)
        else:   # arc through its midpoint: sagitta b * c / 2, right of the chord for b > 0 (counter-clockwise)
            s, dx, dy = b * c / 2.0, (p1.X - p0.X) / c, (p1.Y - p0.Y) / c
            seg = rg.ArcCurve(rg.Arc(p0, rg.Point3d((p0.X + p1.X) / 2 + s * dy, (p0.Y + p1.Y) / 2 - s * dx, z), p1))
        if not pc.Append(seg):
            raise Exception("segments do not join")
    if closed and not pc.IsClosed:
        raise Exception("outline does not close")
    return pc


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def ngon(n, af, rot=0.0, cx=0.0, cy=0.0):
    """Regular n-gon by its across-flats size; rot = 0 puts a flat at the bottom (-Y)."""
    rc = af / 2.0 / math.cos(math.pi / n)
    return [(cx + rc * math.cos(rot - math.pi / 2 + math.pi / n + 2 * math.pi * k / n),
             cy + rc * math.sin(rot - math.pi / 2 + math.pi / n + 2 * math.pi * k / n)) for k in range(n)]


def arc_pts(cx, cy, r, a0, a1, n=24):
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n))
            for k in range(n + 1)]


# ----------------------------------------------------------------------------------------- the log
def log_geometry(L=1300.0, r0=140.0, r1=118.0, bow_y=26.0, bow_z=-6.0, s_y=7.0, phase=0.4, knots=None,
                 dx=10.0, dth=2.5, caps=(True, True), through=None):
    """Crooked, tapered, knotty sample log along X from -L/2 to +L/2. The centres of both sawn ends lie on
    the X axis (that is the turning axis of a between-centres jig). through: a log-local x whose centre lies on the
    axis instead of the end at +L/2 (the hybrid: the axis runs from end A through the section in the V). caps: sawn
    end faces at -L/2 and +L/2 (an end hidden inside another piece stays open). Returns (bark, ends, closed,
    centre, radius)."""
    if knots is None:
        knots = [(-0.14, 1.9, 14.0, 34.0, 0.26), (0.10, 4.3, 10.0, 30.0, 0.22),
                 (0.19, 2.5, 8.0, 26.0, 0.25), (-0.43, 5.6, 12.0, 30.0, 0.30)]

    def bent(x):
        t = (x + L / 2.0) / L
        return (bow_y * math.sin(math.pi * t) + s_y * math.sin(2 * math.pi * t), bow_z * math.sin(math.pi * t))

    def centre(x):
        if through is None:
            return bent(x)
        (y0, z0), k = bent(through), (x + L / 2.0) / (through + L / 2.0)   # tilt about end A: through lands on the axis
        y, z = bent(x)
        return y - k * y0, z - k * z0

    def radius(x, th):
        t = (x + L / 2.0) / L
        r = (r0 + (r1 - r0) * t) * (1 + 0.05 * math.cos(2 * (th - (phase + 0.08 * x / (L / 2.0)))))
        for xr, t0, hgt, sx, st in knots:
            dth_ = math.atan2(math.sin(th - t0), math.cos(th - t0))
            r += hgt * math.exp(-((x - xr * L) / sx) ** 2 - (dth_ / st) ** 2)
        # bark furrows run along the trunk (slightly wavy, uneven depth), not around it
        r += 1.7 * furrow(x, th) + 0.6 * math.sin(11 * th - x / 170.0 + 1.7) + 0.4 * math.sin(x / 53.0 + 2 * th)
        return r

    def furrow(x, th):
        return math.sin(19 * th + 0.6 * math.sin(x / 85.0)) * (0.65 + 0.35 * math.sin(5 * th + x / 310.0))

    nx = int(round(L / dx)) + 1
    xs = [-L / 2.0 + i * L / (nx - 1) for i in range(nx)]
    ths = [math.radians(k * dth) for k in range(int(round(360.0 / dth)))]
    nt = len(ths)
    bark, ends, closed = rg.Mesh(), rg.Mesh(), rg.Mesh()
    for x in xs:
        cy, cz = centre(x)
        for th in ths:
            r = radius(x, th)
            p = (x, cy + r * math.cos(th), cz + r * math.sin(th))
            for m in (bark, closed):
                m.Vertices.Add(*p)
            shade = 0.84 + 0.10 * furrow(x, th) + 0.05 * math.sin(x / 140.0 + th) + 0.03 * math.sin(11 * th - x / 170.0)
            bark.VertexColors.Add(sd.Color.FromArgb(int(110 * shade), int(78 * shade), int(52 * shade)))
    for i in range(nx - 1):
        for k in range(nt):
            a, b = i * nt + k, i * nt + (k + 1) % nt
            for m in (bark, closed):
                m.Faces.AddFace(a, b, b + nt, a + nt)
    # sawn end faces (fans): a separate mesh for the end-grain material, and part of the closed mesh
    for i in [j for j, c in zip((0, nx - 1), caps) if c]:
        cy, cz = centre(xs[i])
        base = ends.Vertices.Count
        for k in range(nt):
            ends.Vertices.Add(closed.Vertices[i * nt + k])
        ends.Vertices.Add(xs[i], cy, cz)
        c_e = ends.Vertices.Count - 1
        closed.Vertices.Add(xs[i], cy, cz)
        c_c = closed.Vertices.Count - 1
        for k in range(nt):
            a, b = k, (k + 1) % nt
            if i == 0:
                ends.Faces.AddFace(c_e, base + b, base + a)
                closed.Faces.AddFace(c_c, i * nt + b, i * nt + a)
            else:
                ends.Faces.AddFace(c_e, base + a, base + b)
                closed.Faces.AddFace(c_c, i * nt + a, i * nt + b)
    for m in (bark, ends, closed):
        m.Normals.ComputeNormals()
        m.Compact()
    return bark, ends, closed, centre, radius


def add_log(lay, xf=None, name="sample log", **kw):
    bark, ends, closed, centre, radius = log_geometry(**kw)
    for m in (bark, ends, closed):
        if xf is not None:
            m.Transform(xf)
    add(bark, lay, name + " bark", "log bark")
    add(ends, lay, name + " sawn ends", "log end grain")
    return closed, centre, radius


# ----------------------------------------------------------------------------------------- markers
def marker_tile(mid, pl, lay, size=128.0, cell=16.0, thick=5.0, proud=0.4):
    """Printed ArUco DICT_4X4_50 tile: the face lies in pl (pl.ZAxis out of the face, pl.YAxis = marker up),
    the white body behind it, the black cells proud of the face (no z-fighting in captures)."""
    h = size / 2.0
    body = rg.Plane(pl.Origin - pl.ZAxis * thick, pl.XAxis, pl.YAxis)   # the big top-left corner keys the tile (as LJ1)
    add(plate(rrect4(-h, -h, h, h, (4.0, 4.0, 4.0, 13.0)), (), thick, body), lay, "ArUco DICT_4X4_50 ID %d tile" % mid,
        "marker white")
    bits = BITS[str(mid)]
    m = rg.Mesh()
    half = 3 * cell
    for r in range(6):
        for c in range(6):
            if bits[r][c]:
                continue
            x0, y1 = -half + c * cell, half - r * cell
            x1, y0 = x0 + cell, y1 - cell
            n = m.Vertices.Count
            for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
                m.Vertices.Add(pl.PointAt(x, y, proud))
            m.Faces.AddFace(n, n + 1, n + 2, n + 3)
    m.Normals.ComputeNormals()
    add(m, lay, "ArUco DICT_4X4_50 ID %d black cells" % mid, "marker black")
    return [pl.PointAt(-half, half), pl.PointAt(half, half), pl.PointAt(half, -half), pl.PointAt(-half, -half)]


# ----------------------------------------------------------------------------------------- capture
def find_view():
    for v in doc.Views:
        if v.ActiveViewport.Name in ("Perspective", "Perspektive"):      # English or German Rhino
            return v
    return doc.Views.ActiveView


def set_visible(prefixes):
    """Show only the layers under the given full-path prefixes; parents are switched first, so a parent
    switched on cannot turn its other sublayers back on."""
    keep = set()
    for L in doc.Layers:
        if not L.IsDeleted and any(L.FullPath == p or L.FullPath.startswith(p + "::") for p in prefixes):
            keep.add(L.Index)
    order = sorted([L for L in doc.Layers if not L.IsDeleted], key=lambda L: L.FullPath.count("::"))
    for L in order:
        L.IsVisible = L.Index in keep or any(doc.Layers[k].FullPath.startswith(L.FullPath + "::") for k in keep)


def visible_bbox(prefixes=None):
    bb = rg.BoundingBox.Empty
    for o in doc.Objects:
        if o.Attributes.Space != MS or isinstance(o.Geometry, rg.TextDot):
            continue
        L = doc.Layers[o.Attributes.LayerIndex]
        if not L.IsVisible:
            continue
        if prefixes and not any(L.FullPath == p or L.FullPath.startswith(p + "::") for p in prefixes):
            continue
        bb.Union(o.Geometry.GetBoundingBox(True))
    return bb


def capture(fn, shown, direction=(1.0, -1.3, 0.9), target=None, lens=50, zoom=None, inflate=40.0,
            projection="perspective", width=2000, mode="rendered", aspect=None):
    """Real viewport capture. direction = from the target to the camera; projection 'top', 'front' (from -Y),
    'end' (from -X) or 'perspective'; zoom = layer prefixes to frame (default: all shown); aspect = image
    height / width (default: the viewport's; ViewCapture re-frames the zoomed view to it)."""
    set_visible(shown)
    view = find_view()
    doc.Views.ActiveView = view
    vp = view.ActiveViewport
    dm = Rhino.Display.DisplayModeDescription
    vp.DisplayMode = dm.GetDisplayMode(dm.RenderedId if mode == "rendered" else dm.ShadedId)
    bb = (rg.BoundingBox(P(*zoom[0]), P(*zoom[1])) if zoom and isinstance(zoom[0], tuple)
          else visible_bbox(zoom or shown))         # zoom: layer prefixes, or two corner points
    t = P(*target) if target else bb.Center
    if projection == "top":
        vp.ChangeToParallelProjection(True)
        vp.SetCameraLocations(t, t + V(0, 0, 8000))
        vp.CameraUp = V(0, 1, 0)
    elif projection == "front":
        vp.ChangeToParallelProjection(True)
        vp.SetCameraLocations(t, t + V(0, -8000, 0))
        vp.CameraUp = V(0, 0, 1)
    elif projection == "end":
        vp.ChangeToParallelProjection(True)
        vp.SetCameraLocations(t, t + V(-8000, 0, 0))
        vp.CameraUp = V(0, 0, 1)
    else:
        vp.ChangeToPerspectiveProjection(True, lens)
        d = V(*direction)
        d.Unitize()
        vp.SetCameraLocations(t, t + d * 8000)
        vp.CameraUp = V(0, 0, 1)
    bb.Inflate(inflate)
    vp.ZoomBoundingBox(bb)
    view.Redraw()
    Rhino.RhinoApp.Wait()
    vc = Rhino.Display.ViewCapture()
    vc.Width = width
    vc.Height = int(round(width * (aspect or vp.Size.Height / float(vp.Size.Width))))
    vc.DrawAxes, vc.DrawGrid, vc.DrawGridAxes = False, False, False
    vc.TransparentBackground = False
    bmp = vc.CaptureToBitmap(view)
    if bmp is None:
        return None
    if all(bmp.GetPixel(x, y).R > 250 for x in range(0, bmp.Width, 50) for y in range(0, bmp.Height, 50)):
        raise Exception("blank capture %d x %d px (the hidden display returns white above about 6 MPix)"
                        % (bmp.Width, bmp.Height))
    bmp.Save(fn, System.Drawing.Imaging.ImageFormat.Png)
    return fn


# ----------------------------------------------------------------------------------------- bought parts
# Simplified, recognisable models with catalogue sizes (not exact vendor geometry).
def star_knob(base, axis, d=40.0, lay="Hardware", name="star knob M10"):
    b, a = P(*base), V(*axis)
    a.Unitize()
    add(cyl(b, b + a * 3, 15.0), lay, name + " washer", "steel")
    add(cyl(b + a * 3, b + a * 23, d / 2.0), lay, name, "black plastic")


def strap_band(pts, width=35.0, lay="Hardware::strap", name="ratchet strap 35 mm", normal=(1, 0, 0)):
    """Strap as a band: polyline path pts (closed if first == last), extruded across by width along normal."""
    n = V(*normal)
    n.Unitize()
    crv = rg.PolylineCurve([P(*p) - n * (width / 2.0) for p in pts])
    srf = rg.Surface.CreateExtrusion(crv, n * width).ToBrep()
    add(srf, lay, name, "strap")
    return srf


# ----------------------------------------------------------------------------------------- outlines, bolts, text
def stadium(a, b, w, n=10):
    """Slot outline around the centre line a-b ((x, y) points), width w."""
    (x0, y0), (x1, y1) = a, b
    ang = math.atan2(y1 - y0, x1 - x0) if (x1, y1) != (x0, y0) else 0.0
    r = w / 2.0
    pts = [(x1 + r * math.cos(ang - math.pi / 2 + math.pi * k / n), y1 + r * math.sin(ang - math.pi / 2 + math.pi * k / n))
           for k in range(n + 1)]
    pts += [(x0 + r * math.cos(ang + math.pi / 2 + math.pi * k / n), y0 + r * math.sin(ang + math.pi / 2 + math.pi * k / n))
            for k in range(n + 1)]
    return pts


def rrect4(x0, y0, x1, y1, radii, n=8):
    """Rounded rectangle with its own radius per corner: (bottom-left, bottom-right, top-right, top-left)."""
    bl, br, tr, tl = radii
    pts = []
    for cx, cy, a0, r in ((x1 - br, y0 + br, -90.0, br), (x1 - tr, y1 - tr, 0.0, tr), (x0 + tl, y1 - tl, 90.0, tl),
                          (x0 + bl, y0 + bl, 180.0, bl)):
        pts += [(cx + r * math.cos(math.radians(a0 + 90.0 * k / n)), cy + r * math.sin(math.radians(a0 + 90.0 * k / n)))
                for k in range(n + 1)]
    return pts


def rrect(x0, y0, x1, y1, r, n=6):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90.0), (x1 - r, y1 - r, 0.0), (x0 + r, y1 - r, 90.0), (x0 + r, y0 + r, 180.0)):
        pts += [(cx + r * math.cos(math.radians(a0 + 90.0 * k / n)), cy + r * math.sin(math.radians(a0 + 90.0 * k / n)))
                for k in range(n + 1)]
    return pts


def hex_prism(face_pt, axis_out, af, k, lay, name, mat="steel dark"):
    """Hex head (nut, bolt head) standing on a face: across flats af, height k along axis_out."""
    pl = rg.Plane(_pt(face_pt), V(*axis_out))
    add(plate(ngon(6, af), (), k, pl), lay, name, mat)


def bolt(face_pt, axis_in, length, d=12.0, af=18.0, k=7.5, lay="Hardware", name="hex bolt"):
    """Hex bolt whose head bears on a face at face_pt; the shank runs along axis_in."""
    a = V(*axis_in)
    a.Unitize()
    f = _pt(face_pt)
    hex_prism(f, -a, af, k, lay, name + " head")
    add(cyl(f, f + a * length, d / 2.0), lay, name + " shank", "steel")


DIMSTYLE = None


def text_inlay(text, centre, xaxis, yaxis, height, lay, name, mat="engraving"):
    """Engraved text as dark planar letters centred on 'centre' in the plane (xaxis, yaxis); place centre
    0.3 mm proud of the face (no z-fighting in captures)."""
    global DIMSTYLE
    if DIMSTYLE is None:
        DIMSTYLE = Rhino.DocObjects.DimensionStyle()
        DIMSTYLE.Font = Rhino.DocObjects.Font("Arial")
        DIMSTYLE.DrawForward = False      # keep text exactly in its plane (draw-forward turned planes facing -Y upside down)
    DIMSTYLE.TextHeight = height
    c = _pt(centre)
    pl = rg.Plane(c, V(*xaxis) if not isinstance(xaxis, rg.Vector3d) else xaxis,
                  V(*yaxis) if not isinstance(yaxis, rg.Vector3d) else yaxis)
    te = rg.TextEntity.Create(text, pl, DIMSTYLE, False, 0, 0)
    srfs = te.CreateSurfaces(DIMSTYLE, 1.0, 0.0)
    bb = rg.BoundingBox.Empty
    for s_ in srfs:
        bb.Union(s_.GetBoundingBox(True))
    mv = rg.Transform.Translation(c - bb.Center)
    for s_ in srfs:
        s_.Transform(mv)
        add(s_, lay, name, mat)
    return len(srfs)


# ----------------------------------------------------------------------------------------- straps
def _hull(pts):
    """Convex hull (monotone chain) of (y, z) tuples, counter-clockwise."""
    pts = sorted(set(pts))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def strap_path(section, hooks, gap=1.5):
    """Strap path in (y, z): from the right hook over the piece to the left hook along the convex hull of the
    section (pushed out by gap) and the hooks (same idea as the LJ1 straps)."""
    cy = sum(p[0] for p in section) / len(section)
    cz = sum(p[1] for p in section) / len(section)
    pts = [(p[0] + (p[0] - cy) * gap / math.hypot(p[0] - cy, p[1] - cz),
            p[1] + (p[1] - cz) * gap / math.hypot(p[0] - cy, p[1] - cz)) for p in section]
    hl, hr = tuple(hooks[0]), tuple(hooks[1])
    hull = _hull(pts + [hl, hr])
    assert hl in hull and hr in hull, "strap hooks must lie outside the piece"
    k, path = hull.index(hr), []
    while True:
        path.append(hull[k])
        if hull[k] == hl:
            return path
        k = (k + 1) % len(hull)
