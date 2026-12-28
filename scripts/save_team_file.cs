// Save Team File (Digital Woodcraft): writes this team's robot program (JSON from PRC Serialize Commands) to
// exchange/<team>.json. The file also carries the cell it was planned in (stock, table, jig: Cell, from Cell Parts,
// scripts/cell_parts.cs), the drawn operations (every curve and saw surface on the DW layers the rows read, with its
// layer and colour) and the PRC build, so the robot operator sees the program on the same log and jig, and the browser
// viewer can draw it without Rhino.
// Only when Valid in 11 STATUS reads True. The report stays until the program or the cell changes; then the block asks for a new save.
// The folder is found from this .gh file: <repo>/grasshopper/DW_Master.gh -> <repo>/exchange/.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Special;
using Grasshopper.Kernel.Types;
using Rhino.FileIO;
using Rhino.Geometry;

public class Script_Instance : GH_ScriptInstance
{
  // the layers the rows read: DW::Drill*, DW::Pocket*, DW::Contour*, DW::Slot and DW::Slot::*, DW::Slot_Inclined*, DW::Saw*
  static readonly Regex OpLayer = new Regex(@"^DW::(Drill|Pocket|Contour|Slot_Inclined|Saw)|^DW::Slot(::|$)", RegexOptions.IgnoreCase);
  // the last save, per block: file, what was saved, report, time (a button is down for one solve only, then the report would be gone)
  static readonly Dictionary<Guid, string[]> Last = new Dictionary<Guid, string[]>();
  const int ViewFaces = 5000;  // triangles per object for the browser: a scanned log has far more than a screen needs
  // the master's rows by group number, for the task lines
  static readonly Dictionary<string, string> RowOp = new Dictionary<string, string> { { "03", "Drill" }, { "04", "Pocket" },
    { "05", "Contour" }, { "06", "Slot" }, { "07", "Slot_Inclined" }, { "08", "Saw" }, { "09", "NC" }, { "10", "Moves" } };

