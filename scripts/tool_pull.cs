// Pull Tool Set (Digital Woodcraft): fetches the newest tools/tool_set.json from GitHub into this copy of the repo, no
// git and no login; a different local copy goes to tools/_kept/ first. Then every block that reads the file is solved
// again. Info names the tool set here (name, checksum, placeholder or measured) and says what the last pull did.
// A clone pulls from the repo it was cloned from (a fork too), a downloaded zip from the course repo.
// The folder is found from this .gh file: <repo>/grasshopper/<file>.gh -> <repo>/tools/tool_set.json.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.Geometry;
using IOFile = System.IO.File;

public class Script_Instance : GH_ScriptInstance
{
  // the course repo, for a downloaded zip; a clone pulls from the repo it was cloned from (a fork too)
  const string CourseRepo = "Leonardboeker/digital-woodcraft";
  const string RepoPath = "tools/tool_set.json";
  static readonly HttpClient Web = MakeClient();
  static readonly Dictionary<Guid, string> Last = new Dictionary<Guid, string>();  // the last pull's report, per block
  static readonly Dictionary<Guid, bool> Held = new Dictionary<Guid, bool>();      // the button's last state
  static readonly CultureInfo IC = CultureInfo.InvariantCulture;

  private void RunScript(object Pull, ref object Info)
  {
    Pins("Pull", "Pull", "A button: press it to fetch the newest tools/tool_set.json from GitHub.",
         "Info", "Info", "The tool set here (name, checksum, placeholder or measured) and what the last pull did.");
    Guid id = Component.InstanceGuid;
    Mark(id);
    bool press = Pressed(Pull);
    string ghPath = Component.OnPingDocument()?.FilePath;
    if (string.IsNullOrEmpty(ghPath)) { Component.AddRuntimeMessage(GH_RuntimeMessageLevel.Error, "Save this .gh file inside your copy of the repo first."); return; }
    string root = Path.GetFullPath(Path.Combine(Path.GetDirectoryName(ghPath), ".."));
    string file = Path.Combine(root, "tools", "tool_set.json");
    if (press)
    {
      bool wrote;
      Last[id] = Fetch(root, file, out wrote);
      if (wrote) Refresh();
    }
    string last;
    Last.TryGetValue(id, out last);
    Tuple<string, Dictionary<string, object>, List<string>> set = Shared(file);
    List<string> info = new List<string>();
    if (set.Item3.Count > 0)
    {
      Component.Message = "no tools";
      Component.AddRuntimeMessage(GH_RuntimeMessageLevel.Warning, "tools/tool_set.json is not complete: see the Tool Value blocks, or press Pull.");
      info.Add("No tools: " + string.Join("\n", set.Item3));
    }
    else
    {
      Dictionary<string, object> v = set.Item2;
      bool measured = (string)v["status"] == "measured";
      Component.Message = (measured ? "measured" : "placeholder") + " #" + v["checksum"];
      info.Add("tools/tool_set.json: " + v["name"] + " #" + v["checksum"] + ", " + (measured ? "measured at the cell." : "placeholder values: measure the tools before cutting."));
    }
    info.Add(last ?? "Pull fetches the newest tool set from GitHub. Changed the file by hand? Press F5 to read it again.");
    Info = string.Join("\n", info);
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

  // GitHub's file into tools/, a different local copy to tools/_kept/ first
  static string Fetch(string root, string file, out bool wrote)
  {
    wrote = false;
    string commit;
    byte[] data;
    string error = Download(root, RepoPath, out commit, out data);
    if (error != null) return error + " The tool set here stays as it is.";
    string at = " (main at " + commit.Substring(0, 7) + ", " + DateTime.Now.ToString("HH:mm") + ")";
    if (data == null) return "GitHub has no " + RepoPath + at + ": the tool set here stays as it is.";
    try { if (IOFile.Exists(file) && SameText(IOFile.ReadAllBytes(file), data)) return "The tool set here is already the newest one on GitHub" + at + "."; }
    catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)
    {
      return "Not pulled: file is locked or read-only: close the program holding it and press again. The tool set here stays as it is.";
    }
    string kept;
    try { kept = Keep(file); Write(file, data); }
    catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)  // a sync client or a virus scanner holds the file
    {
      return "Not pulled: file is locked or read-only: close the program holding it and press again. The tool set here stays as it is.";
    }
    wrote = true;
    return "Pulled the tool set from GitHub" + at + "." + kept;
  }

  // a git clone on Windows has CRLF line ends where the file on GitHub has LF: compare with LF line ends only
  static bool SameText(byte[] a, byte[] b)
  {
    Func<byte[], string> norm = x => Encoding.UTF8.GetString(x).Replace("\r\n", "\n");
    return norm(a) == norm(b);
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

  // the commit main points at, from GitHub's git address, then the file at exactly that commit; data stays null when
  // the file is not in it. Returns an error text, or null. (The same as in pull_team_file.cs.)
  static string Download(string root, string path, out string commit, out byte[] data)
  {
    commit = ""; data = null;
    string repo = RepoOf(root);
    try
    {
      int status;
      byte[] refs = Get("https://github.com/" + repo + ".git/info/refs?service=git-upload-pack", out status);
      if (refs == null) return "GitHub did not answer (HTTP " + status + ").";
      Match m = Regex.Match(Encoding.ASCII.GetString(refs), "([0-9a-f]{40}) refs/heads/main\n");
      if (!m.Success) return "GitHub has no main branch for this repo.";
      commit = m.Groups[1].Value;
      data = Get("https://raw.githubusercontent.com/" + repo + "/" + commit + "/" + path, out status);
      return data == null && status != 404 ? "GitHub sent HTTP " + status + " for " + path + "." : null;
    }
    catch (Exception e)
    {
      return "GitHub could not be reached (" + e.GetBaseException().Message + ").";
    }
  }

  // on a worker thread: waiting on the canvas thread itself can hang it
  static byte[] Get(string url, out int status)
  {
    Tuple<int, byte[]> r = Task.Run(async () =>
    {
      using (HttpResponseMessage m = await Web.GetAsync(url).ConfigureAwait(false))
        return Tuple.Create((int)m.StatusCode, m.IsSuccessStatusCode ? await m.Content.ReadAsByteArrayAsync().ConfigureAwait(false) : null);
    }).GetAwaiter().GetResult();
    status = r.Item1;
    return r.Item2;
  }

  static string RepoOf(string root)
  {
    string config = Path.Combine(root, ".git", "config");
    if (IOFile.Exists(config))
    {
      Match m = Regex.Match(IOFile.ReadAllText(config), @"url\s*=\s*(?:https://github\.com/|git@github\.com:)([\w.-]+/[\w.-]+?)(?:\.git)?\s*$", RegexOptions.Multiline);
      if (m.Success) return m.Groups[1].Value;
    }
    return CourseRepo;
  }

  static HttpClient MakeClient()
  {
    HttpClient c = new HttpClient { Timeout = TimeSpan.FromSeconds(20) };
    c.DefaultRequestHeaders.UserAgent.ParseAdd("digital-woodcraft-pull");
    return c;
  }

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
