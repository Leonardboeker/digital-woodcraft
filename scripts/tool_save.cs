// Save Tool Set (Digital Woodcraft), robot operator: writes the TCPs and meshes of row 02 into tools/tool_set.json as
// measured values once both TCPs are typed (a mesh alone keeps the status); the old file goes to tools/_kept/ first. SpindleTcp and ChainsawTcp come from the Tool TCP blocks
// (typed in row 02, or the file's), SpindleMesh and ChainsawMesh from the mesh inputs of row 02 (empty: the file's mesh
// stays). Upload the saved file on the GitHub page; then every master can pull it.
// Also warns when a tool's mesh and its TCP do not fit together (a mesh misleads the eye only, no check uses it).
// The folder is found from this .gh file: <repo>/grasshopper/<file>.gh -> <repo>/tools/tool_set.json.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.FileIO;
using Rhino.Geometry;
using IOFile = System.IO.File;

public class Script_Instance : GH_ScriptInstance
{
  const int MeshFaces = 20000;  // a tool mesh is for the eye: a finer one only makes the file heavy
  static readonly Dictionary<Guid, string> Last = new Dictionary<Guid, string>();  // the last save's report, per block
  static readonly Dictionary<Guid, bool> Held = new Dictionary<Guid, bool>();      // the button's last state
  static readonly CultureInfo IC = CultureInfo.InvariantCulture;

