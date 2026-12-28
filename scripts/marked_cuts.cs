// Marked Cuts (Digital Woodcraft): shows in the Rhino viewport which drawn cut a check means. Every curve, and the edges of every
// surface, is drawn thick over everything else, with a small tag at its highest point. A plain preview is not enough: Rhino draws
// its own line, in the layer's colour, on top of it. Tag holds one text per cut; the last one also goes for all cuts after it, so
// one text is enough when all cuts mean the same. Its first word gives the colour: STOP is red, ! is orange, any other word is
// magenta. An empty Cuts input draws nothing. Right-click > Preview hides the marks.
using System;
using System.Collections.Generic;
using System.Drawing;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;
using Rhino.Display;
using Rhino.Geometry;

public class Script_Instance : GH_ScriptInstance
{
  const int LineWidth = 5, DotHeight = 10;  // pixels

  readonly List<KeyValuePair<Curve, Color>> _lines = new List<KeyValuePair<Curve, Color>>();
  readonly List<KeyValuePair<TextDot, Color>> _dots = new List<KeyValuePair<TextDot, Color>>();
  BoundingBox _box = BoundingBox.Empty;

  private void RunScript(List<object> Cuts, List<string> Tag, ref object Count)
  {
    _lines.Clear(); _dots.Clear(); _box = BoundingBox.Empty;
    for (int i = 0; Cuts != null && i < Cuts.Count; i++)  // an empty layer gives no list at all
    {
      string tag = Tag == null || Tag.Count == 0 ? "" : (Tag[Math.Min(i, Tag.Count - 1)] ?? "").Trim();
      var colour = tag.StartsWith("STOP") ? Color.FromArgb(205, 30, 30) : tag.StartsWith("!") ? Color.FromArgb(215, 120, 0) : Color.Magenta;
      var cut = Cuts[i] is IGH_Goo g ? g.ScriptVariable() : Cuts[i];
      Curve[] lines = cut is Curve c ? new[] { c } : cut is Line l ? new Curve[] { new LineCurve(l) } : cut is Brep b ? b.DuplicateEdgeCurves() : new Curve[0];
      if (lines.Length == 0) continue;
      var box = BoundingBox.Empty;
      foreach (var line in lines) { box.Union(line.GetBoundingBox(true)); _lines.Add(new KeyValuePair<Curve, Color>(line, colour)); }
      _box.Union(box);
      var dot = new TextDot(tag, new Point3d(box.Center.X, box.Center.Y, box.Max.Z)) { FontHeight = DotHeight, FontFace = "Arial" };
      _dots.Add(new KeyValuePair<TextDot, Color>(dot, colour));
    }
    Count = _dots.Count;
  }

  public override BoundingBox ClippingBox { get { return _box; } }

  public override void DrawViewportWires(IGH_PreviewArgs args)
  {
    var d = args.Display;
    d.PushDepthTesting(false);  // also through the log: a pocket's outline lies partly inside the bark
    foreach (var line in _lines) d.DrawCurve(line.Key, line.Value, LineWidth);
    d.PopDepthTesting();
    foreach (var dot in _dots) d.DrawDot(dot.Key, dot.Value, Color.White, Color.Black);
  }
}
