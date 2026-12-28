// Motion Check (Digital Woodcraft master, 11 TOOL CLEARANCE): goes through PRC's simulation pose by pose and tests what PRC
// does not test: how close the wrist comes to straight (A5), how far it winds within a tool block (A4, A6), and whether a
// tool touches the table, the jig or the wood where it must not. For the spindle it also tests that the cutter reaches
// each cut from its own side: the tool axis must leave the wood without passing through more wood. Every line it prints
// starts with OK, ! or STOP; a STOP keeps Valid False. The tags in the viewport mark where.
// The tools are the stand-ins built from the tool set's sizes in 10 TOOLS (a mesh from the tool set is drawn, not tested),
// one tool block after the other as the Safe Moves blocks give them. PRC gives a pose about every 10 mm of the tool tip;
// where the tool turns, the check adds poses in between, so no point of the tool jumps more than 10 mm.
// The wood tests need the stock as a closed mesh: one with its normals pointing in is turned round, an open one gives a !.
using System;
using System.Collections.Generic;
using System.Linq;
using Grasshopper;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Data;
using Grasshopper.Kernel.Types;
using Rhino.Geometry;
using Rhino.Geometry.Intersect;

public class Script_Instance : GH_ScriptInstance
{
  // The limits (README: "What 11 CHECK tests"). Constants on purpose: no slider can loosen a safety check.
  const double A5Stop = 10, A5Warn = 20;       // deg: at A5 = 0 the wrist is straight (singular) and A4 and A6 can spin
  const double WindWarn = 90, WindStop = 180;  // deg A4 or A6 turns away from the start of its tool block: hoses wind up
  const double LimitGap = 5;                   // deg: A4 or A6 this close to its end stop
  static readonly double[] AxisMin = { -170, -65, -180, -300, -130, -360 };  // ABB IRB 6700-150/3.20 as PRC defines it
  static readonly double[] AxisMax = { 170, 85, 70, 300, 130, 360 };
  const double WoodMargin = 10;  // mm: the tool counts this much closer to its tip near the wood, as in 11 DEPTH CHECK
  const double WoodGap = 5;      // mm of wood the cutter's axis may pass beyond its cut (bark, scan noise)
  const double Step = 10;        // mm: the most any point of a tool moves between two tested poses
  const int MaxTags = 24;

  class Tool
  {
    public string Name, Cutting, Body;
    public Mesh Cut, Rest, RestWood;
    public BoundingBox CutBox, RestBox, WoodBox;
    public double Reach, Stickout;
    public Vector3d Axis;  // from the tip toward the flange, in TCP coordinates; zero for a tool that does not cut along its axis
  }

  class Hit { public int Count; public double Worst = double.NaN; public Point3d At; public string Tool; }

