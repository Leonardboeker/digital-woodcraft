// Team Cell (Digital Woodcraft operator): shows what a team file carries besides its program and checks it
// against this cell: when the file was saved, how many moves it has, the team's tool values and PRC build,
// and the stock, table and jig the team planned with (drawn over the cell from Rhino for a check by eye).
// Read File updates by itself when the file changes, e.g. after a pull, and this component with it.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.Geometry;

public class Script_Instance : GH_ScriptInstance
{
  const double CellTol = 5.0;  // mm between bounding-box corners before a part of the cell counts as different
  const double ToolTol = 0.5;  // mm
  static readonly string[] Parts = { "Stock", "Table", "Jig" };
  static readonly string[][] ToolKeys = {
    new[] { "cutter", @"\bcutter ([-0-9.]+) mm" }, new[] { "spindle TCP", @"spindle TCP ([-0-9.]+) mm" },
    new[] { "cutter length", @"cutter length ([-0-9.]+) mm" }, new[] { "chainsaw bar", @"chainsaw bar ([-0-9.]+) mm" },
    new[] { "holder", @"holder ([-0-9.]+) mm" } };

  private void RunScript(object File, List<object> Data, List<object> Rapid, object Time, object Tools,
                         List<object> Stock, List<object> Table, List<object> Jig, ref object TeamCell, ref object Info)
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
    string prcLine = lines.FirstOrDefault(s => s.StartsWith("PRC "));
    string teamText = string.Join("\n", lines.Where(s => !s.StartsWith("cell ") && !s.StartsWith("PRC ")));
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

    var teamGeo = Parts.ToDictionary(p => p, p => new List<GeometryBase>());
    int unread = 0;
    foreach (var s in cellLines)
    {
      int sp = s.IndexOf(' ', 5), br = s.IndexOf('{');
      string part = sp > 0 ? s.Substring(5, sp - 5) : "";
      var geo = br > 0 ? Rhino.Runtime.CommonObject.FromJSON(s.Substring(br)) as GeometryBase : null;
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
      if (unread > 0) info.Add("! " + unread + " cell objects in the file could not be read.");
    }
    Info = string.Join("\n", info);
  }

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
