// Curve Check (Digital Woodcraft): decides for every curve of a drill, pocket or contour row whether it can be cut, and says why
// not. Without it a curve the offset blocks cannot use loses its path without a word, an outline that crosses itself grows
// hundreds of rings, and a circle drawn for a hole turns the blocks of the drill row red. OnStock is the row's own 5 mm test;
// Kind is the word hole, pocket or contour; Radius is the cutter's (not for holes) and Side is Tool side (contours only).
// A hole must be a straight line. A pocket must be closed. Any other closed curve must be flat and must not cross itself, and
// where the cutter runs inside it, it must be wider than the cutter. Cuts: the curves to cut, exactly flat. Keep: the pattern for
// their depths. Centre: the middle of the widest place of each cut, from where the rings of a pocket are counted. Left, Why: the
// others and their tags.
using System;
using System.Collections.Generic;
using System.Linq;
using Rhino;
using Rhino.Geometry;
using Rhino.Geometry.Intersect;

public class Script_Instance : GH_ScriptInstance
{
  const double Even = 0.1;   // mm: a smaller gap is closed, a smaller bump is made flat
  const double Spare = 0.25; // mm of room the cutter needs beyond its radius at the widest place

  private void RunScript(List<Curve> Curves, List<bool> OnStock, double Radius, string Kind, double Side,
    ref object Cuts, ref object Keep, ref object Centre, ref object Left, ref object Why)
  {
    bool hole = (Kind ?? "").Trim() == "hole", pocket = (Kind ?? "").Trim() == "pocket";
    var cuts = new List<Curve>(); var keep = new List<bool>(); var centres = new List<Point3d>();
    var left = new List<Curve>(); var why = new List<string>();
    for (int i = 0; Curves != null && i < Curves.Count; i++)  // an empty layer gives no list at all
    {
      var drawn = Curves[i]; var faults = new List<string>(); var centre = Point3d.Unset;
      var c = drawn == null ? null : drawn.DuplicateCurve();
      if (c == null || !c.IsValid) faults.Add("not readable");
      else
      {
        c.RemoveShortSegments(0.001);  // double points turn Rhino's offset round: the rings would lie outside the outline
        bool closed = c.IsClosed || pocket && c.MakeClosed(Even);
        if (OnStock == null || i >= OnStock.Count || !OnStock[i]) faults.Add("not on the stock");
        if (hole && !c.IsLinear(RhinoDoc.ActiveDoc.ModelAbsoluteTolerance)) faults.Add("not a straight line");
        if (pocket && !closed) faults.Add("not closed");
        if (pocket || closed && !hole)
        {
          Plane plane; double room = 0;
          if (!c.TryGetPlane(out plane, Even)) faults.Add("not flat");
          else if (closed)
          {
            if (!c.IsPlanar(RhinoMath.ZeroTolerance)) c = Curve.ProjectToPlane(c, plane);
            var crossings = Intersection.CurveSelf(c, 0.001);
            if (crossings != null && crossings.Count > 0) faults.Add("crosses itself");
            else
            {
              centre = Widest(c, plane, out room);
              if ((pocket || Side < 0) && room < Radius + Spare) faults.Add("too narrow for the cutter");
            }
          }
        }
      }
      keep.Add(faults.Count == 0);
      if (faults.Count == 0) { cuts.Add(c); centres.Add(centre); }
      else { left.Add(drawn); why.Add("left out: " + string.Join(", ", faults)); }
    }
    Cuts = cuts; Keep = keep; Centre = centres; Left = left; Why = why;
  }

  // The point inside a closed flat outline that is furthest from it, and how far that is. A square around the outline is split into
  // four as long as a point 0.2 mm better than the best so far can still lie in it; then small steps find the last bit.
  static Point3d Widest(Curve c, Plane plane, out double room)
  {
    double Free(Point3d q)  // distance to the outline, negative outside
    {
      double t; c.ClosestPoint(q, out t); double d = q.DistanceTo(c.PointAt(t));
      return c.Contains(q, plane, 0.001) == PointContainment.Inside ? d : -d;
    }
    var box = c.GetBoundingBox(plane); var best = Point3d.Unset; room = 0;
    var squares = new Queue<(double X, double Y, double Half)>();
    squares.Enqueue((box.Center.X, box.Center.Y, Math.Max(box.Diagonal.X, box.Diagonal.Y) / 2));
    while (squares.Count > 0)
    {
      var (x, y, half) = squares.Dequeue(); var q = plane.PointAt(x, y); double free = Free(q);
      if (free > room) { best = q; room = free; }
      if (free + half * Math.Sqrt(2) < room + 0.2) continue;
      foreach (int i in new[] { -1, 1 }) foreach (int k in new[] { -1, 1 }) squares.Enqueue((x + i * half / 2, y + k * half / 2, half / 2));
    }
    for (double step = 0.2; step > 0.01; step /= 2)
      for (int k = 0; k < 8; k++)
      {
        var next = best + step * (Math.Cos(k * Math.PI / 4) * plane.XAxis + Math.Sin(k * Math.PI / 4) * plane.YAxis);
        if (Free(next) > room + 0.001) { best = next; room = Free(next); k = -1; }  // better: go on from there
      }
    return best;
  }
}