  private void RunScript(object Save, object SpindleTcp, object SpindleMesh, object ChainsawTcp, object ChainsawMesh, ref object Info)
  {
    Pins("Save", "Save", "A button: press it to write the TCPs and meshes of row 02 into tools/tool_set.json as measured values.",
         "SpindleTcp", "Spindle TCP", "The spindle TCP in mm on the flange, from its Tool TCP block.",
         "SpindleMesh", "Spindle mesh", "Optional: the spindle mesh set in row 02. Empty: the file's mesh stays.",
         "ChainsawTcp", "Chainsaw TCP", "The chainsaw TCP in mm on the flange, from its Tool TCP block.",
         "ChainsawMesh", "Chainsaw mesh", "Optional: the chainsaw mesh set in row 02. Empty: the file's mesh stays.",
         "Info", "Info", "What row 02 holds instead of the file, and what the last save did.");
    Guid id = Component.InstanceGuid;
    Mark(id);
    bool press = Pressed(Save);
    string last;
    Last.TryGetValue(id, out last);
    string ghPath = Component.OnPingDocument()?.FilePath;
    if (string.IsNullOrEmpty(ghPath)) { Error("Save this .gh file inside your copy of the repo first."); return; }
    string file = Path.GetFullPath(Path.Combine(Path.GetDirectoryName(ghPath), "..", "tools", "tool_set.json"));
    Tuple<string, Dictionary<string, object>, List<string>> set = Shared(file);
    if (set.Item3.Count > 0)
    {
      foreach (string e in set.Item3) Error(e);
      if (press) Last[id] = last = "Not saved: tools/tool_set.json is not complete.";
      Info = "No tools: " + string.Join("\n", set.Item3) + (last == null ? "" : "\n" + last);
      return;
    }
    Dictionary<string, object> v = set.Item2;
    object spIn = SpindleTcp is IGH_Goo ? ((IGH_Goo)SpindleTcp).ScriptVariable() : SpindleTcp;
    object swIn = ChainsawTcp is IGH_Goo ? ((IGH_Goo)ChainsawTcp).ScriptVariable() : ChainsawTcp;
    if (!(spIn is Point3d) || !(swIn is Point3d))
    {
      string missing = !(spIn is Point3d) ? "spindle" : "chainsaw";
      Component.AddRuntimeMessage(GH_RuntimeMessageLevel.Warning, "No " + missing + " TCP: complete or clear its three panels in row 02.");
      if (press) Last[id] = last = "Not saved: no " + missing + " TCP.";
      Info = "No " + missing + " TCP from row 02: complete or clear its three panels." + (last == null ? "" : "\n" + last);
      return;
    }
    Point3d sp = (Point3d)spIn, sw = (Point3d)swIn;
    Mesh spMesh = AsMesh(SpindleMesh), swMesh = AsMesh(ChainsawMesh);
    List<string> over = new List<string>();
    bool spTyped = sp.DistanceTo((Point3d)v["spindle.tcp"]) > 1e-9, swTyped = sw.DistanceTo((Point3d)v["chainsaw.tcp"]) > 1e-9;
    bool measured = Convert.ToString(v["status"]) == "measured";
    if (spTyped) over.Add("spindle TCP");
    if (swTyped) over.Add("chainsaw TCP");
    if (spMesh != null) over.Add("spindle mesh");
    if (swMesh != null) over.Add("chainsaw mesh");

    // "measured" is written only when both TCPs were typed in row 02 (a set of placeholders with one measured value would open the live Run), or once the file is measured
    bool makesMeasured = measured || (spTyped && swTyped);
    if (press && over.Count == 0)
      Last[id] = last = "Not saved: nothing in row 02 differs from tools/tool_set.json (no TCP typed, no mesh set). Type a measured TCP or set a mesh first.";
    else if (press && !measured && (spTyped ^ swTyped))
      Last[id] = last = "Not saved: the file still holds placeholder TCPs. Type both measured TCPs (spindle and chainsaw), then press again.";
    else if (press)
    {
      try
      {
        JsonObject o = JsonNode.Parse(IOFile.ReadAllText(file)).AsObject();
        if (makesMeasured) o["status"] = "measured";  // only a mesh keeps the file's status
        o["spindle"]["tcp"] = Arr(sp);
        o["chainsaw"]["tcp"] = Arr(sw);
        if (spMesh != null) o["spindle"]["mesh"] = MeshJson(spMesh);
        if (swMesh != null) o["chainsaw"]["mesh"] = MeshJson(swMesh);
        string kept = Keep(file);
        Write(file, Encoding.UTF8.GetBytes(o.ToJsonString(new JsonSerializerOptions { WriteIndented = true }) + "\n"));
        Last[id] = last = "Saved tools/tool_set.json " + (makesMeasured ? "as measured" : "(status stays placeholder: no TCP measured yet)") + " at " + DateTime.Now.ToString("HH:mm:ss") + " ("
          + (over.Count == 0 ? "the file's values" : string.Join(", ", over) + " from row 02") + ")." + kept
          + "\nUpload it on the GitHub page (tools/ > Add file > Upload files); then every master can pull it.";
        Refresh();
      }
      catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)  // a sync client or a virus scanner holds the file
      { Last[id] = last = "Not saved: file is locked or read-only: close the program holding it and press again."; }
      catch (Exception e) { Last[id] = last = "Not saved: " + e.GetBaseException().Message; }
    }

