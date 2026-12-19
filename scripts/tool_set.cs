// Tool Set (Digital Woodcraft): reads the course's one tool definition, tools/tool_set.json, and hands its values to
// the script: the cutter, the spindle and the chainsaw with their tool numbers, TCPs and meshes, the feeds and speeds.
// Master and operator read the same file, so a team plans with the tools the robot has. Pull fetches the newest file
// from GitHub (no git, no login); the file also comes with the repo.
// Operator only: a TCP typed into the panels in row 02 counts instead of the file's, a mesh set there instead of the
// file's mesh, and Save writes them into tools/tool_set.json as measured values (the old file goes to tools/_kept/).
// Upload that file on the GitHub page; then every master can pull it.
// A value that is missing or out of range turns this component red and gives no tools, so nothing runs with a wrong one.
// The folder is found from this .gh file: <repo>/grasshopper/<file>.gh -> <repo>/tools/tool_set.json.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.FileIO;
using Rhino.Geometry;
using IOFile = System.IO.File;

public class Script_Instance : GH_ScriptInstance
{
  // the course repo, for a downloaded zip; a clone pulls from the repo it was cloned from (a fork too)
  const string CourseRepo = "Leonardboeker/digital-woodcraft";
  const string RepoPath = "tools/tool_set.json";
  const double Reach = 2000;      // mm: no TCP on the IRB 6700 flange is further out, so a larger value is a typo
  const int MeshFaces = 20000;    // a tool mesh is for the eye: a finer one only makes the file heavy
  static readonly HttpClient Web = MakeClient();
  static readonly Dictionary<Guid, string> Last = new Dictionary<Guid, string>();  // the last Pull or Save report, per component
  static readonly CultureInfo IC = CultureInfo.InvariantCulture;

  class Set
  {
    public string Name, Status, Label, End, Hash;
    public double Approach, Rpm, Dia, Flute, Stick, Nut, Feed, Plunge, Bar, Cut, Kerf, SawFeed, Retract;
    public int SpNo, SwNo;
    public Point3d SpTcp, SwTcp;
    public Mesh SpMesh, SwMesh;
  }

