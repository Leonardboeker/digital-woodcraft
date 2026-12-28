// Pull Team File (Digital Woodcraft): fetches exchange/<team>.json from this repo on GitHub, without git, a login or
// GitHub Desktop. Team takes the team's name as the team typed it in the master (same rule as Save there: "Team A" is
// team_a.json), or the full path to a team file somewhere else, which is then used as it is. Pull fetches the newest
// version on main.
// Operator: the file goes into exchange/ and on through File. A different copy that was already there is first copied
// to exchange/_kept/, so nothing is lost. Master: Compare is wired to the file Save writes, and Pull only compares
// that file with the one on GitHub, to check the upload; nothing is written.
// It reads the public repo through GitHub's git address and raw files: no login, no API limit, no cached older copy.
// The folder is found from this .gh file: <repo>/grasshopper/<file>.gh -> <repo>/exchange/.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Net.Http;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using Grasshopper.Kernel;

public class Script_Instance : GH_ScriptInstance
{
  // the course repo, for a downloaded zip; a clone pulls from the repo it was cloned from (a fork too)
  const string CourseRepo = "Leonardboeker/digital-woodcraft";
  static readonly HttpClient Web = MakeClient();
  // a Pull's report stays when the button comes back up, until the team name or the saved file changes (per component)
  static readonly Dictionary<Guid, string[]> Last = new Dictionary<Guid, string[]>();

  private void RunScript(object Team, object Pull, object Compare, ref object File, ref object Info)
  {
    string text = (Convert.ToString(Team) ?? "").Trim().Trim('"').Trim();  // a path from "Copy as path" comes with quotes
    bool pull = Pull is bool b && b;
    // a wire into Compare means the master: then this only compares, even when Save sends nothing
    bool check = this.Component.Params.Input[2].SourceCount > 0;
    if (text.Length == 0) { Info = check ? "Type your team name and press Save first." : "Type the team's name into the Team panel, as the team typed it in the master."; return; }
    if (!check && Path.IsPathRooted(text) && text.EndsWith(".json", StringComparison.OrdinalIgnoreCase))
    {  // a team file from elsewhere, e.g. a USB stick: used as it is
      if (!System.IO.File.Exists(text)) { Info = "No team file at " + text; return; }
      File = text;
      Info = "Team file " + text + (pull ? "\nPull fetches by team name, not by path." : "");
      return;
    }
    string ghPath = this.Component?.OnPingDocument()?.FilePath;
    if (string.IsNullOrEmpty(ghPath)) { Info = "Save this .gh file inside your copy of the repo first."; return; }
    string root = Path.GetFullPath(Path.Combine(Path.GetDirectoryName(ghPath), ".."));
    string dir = Path.Combine(root, "exchange");
    if (!Directory.Exists(dir)) { Info = "No exchange/ folder next to grasshopper/: open this .gh from your copy of the repo."; return; }
    string bad = Unwritable(text);
    if (bad.Length > 0) { Info = Refuse(bad); return; }
    string team = TeamName(text);
    if (team.Length == 0) { Info = "The team name needs letters or digits."; return; }
    string local = Path.Combine(dir, team + ".json");
    string saved = (Convert.ToString(Compare) ?? "").Trim();
    string stamp = team + (check && System.IO.File.Exists(saved) ? "|" + System.IO.File.GetLastWriteTimeUtc(saved).Ticks : "");

    Guid key = this.Component.InstanceGuid;
    if (!Last.TryGetValue(key, out string[] last) || last[0] != stamp) last = Last[key] = new[] { stamp, "" };
    if (pull) last[1] = check ? Check(root, team, saved) : Fetch(root, team, local);
    if (System.IO.File.Exists(local)) File = local;
    if (last[1].Length > 0) Info = last[1];
    else if (check) Info = "After the upload, press Check upload: it compares the file on GitHub with the one you saved.";
    else if (System.IO.File.Exists(local)) Info = team + ".json here, file time on this computer " + System.IO.File.GetLastWriteTime(local).ToString("dd.MM.yyyy HH:mm") + ". Pull fetches the newest one from GitHub.";
    else Info = "No " + team + ".json here yet: press Pull to fetch it from GitHub.";
  }

