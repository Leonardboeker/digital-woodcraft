// Tool Check (Digital Woodcraft operator): compares the tools a team planned with (the tool lines in its team file)
// with the tools here (row 02: the tool set and the TCPs in use), feeds and speeds included. When they do not fit, Ok
// goes False: Run stays off and the RAPID file gets no program, while the simulation stays visible. A difference this
// cell's simulation covers anyway, or a slower program, is a "!" line only. Loads: the lines of row 04; while they are
// all comments, a "!" line asks for the tool loads.
// Live is Ok and more: the tool set must read "measured" and the loads must be filled in. Only the live Run (row 05, over
// RWS) uses Live; the simulation and the RAPID file (a pendant run at low override) keep Ok.
// There is no "run anyway": mount the team's cutter, or the team plans again with this tool set.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;
using Grasshopper.Kernel;
using Grasshopper.Kernel.Types;

public class Script_Instance : GH_ScriptInstance
{
  const double Tol = 0.5;      // mm: measuring noise
  const double TcpBlock = 20;  // mm: a TCP further off is a typo or another tool, not a measuring difference
  const double SpeedTol = 0.001;  // mm/s: the speeds are typed values, compared as such
  const string N = @"(-?[0-9]+(?:\.[0-9]+)?)";
  static readonly CultureInfo IC = CultureInfo.InvariantCulture;

  class Tools
  {
    public string Id, Hash, Status, Label, End;
    public double Dia, Flute, Stick, Nut, Feed, Plunge, Rpm, Approach, SpNo, SwNo, Bar, Cut, Kerf, SawFeed, Retract, NeedStick, NeedFlute;
    public double[] Sp, Sw;
    public bool Complete { get { return End != null && Sp != null && Sw != null && !new[] { Dia, Flute, Stick, SpNo, SwNo, Bar, Cut, Kerf }.Any(double.IsNaN); } }
  }