    // the cutter may be left out of the spindle mesh
    Plausible("Spindle", spMesh ?? (Mesh)v["spindle.mesh"], sp, (double)v["cutter.stickout"] + 15);
    Plausible("Chainsaw", swMesh ?? (Mesh)v["chainsaw.mesh"], sw, 15);
    Component.Message = over.Count == 0 ? "the file's values" : over.Count + " from row 02";
    Info = (over.Count == 0 ? "Row 02 holds the file's values: type a measured TCP or set a mesh there, then press Save."
                            : "From row 02 instead of the file: " + string.Join(", ", over) + ". Save writes them into the file.")
      + "\n" + (last ?? "Save writes them into tools/tool_set.json (measured once both TCPs are typed); the old file goes to tools/_kept/.");
  }

  // a held button acts once: only the press itself counts, not a solution that runs while it is still down
  bool Pressed(object button)
  {
    bool now = button is bool && (bool)button, before;
    Held.TryGetValue(Component.InstanceGuid, out before);
    Held[Component.InstanceGuid] = now;
    return now && !before;
  }

  // every block that read the old file signed in with Mark: solve them again, after this solution
  void Refresh()
  {
    GH_Document doc = Component.OnPingDocument();
    HashSet<Guid> all = AppDomain.CurrentDomain.GetData("DigitalWoodcraft.ToolReaders") as HashSet<Guid>;
    if (doc == null || all == null) return;
    List<Guid> ids = all.Where(g => g != Component.InstanceGuid).ToList();
    doc.ScheduleSolution(5, d => { foreach (Guid g in ids) { IGH_ActiveObject o = d.FindObject(g, true) as IGH_ActiveObject; if (o != null) o.ExpireSolution(false); } });
  }

  // a wrong mesh misleads the eye only (no check uses it), so it warns
  void Plausible(string tool, Mesh m, Point3d tcp, double tol)
  {
    if (m == null) return;
    double size = m.GetBoundingBox(true).Diagonal.Length;
    if (size < 50 || size > 3000)
      Component.AddRuntimeMessage(GH_RuntimeMessageLevel.Warning, tool + " mesh is " + F(Math.Round(size)) + " mm across: model it in mm, on a flange at the world origin.");
    double d = tcp.DistanceTo(m.ClosestPoint(tcp));
    if (d > tol)
      Component.AddRuntimeMessage(GH_RuntimeMessageLevel.Warning, tool + " TCP is " + F(Math.Round(d)) + " mm away from its mesh: check the TCP and where the mesh sits.");
  }

  static string Keep(string file)
  {
    if (!IOFile.Exists(file)) return "";
    string dir = Path.Combine(Path.GetDirectoryName(file), "_kept");
    Directory.CreateDirectory(dir);
    IOFile.Copy(file, Path.Combine(dir, "tool_set " + DateTime.Now.ToString("yyyy-MM-dd HH-mm-ss") + ".json"), true);
    return " The one that was here is in tools/_kept/.";
  }

  // write next to it, then swap: a reader never sees half a file
  static void Write(string file, byte[] data)
  {
    Directory.CreateDirectory(Path.GetDirectoryName(file));
    string part = file + ".part";
    IOFile.WriteAllBytes(part, data);
    if (IOFile.Exists(file)) IOFile.Replace(part, file, null);
    else IOFile.Move(part, file);
  }

  static JsonArray Arr(Point3d p) { return new JsonArray(Math.Round(p.X, 3), Math.Round(p.Y, 3), Math.Round(p.Z, 3)); }

  static JsonNode MeshJson(Mesh m)
  {
    Mesh r = m.DuplicateMesh();
    if (r.Faces.Count > MeshFaces) r.Reduce(MeshFaces, false, 10, false);
    return JsonNode.Parse(r.ToJSON(new SerializationOptions { WriteUserData = false }));  // the mesh alone: no file path, no user name
  }

  static Mesh AsMesh(object o)
  {
    object g = o is IGH_Goo ? ((IGH_Goo)o).ScriptVariable() : o;
    Mesh m = g as Mesh;
    return m != null && m.IsValid ? m : null;
  }

  void Error(string text) { Component.AddRuntimeMessage(GH_RuntimeMessageLevel.Error, text); }

  // readable pin names and tooltips, set from here so they travel with the code (the pins bind by nickname)
  void Pins(params string[] spec)
  {
    foreach (IGH_Param p in Component.Params.Input.Concat(Component.Params.Output))
      for (int i = 0; i + 2 < spec.Length; i += 3)
        if (p.NickName == spec[i] && p.Description != spec[i + 2]) { p.Name = spec[i + 1]; p.Description = spec[i + 2]; }
  }

  // ---- shared reading of tools/tool_set.json: the same in tool_value.cs, tool_lines.cs, tool_pull.cs and tool_save.cs
  //      (the test battery checks it) ----

  // one reading per file version for every block in this Rhino: each script has its own types, so the slot holds only
  // framework and RhinoCommon types (stamp, values by key, errors)
  static Tuple<string, Dictionary<string, object>, List<string>> Shared(string file)
  {
    string slot = "DigitalWoodcraft.ToolSet|" + file.ToLowerInvariant();
    FileInfo fi = new FileInfo(file);
    string stamp = fi.Exists ? fi.LastWriteTimeUtc.Ticks.ToString(IC) + "/" + fi.Length.ToString(IC) : "none";
    Tuple<string, Dictionary<string, object>, List<string>> hit = AppDomain.CurrentDomain.GetData(slot) as Tuple<string, Dictionary<string, object>, List<string>>;
    if (hit != null && hit.Item1 == stamp) return hit;
    List<string> err = new List<string>();
    Dictionary<string, object> values = Load(file, err);
    Tuple<string, Dictionary<string, object>, List<string>> now = Tuple.Create(stamp, values, err);
    AppDomain.CurrentDomain.SetData(slot, now);
    return now;
  }

  // every block that reads the file signs in, so Pull and Save can solve them again after they wrote it
  static void Mark(Guid id)
  {
    HashSet<Guid> all = AppDomain.CurrentDomain.GetData("DigitalWoodcraft.ToolReaders") as HashSet<Guid>;
    if (all == null) { all = new HashSet<Guid>(); AppDomain.CurrentDomain.SetData("DigitalWoodcraft.ToolReaders", all); }
    all.Add(id);
  }

  // every value is checked: a missing or impossible one is an error, never a silent default
  static Dictionary<string, object> Load(string file, List<string> err)
  {
    Dictionary<string, object> v = new Dictionary<string, object>();
    if (!IOFile.Exists(file)) { err.Add("No tools/tool_set.json next to this file's folder: open the .gh from the unpacked repo folder (tools/ beside "
                    + "grasshopper/), or press Pull tool set (master row 01, operator row 02)."); return v; }
    string raw = IOFile.ReadAllText(file);
    JsonObject o;
    try { o = JsonNode.Parse(raw) as JsonObject; } catch (Exception e) { err.Add("tools/tool_set.json is no valid JSON (" + e.Message + ")."); return v; }
    if (o == null) { err.Add("tools/tool_set.json holds no tool set."); return v; }
    if (Num(o, null, "format", 1, 1, err) != 1) return v;
    v["checksum"] = Hash(raw);
    v["name"] = Str(o, null, "name", err);
    string status = Str(o, null, "status", err);
    v["status"] = status;
    if (status != null && status != "placeholder" && status != "measured") err.Add("status must be placeholder or measured, not \"" + status + "\".");
    v["approach_speed"] = Num(o, null, "approach_speed", 1, 250, err);
    v["spindle.tool_no"] = Int(o, "spindle", "tool_no", err);
    v["spindle.tcp"] = Tcp(o, "spindle", err);
    v["spindle.rpm"] = Num(o, "spindle", "rpm", 1000, 30000, err);
    v["spindle.mesh"] = FileMesh(o, "spindle", err);
    v["cutter.label"] = Str(o, "cutter", "label", err);
    double dia = Num(o, "cutter", "diameter", 1, 30, err), flute = Num(o, "cutter", "flute_length", 1, 200, err);
    double stick = Num(o, "cutter", "stickout", 5, 300, err);
    v["cutter.diameter"] = dia; v["cutter.flute_length"] = flute; v["cutter.stickout"] = stick;
    v["cutter.nut_radius"] = Num(o, "cutter", "nut_radius", 0, 200, err);
    string end = Str(o, "cutter", "end", err);
    v["cutter.end"] = end;
    if (end != null && end != "flat" && end != "ball") err.Add("cutter.end must be flat or ball, not \"" + end + "\".");
    v["cutter.feed"] = Num(o, "cutter", "feed", 0.1, 250, err);
    v["cutter.plunge"] = Num(o, "cutter", "plunge", 0.1, 250, err);
    int spNo = Int(o, "spindle", "tool_no", null), swNo = Int(o, "chainsaw", "tool_no", err);
    v["chainsaw.tool_no"] = swNo;
    v["chainsaw.tcp"] = Tcp(o, "chainsaw", err);
    double bar = Num(o, "chainsaw", "bar_length", 100, 1000, err), cut = Num(o, "chainsaw", "cutting_length", 50, 1000, err);
    v["chainsaw.bar_length"] = bar; v["chainsaw.cutting_length"] = cut;
    v["chainsaw.kerf"] = Num(o, "chainsaw", "kerf", 1, 20, err);
    v["chainsaw.feed"] = Num(o, "chainsaw", "feed", 0.1, 250, err);
    v["chainsaw.retract"] = Num(o, "chainsaw", "retract", 0.1, 250, err);
    v["chainsaw.mesh"] = FileMesh(o, "chainsaw", err);
    if (flute > stick) err.Add("cutter.flute_length (" + F(flute) + ") is longer than its stickout (" + F(stick) + ").");
    if (cut > bar) err.Add("chainsaw.cutting_length (" + F(cut) + ") is longer than the bar (" + F(bar) + ").");
    if (spNo > 0 && spNo == swNo) err.Add("spindle and chainsaw have the same tool_no " + spNo + ".");
    return v;
  }

  static double Num(JsonObject o, string sec, string key, double min, double max, List<string> err)
  {
    JsonNode n = sec == null ? o[key] : o[sec]?[key];
    string name = sec == null ? key : sec + "." + key;
    JsonValue jv = n as JsonValue;
    double d;
    if (jv != null && jv.TryGetValue(out d))
    {
      if (d >= min && d <= max) return d;
      if (err != null) err.Add(name + " = " + F(d) + " is outside " + F(min) + " to " + F(max) + ".");
    }
    else if (err != null) err.Add(name + " is missing or not a number.");
    return double.NaN;
  }

  static int Int(JsonObject o, string sec, string key, List<string> err)
  {
    double d = Num(o, sec, key, 1, 99, err);
    if (double.IsNaN(d)) return 0;
    if (d != Math.Round(d)) { if (err != null) err.Add(sec + "." + key + " must be a whole number."); return 0; }
    return (int)d;
  }

  static string Str(JsonObject o, string sec, string key, List<string> err)
  {
    JsonNode n = sec == null ? o[key] : o[sec]?[key];
    JsonValue jv = n as JsonValue;
    string t;
    if (jv != null && jv.TryGetValue(out t) && t.Trim().Length > 0) return t.Trim();
    err.Add((sec == null ? key : sec + "." + key) + " is missing or empty.");
    return null;
  }

  static Point3d Tcp(JsonObject o, string sec, List<string> err)
  {
    const double Reach = 2000;  // mm: no TCP on the IRB 6700 flange is further out, so a larger value is a typo
    JsonArray a = o[sec]?["tcp"] as JsonArray;
    double[] c = new double[3];
    for (int i = 0; i < 3; i++)
    {
      JsonValue jv = a != null && a.Count == 3 ? a[i] as JsonValue : null;
      double d;
      if (jv != null && jv.TryGetValue(out d) && Math.Abs(d) <= Reach) { c[i] = d; continue; }
      err.Add(sec + ".tcp must be [x, y, z] in mm, each at most " + Reach + "."); return Point3d.Unset;
    }
    return new Point3d(c[0], c[1], c[2]);
  }

  static Mesh FileMesh(JsonObject o, string sec, List<string> err)
  {
    JsonNode n = o[sec]?["mesh"];
    if (n == null) return null;
    try { Mesh m = Rhino.Runtime.CommonObject.FromJSON(n.ToJsonString()) as Mesh; if (m != null && m.IsValid) return m; } catch { }
    err.Add(sec + ".mesh is no Rhino mesh: save it again from the operator script, or set it to null.");
    return null;
  }

  // the first 8 hex digits of SHA-256 over the text with LF line ends: a clone with CRLF and a zip give the same
  static string Hash(string text)
  {
    string norm = text.Replace("\r\n", "\n").TrimStart('\uFEFF').Trim();
    using (SHA256 sha = SHA256.Create())
      return string.Concat(sha.ComputeHash(Encoding.UTF8.GetBytes(norm)).Take(4).Select(b => b.ToString("x2")));
  }

  static string F(double v) { return v.ToString("0.###", IC); }

  // ---- end of the shared reading ----
}