  private void RunScript(List<object> Axes, List<object> Frames, List<object> IDs, DataTree<object> Tools, DataTree<object> Cell,
                         ref object Lines, ref object At, ref object Tags)
  {
    var lines = new List<string>(); var at = new List<Point3d>(); var tags = new List<string>();
    Lines = lines; At = at; Tags = tags;
    Frames = Frames ?? new List<object>(); IDs = IDs ?? new List<object>(); Axes = Axes ?? new List<object>();
    var frames = Frames.Select(Unwrap).OfType<Plane>().ToList();
    var ids = IDs.Select(o => Convert.ToString(Unwrap(o))).ToList();
    var ax = Axes.Select(o => Unwrap(o) is double d ? d : double.NaN).ToList();
    int n = frames.Count;
    if (n == 0) { Stop(lines, "Motion check: no simulation to read: see 10 SIMULATION."); return; }
    int bad = ax.Count(double.IsNaN);  // a value it cannot read must not pass as a good one
    if (ids.Count != n || ax.Count != 12 * n || bad > 0)
    { Stop(lines, string.Format("Motion check cannot read PRC's simulation: {0} poses, {1} IDs, {2} axis values (12 per pose expected), {3} of them unreadable.", n, ids.Count, ax.Count, bad)); return; }
    Func<int, int, double> A = (i, k) => ax[12 * i + k];

    // tool blocks: PRC numbers each source of commands; the home move has the first number. A block runs from home to
    // home; its first move is the joint move to its travel height, which ends where the block starts (the reference).
    var blocks = new List<List<int>>(); var refs = new List<int>();
    string home = ids[0]; List<int> cur = null; bool first = false;
    for (int i = 0; i < n; i++)
    {
      if (ids[i] == home) { if (cur != null) blocks.Add(cur); cur = null; continue; }
      if (cur == null) { cur = new List<int>(); refs.Add(i); first = true; }
      else if (first && ids[i] == ids[cur[0]]) refs[refs.Count - 1] = i;
      else first = false;
      cur.Add(i);
    }
    if (cur != null) blocks.Add(cur);

    var tools = new List<Tool>();
    foreach (var path in Tools?.Paths ?? new List<GH_Path>())
    {
      var parts = Tools.Branch(path).Select(Unwrap).OfType<Mesh>().ToList();
      if (parts.Count >= 2) tools.Add(MakeTool(parts[0], parts.Skip(1).ToList()));
    }
    bool open;
    var stock = Joined(Cell != null && Cell.BranchCount > 0 ? Cell.Branch(Cell.Paths[0]) : null, out open);
    var fixtures = Cell != null && Cell.BranchCount > 1 ? Cell.Branch(Cell.Paths[1]).Select(Unwrap).OfType<Mesh>().Where(m => m.IsValid).ToList() : new List<Mesh>();
    if (stock == null) { Stop(lines, "Motion check: no stock mesh (02 STOCK AS MESH)."); return; }
    if (tools.Count != blocks.Count)
      Stop(lines, string.Format("Motion check: the simulation has {0} tool blocks, the Safe Moves blocks give {1} tools: see 10 TRAVEL MOVES.", blocks.Count, tools.Count));
    if (tools.Count == 0 && blocks.Count == 0) { lines.Add("OK Motion check: no cuts to test"); return; }
    var stockBox = stock.GetBoundingBox(true);
    var fixBoxes = fixtures.Select(m => m.GetBoundingBox(true)).ToList();
    double rayLength = 2 * stockBox.Diagonal.Length + 1000;

    var a5 = new Hit(); var wind = new Hit(); var limit = new Hit(); var fixture = new Hit(); var wood = new Hit(); var side = new Hit();
    double minA5 = double.MaxValue, maxW4 = 0, maxW6 = 0, maxDepth = 0; string minA5Tool = null;
    int poses = 0;
    for (int b = 0; b < Math.Min(blocks.Count, tools.Count); b++)
    {
      var t = tools[b]; var blk = blocks[b]; int r = refs[b];
      for (int j = 0; j < blk.Count; j++)
      {
        int i = blk[j];
        double v5 = Math.Abs(A(i, 4));
        if (v5 < minA5) { minA5 = v5; minA5Tool = t.Name; }
        if (v5 < A5Warn) Mark(a5, v5, frames[i].Origin, t.Name, true);
        for (int k = 3; k <= 5; k += 2)
        {
          double v = A(i, k);
          if (v > AxisMax[k] - LimitGap || v < AxisMin[k] + LimitGap) Mark(limit, Math.Abs(v), frames[i].Origin, t.Name + " A" + (k + 1), false);
        }
        if (i > r)
        {
          double w4 = Math.Abs(A(i, 3) - A(r, 3)), w6 = Math.Abs(A(i, 5) - A(r, 5));
          maxW4 = Math.Max(maxW4, w4); maxW6 = Math.Max(maxW6, w6);
          if (Math.Max(w4, w6) > WindWarn) Mark(wind, Math.Max(w4, w6), frames[i].Origin, t.Name + (w6 >= w4 ? " A6" : " A4"), false);
        }
        // the poses in between: no point of the tool moves more than Step
        var steps = new List<Plane>();
        if (j == 0) steps.Add(frames[i]);
        else
        {
          var p0 = frames[blk[j - 1]]; var p1 = frames[i];
          var q0 = Quaternion.Rotation(Plane.WorldXY, p0); var q1 = Quaternion.Rotation(Plane.WorldXY, p1);
          double move = p0.Origin.DistanceTo(p1.Origin) + t.Reach * Angle(q0, q1);
          int m = Math.Max(1, (int)Math.Ceiling(move / Step));
          for (int s = 1; s <= m; s++)
          {
            double u = (double)s / m; Plane pl;
            Slerp(q0, q1, u).GetRotation(out pl);
            pl.Origin = p0.Origin + (p1.Origin - p0.Origin) * u;
            steps.Add(pl);
          }
        }
        foreach (var pose in steps)
        {
          poses++;
          var x = Transform.PlaneToPlane(Plane.WorldXY, pose);
          var cutBox = Box(t.CutBox, x); var restBox = Box(t.RestBox, x);
          for (int f = 0; f < fixtures.Count; f++)
          {
            Point3d p;
            if (Overlap(cutBox, fixBoxes[f]) && Touches(t.Cut, x, fixtures[f], out p)) Mark(fixture, 1, p, t.Name + " " + t.Cutting, false);
            else if (Overlap(restBox, fixBoxes[f]) && Touches(t.Rest, x, fixtures[f], out p)) Mark(fixture, 1, p, t.Name + " " + t.Body, false);
          }
          Point3d q;
          if (Overlap(Box(t.WoodBox, x), stockBox) && Touches(t.RestWood, x, stock, out q)) Mark(wood, 1, q, t.Name + " " + t.Body, false);
        }
        // the cutter's axis, from the tip toward the spindle: the wood it is in (the real depth), then any wood beyond
        if (t.Axis.IsZero) continue;
        var tip = frames[i].Origin; var dir = frames[i].XAxis * t.Axis.X + frames[i].YAxis * t.Axis.Y + frames[i].ZAxis * t.Axis.Z;
        double depth, beyond;
        Wood(stock, tip, dir, rayLength, out depth, out beyond);
        maxDepth = Math.Max(maxDepth, depth);
        if (beyond > WoodGap) Mark(side, beyond, tip, t.Name, false);
      }
    }

    // the lines, worst first within each check
    if (minA5 == double.MaxValue) minA5 = double.NaN;
    if (a5.Count > 0 && a5.Worst < A5Stop)
      Stop(lines, string.Format("Wrist A5 comes down to {0:0.#} deg with the {1} (STOP below {2} deg): the wrist is almost straight, A4 and A6 may spin. Turn the cut or the log.", a5.Worst, minA5Tool, A5Stop));
    else if (a5.Count > 0)
      lines.Add(string.Format("! Wrist A5 comes down to {0:0.#} deg with the {1} (! below {2} deg): close to straight, where A4 and A6 turn fast. Watch it on the robot.", a5.Worst, minA5Tool, A5Warn));
    else lines.Add(string.Format("OK Wrist A5 stays at least {0:0} deg from straight (! below {1}, STOP below {2} deg)", minA5, A5Warn, A5Stop));
    if (limit.Count > 0)
      Stop(lines, string.Format("{0} comes within {1} deg of its end stop at {2} poses: the robot may stop there. Turn the cut or the log.", limit.Tool, LimitGap, limit.Count));
    if (wind.Count > 0 && wind.Worst > WindStop)
      Stop(lines, string.Format("Wrist winding: {0} turns {1:0} deg within its tool block (STOP beyond {2} deg): the tool flips around and the hoses wind up.", wind.Tool, wind.Worst, WindStop));
    else if (wind.Count > 0)
      lines.Add(string.Format("! Wrist winding: {0} turns {1:0} deg within its tool block (! beyond {2} deg): watch the hoses on the robot.", wind.Tool, wind.Worst, WindWarn));
    else lines.Add(string.Format("OK Wrist winding: within each tool block A4 turns at most {0:0} deg, A6 at most {1:0} deg (! beyond {2}, STOP beyond {3} deg)", maxW4, maxW6, WindWarn, WindStop));
    if (fixture.Count > 0)
      Stop(lines, string.Format("The {0} touches the table or the jig at {1} poses (red tags).", fixture.Tool, fixture.Count));
    else
    {
      // nothing to touch is no pass: name the layer that holds no object (hidden ones count, they are read as well)
      var empty = new[] { "DW::Table", "DW::Jig" }.Where(l => CountOn(l) == 0).ToList();
      if (empty.Count > 0) lines.Add("! " + string.Join(" and ", empty) + (empty.Count == 1 ? " holds" : " hold") + " no object: the tools are not tested against " + (empty.Count == 1 ? "it" : "them") + ".");
      else lines.Add("OK No tool touches the table or the jig");
    }
    if (open)
      lines.Add("! The stock mesh is not closed: the wood and reachable-side tests may miss cuts. Close it (for example ShrinkWrap) before the run.");
    if (wood.Count > 0)
      Stop(lines, string.Format("The {0} comes closer than {1} mm to the wood at {2} poses (red tags): the cut is deeper than the cutter reaches, or the tool passes the log.", wood.Tool, WoodMargin, wood.Count));
    else lines.Add(string.Format("OK Only the cutter and the bar go into the wood; the rest of each tool stays {0} mm clear", WoodMargin));
    if (side.Count > 0)
      Stop(lines, string.Format("The {0} would reach {1} poses through up to {2:0} mm of wood (red tags): the cut lies on a side the tool cannot reach. Draw it on the upper side or turn the log.", side.Tool, side.Count, side.Worst));
    else if (tools.Any(t => !t.Axis.IsZero))
      lines.Add(string.Format("OK The cutter reaches every cut from its own side and goes at most {0:0} mm into the wood", maxDepth));
    Component.Message = string.Format("{0} poses", poses);

    // one tag per kind of hit, at its worst pose, with the same word as its line
    var marks = new[] { Tuple.Create(a5, a5.Worst < A5Stop ? "STOP A5 " + a5.Worst.ToString("0") + " deg" : "! A5 " + a5.Worst.ToString("0") + " deg"),
                        Tuple.Create(limit, "STOP " + limit.Tool + " end stop"),
                        Tuple.Create(wind, (wind.Worst > WindStop ? "STOP " : "! ") + wind.Tool + " " + wind.Worst.ToString("0") + " deg"),
                        Tuple.Create(fixture, "STOP " + fixture.Tool), Tuple.Create(wood, "STOP " + wood.Tool),
                        Tuple.Create(side, "STOP " + side.Tool + " from the far side") };
    foreach (var mk in marks)
      if (mk.Item1.Count > 0 && at.Count < MaxTags) { at.Add(mk.Item1.At); tags.Add(mk.Item2); }
  }

