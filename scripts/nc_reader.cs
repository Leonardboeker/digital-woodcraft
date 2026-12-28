// NC Reader (Digital Woodcraft): a 3-axis G-code file -> robot target planes and speeds for PRC LIN motions.
// A path saved on another computer is looked up by file name in the repo's nc/ folder, next to grasshopper/.
// The planes keep the orientation of the NC zero plane, Z pointing out of the stock, so they work with the
// course tools (TCP Z points from the tool tip back to the spindle). Speeds are mm/s: F is read as mm/min
// (inch/min after G20) and divided by 60. G0 moves use the Rapid input. Feed gets the feed the master uses (01 DERIVED)
// and the tool set's cutter feed: no G1/G2/G3 runs faster than the lower one, a faster F is capped, a slower one stays.
// Status gives the lines for 11 STATUS: how many moves were capped, and a STOP for a G0 that ends below the NC zero or
// passes through the stock (Stock input, the mesh 11 TOOL CLEARANCE tests). A straight retract up the NC Z axis is not
// tested: the cutter has just cut its way down there.
// An empty File Path switches the row off. Reads G0/G1/G2/G3 with I/J (arc centre, incremental unless
// G90.1) or R, G17, G20/G21, G90/G91.
// Arcs become chords of 1 mm. Unknown axes start at their first programmed value, so a first move
// with only Z cannot dive to zero.
// shortcut: G18/G19 arcs are cut as straight lines, canned cycles (G73-G89) are skipped until G80 or the next
// G0-G3, G10/G92 offsets and G41/G42 cutter compensation are ignored, all with a warning in Info and a line in 11 STATUS (STOP for
// canned cycles, G18/G19 arcs and decimal commas, ! for the rest; a missing file is a STOP too); add them to the switch below when a file needs them.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.Geometry;
using Rhino.Geometry.Intersect;

public class Script_Instance : GH_ScriptInstance
{
  const double ArcStep = 1.0;
  static readonly Regex Comment = new Regex(@"\([^)]*\)|;.*$", RegexOptions.Compiled);
  static readonly Regex Word = new Regex(@"([A-Z])\s*([-+]?(?:\d+\.?\d*|\.\d+))", RegexOptions.Compiled);
  static int G(double v) => (int)Math.Round(v * 10);  // G1 -> 10, G90.1 -> 901
  static bool Cycle(int g) => g == 730 || g == 740 || g == 760 || (g >= 810 && g <= 890);
  // Dwell (G4), offsets (G10, G92) and machine moves (G28, G30, G53): their X/Y/Z are no move.
  static bool NoMove(int g) => g == 40 || g == 100 || g == 920 || g == 280 || g == 300 || g == 530;

