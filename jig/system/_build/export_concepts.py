# Write one clean 3dm per concept from the open working document through the file API (no save path, no plug-in list,
# no render settings). Only the concept's own layer tree goes out, with its materials; helper layers start hidden.
# Afterwards run scrub_3dm.py (a separate tool, see note 13 in README.md) on the files: it replaces the account name
# that openNURBS writes into the revision history, renames the construction planes of a German Rhino and checks for paths. Optional global: out_dir (default: the concept folder, one level up).
import os, System, Rhino
import Rhino.Geometry as rg
from Rhino.FileIO import File3dm
from Rhino.DocObjects import ObjectAttributes, ObjectEnumeratorSettings, ActiveSpace, ViewInfo, ObjectMaterialSource

HERE = os.path.dirname(os.path.abspath(__file__))
out_dir = globals().get("out_dir") or os.path.dirname(HERE)

rd = Rhino.RhinoDoc.ActiveDoc
es = ObjectEnumeratorSettings(); es.HiddenObjects = True; es.LockedObjects = True; es.ActiveObjects = True
es.ReferenceObjects = False; es.IncludeLights = False; es.IncludeGrips = False
objs = [o for o in rd.Objects.GetObjectList(es) if o.Attributes.Space == ActiveSpace.ModelSpace]
lay = {l.Index: l for l in rd.Layers if not l.IsDeleted}
# a German Rhino names its standard views differently; the files get the English names
VIEW_NAMES = {"Oben": "Top", "Drauf": "Top", "Vorne": "Front", "Rechts": "Right", "Perspektive": "Perspective"}

COMMON = (" Concept model, 19 Dec 2026, not checked for production. Units mm. Jig frame: origin at the top centre of "
          "base module 1 (LJ1's base, 1400 x 700), +X along the log, +Z up. The context table is a placeholder until the "
          "robot cell is measured. Markers: ArUco DICT_4X4_50, 96 mm black square on a 128 mm tile in a 5 mm pocket; one "
          "tile corner R13, so a tile fits only one way.")
POSTS = ("marker post modules (optional)", "post locating dowels (in the base)")
CONCEPTS = [
    ("LJ2_lobed_disc_dock_concept.3dm", "LJ2 Lobed disc dock (concept)", ("keep-out", "swing circle") + POSTS,
     (-1.0, -1.25, 0.85),
     "LJ2 Lobed disc dock: the log is screwed to two plywood discs whose rims carry 24 round lobes (a cycloid). Each "
     "disc is a 21 mm hub with a 21 mm rim ring glued on, so lobes and lock holes are 42 thick. It drops into a toothed "
     "seat between the two middle layers of a stand (cheek, two saddle plates, cheek: one 84 mm block); an M12 lock pin "
     "through cheek, lobe and cheek holds each 15 deg step. Turned by hand at the four hand slots. Turning axis along +X "
     "at y 0, z 340. Marker IDs 0-5 (optional posts 6-9). Hidden layers: keep-out (130 mm at each log end), swing "
     "circle, the optional marker posts and their dowels." + COMMON),
    ("LJ2_two_modules_long_log_concept.3dm", "LJ2 on two modules, long log (concept)", ("keep-out",),
     (-0.55, -1.35, 0.75),
     "LJ2 on two modules: module 2 at +1400, end to end, joined by a plate screwed across the joint; stand B on module "
     "2; sample log 2200 mm between the discs. Two V-supports at the third points carry the middle of the log: each "
     "V-block floats on four M10 rods in the T-slots and is set once per log; LJ1 wedges fill the gaps at each index. "
     "Marker IDs 0-5 and 10-15. Hidden layer: keep-out." + COMMON),
    ("LJ3_scan_mount_dock_concept.3dm", "LJ3 Scan and mounting dock (concept)", ("V-supports",) + POSTS,
     (-0.8, -1.4, 0.6),
     "LJ3 Scan and mounting station: a station module with the LJ2 stands and discs on a rib frame on trestles, away "
     "from the robot. The discs are screwed on here and the log is scanned while the robot works on the next one. "
     "While the discs are screwed on, the log rests on two V-supports; their V-blocks come off before the scan. "
     "Marker IDs 20-25 (optional posts 26-29). Hidden layers: V-supports (mounting only), the optional marker posts "
     "and their dowels. Trestles are context placeholders." + COMMON),
    ("LJ2H_hybrid_disc_and_V_cradle_concept.3dm", "LJ2H Hybrid: disc and V-cradle (concept)", ("keep-out",),
     (-0.75, -1.3, 0.75),
     "LJ2H Hybrid: end A of the log is screwed to one lobed disc in a disc stand (turning and 15 deg index as LJ2); "
     "end B lies in LJ1's V-cradle, raised on 21 mm risers and a shim so that the section in the V sits on the turning "
     "axis, and is held by a ratchet strap. To turn: strap and cradle knobs loose, lock pin out, turn at the disc; the "
     "cradle slides across with the log. Measure again after every turn. Turning axis along +X at y 0, z 340. Marker "
     "IDs 0-5. Hidden layer: keep-out (130 mm next to the disc)." + COMMON),
]