  private void RunScript(object Pull, object Save, object SpindleX, object SpindleY, object SpindleZ, object SpindleMesh,
                         object SawX, object SawY, object SawZ, object SawMesh,
                         ref object Info, ref object Lines, ref object Diameter, ref object Flute, ref object Stickout, ref object NutRadius,
                         ref object Ball, ref object Feed, ref object Plunge, ref object Approach, ref object Rpm,
                         ref object SpindleNo, ref object SpindleTcp, ref object SpindleShape,
                         ref object SawNo, ref object SawTcp, ref object SawShape, ref object Bar, ref object CutLength, ref object Kerf,
                         ref object SawFeed, ref object Retract)
  {
    Guid key = Component.InstanceGuid;
    string ghPath = Component.OnPingDocument()?.FilePath;
    if (string.IsNullOrEmpty(ghPath)) { Info = Stop(new List<string> { "Save this .gh file inside your copy of the repo first." }, null); return; }
    string root = Path.GetFullPath(Path.Combine(Path.GetDirectoryName(ghPath), ".."));
    string file = Path.Combine(root, "tools", "tool_set.json");
    if (Pull is bool pull && pull) Last[key] = Fetch(root, file);
    Last.TryGetValue(key, out string last);

    var err = new List<string>();
    Set s = Load(file, err);
    // the operator's panels and meshes count instead of the file's values
    var over = new List<string>();
    Point3d sp = s?.SpTcp ?? Point3d.Unset, sw = s?.SwTcp ?? Point3d.Unset;
    if (Typed("Spindle TCP", SpindleX, SpindleY, SpindleZ, ref sp, err)) over.Add("spindle TCP");
    if (Typed("Chainsaw TCP", SawX, SawY, SawZ, ref sw, err)) over.Add("chainsaw TCP");
    Mesh spIn = AsMesh(SpindleMesh), swIn = AsMesh(SawMesh);
    if (spIn != null) over.Add("spindle mesh");
    if (swIn != null) over.Add("chainsaw mesh");
    if (s == null || err.Count > 0) { Info = Stop(err, last); return; }
    s.SpTcp = sp; s.SwTcp = sw;
    if (spIn != null) s.SpMesh = spIn;
    if (swIn != null) s.SwMesh = swIn;

    if (Save is bool save && save)
    {
      try
      {
        var o = JsonNode.Parse(IOFile.ReadAllText(file)).AsObject();
        o["status"] = "measured";
        o["spindle"]["tcp"] = Arr(s.SpTcp);
        o["chainsaw"]["tcp"] = Arr(s.SwTcp);
        if (spIn != null) o["spindle"]["mesh"] = MeshJson(spIn);
        if (swIn != null) o["chainsaw"]["mesh"] = MeshJson(swIn);
        string kept = Keep(file);
        Write(file, Encoding.UTF8.GetBytes(o.ToJsonString(new JsonSerializerOptions { WriteIndented = true }) + "\n"));
        Last[key] = last = "Saved tools/tool_set.json as measured at " + DateTime.Now.ToString("HH:mm:ss") + " ("
          + (over.Count == 0 ? "the file's values" : string.Join(", ", over) + " from row 02") + ")." + kept
          + "\nUpload it on the GitHub page (tools/ > Add file > Upload files); then every master can pull it.";
        s = Load(file, err);
        if (s == null || err.Count > 0) { Info = Stop(err, last); return; }
        s.SpTcp = sp; s.SwTcp = sw;
      }
      catch (Exception e) { Info = Stop(new List<string> { "Not saved: " + e.GetBaseException().Message }, last); return; }
    }

    Plausible("Spindle", s.SpMesh, s.SpTcp, s.Stick + 15);  // the cutter may be left out of the spindle mesh
    Plausible("Chainsaw", s.SwMesh, s.SwTcp, 15);

    Lines = string.Join("\n", new[] {
      "tools " + s.Name + " #" + s.Hash + " (" + s.Status + ")",
      "cutter diameter " + F(s.Dia) + " mm, flute " + F(s.Flute) + " mm, stickout " + F(s.Stick) + " mm, nut radius " + F(s.Nut) + " mm, "
        + s.End + " end, feed " + F(s.Feed) + " mm/s, plunge " + F(s.Plunge) + " mm/s (" + s.Label + ")",
      "spindle tool " + s.SpNo + ", TCP X " + F(s.SpTcp.X) + " Y " + F(s.SpTcp.Y) + " Z " + F(s.SpTcp.Z) + " mm, " + F(s.Rpm) + " rpm",
      "chainsaw tool " + s.SwNo + ", TCP X " + F(s.SwTcp.X) + " Y " + F(s.SwTcp.Y) + " Z " + F(s.SwTcp.Z) + " mm, bar " + F(s.Bar)
        + " mm, cutting length " + F(s.Cut) + " mm, kerf " + F(s.Kerf) + " mm, feed " + F(s.SawFeed) + " mm/s, retract " + F(s.Retract) + " mm/s" });
    Diameter = s.Dia; Flute = s.Flute; Stickout = s.Stick; NutRadius = s.Nut; Ball = s.End == "ball" ? 1 : 0;
    Feed = s.Feed; Plunge = s.Plunge; Approach = s.Approach; Rpm = s.Rpm;
    // no mesh: an empty output, so the stand-in shape is drawn (a null item would be taken as the mesh)
    SpindleNo = s.SpNo; SpindleTcp = s.SpTcp; SpindleShape = s.SpMesh != null ? (object)s.SpMesh : new List<Mesh>();
    SawNo = s.SwNo; SawTcp = s.SwTcp; SawShape = s.SwMesh != null ? (object)s.SwMesh : new List<Mesh>();
    Bar = s.Bar; CutLength = s.Cut; Kerf = s.Kerf; SawFeed = s.SawFeed; Retract = s.Retract;

    var info = new List<string> {
      "tools/tool_set.json: " + s.Name + " #" + s.Hash + ", " + (s.Status == "measured" ? "measured at the cell." : "placeholder values: measure the tools before cutting."),
      "Cutter (" + s.Label + "): diameter " + F(s.Dia) + " mm, flute " + F(s.Flute) + " mm, stickout " + F(s.Stick) + " mm, " + s.End + " end.",
      "Feeds: cutter " + F(s.Feed) + ", plunge " + F(s.Plunge) + ", approach " + F(s.Approach) + ", saw " + F(s.SawFeed) + ", retract " + F(s.Retract)
        + " mm/s; spindle " + F(s.Rpm) + " rpm.",
      "Spindle: tool " + s.SpNo + ", TCP " + P(s.SpTcp) + " mm, " + (s.SpMesh == null ? "stand-in shape." : "mesh" + (spIn != null ? " from row 02." : " from the file.")),
      "Chainsaw: tool " + s.SwNo + ", TCP " + P(s.SwTcp) + " mm, bar " + F(s.Bar) + " mm (cuts " + F(s.Cut) + " mm), kerf " + F(s.Kerf) + " mm, "
        + (s.SwMesh == null ? "stand-in shape." : "mesh" + (swIn != null ? " from row 02." : " from the file.")) };
    if (over.Count > 0) info.Add("From row 02 instead of the file: " + string.Join(", ", over) + ". Save writes them into the file.");
    info.Add(last ?? "Pull fetches the newest tool set from GitHub. Changed the file by hand? Press F5 to read it again.");
    Info = string.Join("\n", info);
  }