  private void RunScript(List<object> Data, object Tools, List<object> Loads, ref object Ok, ref object Live, ref object Info)
  {
    Ok = false; Live = false;
    string team = string.Join("\n", (Data ?? new List<object>()).Select(Txt).Where(s => s.Length > 0 && !Regex.IsMatch(s, "^(cell|op|task|PRC) ")));
    string here = Txt(Tools);
    if (team.Length == 0) { Info = "No team file loaded: pull one in row 01."; return; }
    var h = Parse(here);
    if (!h.Complete) { Info = "BLOCKED: no complete tool set here: see the red or orange block in row 02."; return; }
    var t = Parse(team);
    var block = new List<string>(); var warn = new List<string>(); var note = new List<string>();
    if (t.Id == null)
    {
      var said = team.Split('\n').Select(s => s.Trim()).Where(s => Regex.IsMatch(s, "^(cutter|spindle TCP|chainsaw bar) ")).ToList();
      warn.Add(said.Count == 0 ? "! The team file carries no tool values (saved before v0.11): make sure the team planned with the cutter mounted here."
                               : "! The team file names no tool set (saved before v0.14). It says: " + string.Join("; ", said) + ". Compare with row 02.");
      double old = Find(Line(team, "cutter "), "^cutter " + N + " mm");  // "cutter 10 mm, step down ..." up to v0.13
      if (!double.IsNaN(old) && Math.Abs(old - h.Dia) > Tol)
        block.Add("cutter " + F(old) + " mm in the team file, " + F(h.Dia) + " mm here: mount the team's cutter or let the team plan again.");
    }
    else if (!t.Complete) block.Add("the team file's tool lines are incomplete: let the team save its file again.");
    else
    {
      if (Math.Abs(t.Dia - h.Dia) > Tol)
        block.Add("cutter diameter " + F(t.Dia) + " mm in the team file, " + F(h.Dia) + " mm here: the paths are offset for the team's cutter. Mount that one or let the team plan again.");
      if (t.End != h.End)
        block.Add("cutter end " + t.End + " in the team file, " + h.End + " here: inclined slots are corrected for the team's cutter end.");
      if (t.NeedStick > h.Stick)
        block.Add("the team's cuts need a stickout of " + F(t.NeedStick) + " mm, the cutter here sticks out " + F(h.Stick) + " mm: the collet nut would hit the wood.");
      if (t.NeedFlute > h.Flute)
        block.Add("the team's cuts need " + F(t.NeedFlute) + " mm of flute, the cutter here has " + F(h.Flute) + " mm: the shank would rub and burn the wood.");
      if (t.SpNo != h.SpNo || t.SwNo != h.SwNo)
        block.Add("tool numbers spindle " + F(t.SpNo) + ", chainsaw " + F(t.SwNo) + " in the team file, " + F(h.SpNo) + ", " + F(h.SwNo) + " here: paths would run with the wrong tool.");
      if (h.Bar < t.Bar - Tol)
        block.Add("chainsaw bar " + F(h.Bar) + " mm here, " + F(t.Bar) + " mm planned: the cuts do not go through and the tip may touch the wood.");
      else if (h.Bar > t.Bar + Tol)
        warn.Add("! chainsaw bar " + F(h.Bar) + " mm here, " + F(t.Bar) + " mm planned: the longer bar reaches further back toward the robot. Watch the table and jig.");
      if (h.Cut < t.Cut - Tol)
        block.Add("chainsaw cutting length " + F(h.Cut) + " mm here, " + F(t.Cut) + " mm planned: the deepest cuts do not go through.");
      Tcp("spindle", t.Sp, h.Sp, block, warn);
      Tcp("chainsaw", t.Sw, h.Sw, block, warn);
      if (Math.Abs(t.Kerf - h.Kerf) > Tol)
        warn.Add("! kerf " + F(t.Kerf) + " mm in the team file, " + F(h.Kerf) + " mm here: the saw surfaces sit " + F(Math.Abs(t.Kerf - h.Kerf) / 2) + " mm off.");
      // speeds: faster than this tool set allows blocks, slower only warns; rpm is set by hand at the first stop
      var unread = new List<string>();
      Speed("cutter feed", t.Feed, h.Feed, block, warn, unread);
      Speed("plunge feed", t.Plunge, h.Plunge, block, warn, unread);
      Speed("chainsaw feed", t.SawFeed, h.SawFeed, block, warn, unread);
      Speed("chainsaw retract speed", t.Retract, h.Retract, block, warn, unread);
      Speed("approach speed", t.Approach, h.Approach, block, warn, unread);
      if (double.IsNaN(t.NeedStick) || double.IsNaN(t.NeedFlute)) unread.Add("stickout and flute the cuts need");
      if (double.IsNaN(t.Rpm)) unread.Add("spindle rpm");
      else if (Math.Abs(t.Rpm - h.Rpm) > 0.5)
        warn.Add("! spindle " + F(t.Rpm) + " rpm in the team file, " + F(h.Rpm) + " rpm here: the program's first stop asks for " + F(t.Rpm)
                 + " rpm. Set that only if this cutter takes it.");
      if (double.IsNaN(t.Nut)) unread.Add("collet nut radius");
      else if (t.Nut < h.Nut - Tol)
        block.Add("collet nut radius " + F(t.Nut) + " mm in the team file, " + F(h.Nut) + " mm here: the team's depth check counted with the smaller"
                  + " nut, so tilted cuts may bring this one into the wood. Let the team plan again with this tool set.");
      if (unread.Count > 0)
        note.Add("The team file names no " + string.Join(", ", unread) + ": it was saved with an older master, so " + (unread.Count == 1 ? "this was" : "these were")
                 + " not compared.");
      if (t.Hash != h.Hash)
        note.Add("The team planned with tool set #" + t.Hash + " (" + t.Status + "), this cell has #" + h.Hash + " (" + h.Status + ")."
                 + (block.Count + warn.Count == 0 ? " The values checked here match." : ""));
    }
    // a load counts only as a line "tool_<no>.tload := ..." for the spindle's and the chainsaw's tool number: a prose line without "!" is no load
    var written = new HashSet<string>(
      (Loads ?? new List<object>()).SelectMany(o => Txt(o).Split('\n')).Select(s => Regex.Match(s.Trim(), @"^tool_(\d+)\.tload\s*:=")).Where(m => m.Success).Select(m => m.Groups[1].Value));
    var noLoad = new[] { h.SpNo, h.SwNo }.Select(F).Distinct().Where(no => !written.Contains(no)).ToList();
    bool loads = noLoad.Count == 0;
    if (!loads)
      warn.Add("! Tool load: row 04 has no line \"tool_" + string.Join(".tload := ...\" or \"tool_", noLoad) + ".tload := ...\", so the robot moves "
               + (noLoad.Count == 1 ? "that tool" : "those tools") + " as if " + (noLoad.Count == 1 ? "it weighed" : "they weighed") + " 0.001 kg. Write the load of the controller's"
               + " calibrated tool there before the first run (README: before the first run).");
    if (h.Status != "measured") warn.Add("! The tool set here holds placeholder values: measure the TCPs, then press Save tool set in row 02.");
    Ok = block.Count == 0;
    Live = block.Count == 0 && h.Status == "measured" && loads && t.Id != null;  // a team file from before v0.14 names no tool set: it never opens the live Run
    var info = new List<string> { "Mount: " + (t.Label ?? h.Label) + (double.IsNaN(t.NeedStick) ? "" : ", sticking out at least " + F(t.NeedStick) + " mm")
                                  + "; spindle at " + F(h.Rpm) + " rpm." };
    info.AddRange(block.Select(b => "BLOCKED: " + b));
    info.AddRange(warn);
    info.AddRange(note);
    info.Add(block.Count > 0 ? "Run and the RAPID file stay off until every BLOCKED line is solved."
           : Live != null && (bool)Live ? "Tools fit: Run (row 05) and the RAPID file (row 06) are free."
           : "Tools fit: the simulation and the RAPID file (row 06) are free. The live Run (row 05) stays off until the tool set reads measured and the loads in row 04 are filled in.");
    Info = string.Join("\n", info);
  }