def in_tree(path, root):
    return path == root or path.startswith(root + "::")


def set_views(f, bb, direction):
    c = bb.Center
    d = rg.Vector3d(*direction); d.Unitize()
    for v in rd.Views.GetStandardRhinoViews():
        vp = v.ActiveViewport
        if not vp.IsParallelProjection:
            vp.SetCameraLocations(c, c + d * bb.Diagonal.Length * 2.0)
        vp.ZoomBoundingBox(bb)
        vi = ViewInfo(vp)
        vi.Name = VIEW_NAMES.get(vp.Name, vp.Name)
        assert vi.Name in ("Top", "Front", "Right", "Perspective"), vp.Name
        f.Views.Add(vi)


def build(name, root, hidden, direction, note):
    f = File3dm()
    f.Settings.ModelUnitSystem = Rhino.UnitSystem.Millimeters
    f.Settings.ModelAbsoluteTolerance = rd.ModelAbsoluteTolerance
    f.Settings.ModelAngleToleranceRadians = rd.ModelAngleToleranceRadians
    mine = [o for o in objs if in_tree(lay[o.Attributes.LayerIndex].FullPath, root)]
    # materials first, in a fixed order, so the object indices can be mapped
    used = sorted({o.Attributes.MaterialIndex for o in mine
                   if o.Attributes.MaterialSource == ObjectMaterialSource.MaterialFromObject and o.Attributes.MaterialIndex >= 0})
    mat_map, by_name = {}, {}                     # one file material per name (the work doc holds duplicates)
    for mi in used:
        src = rd.Materials[mi]
        if src.Name not in by_name:
            m = Rhino.DocObjects.Material()
            m.Name = src.Name; m.DiffuseColor = src.DiffuseColor; m.Transparency = src.Transparency; m.Shine = src.Shine
            f.AllMaterials.Add(m)
            by_name[src.Name] = (len(list(f.AllMaterials)) - 1, src.DiffuseColor.ToArgb(), src.Transparency)
        assert by_name[src.Name][1:] == (src.DiffuseColor.ToArgb(), src.Transparency), ("material differs", src.Name)
        mat_map[mi] = by_name[src.Name][0]
    lay_map = {}
    used_paths = {lay[o.Attributes.LayerIndex].FullPath for o in mine}       # empty layers (old names) stay home
    for L in sorted([l for l in lay.values() if in_tree(l.FullPath, root)
                     and any(in_tree(u, l.FullPath) for u in used_paths)], key=lambda l: l.FullPath.count("::")):
        n = Rhino.DocObjects.Layer()
        n.Name = L.Name; n.Id = L.Id; n.Color = L.Color; n.IsLocked = False
        n.IsVisible = not any(in_tree(L.FullPath, root + "::" + h) for h in hidden)
        if L.ParentLayerId != System.Guid.Empty:
            n.ParentLayerId = L.ParentLayerId
        f.AllLayers.Add(n)
        lay_map[L.Index] = [l.Index for l in f.AllLayers if l.Id == L.Id][0]
    bb = rg.BoundingBox.Empty
    for o in mine:
        s = o.Attributes
        a = ObjectAttributes()
        a.LayerIndex = lay_map[s.LayerIndex]; a.Name = s.Name; a.Visible = True
        a.ColorSource = s.ColorSource; a.ObjectColor = s.ObjectColor
        if s.MaterialIndex in mat_map and s.MaterialSource == ObjectMaterialSource.MaterialFromObject:
            a.MaterialIndex = mat_map[s.MaterialIndex]; a.MaterialSource = ObjectMaterialSource.MaterialFromObject
        f.Objects.Add(o.Geometry, a)
        if not any(in_tree(lay[s.LayerIndex].FullPath, root + "::" + h) for h in hidden):
            bb.Union(o.Geometry.GetBoundingBox(True))
    set_views(f, bb, direction)
    f.Notes.Notes = note
    data = f.ToByteArray()
    # self-check: read the bytes back and compare layers, objects and material names with the source
    g = File3dm.FromByteArray(data)
    glay = {l.Index: l.FullPath for l in g.AllLayers}
    gmat = {i: m.Name for i, m in enumerate(g.AllMaterials)}
    got = sorted((glay[o.Attributes.LayerIndex], o.Attributes.Name or "", gmat.get(o.Attributes.MaterialIndex, ""))
                 for o in g.Objects)
    want = sorted((lay[o.Attributes.LayerIndex].FullPath, o.Attributes.Name or "",
                   rd.Materials[o.Attributes.MaterialIndex].Name if o.Attributes.MaterialIndex in mat_map else "")
                  for o in mine)
    assert got == want, (name, len(got), len(want))
    out = os.path.join(out_dir, name)
    System.IO.File.WriteAllBytes(out, data)
    return {"objects": len(mine), "layers": len(lay_map), "materials": len(by_name), "bytes": len(data),
            "hidden": [l.FullPath for l in g.AllLayers if not l.IsVisible], "views": [v.Name for v in g.Views]}


result = {c[0]: build(*c) for c in CONCEPTS}