  static void Stop(List<string> lines, string text) { lines.Add("STOP " + text); }

  // keep the worst value (smallest for A5, largest otherwise) and where it happened
  static void Mark(Hit h, double v, Point3d p, string tool, bool smallest)
  {
    h.Count++;
    if (double.IsNaN(h.Worst) || (smallest ? v < h.Worst : v > h.Worst)) { h.Worst = v; h.At = p; h.Tool = tool; }
  }

  Tool MakeTool(Mesh cut, List<Mesh> rest)
  {
    var t = new Tool { Cut = cut.DuplicateMesh(), Rest = new Mesh() };
    foreach (var m in rest) t.Rest.Append(m);
    t.CutBox = t.Cut.GetBoundingBox(true); t.RestBox = t.Rest.GetBoundingBox(true);
    // toward the wood the rest of the tool counts WoodMargin closer to the tip
    var toTip = Point3d.Origin - t.RestBox.Center; toTip.Unitize();
    t.RestWood = t.Rest.DuplicateMesh(); t.RestWood.Translate(toTip * WoodMargin); t.WoodBox = t.RestWood.GetBoundingBox(true);
    foreach (var p in t.Cut.Vertices.ToPoint3dArray().Concat(t.Rest.Vertices.ToPoint3dArray())) t.Reach = Math.Max(t.Reach, p.DistanceTo(Point3d.Origin));
    // a cutter along its axis (the spindle) is long in Z and thin around it; the chainsaw's bar lies across its TCP axis
    var c = t.CutBox; double along = Math.Max(Math.Abs(c.Min.Z), Math.Abs(c.Max.Z));
    double across = new[] { c.Min.X, c.Max.X, c.Min.Y, c.Max.Y }.Max(v => Math.Abs(v));
    bool spindle = along > 3 * across;
    t.Axis = spindle ? new Vector3d(0, 0, Math.Sign(c.Center.Z)) : Vector3d.Zero;
    t.Stickout = along;
    t.Name = spindle ? "spindle" : "chainsaw";
    t.Cutting = spindle ? "cutter" : "bar";
    t.Body = spindle ? "collet nut or spindle body" : "saw motor or holder";
    return t;
  }

