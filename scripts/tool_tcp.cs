// Tool TCP (Digital Woodcraft), robot operator: the TCP one tool uses, in mm on the flange. X, Y and Z are the three
// panels of row 02, where the operator types the TCP measured at the cell; File is the TCP in tools/tool_set.json, from
// a Tool Value block. All three panels empty: the file's TCP. Typed: all three count, a decimal comma and "mm" are fine.
// A panel left empty or not a number turns this block red and gives no TCP, so nothing runs with half a TCP.
// The block's name (Spindle TCP, Chainsaw TCP) names its tool in the messages.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.Geometry;

public class Script_Instance : GH_ScriptInstance
{
  const double Reach = 2000;  // mm: no TCP on the IRB 6700 flange is further out, so a larger value is a typo
  static readonly CultureInfo IC = CultureInfo.InvariantCulture;

  private void RunScript(object X, object Y, object Z, object File, ref object Tcp)
  {
    Pins("X", "X", "The TCP's X offset in mm, as measured at the cell. All three empty: the file's TCP.",
         "Y", "Y", "The TCP's Y offset in mm, as measured at the cell. All three empty: the file's TCP.",
         "Z", "Z", "The TCP's Z offset in mm, as measured at the cell. All three empty: the file's TCP.",
         "File", "File TCP", "The TCP in tools/tool_set.json, from a Tool Value block (spindle.tcp or chainsaw.tcp).",
         "Tcp", "TCP", "The TCP this tool uses, in mm on the flange: the typed one, or the file's.");
    string what = Component.NickName;
    string[] t = { Txt(X), Txt(Y), Txt(Z) };
    if (t.All(s => s.Length == 0))
    {
      object f = File is IGH_Goo ? ((IGH_Goo)File).ScriptVariable() : File;
      if (!(f is Point3d)) { Component.Message = "no TCP"; Error(what + ": none typed in row 02, and none from the file (see its Tool Value block)."); return; }
      Component.Message = "file: " + P((Point3d)f) + " mm";
      Tcp = (Point3d)f;
      return;
    }
    double[] v = new double[3];
    bool ok = true;
    for (int i = 0; i < 3; i++)
    {
      // Grasshopper alone reads "287,35" as a point: a decimal comma counts as a point here
      string s = Regex.Replace(t[i], @"\s*mm$", "", RegexOptions.IgnoreCase);
      if (double.TryParse(s.Replace(',', '.'), NumberStyles.Float, IC, out v[i]) && Math.Abs(v[i]) <= Reach) continue;
      Error(what + " " + "XYZ"[i] + (t[i].Length == 0 ? " is empty: type all three offsets in mm (0 for none), or clear all three to use the file."
                                                      : ": \"" + t[i] + "\" is not an offset in mm (at most " + Reach + ")."));
      ok = false;
    }
    if (!ok) { Component.Message = "no TCP"; return; }
    Point3d typed = new Point3d(v[0], v[1], v[2]);
    Component.Message = "typed: " + P(typed) + " mm";
    Tcp = typed;
  }

  void Error(string text) { Component.AddRuntimeMessage(GH_RuntimeMessageLevel.Error, text); }

  // readable pin names and tooltips, set from here so they travel with the code (the pins bind by nickname)
  void Pins(params string[] spec)
  {
    foreach (IGH_Param p in Component.Params.Input.Concat(Component.Params.Output))
      for (int i = 0; i + 2 < spec.Length; i += 3)
        if (p.NickName == spec[i] && p.Description != spec[i + 2]) { p.Name = spec[i + 1]; p.Description = spec[i + 2]; }
  }

  static string Txt(object o)
  {
    IGH_Goo g = o as IGH_Goo;
    return (g != null ? Convert.ToString(g.ScriptVariable(), IC) : Convert.ToString(o, IC) ?? "").Trim();
  }

  static string F(double v) { return v.ToString("0.###", IC); }
  static string P(Point3d p) { return F(p.X) + ", " + F(p.Y) + ", " + F(p.Z); }
}