  // every value is checked: a missing or impossible one is an error, never a silent default
  static Set Load(string file, List<string> err)
  {
    if (!IOFile.Exists(file)) { err.Add("No tools/tool_set.json in this copy of the repo: press Pull to fetch it from GitHub."); return null; }
    string raw = IOFile.ReadAllText(file);
    JsonObject o;
    try { o = JsonNode.Parse(raw) as JsonObject; } catch (Exception e) { err.Add("tools/tool_set.json is no valid JSON (" + e.Message + ")."); return null; }
    if (o == null) { err.Add("tools/tool_set.json holds no tool set."); return null; }
    var s = new Set { Hash = Hash(raw) };
    if (Num(o, null, "format", 1, 1, err) != 1) return null;
    s.Name = Str(o, null, "name", err);
    s.Status = Str(o, null, "status", err);
    if (s.Status != null && s.Status != "placeholder" && s.Status != "measured") err.Add("status must be placeholder or measured, not \"" + s.Status + "\".");
    s.Approach = Num(o, null, "approach_speed", 1, 250, err);
    s.SpNo = Int(o, "spindle", "tool_no", err);
    s.SpTcp = Tcp(o, "spindle", err);
    s.Rpm = Num(o, "spindle", "rpm", 1000, 30000, err);
    s.SpMesh = FileMesh(o, "spindle", err);
    s.Label = Str(o, "cutter", "label", err);
    s.Dia = Num(o, "cutter", "diameter", 1, 30, err);
    s.Flute = Num(o, "cutter", "flute_length", 1, 200, err);
    s.Stick = Num(o, "cutter", "stickout", 5, 300, err);
    s.Nut = Num(o, "cutter", "nut_radius", 0, 200, err);
    s.End = Str(o, "cutter", "end", err);
    if (s.End != null && s.End != "flat" && s.End != "ball") err.Add("cutter.end must be flat or ball, not \"" + s.End + "\".");
    s.Feed = Num(o, "cutter", "feed", 0.1, 250, err);
    s.Plunge = Num(o, "cutter", "plunge", 0.1, 250, err);
    s.SwNo = Int(o, "chainsaw", "tool_no", err);
    s.SwTcp = Tcp(o, "chainsaw", err);
    s.Bar = Num(o, "chainsaw", "bar_length", 100, 1000, err);
    s.Cut = Num(o, "chainsaw", "cutting_length", 50, 1000, err);
    s.Kerf = Num(o, "chainsaw", "kerf", 1, 20, err);
    s.SawFeed = Num(o, "chainsaw", "feed", 0.1, 250, err);
    s.Retract = Num(o, "chainsaw", "retract", 0.1, 250, err);
    s.SwMesh = FileMesh(o, "chainsaw", err);
    if (s.Flute > s.Stick) err.Add("cutter.flute_length (" + F(s.Flute) + ") is longer than its stickout (" + F(s.Stick) + ").");
    if (s.Cut > s.Bar) err.Add("chainsaw.cutting_length (" + F(s.Cut) + ") is longer than the bar (" + F(s.Bar) + ").");
    if (s.SpNo > 0 && s.SpNo == s.SwNo) err.Add("spindle and chainsaw have the same tool_no " + s.SpNo + ".");
    return err.Count == 0 ? s : null;
  }

