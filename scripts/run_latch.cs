// Run Latch (Digital Woodcraft), robot operator, row 05: the Run toggle counts for one program only. Run opens the live run only if the toggle
// is switched on while every gate is open (Gate = the Min chain: tool check Live, Cell Ok, Valid). When a gate closes, or another team file
// or tool set is loaded (Key changes), while Run is on, this block switches the toggle off itself, so the person sees it, and the robot gets
// no program until Run is switched on again. Without it a gate that opens again by itself (a fixed cell, a re-pulled file) restarts the run
// the toggle was left on for.
using System;
using System.Collections.Generic;
using System.Linq;
using Grasshopper;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Special;
using Grasshopper.Kernel.Types;

public class Script_Instance : GH_ScriptInstance
{
  class State { public bool Run, Armed, Dropped; public string Key = "", Why = ""; }
  static readonly Dictionary<Guid, State> Seen = new Dictionary<Guid, State>();  // per block: what the last solution saw

  private void RunScript(DataTree<object> Run, DataTree<object> Gate, DataTree<object> Key, ref object Out)
  {
    Guid id = Component.InstanceGuid;
    State s;
    if (!Seen.TryGetValue(id, out s)) Seen[id] = s = new State();
    // tree access: the toggle, the gates and the key come on different paths, and one solution must see all three at once
    bool run = Truth(Run.AllData().FirstOrDefault()), gate = Truth(Gate.AllData().FirstOrDefault());
    // the first line of every item: file name and time of the team file, then the tool set's name and hash
    string key = string.Join("|", (Key == null ? new List<object>() : Key.AllData()).Select(o => Text(o).Split('\n')[0].Trim()).Where(t => t.Length > 0));
    string why = null;
    if (!run) { s.Armed = false; s.Dropped = false; }
    else if (s.Dropped) { }  // the toggle is on its way off: no new off -> on edge until it is False
    else if (!s.Run) { s.Armed = gate; if (!gate) why = "not every gate was open when Run was switched on"; }   // off -> on
    else if (s.Armed && (!gate || key != s.Key)) { s.Armed = false; why = gate ? "another team file or tool set was loaded" : "a gate closed"; }
    if (why != null) { s.Dropped = true; s.Why = why; }
    else if (run && s.Armed) s.Why = "";
    s.Run = run; s.Key = key;
    Out = run && s.Armed && gate ? 1 : 0;  // 1 or 0 like the gates in front of it: the core's Run pin and the panel read the same
    // the caption keeps the reason until Run is switched on again
    Component.Message = run && s.Armed ? "armed" : s.Why.Length > 0 ? "Run was off: " + s.Why : "";
    if (why == null) return;
    Component.AddRuntimeMessage(GH_RuntimeMessageLevel.Remark, "Run was switched off: " + why + ". Switch it on again when all gates are open.");
    foreach (var src in Component.Params.Input.First(p => p.NickName == "Run").Sources)
    {
      var toggle = src.Attributes.GetTopLevel.DocObject as GH_BooleanToggle;
      if (toggle != null) Component.OnPingDocument().ScheduleSolution(5, d => { toggle.Value = false; toggle.ExpireSolution(false); });
    }
  }

  // the gates are Operator_Minimum results: 1 or 0, not True or False
  static bool Truth(object o)
  {
    object v = o is IGH_Goo g ? g.ScriptVariable() : o;
    return v is bool b ? b : v is int i ? i != 0 : v is double d && d != 0;
  }
  static string Text(object o) { return (o is IGH_Goo g ? Convert.ToString(g.ScriptVariable()) : Convert.ToString(o)) ?? ""; }
}
