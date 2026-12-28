// Simulation State (Digital Woodcraft): lets PRC's Valid through only if it belongs to the program the core reads now.
// PRC simulates in the background and tells the blocks behind it nothing until the new result is there. If its server does
// not answer, the old Valid stays for good, for a program that PRC has never simulated.
// So this block reads the same wires as the core (Program) and sees each change at once. A result counts for the program
// that was there before the result came; one that comes together with a change belongs to the program before the change.
// Valid is PRC's own value, and False while no result belongs to the current program. Line is for the status.
using System;
using System.Collections.Generic;
using System.Linq;
using Grasshopper;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;

public class Script_Instance : GH_ScriptInstance
{
  int _program;     // the program of the last solution
  int _simulated;   // the program the last result belongs to
  object _result;   // the last result

  private void RunScript(DataTree<object> Program, List<object> PrcValid, List<object> Sim, ref object Valid, ref object Line)
  {
    int program = Fingerprint(Component.Params.Input.First(p => p.NickName == "Program"));
    object result = (Sim ?? new List<object>()).Select(Unwrap).FirstOrDefault(o => o != null);
    if (result != null && !ReferenceEquals(result, _result)) { _simulated = _program; _result = result; }
    _program = program;
    bool current = result != null && _simulated == program;
    Valid = current && PrcValid != null && PrcValid.Count > 0 && PrcValid.All(v => Unwrap(v) is bool b && b);
    Line = current ? "OK PRC has simulated this program" : "! PRC has not simulated this program yet: Valid stays False. If this line stays, press F5.";
    Component.Message = current ? "current" : "waiting for PRC";
  }

  // One number for all the core reads. What travels on PRC's wires has a Hash made from its content; the rest counts by its text.
  static int Fingerprint(IGH_Param pin)
  {
    int h = 17;
    foreach (var item in pin.VolatileData.AllData(true))
    {
      var hash = item.GetType().GetProperty("Hash");
      h = unchecked(h * 31 + (hash != null ? hash.GetValue(item, null) : item.ToString() ?? "").GetHashCode());
    }
    return h;
  }

  static object Unwrap(object o) { return o is IGH_Goo g ? g.ScriptVariable() : o; }
}
