// Tool Value (Digital Woodcraft): one value from the course's tool definition, tools/tool_set.json. Key is the value's
// path in that file, e.g. cutter.stickout, chainsaw.bar_length, spindle.tcp or chainsaw.mesh (tools/README.md lists
// them all), typed in the panel left of the block; Value is that value: a number, a tool number, a text, a TCP point or
// a mesh, shown below the block. Master and operator read the same file, so a team plans with the tools the robot has.
// Every value in the file is checked, as in 0.14: one missing or impossible value turns every Tool Value red and gives
// nothing, so nothing runs with a wrong one. All Tool Value and Tool Lines blocks share one reading of the file, renewed
// when the file changes; Pull and Save solve the script again. Changed the file by hand? Press F5.
// The folder is found from this .gh file: <repo>/grasshopper/<file>.gh -> <repo>/tools/tool_set.json.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.Geometry;
using IOFile = System.IO.File;

public class Script_Instance : GH_ScriptInstance
{
  static readonly CultureInfo IC = CultureInfo.InvariantCulture;
  static readonly Dictionary<string, string> Unit = new Dictionary<string, string> {
    { "approach_speed", "mm/s" }, { "cutter.diameter", "mm" }, { "cutter.flute_length", "mm" }, { "cutter.stickout", "mm" },
    { "cutter.nut_radius", "mm" }, { "cutter.feed", "mm/s" }, { "cutter.plunge", "mm/s" }, { "spindle.rpm", "rpm" },
    { "spindle.tcp", "mm" }, { "chainsaw.tcp", "mm" }, { "chainsaw.bar_length", "mm" }, { "chainsaw.cutting_length", "mm" },
    { "chainsaw.kerf", "mm" }, { "chainsaw.feed", "mm/s" }, { "chainsaw.retract", "mm/s" } };

  private void RunScript(object Key, ref object Value)
  {
    Pins("Key", "Key", "The value's path in tools/tool_set.json, e.g. cutter.stickout or chainsaw.bar_length (tools/README.md lists them all).",
         "Value", "Value", "That value: a number in mm, mm/s or rpm, a tool number, a text, a TCP point in mm on the flange, or a mesh (none: empty, and the stand-in shape is drawn).");
    Mark(Component.InstanceGuid);
    string key = Txt(Key);
    Component.Message = key.Length > 0 ? "no value" : "no key";
    string ghPath = Component.OnPingDocument()?.FilePath;
    if (string.IsNullOrEmpty(ghPath)) { Error("Save this .gh file inside your copy of the repo first."); return; }
    string file = Path.GetFullPath(Path.Combine(Path.GetDirectoryName(ghPath), "..", "tools", "tool_set.json"));
    Tuple<string, Dictionary<string, object>, List<string>> set = Shared(file);
    if (set.Item3.Count > 0) { foreach (string e in set.Item3) Error(e); return; }
    object v;
    if (!set.Item2.TryGetValue(key, out v)) { Error("tools/tool_set.json has no value \"" + key + "\". Keys: " + string.Join(", ", set.Item2.Keys) + "."); return; }
    Component.Message = Show(key, v);  // the key stands in the panel that feeds Key: below the block, the value alone reads large
    // no mesh: an empty output, so the stand-in shape is drawn (a null item would be taken as the mesh)
    if (v == null) Value = new List<Mesh>();
    else if (v is Mesh) Value = ((Mesh)v).DuplicateMesh();
    else Value = v;
  }

  void Error(string text) { Component.AddRuntimeMessage(GH_RuntimeMessageLevel.Error, text); }

  // readable pin names and tooltips, set from here so they travel with the code (the pins bind by nickname)
  void Pins(params string[] spec)
  {
    foreach (IGH_Param p in Component.Params.Input.Concat(Component.Params.Output))
      for (int i = 0; i + 2 < spec.Length; i += 3)
        if (p.NickName == spec[i] && p.Description != spec[i + 2]) { p.Name = spec[i + 1]; p.Description = spec[i + 2]; }
  }

  static string Show(string key, object v)
  {
    string unit = Unit.ContainsKey(key) ? " " + Unit[key] : "";
    if (v == null) return "none (stand-in)";
    if (v is Mesh) return "mesh, " + ((Mesh)v).Faces.Count + " faces";
    if (v is Point3d) { Point3d p = (Point3d)v; return F(p.X) + ", " + F(p.Y) + ", " + F(p.Z) + unit; }
    if (v is double) return F((double)v) + unit;
    return Convert.ToString(v, IC) + unit;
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

  static string Txt(object o)
  {
    IGH_Goo g = o as IGH_Goo;
    return (g != null ? Convert.ToString(g.ScriptVariable(), IC) : Convert.ToString(o, IC) ?? "").Trim();
  }
}