  static void Speed(string what, double team, double here, List<string> block, List<string> warn, List<string> unread)
  {
    if (double.IsNaN(team)) { unread.Add(what); return; }
    if (double.IsNaN(here)) return;
    if (team > here + SpeedTol)
      block.Add(what + " " + F(team) + " mm/s in the team file, " + F(here) + " mm/s here: the program would run faster than this tool set allows."
                + " Let the team pull the tool set and plan again.");
    else if (team < here - SpeedTol)
      warn.Add("! " + what + " " + F(team) + " mm/s in the team file, " + F(here) + " mm/s here: the program runs slower than this tool set allows.");
  }

  static void Tcp(string tool, double[] team, double[] here, List<string> block, List<string> warn)
  {
    double d = Enumerable.Range(0, 3).Max(i => Math.Abs(team[i] - here[i]));
    string text = tool + " TCP " + P(team) + " mm in the team file, " + P(here) + " mm here (" + F(d) + " mm off)";
    if (d > TcpBlock) block.Add(text + ": a typo or another tool. Measure again, or let the team plan with this tool set.");
    else if (d > Tol) warn.Add("! " + text + ": the simulation here uses this cell's TCP, so Valid decides.");
  }

  // the lines Tool Lines writes (scripts/tool_lines.cs), and the master's "cuts need ..." line
  static Tools Parse(string text)
  {
    var t = new Tools();
    var m = Regex.Match(text, @"^tools (.+) #([0-9a-f]{8}) \((\w+)\)\s*$", RegexOptions.Multiline);
    if (m.Success) { t.Id = m.Groups[1].Value; t.Hash = m.Groups[2].Value; t.Status = m.Groups[3].Value; }
    string cutter = Line(text, "cutter "), sp = Line(text, "spindle "), sw = Line(text, "chainsaw "), need = Line(text, "cuts need ");
    t.Dia = Find(cutter, @"\bdiameter " + N + " mm");
    t.Flute = Find(cutter, @"\bflute " + N + " mm");
    t.Stick = Find(cutter, @"\bstickout " + N + " mm");
    var e = Regex.Match(cutter, @"\b(flat|ball) end\b"); t.End = e.Success ? e.Groups[1].Value : null;
    var l = Regex.Match(cutter, @"\((.*)\)\s*$"); t.Label = l.Success ? l.Groups[1].Value : null;
    t.Nut = Find(cutter, @"\bnut radius " + N + " mm");
    t.Feed = Find(cutter, @"\bfeed " + N + " mm/s"); t.Plunge = Find(cutter, @"\bplunge " + N + " mm/s");
    t.SpNo = Find(sp, "^spindle tool " + N); t.Sp = Xyz(sp); t.Rpm = Find(sp, N + " rpm"); t.Approach = Find(sp, @"\bapproach " + N + " mm/s");
    t.SwNo = Find(sw, "^chainsaw tool " + N); t.Sw = Xyz(sw);
    t.SawFeed = Find(sw, @"\bfeed " + N + " mm/s"); t.Retract = Find(sw, @"\bretract " + N + " mm/s");
    t.Bar = Find(sw, @"\bbar " + N + " mm"); t.Cut = Find(sw, @"\bcutting length " + N + " mm"); t.Kerf = Find(sw, @"\bkerf " + N + " mm");
    t.NeedStick = Find(need, @"\bstickout " + N + " mm"); t.NeedFlute = Find(need, @"\bflute " + N + " mm");
    return t;
  }

  static double[] Xyz(string line)
  {
    var m = Regex.Match(line, "TCP X " + N + " Y " + N + " Z " + N + " mm");
    return m.Success ? new[] { Num(m.Groups[1].Value), Num(m.Groups[2].Value), Num(m.Groups[3].Value) } : null;
  }

  static string Line(string text, string start) { return text.Split('\n').Select(s => s.Trim()).FirstOrDefault(s => s.StartsWith(start)) ?? ""; }
  static double Find(string text, string rx) { var m = Regex.Match(text ?? "", rx); return m.Success ? Num(m.Groups[1].Value) : double.NaN; }
  static double Num(string s) { return double.TryParse(s, NumberStyles.Float, IC, out double v) ? v : double.NaN; }
  static string Txt(object o) { return (o is IGH_Goo g ? Convert.ToString(g.ScriptVariable()) : Convert.ToString(o) ?? "").Trim(); }
  static string F(double v) { return v.ToString("0.###", IC); }
  static string P(double[] p) { return F(p[0]) + ", " + F(p[1]) + ", " + F(p[2]); }
}
