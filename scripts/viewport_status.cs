// Viewport Status (Digital Woodcraft): every check's line, written top left in the Rhino viewport (green OK, orange !,
// red STOP), and a tag at each point a check marks, so the result shows where the work happens. Report gives the same
// lines for a panel. Ok is True while no line says STOP: Valid (11 STATUS) needs it before the team file can be saved.
// A line that starts with neither OK, ! nor STOP is shown as a plain note. Right-click > Preview hides the list.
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
  const int TextHeight = 13, LineHeight = 19, Left = 16, Top = 36;  // pixels
  static readonly Color Green = Color.FromArgb(0, 135, 60), Orange = Color.FromArgb(215, 120, 0), Red = Color.FromArgb(205, 30, 30), Grey = Color.FromArgb(70, 70, 70);

  List<string> _lines = new List<string>();
  List<Point3d> _at = new List<Point3d>();
  List<string> _tags = new List<string>();

  private void RunScript(List<object> Lines, List<object> At, List<object> Tags, ref object Report, ref object Ok)
  {
    _lines = (Lines ?? new List<object>()).SelectMany(o => Txt(o).Split('\n')).Select(s => s.Trim()).Where(s => s.Length > 0).ToList();
    _at = (At ?? new List<object>()).Select(Unwrap).OfType<Point3d>().ToList();
    _tags = (Tags ?? new List<object>()).Select(Txt).ToList();
    int stop = _lines.Count(l => Word(l) == "STOP"), warn = _lines.Count(l => Word(l) == "!");
    Report = _lines;
    Ok = _lines.Count > 0 && stop == 0;
    Component.Message = _lines.Count == 0 ? "no lines" : stop > 0 ? stop + " STOP" : warn > 0 ? warn + " !" : "OK";
  }

  public override BoundingBox ClippingBox { get { return _at.Count > 0 ? new BoundingBox(_at) : BoundingBox.Empty; } }

  public override void DrawViewportWires(IGH_PreviewArgs args)
  {
    if (_lines.Count == 0) return;
    var d = args.Display;
    int width = 0;
    foreach (var l in _lines) width = Math.Max(width, d.Measure2dText(l, new Point2d(0, 0), false, 0, TextHeight, "Arial").Width);
    d.Draw2dRectangle(new Rectangle(Left - 8, Top - 8, width + 16, _lines.Count * LineHeight + 10), Color.FromArgb(120, 255, 255, 255), 1,
                      Color.FromArgb(200, 255, 255, 255));
    for (int i = 0; i < _lines.Count; i++)
      d.Draw2dText(_lines[i], Colour(Word(_lines[i])), new Point2d(Left, Top + i * LineHeight), false, TextHeight, "Arial");
    for (int i = 0; i < _at.Count; i++)
    {
      string tag = i < _tags.Count ? _tags[i] : "";
      d.DrawDot(_at[i], tag, Colour(Word(tag)), Color.White);
    }
  }

  static string Word(string line) { return line.StartsWith("STOP") ? "STOP" : line.StartsWith("!") ? "!" : line.StartsWith("OK") ? "OK" : ""; }
  static Color Colour(string word) { return word == "STOP" ? Red : word == "!" ? Orange : word == "OK" ? Green : Grey; }
  static object Unwrap(object o) { return o is IGH_Goo g ? g.ScriptVariable() : o; }
  static string Txt(object o) { return (Convert.ToString(Unwrap(o)) ?? "").Trim(); }
}