  // operator: GitHub's file into exchange/, a different local copy to exchange/_kept/ first
  static string Fetch(string root, string team, string local)
  {
    string error = Download(root, "exchange/" + team + ".json", out string commit, out byte[] data);
    if (error != null) return error + " The copy here stays as it is.";
    string at = " (main at " + commit.Substring(0, 7) + ", " + DateTime.Now.ToString("HH:mm") + ")";
    if (data == null) return team + ".json is not on GitHub" + at + ": check the name, or ask the team to upload it.";
    string note = "";
    try
    {
      if (System.IO.File.Exists(local))
      {
        if (SameText(System.IO.File.ReadAllBytes(local), data)) return team + ".json here is already the newest one on GitHub" + at + ".";
        string kept = Path.Combine(Path.GetDirectoryName(local), "_kept");
        Directory.CreateDirectory(kept);
        System.IO.File.Copy(local, Path.Combine(kept, team + " " + DateTime.Now.ToString("yyyy-MM-dd HH-mm-ss") + ".json"));
        note = " The copy that was here is in exchange/_kept/.";
      }
      // write next to it, then swap: Read File never sees half a file
      string part = local + ".part";
      System.IO.File.WriteAllBytes(part, data);
      if (System.IO.File.Exists(local)) System.IO.File.Replace(part, local, null);
      else System.IO.File.Move(part, local);
    }
    catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)  // a sync client or a virus scanner holds the file
    {
      return "Not pulled: file is locked or read-only: close the program holding it and press again. The copy here stays as it is.";
    }
    return "Pulled " + team + ".json from GitHub" + at + "." + note;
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

  // a git clone on Windows has CRLF line ends where the file on GitHub has LF: compare with LF line ends only
  static bool SameText(byte[] a, byte[] b)
  {
    Func<byte[], string> norm = x => Encoding.UTF8.GetString(x).Replace("\r\n", "\n");
    return norm(a) == norm(b);
  }

  // master: is GitHub's file the one Save wrote here?
  static string Check(string root, string team, string saved)
  {
    string error = Download(root, "exchange/" + team + ".json", out string commit, out byte[] data);
    if (error != null) return error;
    string at = " (main at " + commit.Substring(0, 7) + ", " + DateTime.Now.ToString("HH:mm") + ")";
    if (saved.Length == 0 || !System.IO.File.Exists(saved)) return "No " + team + ".json saved here yet: press Save first" + (data == null ? "." : " (GitHub has one" + at + ").");
    if (data == null) return team + ".json is not on GitHub yet" + at + ": upload it from exchange/ on the GitHub page (Add file > Upload files).";
    byte[] mine;
    try { mine = System.IO.File.ReadAllBytes(saved); }
    catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { return "Not compared: " + team + ".json is locked or unreadable: close the program holding it and press again."; }
    if (SameText(mine, data)) return "GitHub has exactly the " + team + ".json you saved" + at + ". The operator can pull it.";
    return "GitHub has another " + team + ".json than the one you saved at " + System.IO.File.GetLastWriteTime(saved).ToString("HH:mm") + at + ": upload it again.";
  }

  // the commit main points at, from GitHub's git address, then the file at exactly that commit; data stays null when
  // the file is not in it. Returns an error text, or null.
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
    if (System.IO.File.Exists(config))
    {
      Match m = Regex.Match(System.IO.File.ReadAllText(config), @"url\s*=\s*(?:https://github\.com/|git@github\.com:)([\w.-]+/[\w.-]+?)(?:\.git)?\s*$", RegexOptions.Multiline);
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
