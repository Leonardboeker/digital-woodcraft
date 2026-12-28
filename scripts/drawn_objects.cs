// Drawn Objects (Digital Woodcraft): tests that every object on a DW layer is one its row can read. A point, a block or a bent line on a
// cut layer, an outline drawn in a side view, a curve on DW::Stock or a misspelt layer gives no cut or a wrong one, and without this check
// nobody would notice.
// Objects comes from Query Model Objects with the layer ^DW(::|$): locked objects count and hidden ones do not, as in the rows.
// Count goes into the list of 11 CHECK. At and Tags mark each object in the viewport and say what is wrong with it.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Grasshopper.Kernel;
using Grasshopper.Rhinoceros.Model;
using Rhino;
using Rhino.Geometry;

public class Script_Instance : GH_ScriptInstance
{
  const double Flat = 1;  // mm a saw surface may be out of flat: a chainsaw cannot follow a curve, and cannot show less than this
  const double Steep = 0.7071;  // sine and cosine of 45 degrees: steeper than this an outline or a straight line stands upright

  private void RunScript(List<object> Objects, ref object Count, ref object At, ref object Tags)
  {
    var at = new List<Point3d>();
    var tags = new List<string>();
    var doc = RhinoDoc.ActiveDoc;
    foreach (var item in (Objects ?? new List<object>()).OfType<ModelObject>())
    {
      var o = item.Id is Guid id ? doc.Objects.FindId(id) : null;
      if (o == null) continue;  // deleted since: the Query runs again
      string layer = doc.Layers[o.Attributes.LayerIndex].FullPath, wrong = Wrong(layer, o.Geometry, doc.ModelAbsoluteTolerance);
      if (wrong == null) continue;
      var box = o.Geometry.GetBoundingBox(true);
      at.Add(new Point3d(box.Center.X, box.Center.Y, box.Max.Z));
      tags.Add("STOP " + layer + ": " + wrong);
    }
    Count = at.Count;
    At = at;
    Tags = tags;
    Component.Message = at.Count == 0 ? "OK" : at.Count + " not read";
  }

  // What is wrong with an object on this layer, or null when its row reads it. The layer names are exact, as in the rows.
  static string Wrong(string layer, GeometryBase g, double tolerance)
  {
    if (Regex.IsMatch(layer, "^DW::(NC|Scan)(::|$)")) return null;  // no row reads these
    if (Regex.IsMatch(layer, "^DW::(Stock|Table|Jig)(::|$)")) return g is Brep || g is Surface || g is Mesh ? null : "not a solid, a surface or a mesh";
    if (layer == "DW::Saw")
    {
      var brep = g as Brep ?? (g as Surface)?.ToBrep();
      return brep != null && brep.Faces.Count == 1 && brep.Faces[0].IsPlanar(Flat) ? null : "not one flat surface";
    }
    var curve = g as Curve;
    if (layer == "DW::Drill") return curve != null && curve.IsLinear(tolerance) ? null : "not a straight line";
    var milled = Regex.Match(layer, @"^DW::(Pocket|Contour|Slot|Slot_Inclined)(::depth [0-9]+([.][0-9]+)?)?$");
    if (!milled.Success) return "no row reads this layer";
    if (curve == null) return "not a curve";
    bool straight = curve.IsLinear(tolerance);
    if (milled.Groups[1].Value == "Slot_Inclined" && !straight) return "not a straight line";
    var run = curve.PointAtEnd - curve.PointAtStart;
    bool upright = straight ? Math.Abs(run.Z) > run.Length * Steep : curve.IsClosed && curve.TryGetPlane(out Plane plane, Flat) && Math.Abs(plane.ZAxis.Z) < Steep;
    return upright ? "stands upright: draw it in the Top view" : null;  // the cutter comes from above
  }
}
