// Safe Moves (Digital Woodcraft master, 10 TRAVEL MOVES): the travel moves of one tool block. The tool turns only at its
// travel height: the top of the stock and jig + the reach of the tool + the safe height. Up there no part of the tool can
// touch the stock or the jig, whichever way it points. The master has one block for the spindle and one for the chainsaw.
// The paths (one per branch, in program order, after PRC's Safe Plane) start and end on the safe plane. Between two paths
// that point the same way (within 1 degree) the tool crosses on the safe plane, as before. Otherwise it goes straight up
// to the travel height, across, turns on the spot above the next path, and that path takes it straight down. The block
// starts with a joint move from home to above its first path, already turned that way (Start), and ends straight up at
// the travel height before it goes home.
// The first and last target of each path are read from PRC's path object, read only: PRC has no component that gives
// them, and taking them from the rows would need a second wire per row in 10 PROGRAM ORDER, kept in the same order by
// hand. If a PRC update changes that object, Status says what is missing and Valid stays False: nothing runs without
// these moves.
using System;
using System.Collections.Generic;
using System.Linq;
using Grasshopper;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Data;
using Grasshopper.Kernel.Types;
using Rhino.Geometry;

public class Script_Instance : GH_ScriptInstance
{
  const double SameAngle = 1.0;  // deg: paths that point the same way within this cross on the safe plane
  const double Margin = 50.0;    // mm the travel frame reaches past the paths in the viewport

  private void RunScript(DataTree<object> Paths, List<object> Cell, List<object> Shape, object Frame, object Safe,
                         ref object Start, ref object Moves, ref object Travel, ref object Tool, ref object Status)
  {
    string name = Component.NickName;
    var ends = new List<Tuple<GH_Path, Plane, Plane>>();
    Cell = Cell ?? new List<object>(); Shape = Shape ?? new List<object>();
    foreach (var path in Paths?.Paths ?? new List<GH_Path>())
    {
      var items = Paths.Branch(path).Where(x => x != null).ToList();
      if (items.Count == 0) continue;
      if (items.Count > 1) { Stop(ref Status, name + " needs one path per branch: graft the paths."); return; }
      Plane first, last; string why;
      if (!Ends(Unwrap(items[0]), out first, out last, out why))
      {
        Stop(ref Status, name + " cannot read path " + (ends.Count + 1) + ": " + why + " (PRC " + PrcVersion() + "). It reads the first"
             + " and last target of each path from PRC's path object; update scripts/safe_moves.cs for this PRC build.");
        return;
      }
      ends.Add(Tuple.Create(path, first, last));
    }
    // this tool has no block: no moves, no line; empty trees, because a null turns PTP Path and Cartesian Path red
    if (ends.Count == 0) { Start = new DataTree<Plane>(); Moves = new DataTree<Plane>(); Component.Message = "no paths"; return; }

    double top = double.MinValue;
    foreach (var g in Cell.Select(Unwrap).OfType<GeometryBase>()) top = Math.Max(top, g.GetBoundingBox(true).Max.Z);
    var frame = Unwrap(Frame) is Plane fp && fp.IsValid ? fp : Plane.Unset;
    double safe = Unwrap(Safe) is double sd ? sd : double.NaN;
    var shape = Shape.Select(Unwrap).OfType<GeometryBase>().ToList();
    if (top == double.MinValue || !frame.IsValid || double.IsNaN(safe) || shape.Count == 0)
    { Stop(ref Status, name + " needs the cell, the tool's shape, its TCP plane and the safe height."); return; }
    // the reach: the farthest point of the tool's shape from its TCP (a mesh by its vertices, anything else by its box)
    double reach = 0;
    foreach (var g in shape)
    {
      var pts = g is Mesh m ? m.Vertices.ToPoint3dArray() : g.GetBoundingBox(true).GetCorners();
      foreach (var p in pts) reach = Math.Max(reach, frame.Origin.DistanceTo(p));
    }
    double h = top + reach + safe;

    var moves = new DataTree<Plane>();
    int turns = 0;
    for (int i = 0; i < ends.Count; i++)
    {
      var branch = ends[i].Item1;
      var end = ends[i].Item3;  // a branch only where there are moves: Cartesian Path makes an empty one a null command
      if (i == ends.Count - 1) { moves.Add(Lift(end, h), branch); continue; }  // up before home
      var next = ends[i + 1].Item2;
      if (Same(end, next)) continue;  // crosses on the safe plane: the next path's first move goes there
      moves.Add(Lift(end, h), branch);
      if (Flat(end.Origin).DistanceTo(Flat(next.Origin)) > 0.1)
        moves.Add(new Plane(new Point3d(next.Origin.X, next.Origin.Y, h), end.XAxis, end.YAxis), branch);
      moves.Add(Lift(next, h), branch);  // the turn on the spot: the next path then goes straight down
      turns++;
    }

    var box = new BoundingBox(ends.SelectMany(e => new[] { e.Item2.Origin, e.Item3.Origin }));
    var rect = new Rectangle3d(new Plane(new Point3d(0, 0, h), Vector3d.ZAxis),
      new Interval(box.Min.X - Margin, box.Max.X + Margin), new Interval(box.Min.Y - Margin, box.Max.Y + Margin));
    var toTcp = Transform.PlaneToPlane(frame, Plane.WorldXY);
    var tool = new List<GeometryBase>();
    foreach (var g in shape) { var d = g.Duplicate(); d.Transform(toTcp); tool.Add(d); }

    Start = Lift(ends[0].Item2, h);
    Moves = moves;
    Travel = rect.ToNurbsCurve();
    Tool = tool;
    Status = string.Format("OK {0}: travel height {1:0} mm = top of the stock and jig {2:0} + tool reach {3:0} + safe height {4:0};"
                           + " {5} path{7}, {6} turn{8} up there", name, h, top, reach, safe, ends.Count, turns, ends.Count == 1 ? "" : "s", turns == 1 ? "" : "s");
    Component.Message = string.Format("{0:0} mm, {1} turns", h, turns);
  }