  static double Num(JsonObject o, string sec, string key, double min, double max, List<string> err)
  {
    JsonNode n = sec == null ? o[key] : o[sec]?[key];
    string name = sec == null ? key : sec + "." + key;
    if (n is JsonValue v && v.TryGetValue(out double d))
    {
      if (d >= min && d <= max) return d;
      err.Add(name + " = " + F(d) + " is outside " + F(min) + " to " + F(max) + ".");
    }
    else err.Add(name + " is missing or not a number.");
    return double.NaN;
  }

  static int Int(JsonObject o, string sec, string key, List<string> err)
  {
    double d = Num(o, sec, key, 1, 99, err);
    if (double.IsNaN(d)) return 0;
    if (d != Math.Round(d)) { err.Add(sec + "." + key + " must be a whole number."); return 0; }
    return (int)d;
  }

  static string Str(JsonObject o, string sec, string key, List<string> err)
  {
    JsonNode n = sec == null ? o[key] : o[sec]?[key];
    if (n is JsonValue v && v.TryGetValue(out string t) && t.Trim().Length > 0) return t.Trim();
    err.Add((sec == null ? key : sec + "." + key) + " is missing or empty.");
    return null;
  }

  static Point3d Tcp(JsonObject o, string sec, List<string> err)
  {
    var a = o[sec]?["tcp"] as JsonArray;
    var v = new double[3];
    for (int i = 0; i < 3; i++)
    {
      if (a != null && a.Count == 3 && a[i] is JsonValue j && j.TryGetValue(out double d) && Math.Abs(d) <= Reach) { v[i] = d; continue; }
      err.Add(sec + ".tcp must be [x, y, z] in mm, each at most " + Reach + "."); return Point3d.Unset;
    }
    return new Point3d(v[0], v[1], v[2]);
  }

  static Mesh FileMesh(JsonObject o, string sec, List<string> err)
  {
    JsonNode n = o[sec]?["mesh"];
    if (n == null) return null;
    try { if (Rhino.Runtime.CommonObject.FromJSON(n.ToJsonString()) is Mesh m && m.IsValid) return m; } catch { }
    err.Add(sec + ".mesh is no Rhino mesh: save it again from the operator script, or set it to null.");
    return null;
  }