  private void RunScript(object Team, object Json, object Cell, object Save, object Valid, ref object Path, ref object Info)
  {
    string ghPath = this.Component?.OnPingDocument()?.FilePath;
    if (string.IsNullOrEmpty(ghPath)) { Info = "Save this .gh file inside your copy of the repo first."; return; }
    string bad = Unwritable(Convert.ToString(Team));
    if (bad.Length > 0) { Info = Refuse(bad); return; }
    string team = TeamName(Convert.ToString(Team));
    if (team.Length == 0) { Info = "Type your team name into the panel."; return; }
    string dir = System.IO.Path.GetFullPath(System.IO.Path.Combine(System.IO.Path.GetDirectoryName(ghPath), "..", "exchange"));
    string file = System.IO.Path.Combine(dir, team + ".json");
    Path = file;
    if (!(Valid is bool valid && valid)) { Info = "Not saved: Valid in 11 STATUS must read True first."; return; }
    string json = Convert.ToString(Json), content = json + string.Join(",", Parts(Cell).Select(p => p.Key + p.Value.DataCRC(0)));
    if (!(Save is bool save && save))
    {
      Info = !Last.TryGetValue(this.Component.InstanceGuid, out string[] last) || last[0] != file ? "Press Save team file to write " + file
           : last[1] == content ? last[2] : "! Changed since you saved at " + last[3] + ": press Save team file again.";
      return;
    }
    // a failed press is a report too: after the button comes up the panel must not fall back to an older "Saved ..."
    string Fail(string m) { Last[this.Component.InstanceGuid] = new[] { file, content, m, DateTime.Now.ToString("HH:mm:ss") }; return m; }
    if (string.IsNullOrEmpty(json)) { Info = Fail("Nothing saved: there is no robot program yet."); return; }
    JsonNode root;
    try { root = JsonNode.Parse(json); } catch (Exception e) { Info = Fail("Not saved: the program is no JSON (" + e.Message + ")."); return; }
    if (!(root?["data"]?["data"] is JsonObject data)) { Info = Fail("Not saved: the program has no optional data block."); return; }
    var prc = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => a.GetName().Name == "PRC.GH");
    if (prc != null) Add(data, "PRC " + prc.GetName().Version);
    int cell = AddCell(data, Cell);
    int ops = AddOperations(data, Rhino.RhinoDoc.ActiveDoc);
    AddTasks(data, root, this.Component.OnPingDocument(), Rhino.RhinoDoc.ActiveDoc);
    try
    {
      // write next to it, then swap: a sync client or a crash never leaves half a file
      Directory.CreateDirectory(dir);
      string part = file + ".part";
      File.WriteAllText(part, root.ToJsonString());
      if (File.Exists(file)) File.Replace(part, file, null); else File.Move(part, file);
    }
    catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)  // a sync client or a virus scanner holds the file
    {
      try { File.Delete(file + ".part"); } catch { }
      Info = Fail("Not saved: file is locked or read-only: close the program holding it and press again."); return;
    }
    string time = DateTime.Now.ToString("HH:mm:ss"), report = "Saved " + team + ".json with the program, the cell (" + cell + " objects) and " + ops
      + " drawn operations at " + time + ".\nUpload it from exchange/ on the GitHub page (Add file > Upload files), then press Check upload.";
    Last[this.Component.InstanceGuid] = new[] { file, content, report, time };
    Info = report;
  }

  // ---- shared team name: the same in save_team_file.cs and pull_team_file.cs (Save, Pull and Check upload; the test battery checks it) ----
  // "Jörg" gives joerg, "Team A" team_a, "x.json" x: umlauts spelled out, other accents dropped, a trailing .json removed, then
  // only letters, digits, - and _ stay, so the name cannot point outside exchange/
  static string TeamName(string text)
  {
    string t = (text ?? "").Trim().ToLowerInvariant().Replace("ä", "ae").Replace("ö", "oe").Replace("ü", "ue").Replace("ß", "ss");
    t = new string(t.Normalize(NormalizationForm.FormD).Where(c => CharUnicodeInfo.GetUnicodeCategory(c) != UnicodeCategory.NonSpacingMark).ToArray());
    return Regex.Replace(Regex.Replace(t, @"\.json$", ""), "[^a-z0-9_-]+", "_").Trim('_');
  }
  // letters the name cannot keep (for example Ł, ø or Cyrillic): they would drop out silently and two teams could end up with the same file
  static string Unwritable(string text)
  {
    string t = (text ?? "").Trim().ToLowerInvariant().Replace("ä", "ae").Replace("ö", "oe").Replace("ü", "ue").Replace("ß", "ss");
    t = new string(t.Normalize(NormalizationForm.FormD).Where(c => CharUnicodeInfo.GetUnicodeCategory(c) != UnicodeCategory.NonSpacingMark).ToArray());
    return new string(t.Where(c => char.IsLetter(c) && (c < 'a' || c > 'z')).Distinct().ToArray());
  }
  static string Refuse(string bad) { return "The team name has letters that cannot be written a-z (" + bad + "): write the name with plain letters, for example Lukasz."; }
  // ---- end of the shared team name ----

  static void Add(JsonObject data, string line) { data[data.Count.ToString()] = line; }

  // ToJSON writes the object alone (no file path, no user name), without user data.
  static JsonNode Geo(GeometryBase g) { return JsonNode.Parse(g.ToJSON(new SerializationOptions { WriteUserData = false })); }

  static IEnumerable<KeyValuePair<string, GeometryBase>> Parts(object cell)
  {
    return (cell is IGH_Goo goo ? goo.ScriptVariable() : cell) as IEnumerable<KeyValuePair<string, GeometryBase>> ?? Enumerable.Empty<KeyValuePair<string, GeometryBase>>();
  }

  // One line per object of the cell, in the order Cell Parts gives (stock, table, jig):
  // cell {"part": ..., "geometry": Rhino object, "view": mesh for the browser}
  static int AddCell(JsonObject data, object cell)
  {
    int n = 0;
    foreach (var p in Parts(cell))
    {
      Add(data, "cell " + new JsonObject { ["part"] = p.Key, ["geometry"] = Geo(p.Value), ["view"] = MeshView(p.Value) }.ToJsonString());
      n++;
    }
    return n;
  }

  // One line per drawn operation: op {"layer": ..., "color": [r, g, b], "geometry": ..., "view": points or mesh}.
  // Same objects as the rows: visible curves, on DW::Saw* only surfaces (saw lines are not read). Hidden objects are not cut.
  static int AddOperations(JsonObject data, Rhino.RhinoDoc doc)
  {
    if (doc == null) return 0;
    int n = 0;
    var all = new Rhino.DocObjects.ObjectEnumeratorSettings { HiddenObjects = false, LockedObjects = true, IncludeLights = false };
    foreach (var obj in doc.Objects.GetObjectList(all))
    {
      string layer = doc.Layers[obj.Attributes.LayerIndex].FullPath;
      if (!OpLayer.IsMatch(layer) || !obj.Visible) continue;
      GeometryBase geo = obj.Geometry;
      JsonObject view;
      if (layer.StartsWith("DW::Saw", StringComparison.OrdinalIgnoreCase)) { if (!(geo is Brep || geo is Extrusion)) continue; view = MeshView(geo); }
      else if (geo is Curve c) view = PointView(c);
      else continue;
      var col = obj.Attributes.DrawColor(doc);
      Add(data, "op " + new JsonObject { ["layer"] = layer, ["color"] = new JsonArray(col.R, col.G, col.B), ["geometry"] = Geo(geo), ["view"] = view }.ToJsonString());
      n++;
    }
    return n;
  }

  // One line per robot path component: task {"id": ..., "op": "Pocket", "color": [r, g, b]}. PRC gives every program task
  // the first 8 hex digits of the id of the component that made it; the component's group number names the row.
  static void AddTasks(JsonObject data, JsonNode root, GH_Document gh, Rhino.RhinoDoc doc)
  {
    if (gh == null || !(root["payload"] is JsonArray payload)) return;
    var groups = gh.Objects.OfType<GH_Group>().ToList();
    var ids = payload.Select(t => (string)t?["motionGroupTask"]?["data"]?["id"]).Where(s => !string.IsNullOrEmpty(s)).Distinct();
    foreach (string id in ids)
    {
      var obj = gh.Objects.FirstOrDefault(o => o.InstanceGuid.ToString("N").StartsWith(id));
      string row = obj == null ? "" : groups.Where(g => g.ObjectIDs.Contains(obj.InstanceGuid))
        .Select(g => Regex.Match(g.NickName, "^[0-9]{2}").Value).FirstOrDefault(r => RowOp.ContainsKey(r)) ?? "";
      string op = RowOp.TryGetValue(row, out string name) ? name : "Other";
      int li = doc == null ? -1 : doc.Layers.FindByFullPath("DW::" + op, -1);
      var col = li >= 0 ? doc.Layers[li].Color : System.Drawing.Color.FromArgb(125, 128, 136);
      Add(data, "task " + new JsonObject { ["id"] = id, ["op"] = op, ["color"] = new JsonArray(col.R, col.G, col.B) }.ToJsonString());
    }
  }

  // For the browser: flat lists, 0.1 mm. A curve as polyline points (0.2 mm off the curve at most), a solid or surface as triangles.
  static JsonObject PointView(Curve c)
  {
    var pl = c.ToPolyline(0.2, 0.05, 0, 0);
    var p = new JsonArray();
    if (pl != null) foreach (var q in pl.ToPolyline()) { p.Add(R(q.X)); p.Add(R(q.Y)); p.Add(R(q.Z)); }
    return new JsonObject { ["p"] = p };
  }

  static JsonObject MeshView(GeometryBase g)
  {
    Mesh mesh = (g as Mesh)?.DuplicateMesh();
    if (mesh == null)
    {
      Brep b = g is Extrusion e ? e.ToBrep() : g as Brep;
      mesh = new Mesh();
      foreach (var m in (b == null ? null : Mesh.CreateFromBrep(b, MeshingParameters.FastRenderMesh)) ?? new Mesh[0]) mesh.Append(m);
    }
    if (mesh.Faces.Count > ViewFaces) mesh.Reduce(ViewFaces, false, 10, false);
    mesh.Faces.ConvertQuadsToTriangles();
    var v = new JsonArray(); var t = new JsonArray();
    foreach (var q in mesh.Vertices) { v.Add(R(q.X)); v.Add(R(q.Y)); v.Add(R(q.Z)); }
    foreach (var f in mesh.Faces) { t.Add(f.A); t.Add(f.B); t.Add(f.C); }
    return new JsonObject { ["v"] = v, ["t"] = t };
  }

  static double R(double x) { return Math.Round(x, 1); }
}