  void Stop(ref object status, string text)
  {
    status = "STOP " + text;
    Component.Message = "STOP";
  }

  static object Unwrap(object o) { return o is IGH_Goo g ? g.ScriptVariable() : o; }
  static Point3d Flat(Point3d p) { return new Point3d(p.X, p.Y, 0); }
  static Plane Lift(Plane p, double z) { return new Plane(new Point3d(p.Origin.X, p.Origin.Y, z), p.XAxis, p.YAxis); }

  static bool Same(Plane a, Plane b)
  {
    double tol = SameAngle * Math.PI / 180.0;
    return Vector3d.VectorAngle(a.XAxis, b.XAxis) < tol && Vector3d.VectorAngle(a.ZAxis, b.ZAxis) < tol;
  }

  // first and last target of a PRC path: CPMotions[0] and CPMotions[^1], each Target.Position.Matrix (PRC 1.817)
  static bool Ends(object path, out Plane first, out Plane last, out string why)
  {
    first = last = Plane.Unset; why = null;
    if (path == null) { why = "an empty path"; return false; }
    var motions = path.GetType().GetField("CPMotions")?.GetValue(path) as Array;
    if (motions == null || motions.Length == 0) { why = path.GetType().Name + " has no CPMotions"; return false; }
    return Target(motions.GetValue(0), out first, out why) && Target(motions.GetValue(motions.Length - 1), out last, out why);
  }

  static bool Target(object motion, out Plane plane, out string why)
  {
    plane = Plane.Unset; why = null;
    var target = motion?.GetType().GetProperty("Target")?.GetValue(motion);
    var position = target?.GetType().GetField("Position")?.GetValue(target);
    var matrix = position?.GetType().GetField("Matrix")?.GetValue(position);
    if (!(matrix is System.Numerics.Matrix4x4))
    { why = (motion == null ? "a move" : motion.GetType().Name) + " has no Target.Position.Matrix"; return false; }
    var parent = position.GetType().GetField("Parent")?.GetValue(position);
    if (parent is System.Numerics.Matrix4x4 && !((System.Numerics.Matrix4x4)parent).IsIdentity)
    { why = "a target relative to a base (the master has none)"; return false; }
    var x = (System.Numerics.Matrix4x4)matrix;  // rows: X axis, Y axis, Z axis, origin
    plane = new Plane(new Point3d(x.M41, x.M42, x.M43), new Vector3d(x.M11, x.M12, x.M13), new Vector3d(x.M21, x.M22, x.M23));
    if (!plane.IsValid) { why = "a target that is not a plane"; return false; }
    return true;
  }

  static string PrcVersion()
  {
    var prc = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => a.GetName().Name == "PRC.Core");
    return prc == null ? "?" : prc.GetName().Version.ToString();
  }
}