  // the stock as one mesh, each closed piece with its normals pointing out (the wood tests count crossings by them);
  // open: a piece has holes, so a ray or a point test may not see the wood
  static Mesh Joined(IEnumerable<object> items, out bool open)
  {
    open = false;
    if (items == null) return null;
    var m = new Mesh();
    foreach (var g in items.Select(Unwrap).OfType<Mesh>())
      foreach (var piece in g.SplitDisjointPieces())  // copies: the input stays as Grasshopper shares it
      {
        if (!piece.IsClosed) open = true;
        else
        {
          piece.UnifyNormals();  // the volume comes out negative when the faces point in (SolidOrientation can keep an old answer)
          var vp = VolumeMassProperties.Compute(piece, true, false, false, false);
          if (vp != null && vp.Volume < 0) piece.Flip(true, true, true);
        }
        m.Append(piece);
      }
    if (m.Faces.Count == 0) return null;
    m.FaceNormals.ComputeFaceNormals();
    return m;
  }

  static BoundingBox Box(BoundingBox b, Transform x) { var c = b.GetCorners(); for (int i = 0; i < 8; i++) c[i].Transform(x); return new BoundingBox(c); }
  static bool Overlap(BoundingBox a, BoundingBox b)
  { return a.Min.X <= b.Max.X && b.Min.X <= a.Max.X && a.Min.Y <= b.Max.Y && b.Min.Y <= a.Max.Y && a.Min.Z <= b.Max.Z && b.Min.Z <= a.Max.Z; }

