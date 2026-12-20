// Team Operations (Digital Woodcraft operator): draws the operations a team drew, from the op lines of its team file
// (every curve and saw surface on the DW layers the master reads, with its layer and colour), over the cell in their
// layer colours, with one name per layer. Show picks which operations to draw; nothing wired into Show draws all.
// Team Cell beside it checks the rest of the file (scripts/team_cell.cs).
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Linq;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.Geometry;

public class Script_Instance : GH_ScriptInstance
{
  const double LabelLift = 90; // mm between the rows of operation names above the highest drawn object
  static readonly Regex OpType = new Regex(@"^DW::(Slot_Inclined|Drill|Pocket|Contour|Saw|Slot)", RegexOptions.IgnoreCase);

  private void RunScript(List<object> Data, List<object> Show, ref object Ops, ref object Colours, ref object Labels, ref object LabelAt, ref object Info)
  {
    var info = new List<string>();
    var opLines = (Data ?? new List<object>()).Select(Text).Where(s => s.StartsWith("op ")).ToList();
    int unread = 0;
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
    if (unread > 0) info.Add("! " + unread + " operations in the file could not be read.");
    Info = string.Join("\n", info);
  }

  static string Name(string layer) { return Regex.Replace(layer, "^DW::", "").Replace("::", " "); }  // DW::Pocket::depth 15 -> Pocket depth 15
  static JsonNode Parse(string s) { try { return JsonNode.Parse(s); } catch { return null; } }
  static GeometryBase FromJson(string s) { try { return s == null ? null : Rhino.Runtime.CommonObject.FromJSON(s) as GeometryBase; } catch { return null; } }
  static string Text(object o) { return o is IGH_Goo g ? Convert.ToString(g.ScriptVariable()) ?? "" : Convert.ToString(o) ?? ""; }
}
