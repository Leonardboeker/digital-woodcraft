// Team Cell (Digital Woodcraft operator): shows what a team file carries besides its program and checks it
// against this cell: when the file was saved, how many moves it has, the team's tool values and PRC build,
// the stock, table and jig the team planned with (drawn over the cell from Rhino for a check by eye), and the
// operations the team drew, in their layer colours and with their layer names. Show picks which operations to draw.
// Read File updates by itself when the file changes, e.g. after a pull, and this component with it.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Globalization;
using System.Linq;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.Geometry;

public class Script_Instance : GH_ScriptInstance
{
  const double CellTol = 5.0;  // mm between bounding-box corners before a part of the cell counts as different
  const double ToolTol = 0.5;  // mm
  const double LabelLift = 90; // mm between the rows of operation names above the highest drawn object
  static readonly string[] Parts = { "Stock", "Table", "Jig" };
  static readonly Regex OpType = new Regex(@"^DW::(Slot_Inclined|Drill|Pocket|Contour|Saw|Slot)", RegexOptions.IgnoreCase);
  static readonly string[][] ToolKeys = {
    new[] { "cutter", @"\bcutter ([-0-9.]+) mm" }, new[] { "spindle TCP", @"spindle TCP ([-0-9.]+) mm" },
    new[] { "cutter length", @"cutter length ([-0-9.]+) mm" }, new[] { "chainsaw bar", @"chainsaw bar ([-0-9.]+) mm" },
    new[] { "holder", @"holder ([-0-9.]+) mm" } };

  private void RunScript(object File, List<object> Data, List<object> Rapid, object Time, object Tools,
                         List<object> Stock, List<object> Table, List<object> Jig, List<object> Show,
                         ref object TeamCell, ref object Ops, ref object Colours, ref object Labels, ref object LabelAt, ref object Info)
  {
    var info = new List<string>();
    string path = Text(File);
    if (System.IO.File.Exists(path))
      info.Add("Team file " + System.IO.Path.GetFileName(path) + ", saved " + System.IO.File.GetLastWriteTime(path).ToString("dd.MM.yyyy HH:mm") + ".");
    // the moves the controller runs: one Move instruction per line of the RAPID program
    int moves = Regex.Matches(string.Join("\n", (Rapid ?? new List<object>()).Select(Text)), @"^\s*Move(L|J|C|AbsJ)\b", RegexOptions.Multiline).Count;
    double time = Num(Text(Time));
    info.Add("Moves: " + moves + " in the RAPID program" + (double.IsNaN(time) ? "." : ", " + (int)(time / 60) + " min " + (int)(time % 60) + " s in this cell's simulation."));

    var lines = (Data ?? new List<object>()).Select(Text).Where(s => s.Length > 0).ToList();
    var cellLines = lines.Where(s => s.StartsWith("cell ")).ToList();
    var opLines = lines.Where(s => s.StartsWith("op ")).ToList();
    string prcLine = lines.FirstOrDefault(s => s.StartsWith("PRC "));
    string teamText = string.Join("\n", lines.Where(s => !Regex.IsMatch(s, "^(cell|op|task|PRC) ")));
    if (teamText.Length > 0) info.Add(teamText);

    var prc = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => a.GetName().Name == "PRC.GH");
    string here = prc == null ? "?" : prc.GetName().Version.ToString();
    if (prcLine == null) info.Add("PRC build of the team: not in the file (saved before v0.11). Here: " + here + ".");
    else if (prcLine.Substring(4).Trim() != here) info.Add("! PRC build differs: team " + prcLine.Substring(4).Trim() + ", here " + here + ". Check the simulation closely.");

    string toolsHere = Text(Tools);
    foreach (var k in ToolKeys)
    {
      double team = Find(teamText, k[1]), mine = Find(toolsHere, k[1]);
      if (double.IsNaN(team) || double.IsNaN(mine) || Math.Abs(team - mine) <= ToolTol) continue;
      info.Add("! " + k[0] + ": " + Fmt(team) + " mm in the team file, " + Fmt(mine) + " mm here. " + (k[0] == "cutter"
        ? "The paths are offset for the team's cutter: mount that one or let the team plan again."
        : "This cell's value counts for the simulation (Valid)."));
    }

    // cell lines: cell {"part": "Stock", "geometry": ...} since v0.12, cell Stock {geometry} in v0.11
    var teamGeo = Parts.ToDictionary(p => p, p => new List<GeometryBase>());
    int unread = 0;
    foreach (var s in cellLines)
    {
      string part = "", geoJson = null;
      if (s.StartsWith("cell {")) { var o = Parse(s.Substring(5)); part = (string)o?["part"] ?? ""; geoJson = o?["geometry"]?.ToJsonString(); }
      else { int sp = s.IndexOf(' ', 5), br = s.IndexOf('{'); if (sp > 0) part = s.Substring(5, sp - 5); if (br > 0) geoJson = s.Substring(br); }
      var geo = FromJson(geoJson);
      if (geo != null && teamGeo.ContainsKey(part)) teamGeo[part].Add(geo); else unread++;
    }
    TeamCell = teamGeo.Values.SelectMany(g => g).ToList();
    if (cellLines.Count == 0) info.Add("The team file carries no cell (saved before v0.11): check the stock and jig by eye.");
    else
    {
      var mine = new Dictionary<string, List<object>> { { "Stock", Stock }, { "Table", Table }, { "Jig", Jig } };
      var diff = new List<string>();
      foreach (var p in Parts)
      {
        var a = Box(teamGeo[p].Cast<object>()); var b = Box(mine[p]);
        int na = teamGeo[p].Count, nb = (mine[p] ?? new List<object>()).Count(o => o != null);
        if (na == 0 && nb == 0) continue;
        if (na == 0 || nb == 0) { diff.Add(p + ": " + na + " objects in the team file, " + nb + " on DW::" + p + " here"); continue; }
        double d = Math.Max(a.Min.DistanceTo(b.Min), a.Max.DistanceTo(b.Max));
        if (d > CellTol) diff.Add(p + ": off by " + Fmt(Math.Round(d)) + " mm (bounding box)");
      }
      info.Add(diff.Count == 0 ? "Cell: stock, table and jig match this cell (within " + CellTol + " mm)."
        : "! Cell differs. " + string.Join("; ", diff) + ". The team planned on the cell drawn in orange: move the log or jig, or let the team plan again.");
    }