  // three panels: all empty = the file's TCP; a decimal comma counts as a point (Grasshopper alone reads "287,35" as a point)
  bool Typed(string what, object x, object y, object z, ref Point3d tcp, List<string> err)
  {
    string[] t = { Txt(x), Txt(y), Txt(z) };
    if (t.All(s => s.Length == 0)) return false;
    var v = new double[3];
    bool ok = true;
    for (int i = 0; i < 3; i++)
    {
      string s = Regex.Replace(t[i], @"\s*mm$", "", RegexOptions.IgnoreCase);
      if (double.TryParse(s.Replace(',', '.'), NumberStyles.Float, IC, out v[i]) && Math.Abs(v[i]) <= Reach) continue;
      err.Add(what + " " + "XYZ"[i] + (t[i].Length == 0 ? " is empty: type all three offsets in mm (0 for none), or clear all three to use the file."
                                                         : ": \"" + t[i] + "\" is not an offset in mm (at most " + Reach + ")."));
      ok = false;
    }
    if (ok) tcp = new Point3d(v[0], v[1], v[2]);
    return ok;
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

  string Stop(List<string> err, string last)
  {
    foreach (var e in err) Component.AddRuntimeMessage(GH_RuntimeMessageLevel.Error, e);
    return "No tools: " + string.Join("\n", err) + (last == null ? "" : "\n" + last);
  }

  // operator and master: GitHub's file into tools/, a different local copy to tools/_kept/ first
  static string Fetch(string root, string file)
  {
    string error = Download(root, RepoPath, out string commit, out byte[] data);
    if (error != null) return error + " The tool set here stays as it is.";
    string at = " (main at " + commit.Substring(0, 7) + ", " + DateTime.Now.ToString("HH:mm") + ")";
    if (data == null) return "GitHub has no " + RepoPath + at + ": the tool set here stays as it is.";
    if (IOFile.Exists(file) && IOFile.ReadAllBytes(file).SequenceEqual(data)) return "The tool set here is already the newest one on GitHub" + at + ".";
    string kept = Keep(file);
    Write(file, data);
    return "Pulled the tool set from GitHub" + at + "." + kept;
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

  // the first 8 hex digits of SHA-256 over the text with LF line ends: a clone with CRLF and a zip give the same
  static string Hash(string text)
  {
    string norm = text.Replace("\r\n", "\n").TrimStart('\uFEFF').Trim();
    using (var sha = SHA256.Create())
      return string.Concat(sha.ComputeHash(Encoding.UTF8.GetBytes(norm)).Take(4).Select(b => b.ToString("x2")));
  }

  static JsonArray Arr(Point3d p) { return new JsonArray(Math.Round(p.X, 3), Math.Round(p.Y, 3), Math.Round(p.Z, 3)); }

  static JsonNode MeshJson(Mesh m)
  {
    var r = m.DuplicateMesh();
    if (r.Faces.Count > MeshFaces) r.Reduce(MeshFaces, false, 10, false);
    return JsonNode.Parse(r.ToJSON(new SerializationOptions { WriteUserData = false }));  // the mesh alone: no file path, no user name
  }

  static Mesh AsMesh(object o)
  {
    object g = o is IGH_Goo goo ? goo.ScriptVariable() : o;
    return g is Mesh m && m.IsValid ? m : null;
  }

  static string Txt(object o) { return (o is IGH_Goo g ? Convert.ToString(g.ScriptVariable()) : Convert.ToString(o) ?? "").Trim(); }
  static string F(double v) { return v.ToString("0.###", IC); }
  static string P(Point3d p) { return F(p.X) + ", " + F(p.Y) + ", " + F(p.Z); }

  // the commit main points at, from GitHub's git address, then the file at exactly that commit; data stays null when
  // the file is not in it. Returns an error text, or null. (The same as in pull_team_file.cs.)
  static string Download(string root, string path, out string commit, out byte[] data)
  {
    commit = ""; data = null;
    string repo = RepoOf(root);
    try
    {
      byte[] refs = Get("https://github.com/" + repo + ".git/info/refs?service=git-upload-pack", out int status);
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
    var r = Task.Run(async () =>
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
    var c = new HttpClient { Timeout = TimeSpan.FromSeconds(20) };
    c.DefaultRequestHeaders.UserAgent.ParseAdd("digital-woodcraft-pull");
    return c;
  }
}
