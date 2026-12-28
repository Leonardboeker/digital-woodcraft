// Team Cell (Digital Woodcraft operator): shows what a team file carries besides its program and checks it
// against this cell: when the file was saved, how many moves it has, the team's strategy and PRC build, and the
// stock, table and jig the team planned with (drawn over the cell from Rhino for a check by eye), compared with this
// cell (Cell, from Cell Parts: scripts/cell_parts.cs). Team Operations beside it draws the operations the team drew
// (scripts/team_operations.cs). Read File updates by itself when the file changes, e.g. after a pull, and this
// component with it. The team's tools are compared by the Tool Check next to it (scripts/tool_check.cs). Ok: the cell
// matches (within CellTol) and a stock is on DW::Stock. A second instance without the RAPID moves, Cell Ok, gates the run and the RAPID file
// (this one reads the RAPID code, which Ok gates, so one component would be a cycle).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.Geometry;

public class Script_Instance : GH_ScriptInstance
{
  static readonly CultureInfo IC = CultureInfo.InvariantCulture;
  const double CellTol = 5.0;  // mm between bounding-box corners before a part of the cell counts as different
  static readonly string[] Parts = { "Stock", "Table", "Jig" };
  static readonly Regex ToolLine = new Regex(@"^(tools|cutter|spindle|chainsaw|cuts need) ");  // shown by the Tool Check

  private void RunScript(object File, List<object> Data, List<object> Rapid, object Time, object Cell, ref object TeamCell, ref object Ok, ref object Info)
  {
    Ok = false;
    var info = new List<string>();
    string path = Text(File);
    // the time of the file on this computer (unpacked or pulled), not when the team saved it
    if (System.IO.File.Exists(path))
      info.Add("Team file " + System.IO.Path.GetFileName(path) + ", file time on this computer " + System.IO.File.GetLastWriteTime(path).ToString("dd.MM.yyyy HH:mm", IC) + ".");
    // the moves the controller runs: one Move instruction per line of the RAPID program
    int moves = Regex.Matches(string.Join("\n", (Rapid ?? new List<object>()).Select(Text)), @"^\s*Move(L|J|C|AbsJ)\b", RegexOptions.Multiline).Count;
    double time = Num(Text(Time));
    string sim = double.IsNaN(time) ? "." : ", " + (int)(time / 60) + " min " + (int)(time % 60) + " s in this cell's simulation.";
    info.Add(moves > 0 ? "Moves: " + moves + " in the RAPID program" + sim
                       : "Moves: none in the RAPID program, while row 03 blocks it (tool check or Cell Ok) or the file holds no program" + sim);

    var lines = (Data ?? new List<object>()).Select(Text).Where(s => s.Length > 0).ToList();
    var cellLines = lines.Where(s => s.StartsWith("cell ")).ToList();
    string prcLine = lines.FirstOrDefault(s => s.StartsWith("PRC "));
    // the team's own lines (name, strategy, valid, time), one item since v0.11, without the tool lines
    string teamText = string.Join("\n", lines.Where(s => !Regex.IsMatch(s, "^(cell|op|task|PRC) "))
      .SelectMany(s => s.Split('\n')).Select(s => s.Trim()).Where(s => s.Length > 0 && !ToolLine.IsMatch(s)));
    if (teamText.Length > 0) info.Add(teamText);

    var prc = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => a.GetName().Name == "PRC.GH");
    string here = prc == null ? "?" : prc.GetName().Version.ToString();
    if (prcLine == null) info.Add("PRC build of the team: not in the file (saved before v0.11). Here: " + here + ".");
    else if (prcLine.Substring(4).Trim() != here) info.Add("! PRC build differs: team " + prcLine.Substring(4).Trim() + ", here " + here + ". Check the simulation closely.");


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
    if (cellLines.Count == 0) info.Add("The team file carries no cell (saved before v0.11): check the stock and jig by eye. Run and the RAPID file stay off: let the team save again.");
    else
    {
      var mine = Parts.ToDictionary(p => p, p => new List<GeometryBase>());
      var cell = (Cell is IGH_Goo cg ? cg.ScriptVariable() : Cell) as IEnumerable<KeyValuePair<string, GeometryBase>>;
      foreach (var kv in cell ?? Enumerable.Empty<KeyValuePair<string, GeometryBase>>())
        if (mine.ContainsKey(kv.Key)) mine[kv.Key].Add(kv.Value);
      var diff = new List<string>();
      foreach (var p in Parts)
      {
        var a = Box(teamGeo[p]); var b = Box(mine[p]);
        int na = teamGeo[p].Count, nb = mine[p].Count;
        if (na == 0 && nb == 0) continue;
        if (na == 0 || nb == 0) { diff.Add(p + ": " + na + " objects in the team file, " + nb + " on DW::" + p + " here"); continue; }
        double d = Math.Max(a.Min.DistanceTo(b.Min), a.Max.DistanceTo(b.Max));
        if (d > CellTol) diff.Add(p + ": off by " + Fmt(Math.Round(d)) + " mm (bounding box)");
      }
      // a part with no object in the file and none here was not compared: the match line names only the parts it looked at
      var none = Parts.Where(p => teamGeo[p].Count == 0 && mine[p].Count == 0).ToList();
      var looked = Parts.Where(p => !none.Contains(p)).Select(p => p.ToLowerInvariant()).ToList();
      info.Add(diff.Count == 0 ? "Cell: " + (looked.Count > 1 ? string.Join(", ", looked.Take(looked.Count - 1)) + " and " + looked.Last() : looked.FirstOrDefault() ?? "nothing") + " match this cell (within " + CellTol + " mm)."
        : "! Cell differs. " + string.Join("; ", diff) + ". The team planned on the cell drawn in orange: move the log or jig, or let the team plan again.");
      foreach (var p in none) if (p != "Stock") info.Add("! DW::" + p + " holds no object, in the file and here: nothing was compared for it.");
      if (mine["Stock"].Count == 0) info.Add("! No stock on DW::Stock here: place the log first.");
      bool ok = diff.Count == 0 && unread == 0 && mine["Stock"].Count > 0;
      Ok = ok;
      if (!ok) info.Add("Run (row 05) and the RAPID file (row 06) stay off until the cell matches, a stock is on DW::Stock and every object in the file is read.");
    }

    if (unread > 0) info.Add("! " + unread + " objects in the file could not be read.");
    Info = string.Join("\n", info);
    // the instance whose Rapid pin has no wire is the gate (Cell Ok): its caption says what it decides
    if (Component.Params.Input[2].SourceCount == 0) Component.Message = "Cell Ok: " + ((bool)Ok ? "True" : "False");
  }

  static JsonNode Parse(string s) { try { return JsonNode.Parse(s); } catch { return null; } }
  static GeometryBase FromJson(string s) { try { return s == null ? null : Rhino.Runtime.CommonObject.FromJSON(s) as GeometryBase; } catch { return null; } }
  // invariant: a German or Spanish Rhino would write 999,3 and Num could not read it back
  static string Text(object o) { return Convert.ToString(o is IGH_Goo g ? g.ScriptVariable() : o, IC) ?? ""; }
  static double Num(string s) { return double.TryParse(s, NumberStyles.Float, IC, out double v) ? v : double.NaN; }
  static string Fmt(double v) { return v.ToString("0.#", IC); }

  static BoundingBox Box(IEnumerable<GeometryBase> items)
  {
    var box = BoundingBox.Empty;
    foreach (var g in items) box.Union(g.GetBoundingBox(true));
    return box;
  }
}
