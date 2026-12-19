// Save Team File (Digital Woodcraft): writes this team's robot program (JSON from PRC Serialize Commands) to
// exchange/<team>.json. The file also carries the cell it was planned in (stock, table, jig) and the PRC build,
// so the robot operator sees the program on the same log and jig. Only when 11 CHECK reads True.
// The folder is found from this .gh file: <repo>/grasshopper/DW_Master.gh -> <repo>/exchange/.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.FileIO;
using Rhino.Geometry;

public class Script_Instance : GH_ScriptInstance
{
  private void RunScript(object Team, object Json, object Save, object Valid, List<object> Stock, List<object> Table, List<object> Jig,
                         ref object Path, ref object Info)
  {
    string ghPath = this.Component?.OnPingDocument()?.FilePath;
    if (string.IsNullOrEmpty(ghPath)) { Info = "Save this .gh file inside your copy of the repo first."; return; }
    // only letters, digits, - and _ : the name cannot point outside exchange/
    string team = Regex.Replace((Convert.ToString(Team) ?? "").Trim().ToLowerInvariant(), "[^a-z0-9_-]+", "_").Trim('_');
    if (team.Length == 0) { Info = "Type your team name into the panel."; return; }
    string dir = System.IO.Path.GetFullPath(System.IO.Path.Combine(System.IO.Path.GetDirectoryName(ghPath), "..", "exchange"));
    string file = System.IO.Path.Combine(dir, team + ".json");
    Path = file;
    if (!(Valid is bool valid && valid)) { Info = "Not saved: 11 CHECK must read True first."; return; }
    if (!(Save is bool save && save)) { Info = "Press Save to write " + file; return; }
    string json = Convert.ToString(Json);
    if (string.IsNullOrEmpty(json)) { Info = "Nothing saved: there is no robot program yet."; return; }
    JsonNode root;
    try { root = JsonNode.Parse(json); } catch (Exception e) { Info = "Not saved: the program is no JSON (" + e.Message + ")."; return; }
    if (!(root?["data"]?["data"] is JsonObject data)) { Info = "Not saved: the program has no optional data block."; return; }
    var prc = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => a.GetName().Name == "PRC.GH");
    if (prc != null) Add(data, "PRC " + prc.GetName().Version);
    int count = AddCell(data, "Stock", Stock) + AddCell(data, "Table", Table) + AddCell(data, "Jig", Jig);
    Directory.CreateDirectory(dir);
    File.WriteAllText(file, root.ToJsonString());
    Info = "Saved " + team + ".json with the program and the cell (" + count + " objects) at " + DateTime.Now.ToString("HH:mm:ss")
         + ".\nUpload it from exchange/ on the GitHub page: Add file > Upload files.";
  }

  static void Add(JsonObject data, string line) { data[data.Count.ToString()] = line; }

  // One line per object, "cell <layer> <geometry JSON>". ToJSON writes the object alone: no file path, no user name.
  static int AddCell(JsonObject data, string layer, List<object> items)
  {
    int n = 0;
    var options = new SerializationOptions();
    foreach (var item in items ?? new List<object>())
    {
      object g = item is IGH_Goo goo ? goo.ScriptVariable() : item;
      if (g is GeometryBase geo && (geo is Brep || geo is Extrusion || geo is Mesh))
      {
        Add(data, "cell " + layer + " " + geo.ToJSON(options));
        n++;
      }
    }
    return n;
  }
}