    // op lines: op {"layer": "DW::Pocket::depth 15", "color": [r, g, b], "geometry": ...}, one per drawn curve or saw surface
    var show = new HashSet<string>((Show ?? new List<object>()).Select(Text), StringComparer.OrdinalIgnoreCase);
    bool pick = Component.Params.Input.Any(p => p.Name == "Show" && p.SourceCount > 0);  // nothing wired into Show: draw all
    var ops = new List<GeometryBase>(); var colours = new List<Color>();
    var layers = new List<string>(); var count = new Dictionary<string, int>(); var boxes = new Dictionary<string, BoundingBox>();
    var layerColour = new Dictionary<string, Color>();
    foreach (var s in opLines)
    {
      var o = Parse(s.Substring(3));
      var geo = FromJson(o?["geometry"]?.ToJsonString());
      string layer = (string)o?["layer"] ?? "";
      if (geo == null) { unread++; continue; }
      if (!count.ContainsKey(layer)) { layers.Add(layer); count[layer] = 0; boxes[layer] = BoundingBox.Empty; }
      count[layer]++;
      var c = o["color"] as JsonArray;
      var col = c != null && c.Count == 3 ? Color.FromArgb((int)c[0], (int)c[1], (int)c[2]) : Color.Black;
      if (pick && !show.Contains(OpType.Match(layer).Groups[1].Value)) continue;
      ops.Add(geo); colours.Add(col); layerColour[layer] = col;
      var bb = boxes[layer]; bb.Union(geo.GetBoundingBox(true)); boxes[layer] = bb;
    }
    var shown = layers.Where(l => boxes[l].IsValid).ToList();
    Labels = shown.Select(Name).ToList();
    // one name per layer, in three staggered rows above everything drawn, ordered along the log (the longer side of all
    // drawn objects) so neighbours never share a row; each gets a thin leader in its layer colour, sent out with the operations
    var all = BoundingBox.Empty;
    foreach (var l in shown) all.Union(boxes[l]);
    bool alongY = all.IsValid && all.Max.Y - all.Min.Y > all.Max.X - all.Min.X;
    double top = all.IsValid ? all.Max.Z : 0;
    var at = new Point3d[shown.Count];
    var order = shown.OrderBy(l => alongY ? boxes[l].Center.Y : boxes[l].Center.X).ToList();
    for (int i = 0; i < order.Count; i++)
    {
      var b = boxes[order[i]];
      var p = new Point3d(b.Center.X, b.Center.Y, top + LabelLift * (1 + i % 3));
      at[shown.IndexOf(order[i])] = p;
      ops.Add(new LineCurve(new Point3d(p.X, p.Y, b.Max.Z), p)); colours.Add(layerColour[order[i]]);
    }
    Ops = ops; Colours = colours; LabelAt = at.ToList();
    if (opLines.Count == 0) info.Add("The team file carries no drawn operations (saved before v0.12): the paths show in the simulation only.");
    else info.Add("Operations: " + string.Join(", ", layers.Select(l => count[l] + " " + Name(l))) + " (drawn in their layer colours, "
                  + (shown.Count == layers.Count ? "all shown" : shown.Count + " of " + layers.Count + " layers shown") + ").");
    if (unread > 0) info.Add("! " + unread + " objects in the file could not be read.");
    Info = string.Join("\n", info);
  }

  static string Name(string layer) { return Regex.Replace(layer, "^DW::", "").Replace("::", " "); }  // DW::Pocket::depth 15 -> Pocket depth 15
  static JsonNode Parse(string s) { try { return JsonNode.Parse(s); } catch { return null; } }
  static GeometryBase FromJson(string s) { try { return s == null ? null : Rhino.Runtime.CommonObject.FromJSON(s) as GeometryBase; } catch { return null; } }
  static string Text(object o) { return o is IGH_Goo g ? Convert.ToString(g.ScriptVariable()) ?? "" : Convert.ToString(o) ?? ""; }
  static double Num(string s) { return double.TryParse(s, NumberStyles.Float, CultureInfo.InvariantCulture, out double v) ? v : double.NaN; }
  static double Find(string text, string rx) { var m = Regex.Match(text ?? "", rx); return m.Success ? Num(m.Groups[1].Value) : double.NaN; }
  static string Fmt(double v) { return v.ToString("0.#", CultureInfo.InvariantCulture); }

  static BoundingBox Box(IEnumerable<object> items)
  {
    var box = BoundingBox.Empty;
    foreach (var o in items ?? Enumerable.Empty<object>())
    {
      object g = o is IGH_Goo goo ? goo.ScriptVariable() : o;
      if (g is GeometryBase geo) box.Union(geo.GetBoundingBox(true));
    }
    return box;
  }
}
