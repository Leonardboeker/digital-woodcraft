// Cell Parts (Digital Woodcraft): the cell as one item: the stock, table and jig from Rhino (DW::Stock, DW::Table and
// DW::Jig), each with its part name. In the master, Save Team File writes them into the team file (row 12); in the
// operator, Team Cell compares them with the cell a team file carries (row 03). Only solids, extrusions and meshes count,
// as in the team file. The message says how many objects each part has.
using System;
using System.Collections.Generic;
using System.Linq;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.Geometry;

public class Script_Instance : GH_ScriptInstance
{
  private void RunScript(List<object> Stock, List<object> Table, List<object> Jig, ref object Cell)
  {
    var parts = new List<KeyValuePair<string, GeometryBase>>();
    foreach (var (part, items) in new[] { ("Stock", Stock), ("Table", Table), ("Jig", Jig) })
      foreach (var item in items ?? new List<object>())
        if ((item is IGH_Goo goo ? goo.ScriptVariable() : item) is GeometryBase g && (g is Brep || g is Extrusion || g is Mesh))
          parts.Add(new KeyValuePair<string, GeometryBase>(part, g));
    Component.Message = string.Join(", ", new[] { "Stock", "Table", "Jig" }
      .Select(p => parts.Count(x => x.Key == p) + " " + p.ToLowerInvariant()));
    Cell = new GH_ObjectWrapper(parts);  // one item on one wire: Save Team File and Team Cell read the list inside
  }
}