  // the moved part crosses the obstacle's surface, or lies inside it
  static bool Touches(Mesh part, Transform x, Mesh obstacle, out Point3d p)
  {
    var m = part.DuplicateMesh(); m.Transform(x);
    var cross = Intersection.MeshMeshFast(m, obstacle);
    if (cross != null && cross.Length > 0) { p = cross[0].PointAt(0.5); return true; }
    p = m.Vertices.Count > 0 ? (Point3d)m.Vertices[0] : Point3d.Origin;
    return obstacle.IsClosed && obstacle.IsPointInside(p, 0.01, false);
  }

  // along the cutter's axis from the tip: how deep the tip is in the wood, and how much wood lies beyond the first gap
  static void Wood(Mesh stock, Point3d tip, Vector3d dir, double length, out double depth, out double beyond)
  {
    depth = beyond = 0;
    dir.Unitize();
    int[] faces;
    var pts = Intersection.MeshLine(stock, new Line(tip, tip + dir * length), out faces);
    if (pts == null || pts.Length == 0) return;
    var hits = pts.Select((p, k) => new { t = (p - tip) * dir, f = faces[k] }).OrderBy(h => h.t).ToList();
    var ts = new List<double>(); int firstFace = hits[0].f;
    foreach (var h in hits) if (ts.Count == 0 || h.t - ts[ts.Count - 1] > 0.01) ts.Add(h.t);  // one hit per crossing at an edge
    bool inside = stock.FaceNormals[firstFace] * dir > 0;  // the first crossing leaves the wood: the tip is in it
    double from = 0;
    for (int k = 0; k < ts.Count; k++)
    {
      if (inside) { if (from == 0 && k == 0) depth = ts[0]; else beyond += ts[k] - from; }
      else from = ts[k];
      inside = !inside;
    }
  }

  static double Angle(Quaternion a, Quaternion b)
  {
    double d = Math.Abs(a.A * b.A + a.B * b.B + a.C * b.C + a.D * b.D);
    return 2 * Math.Acos(Math.Min(1.0, d));
  }

  static Quaternion Slerp(Quaternion a, Quaternion b, double u)
  {
    double d = a.A * b.A + a.B * b.B + a.C * b.C + a.D * b.D;
    if (d < 0) { b = new Quaternion(-b.A, -b.B, -b.C, -b.D); d = -d; }
    double wa = 1 - u, wb = u;
    if (d < 0.9995) { double th = Math.Acos(d), s = Math.Sin(th); wa = Math.Sin((1 - u) * th) / s; wb = Math.Sin(u * th) / s; }
    var q = new Quaternion(wa * a.A + wb * b.A, wa * a.B + wb * b.B, wa * a.C + wb * b.C, wa * a.D + wb * b.D);
    q.Unitize();
    return q;
  }

  // objects on the layer or its sublayers, hidden and locked ones too
  static int CountOn(string layer)
  {
    var doc = Rhino.RhinoDoc.ActiveDoc;
    if (doc == null) return 0;
    var all = new Rhino.DocObjects.ObjectEnumeratorSettings { HiddenObjects = true, LockedObjects = true };
    return doc.Objects.GetObjectList(all).Count(o => { string p = doc.Layers[o.Attributes.LayerIndex].FullPath; return p == layer || p.StartsWith(layer + "::"); });
  }

  static object Unwrap(object o) { return o is IGH_Goo g ? g.ScriptVariable() : o; }
}