  private void RunScript(object File, object Origin, object Rapid, List<object> Feed, List<object> Stock,
                         ref object Planes, ref object Speeds, ref object Preview, ref object Info, ref object Status)
  {
    Planes = new List<Plane>(); Speeds = new List<double>(); Status = new List<string>();  // empty, not null, while the row is off
    string file = Convert.ToString(File) ?? "";
    string gh = this.Component?.OnPingDocument()?.FilePath;
    if (!System.IO.File.Exists(file) && file.Length > 0 && !string.IsNullOrEmpty(gh))
    {
      string alt = System.IO.Path.GetFullPath(System.IO.Path.Combine(System.IO.Path.GetDirectoryName(gh), "..", "nc", System.IO.Path.GetFileName(file)));
      if (System.IO.File.Exists(alt)) file = alt;
    }
    if (file.Trim().Length == 0) { Info = "No NC file: this row adds nothing to the program,\nso CP MOTIONS next to it warns (orange). That is expected.\nPick a .nc file with the File Path input to add one."; return; }
    if (!System.IO.File.Exists(file))
    {
      Info = "NC file not found: " + file + "\nPick it with the File Path input.";
      Status = new List<string> { "STOP NC file not found: " + file + ". Pick it with the File Path input, or clear the input." };
      return;
    }
    var Lines = System.IO.File.ReadAllLines(file).Cast<object>().ToList();
    var origin = Origin is Plane op && op.IsValid ? op : Plane.WorldXY;
    double rapid = 100.0;
    if (Rapid != null)
      double.TryParse(Convert.ToString(Rapid, CultureInfo.InvariantCulture), NumberStyles.Float, CultureInfo.InvariantCulture, out rapid);
    if (rapid <= 0) rapid = 100.0;
    // the master's feed (cutter.feed x the Feed share in 01 STRATEGY) and the tool set's cutter feed, mm/s
    var feeds = (Feed ?? new List<object>()).Select(o => Number(Unwrap(o))).Where(f => f > 0).ToList();
    double cap = feeds.Count > 0 ? feeds.Min() : 0, full = feeds.Count > 0 ? feeds.Max() : 0;
    var logs = (Stock ?? new List<object>()).Select(o => Unwrap(o) as Mesh).Where(m => m != null && m.IsValid).ToList();
    if (Lines.Count == 0) { Info = "The NC file is empty."; return; }

    var text = Lines.SelectMany(l => (Convert.ToString(l) ?? "").Split('\n'))
                    .Select(l => Comment.Replace(l, "").ToUpperInvariant()).ToList();
    var blocks = text.Select(l => Word.Matches(l).Cast<Match>()
                     .Select(m => (L: m.Groups[1].Value[0], V: double.Parse(m.Groups[2].Value, CultureInfo.InvariantCulture)))
                     .ToList()).ToList();
    // First absolute X, Y and Z of a real move: the start for axes the first move leaves out.
    // A header like "G28 G91 Z0." must not count, or the first move would dive to Z 0.
    double? fx = null, fy = null, fz = null;
    bool inc0 = false, cycle0 = false;
    foreach (var b in blocks)
    {
      bool noMove = false;
      foreach (var w in b.Where(w => w.L == 'G'))
      {
        int g = G(w.V);
        if (g == 900) inc0 = false;
        else if (g == 910) inc0 = true;
        else if (g == 800 || g == 0 || g == 10 || g == 20 || g == 30) cycle0 = false;  // a motion code ends a canned cycle too
        else if (Cycle(g)) cycle0 = true;
        else if (NoMove(g)) noMove = true;
      }
      if (noMove || inc0 || cycle0) continue;
      foreach (var w in b)
      {
        if (w.L == 'X' && fx == null) fx = w.V;
        if (w.L == 'Y' && fy == null) fy = w.V;
        if (w.L == 'Z' && fz == null) fz = w.V;
      }
    }

    var warnings = new SortedSet<string>();
    var pts = new List<Point3d>();
    var spd = new List<double>();
    double scale = 1.0, feed = double.NaN;
    bool incremental = false, arcAbs = false, cycle = false;
    int motion = 0, arcPlane = 17, moves = 0, arcs = 0, capped = 0, low = 0, through = 0;
    double asked = 0;
    double? px = null, py = null, pz = null;

    void Add(Point3d p, double v)
    {
      if (pts.Count > 0 && pts[pts.Count - 1].DistanceTo(p) < 1e-6) return;
      pts.Add(p); spd.Add(v);
    }

    foreach (var b in blocks)
    {
      if (b.Count == 0) continue;
      double? X = null, Y = null, Z = null, I = null, J = null, R = null;
      bool skip = false;
      foreach (var w in b)
      {
        switch (w.L)
        {
          case 'G':
            int g = G(w.V);
            if (g == 0 || g == 10 || g == 20 || g == 30) { motion = g / 10; cycle = false; }  // G0-G3 end a canned cycle, as G80 does
            else if (g == 170 || g == 180 || g == 190) arcPlane = g / 10;
            else if (g == 200) scale = 25.4;
            else if (g == 210) scale = 1.0;
            else if (g == 900) incremental = false;
            else if (g == 910) incremental = true;
            else if (g == 901) arcAbs = true;
            else if (g == 911) arcAbs = false;
            else if (g == 800) cycle = false;
            else if (Cycle(g)) { cycle = true; warnings.Add("Canned cycles (G73-G89) are skipped until G80 or the next G0-G3."); }
            else if (g == 410 || g == 420) warnings.Add("G41/G42 cutter compensation is ignored: the tool centre runs on the programmed line.");
            else if (NoMove(g))
            {
              skip = true;
              if (g == 280 || g == 300 || g == 530) warnings.Add("G28/G30/G53 machine moves are skipped.");
              if (g == 100 || g == 920) warnings.Add("G10/G92 offsets are ignored: coordinates are read as written.");
            }
            break;
          case 'X': X = w.V; break;
          case 'Y': Y = w.V; break;
          case 'Z': Z = w.V; break;
          case 'I': I = w.V; break;
          case 'J': J = w.V; break;
          case 'R': R = w.V; break;
          case 'F': feed = w.V; break;
        }
      }
      if (skip || cycle || (X == null && Y == null && Z == null)) continue;

      double sx = px ?? (fx ?? 0) * scale, sy = py ?? (fy ?? 0) * scale, sz = pz ?? (fz ?? 0) * scale;
      double tx = X.HasValue ? (incremental ? sx + X.Value * scale : X.Value * scale) : sx;
      double ty = Y.HasValue ? (incremental ? sy + Y.Value * scale : Y.Value * scale) : sy;
      double tz = Z.HasValue ? (incremental ? sz + Z.Value * scale : Z.Value * scale) : sz;
      bool first = px == null;
      if (first && incremental) warnings.Add("The program starts in G91 (incremental) without a known position: its moves start at the NC zero.");
      px = tx; py = ty; pz = tz;
      moves++;
      var start = new Point3d(sx, sy, sz);
      var end = new Point3d(tx, ty, tz);
      double v = rapid;
      if (motion != 0)
      {
        if (double.IsNaN(feed)) { warnings.Add("No F before the first cut: 5 mm/s used."); v = 5.0; }
        else v = feed * scale / 60.0;
        if (cap > 0 && v > cap + 1e-6) { capped++; asked = Math.Max(asked, v); v = cap; }
      }
      else if (tz < -1e-6) low++;  // a rapid that ends below the NC zero
      else if (!(Math.Abs(tx - sx) < 1e-6 && Math.Abs(ty - sy) < 1e-6 && tz > sz)
               && Through(logs, origin.PointAt(sx, sy, sz), origin.PointAt(tx, ty, tz))) through++;
      if (first || motion < 2) { Add(end, v); continue; }
      if (arcPlane != 17) { warnings.Add("G18/G19 arcs are cut as straight lines."); Add(end, v); continue; }

      Point3d c;
      if (I.HasValue || J.HasValue)
      {
        double ci = (I ?? 0) * scale, cj = (J ?? 0) * scale;
        c = arcAbs ? new Point3d(ci, cj, 0) : new Point3d(sx + ci, sy + cj, 0);
      }
      else if (R.HasValue)
      {
        double r = R.Value * scale, dx = tx - sx, dy = ty - sy, d = Math.Sqrt(dx * dx + dy * dy);
        if (d < 1e-9) { warnings.Add("Full circles need I/J, not R: cut as a point."); Add(end, v); continue; }
        // centre right of the chord for G2, left for G3; a negative R picks the long way round
        double h = Math.Sqrt(Math.Max(0, r * r - d * d / 4)) * (r < 0 ? -1 : 1) * (motion == 2 ? -1 : 1);
        c = new Point3d((sx + tx) / 2 - h * dy / d, (sy + ty) / 2 + h * dx / d, 0);
      }
      else { warnings.Add("Arc without I/J or R cut as a straight line."); Add(end, v); continue; }

      double rad = Math.Sqrt((sx - c.X) * (sx - c.X) + (sy - c.Y) * (sy - c.Y));
      double a0 = Math.Atan2(sy - c.Y, sx - c.X), a1 = Math.Atan2(ty - c.Y, tx - c.X);
      double sweep = motion == 2 ? a0 - a1 : a1 - a0;
      while (sweep <= 0) sweep += 2 * Math.PI;
      // end on the start (CAM output rounds it, e.g. to 0.001 mm): a full circle, not a tiny arc
      if (Math.Sqrt((tx - sx) * (tx - sx) + (ty - sy) * (ty - sy)) < 0.01) sweep = 2 * Math.PI;
      int n = Math.Max(2, (int)Math.Ceiling(rad * sweep / ArcStep));
      for (int k = 1; k <= n; k++)
      {
        double t = (double)k / n, a = motion == 2 ? a0 - sweep * t : a0 + sweep * t;
        Add(k == n ? end : new Point3d(c.X + rad * Math.Cos(a), c.Y + rad * Math.Sin(a), sz + (tz - sz) * t), v);
      }
      arcs++;
    }

    var planes = pts.Select(p => new Plane(origin.PointAt(p.X, p.Y, p.Z), origin.XAxis, origin.YAxis)).ToList();
    double len = 0, time = 0;
    for (int i = 1; i < planes.Count; i++)
    {
      double d = planes[i].Origin.DistanceTo(planes[i - 1].Origin);
      len += d; time += d / spd[i];
    }
    Planes = planes;
    Speeds = spd;
    Preview = planes.Count > 1 ? new PolylineCurve(planes.Select(p => p.Origin)) : null;
    Info = string.Format(CultureInfo.InvariantCulture,
      "{0} lines, {1} moves, {2} arcs -> {3} targets\npath {4:0} mm, about {5:0} s {6}{7}",
      text.Count, moves, arcs, planes.Count, len, time, capped > 0 ? "with the speeds capped" : "at the programmed speeds",
      warnings.Count > 0 ? "\n" + string.Join("\n", warnings) : "");
    var status = new List<string>();
    var inv = CultureInfo.InvariantCulture;
    // below 100 % in 01 STRATEGY the cap is the master's feed; at 100 % it is the tool set's cutter feed itself
    string share = cap < full - 1e-6 ? string.Format(inv, "{0:0} % of the tool set's cutter feed", 100 * cap / full) : null;
    string at = share == null ? string.Format(inv, "the tool set's cutter feed {0:0.#} mm/s", cap)
                              : string.Format(inv, "the master's feed {0:0.#} mm/s ({1})", cap, share);
    if (cap <= 0) status.Add("STOP NC file: the tool set gives no cutter feed, so its cutting speeds cannot be capped.");
    else if (capped > 0)
      status.Add(capped == 1 ? string.Format(inv, "! NC file: 1 move asks for {0:0.#} mm/s; capped at {1}", asked, at)
                             : string.Format(inv, "! NC file: {0} moves ask for up to {1:0.#} mm/s; capped at {2}", capped, asked, at));
    else status.Add(share == null ? string.Format(inv, "OK NC file: no move faster than the tool set's cutter feed ({0:0.#} mm/s)", cap)
                                  : string.Format(inv, "OK NC file: no move faster than the master's feed ({0:0.#} mm/s, {1})", cap, share));
    if (low > 0)
      status.Add(low == 1 ? "STOP NC file: 1 rapid move (G0) ends below the NC zero, inside the material: change the file."
                          : "STOP NC file: " + low + " rapid moves (G0) end below the NC zero, inside the material: change the file.");
    if (through > 0)
      status.Add(through == 1 ? "STOP NC file: 1 rapid move (G0) passes through the log: change the file."
                              : "STOP NC file: " + through + " rapid moves (G0) pass through the log: change the file.");
    // what the file asked for and this block does not do: the warnings of Info, one line each in 11 STATUS (a STOP where the cut would not
    // follow the file, a ! where the tool centre or the start is only handled differently)
    foreach (var w in warnings)
      status.Add((w.StartsWith("Canned") || w.StartsWith("G18") || w.StartsWith("Arc without") ? "STOP" : "!") + " NC file: " + w);
    int commas = text.Count(l => Regex.IsMatch(l, @"[A-Z]\s*[-+]?\d+,\d"));
    if (commas > 0)
      status.Add("STOP NC file: " + (commas == 1 ? "1 line uses" : commas + " lines use") + " a decimal comma (X12,5): it is read as X12. Write 12.5 in the file.");
    Status = status;
  }

  // A rapid move's tip line crosses the stock, or starts or ends inside a closed piece of it; touching its surface is no crossing.
  static bool Through(List<Mesh> logs, Point3d a, Point3d b)
  {
    foreach (var m in logs)
    {
      if (m.IsClosed && (m.IsPointInside(a, 0.01, true) || m.IsPointInside(b, 0.01, true))) return true;
      if (a.DistanceTo(b) < 1e-6) continue;
      var hits = Intersection.MeshLine(m, new Line(a, b));
      if (hits != null && hits.Any(p => p.DistanceTo(a) > 0.01 && p.DistanceTo(b) > 0.01)) return true;
    }
    return false;
  }

  static object Unwrap(object o) { return o is IGH_Goo g ? g.ScriptVariable() : o; }
  static double Number(object o)
  {
    double v;
    return double.TryParse(Convert.ToString(o, CultureInfo.InvariantCulture), NumberStyles.Float, CultureInfo.InvariantCulture, out v) ? v : 0;
  }
}
