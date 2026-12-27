// Viewport Status (Digital Woodcraft): a short status in the Rhino viewport, top left, and a small tag at each point a
// check marks, so the result shows where the work happens. The viewport shows the first line, then every STOP (red) and
// every ! (orange) line, then one green line that counts the other OK lines ("OK 14 more checks"), then plain notes.
// Report gives every line for a panel. Ok is True while no line says STOP: Valid (11 STATUS) needs it before the team
// file can be saved. A line that starts with neither OK, ! nor STOP is a plain note (grey). Right-click > Preview hides it.
// A checker, relay, parameter or Merge on the way to Lines that is switched off (locked) or in error adds no line of its own, so this block adds one:
// "STOP <name> failed or is switched off: <first error>". Without it a broken check would read as a passed one.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Linq;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.Display;
using Rhino.Geometry;

public class Script_Instance : GH_ScriptInstance
{
  const int TextHeight = 12, LineHeight = 16, DotHeight = 10, Left = 16, Top = 36;  // pixels
  static readonly Guid MergeGuid = new Guid("3cadddef-1e2b-4c09-9390-0e8f78f7609f");  // Grasshopper's Merge component
  static readonly Guid CullPatternGuid = new Guid("008e9a6f-478a-4813-8c8a-546273bc3a6b");  // Cull Pattern: a check that gives no line when all is well sits behind it, so the walk goes through it
  static readonly Color Green = Color.FromArgb(0, 135, 60), Orange = Color.FromArgb(215, 120, 0), Red = Color.FromArgb(205, 30, 30), Grey = Color.FromArgb(70, 70, 70);

  List<string> _shown = new List<string>();  // what the viewport writes
  List<TextDot> _dots = new List<TextDot>();
  List<Color> _dotColours = new List<Color>();
  List<Point3d> _at = new List<Point3d>();

  private void RunScript(List<object> Lines, List<object> At, List<object> Tags, ref object Report, ref object Ok)
  {
    var lines = (Lines ?? new List<object>()).SelectMany(o => Txt(o).Split('\n')).Select(s => s.Trim()).Where(s => s.Length > 0).ToList();
    lines.AddRange(Failed());
    _at = (At ?? new List<object>()).Select(Unwrap).OfType<Point3d>().ToList();
    var tags = (Tags ?? new List<object>()).Select(Txt).ToList();
    _shown = Shown(lines);
    _dots = new List<TextDot>(); _dotColours = new List<Color>();
    for (int i = 0; i < _at.Count; i++)
    {
      string tag = i < tags.Count ? tags[i] : "";
      _dots.Add(new TextDot(tag, _at[i]) { FontHeight = DotHeight, FontFace = "Arial" });
      _dotColours.Add(Colour(Word(tag)));
    }
    int stop = lines.Count(l => Word(l) == "STOP"), warn = lines.Count(l => Word(l) == "!");
    Report = lines;
    Ok = lines.Count > 0 && stop == 0;
    Component.Message = lines.Count == 0 ? "no lines" : stop > 0 ? stop + " STOP" : warn > 0 ? warn + " !" : "OK";
  }

  // The checkers that feed Lines, found by walking back through what only passes data on (parameters, relays, Merge, Cull Pattern) and
  // stopping at the first real component: one line for each that is locked or in error state.
  List<string> Failed()
  {
    var failed = new List<string>();
    var pin = Component.Params.Input.FirstOrDefault(p => p.NickName == "Lines");
    if (pin != null) Walk(pin, failed, new HashSet<Guid>());
    return failed;
  }

  static void Walk(IGH_Param pin, List<string> failed, HashSet<Guid> seen)
  {
    foreach (var source in pin.Sources)
    {
      var owner = source.Attributes == null ? null : source.Attributes.GetTopLevel.DocObject;
      if (owner == null || !seen.Add(owner.InstanceGuid)) continue;
      var param = owner as IGH_Param;
      var comp = owner as IGH_Component;
      bool passThrough = param != null || (comp != null && (comp.ComponentGuid == MergeGuid || comp.ComponentGuid == CullPatternGuid));
      Check(owner, failed);  // a locked relay or Merge on the way hides the checks behind it just as a locked checker does
      if (param != null) { Walk(param, failed, seen); continue; }
      if (passThrough) { foreach (var p in comp.Params.Input) Walk(p, failed, seen); continue; }
    }
  }

  static void Check(IGH_DocumentObject owner, List<string> failed)
  {
    var active = owner as IGH_ActiveObject;
    if (active == null) return;
    if (active.Locked) failed.Add("STOP " + owner.NickName + " failed or is switched off: it is locked");
    else if (active.RuntimeMessageLevel == GH_RuntimeMessageLevel.Error)
    {
      var errors = active.RuntimeMessages(GH_RuntimeMessageLevel.Error);
      string first = errors.Count > 0 ? string.Join(" ", errors[0].Split(new[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries)).Trim() : "error";
      failed.Add("STOP " + owner.NickName + " failed or is switched off: " + first);
    }
  }

  // The lines the viewport writes: the first line as it is, every STOP, every !, one line that counts the other OK lines, the notes.
  static List<string> Shown(List<string> lines)
  {
    var shown = new List<string>();
    if (lines.Count == 0) return shown;
    var rest = lines.Skip(1).ToList();
    shown.Add(lines[0]);
    shown.AddRange(rest.Where(l => Word(l) == "STOP"));
    shown.AddRange(rest.Where(l => Word(l) == "!"));
    int ok = rest.Count(l => Word(l) == "OK");
    if (ok > 0) shown.Add("OK " + ok + " more check" + (ok == 1 ? "" : "s"));
    shown.AddRange(rest.Where(l => Word(l) == ""));
    return shown;
  }

  public override BoundingBox ClippingBox { get { return _at.Count > 0 ? new BoundingBox(_at) : BoundingBox.Empty; } }

  public override void DrawViewportWires(IGH_PreviewArgs args)
  {
    if (_shown.Count == 0) return;
    var d = args.Display;
    int width = 0;
    foreach (var l in _shown) width = Math.Max(width, d.Measure2dText(l, new Point2d(0, 0), false, 0, TextHeight, "Arial").Width);
    d.Draw2dRectangle(new Rectangle(Left - 6, Top - 5, width + 12, (_shown.Count - 1) * LineHeight + TextHeight + 10), Color.FromArgb(120, 255, 255, 255), 1,
                      Color.FromArgb(200, 255, 255, 255));
    for (int i = 0; i < _shown.Count; i++)
      d.Draw2dText(_shown[i], Colour(Word(_shown[i])), new Point2d(Left, Top + i * LineHeight), false, TextHeight, "Arial");
    for (int i = 0; i < _dots.Count; i++)
      d.DrawDot(_dots[i], _dotColours[i], Color.White, Color.Black);
  }

  static string Word(string line) { return line.StartsWith("STOP") ? "STOP" : line.StartsWith("!") ? "!" : line.StartsWith("OK") ? "OK" : ""; }
  static Color Colour(string word) { return word == "STOP" ? Red : word == "!" ? Orange : word == "OK" ? Green : Grey; }
  static object Unwrap(object o) { return o is IGH_Goo g ? g.ScriptVariable() : o; }
  static string Txt(object o) { return (Convert.ToString(Unwrap(o)) ?? "").Trim(); }
}
