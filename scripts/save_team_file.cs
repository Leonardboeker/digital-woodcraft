// Save Team File (Digital Woodcraft): writes this team's robot program (JSON from PRC Serialize Commands)
// to exchange/<team>.json in the repo, so the robot operator can pull it with git.
// The folder is found from this .gh file: <repo>/grasshopper/DW_Master.gh -> <repo>/exchange/.
using System;
using System.IO;
using System.Text.RegularExpressions;
using Grasshopper.Kernel;

public class Script_Instance : GH_ScriptInstance
{
  private void RunScript(object Team, object Json, object Save, ref object Path, ref object Info)
  {
    string ghPath = this.Component?.OnPingDocument()?.FilePath;
    if (string.IsNullOrEmpty(ghPath)) { Info = "Save this .gh file inside your copy of the repo first."; return; }
    // only letters, digits, - and _ : the name cannot point outside exchange/
    string team = Regex.Replace((Convert.ToString(Team) ?? "").Trim().ToLowerInvariant(), "[^a-z0-9_-]+", "_").Trim('_');
    if (team.Length == 0) { Info = "Type your team name into the panel."; return; }
    string dir = System.IO.Path.GetFullPath(System.IO.Path.Combine(System.IO.Path.GetDirectoryName(ghPath), "..", "exchange"));
    string file = System.IO.Path.Combine(dir, team + ".json");
    Path = file;
    if (!(Save is bool save && save)) { Info = "Press Save to write " + file; return; }
    string json = Convert.ToString(Json);
    if (string.IsNullOrEmpty(json)) { Info = "Nothing saved: there is no robot program yet."; return; }
    Directory.CreateDirectory(dir);
    File.WriteAllText(file, json);
    Info = "Saved " + file + " at " + DateTime.Now.ToString("HH:mm:ss") + ".\nCommit and push it with GitHub Desktop.";
  }
}
