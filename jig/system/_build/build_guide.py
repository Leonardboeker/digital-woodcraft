# Builds ../guide/LJ_assembly_guide.pdf: the fabrication and assembly guide of the log jig system, A3 landscape,
# English, IAAC logo only. Numbers come from ../nesting/nesting.json, ../nesting/cnc_raptor_xsl/cnc_check.txt and
# ../hardware_list.xlsx; the procedures follow ../README.md; every picture is a real Rhino capture from ../images.
# The part numbers on the exploded views come from guide_labels.json (written by capture_guide.py, shifted by
# crop_images.py) and match the "No." column of the parts lists.
# HTML -> Chrome headless (print to PDF). A script in the page first sizes every picture box to its image, then
# the build fails on any overflowing text box and prints the pictures that leave more than 8 mm unused.
# Plain Python (Pillow, openpyxl):  python build_guide.py [--keep-html]
import ast
import collections
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from openpyxl import load_workbook
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPT = os.path.dirname(HERE)
IMAGES = os.path.join(CONCEPT, "images")
OUT = os.path.join(CONCEPT, "guide", "LJ_assembly_guide.pdf")
STATUS = "20.12.2026"
NEST = json.load(open(os.path.join(CONCEPT, "nesting", "nesting.json"), encoding="utf-8"))
LABELS = json.load(open(os.path.join(HERE, "guide_labels.json"), encoding="utf-8"))
CHROME = next(p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                          r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") if os.path.exists(p))

# ---- data ---------------------------------------------------------------------------------------------------------
CHECK = {}
for line in open(os.path.join(CONCEPT, "nesting", "cnc_raptor_xsl", "cnc_check.txt"), encoding="utf-8"):
    m = re.match(r"(sheet\d\d)_(P\d)_\S+\.nc\s+(\S+)\s+([\d.]+) min\s+(\{.*\})\s*$", line)
    if m:
        CHECK[(m.group(1), m.group(2))] = (m.group(3), float(m.group(4)), ast.literal_eval(m.group(5)))
assert len(CHECK) == 2 * len(NEST["sheets"]) + 1 and all(v[0] == "ok" for v in CHECK.values()), "CNC check not clean"
TOTAL_MIN = sum(v[1] for v in CHECK.values())
SBP = {}
for line in open(os.path.join(CONCEPT, "nesting", "cnc_shopbot", "cnc_check.txt"), encoding="utf-8"):
    m = re.match(r"(sheet\d\d)_(P\d)_\S+\.sbp\s+(\S+)\s+([\d.]+) min\s+(\{.*\})\s*$", line)
    if m:
        SBP[(m.group(1), m.group(2))] = (m.group(3), float(m.group(4)), ast.literal_eval(m.group(5)))
assert set(SBP) == set(CHECK) and all(v[0] == "ok" and v[2].get("same_moves_as_nc") for v in SBP.values()), \
    "ShopBot check not clean"
SBP_MIN = sum(v[1] for v in SBP.values())
CLEARED = sum(v[2].get("cut_outs_cleared", 0) for v in CHECK.values())

ws = load_workbook(os.path.join(CONCEPT, "hardware_list.xlsx"))["Hardware"]
HW = []
for r in range(7, ws.max_row + 1):
    iid = ws.cell(r, 1).value
    if iid and re.match(r"H\d\d$", str(iid)):
        need = [ws.cell(r, c).value or 0 for c in range(5, 10)]
        HW.append((iid, ws.cell(r, 2).value, ws.cell(r, 3).value or "", ws.cell(r, 4).value, need, ws.cell(r, 11).value))
assert len(HW) > 30 and "H38" in [h[0] for h in HW]

NAMES = {"BT-M1": "M1 top layer", "BB-M1L": "M1 bottom half L", "BB-M1R": "M1 bottom half R",
         "BT-M2": "M2 top layer", "BB-M2L": "M2 bottom half L", "BB-M2R": "M2 bottom half R",
         "BT-ST": "station top layer", "BB-STL": "station bottom half L", "BB-STR": "station bottom half R",
         "LJ1-CF": "cradle foot", "LJ1-CV": "cradle V-plate", "LJ1-CE": "cradle end web", "LJ1-W": "wedge",
         "SYS-SF": "foot", "LJ2-SS": "saddle plate", "LJ2-SC": "cheek", "LJ2-SW": "web", "SYS-VP": "V-plate",
         "LJ2-DA": "disc hub A", "LJ2-DB": "disc hub B", "LJ2-RA": "rim ring A", "LJ2-RB": "rim ring B",
         "LJ2H-RS": "riser", "LJ3-RL": "long rib", "LJ3-RC": "cross rib", "SYS-SP": "splice plate",
         "SYS-PT": "post tile plate", "SYS-PC": "post clamp plate", "SYS-PG": "post gusset"}
assert {p["code"] for p in NEST["parts"]} <= set(NAMES), "a new part code needs a name here"

sheets = NEST["sheets"]
n_screws = sum(len(s["screws"]) for s in sheets)
max_screws = max(len(s["screws"]) for s in sheets)


def sheet_parts(s):
    c = collections.Counter(p["code"] for p in s["parts"])
    out = []
    for code in sorted(c, key=list(NAMES).index):
        n, name = c[code], NAMES[code]
        if n > 1:
            w = name.split()
            k = -2 if len(w[-1]) == 1 else -1            # "rim ring A" -> "rim rings A"
            w[k] = w[k][:-4] + "feet" if w[k].endswith("foot") else w[k] + "s"
            name = " ".join(w)
        out.append(("%d %s" % (n, name)) if n > 1 else name)
    return ", ".join(out)


# ---- page kit -----------------------------------------------------------------------------------------------------
USED = {}            # jpg name -> (png name, crop box or None)
PAGES = []


def esc(s):
    return html.escape(str(s), quote=False)


def fn(s):
    """A file name in code type that may break after an underscore or a slash."""
    return "<code>%s</code>" % re.sub(r"([_/])(?=.)", "\\1<wbr>", s)


class Fig(str):
    """A figure's HTML that also knows the aspect ratio (width / height) of its picture."""
    ar = 1.0


def badges(labels, w, h):
    """Part numbers on a picture in % of its box; an offset badge gets a leader line to a dot on the part."""
    lines, spans = [], []
    for num, x, y, dx, dy in labels:
        bx, by = x + dx, y + dy
        if dx or dy:
            xy = (x, y, bx, by)
            lines.append('<line class="h" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % xy +
                         '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % xy)
            spans.append('<span class="dot" style="left: %.2f%%; top: %.2f%%"></span>' % (100 * x / w, 100 * y / h))
        spans.append('<span class="bdg" style="left: %.2f%%; top: %.2f%%">%d</span>' % (100 * bx / w, 100 * by / h, num))
    svg = ('<svg class="ldr" viewBox="0 0 %d %d" preserveAspectRatio="none">%s</svg>' % (w, h, "".join(lines))
           if lines else "")
    return svg + "".join(spans)


def fig(name, caption, cls="", crop=None):
    w, h = Image.open(os.path.join(IMAGES, name + ".png")).size
    key, over = name, ""
    lab = LABELS.get(name)
    if lab:
        assert not crop and lab["size"] == [w, h], name + ": guide_labels.json is out of date (capture_guide, crop_images)"
        over = badges(lab["labels"], w, h)
    if crop:
        key, w, h = name + "_crop", crop[2] - crop[0], crop[3] - crop[1]
    USED[key] = (name, crop)
    f = Fig('<figure class="%s"><div class="ph" data-ar="%.4f"><div class="fr"><img src="img/%s.jpg" alt="">%s</div>'
            '</div><figcaption><b>Fig. @F@</b> %s</figcaption></figure>' % (cls, w / h, key, over, caption))
    f.ar = w / h
    return f


def vstack(*figs, cls=""):
    """Pictures one above the other: row heights follow 1 / aspect, so at one width each fills its row.
    The factors are normalised to a sum of 1: grid tracks whose fr add up to less leave the rest of the space empty."""
    s = sum(1 / g.ar for g in figs)
    return ('<div class="stack %s" style="grid-template-rows: %s">%s</div>'
            % (cls, " ".join("minmax(0, %.4ffr)" % (1 / g.ar / s) for g in figs), "".join(figs)))


def hrow(*figs):
    """Pictures side by side: column widths follow the aspect, so at one height each fills its column."""
    s = sum(g.ar for g in figs)
    f = Fig('<div class="stack" style="grid-template-columns: %s">%s</div>'
            % (" ".join("minmax(0, %.4ffr)" % (g.ar / s) for g in figs), "".join(figs)))
    f.ar = s
    return f


def steps(items, start=1):
    return '<ol class="steps" start="%d" style="counter-reset: s %d">%s</ol>' % (
        start, start - 1, "".join("<li>%s</li>" % i for i in items))


def bullets(items):
    return "<ul>%s</ul>" % "".join("<li>%s</li>" % i for i in items)


def table(head, rows, cls="", nowrap=(), num=(), cols=None):
    cg = "<colgroup>%s</colgroup>" % "".join('<col style="width: %s%%">' % c for c in cols) if cols else ""
    th = "".join('<th%s>%s</th>' % (' class="n"' if k in num else "", h) for k, h in enumerate(head))

    def td(k, c):
        cl = " ".join(x for x, on in (("nw", k in nowrap), ("n", k in num)) if on)
        return '<td%s>%s</td>' % (' class="%s"' % cl if cl else "", c)
    tr = "".join("<tr>%s</tr>" % "".join(td(k, c) for k, c in enumerate(r)) for r in rows)
    return '<table class="%s">%s<thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (cls, cg, th, tr)


def parts_box(rows):
    """No. (the badge in the exploded view), Qty, Part, Code."""
    rows = [['<span class="bn">%s</span>' % r[0] if r[0] else "–"] + r[1:] for r in rows]
    return table(["No.", "Qty", "Part", "Code or ID"], rows, "small parts", nowrap=(3,), num=(1,), cols=(8, 7, 61, 24))


def page(key, kicker, title, body, grid, cls=""):
    PAGES.append((key, kicker, title, body, grid, cls))


def tidy(body):
    """No line break inside a number and its unit, a size, a tolerance, a range or a coordinate."""
    parts = re.split(r"(<[^>]+>)", body)
    for i in range(0, len(parts), 2):
        t = parts[i].replace(" × ", "\u00a0×\u00a0").replace(" ± ", "\u00a0±\u00a0")
        t = t.replace(" + ", "\u00a0+\u00a0").replace(" − ", "\u00a0−\u00a0")
        t = re.sub(r"(\d) (mm|kg|N|min|h|m|rpm|daN|%)(?!\w)", "\\1\u00a0\\2", t)
        t = re.sub(r"\b([xyzr]) (?=[−+±]?\d)", "\\1\u00a0", t)
        # no break at a hyphen (T-slot, flush-trim) or in a range (163–457); a span, so the PDF text stays whole
        t = re.sub(r"(?<![\w-])(\w+(?:-\w+)+|\d[\d.]*–\d[\d.]*)(?![\w-])", '<span class="nw">\\1</span>', t)
        parts[i] = t
    return "".join(parts)


def render_page(n, key, kicker, title, body, grid, cls):
    k = iter(range(1, 99))
    body = re.sub("@F@", lambda m: "%d.%d" % (n, next(k)), tidy(body))
    head = ("" if cls.startswith("cover") else
            '<header class="head"><div><div class="kicker">%s</div><h1>%s</h1></div>'
            '<img class="logo" src="iaac_logo.svg" alt="IAAC"></header>' % (kicker, title))
    return ('<section class="page %s">%s<div class="body" style="%s">%s</div>'
            '<footer class="foot"><span>Log jig system: fabrication and assembly guide · all dimensions in mm</span>'
            '<span>Status %s: ready to cut, not yet built or tested</span><span>%d</span></footer></section>'
            % (cls, head, grid, body, STATUS, n))


CSS = """
@page { size: 420mm 297mm; margin: 0 }
* { box-sizing: border-box; margin: 0; padding: 0 }
html, body { font-family: Arial, Helvetica, sans-serif; color: #141414; font-size: 10.2pt; line-height: 1.36;
  -webkit-print-color-adjust: exact; print-color-adjust: exact }
.page { width: 420mm; height: 297mm; padding: 13mm 16mm 13mm; position: relative; display: flex;
  flex-direction: column; overflow: hidden; break-after: page }
.head { display: flex; align-items: flex-end; justify-content: space-between; border-bottom: 0.45mm solid #141414;
  padding-bottom: 3mm; margin-bottom: 6mm; flex: none }
.kicker { font-size: 8.5pt; letter-spacing: .08em; text-transform: uppercase; color: #555; margin-bottom: 1mm }
.head h1 { font-size: 21pt; line-height: 1.1 }
.logo { height: 8.5mm }
.foot { position: absolute; left: 16mm; right: 16mm; bottom: 5.5mm; display: grid; grid-template-columns: 1fr auto 1fr;
  gap: 6mm; font-size: 8.2pt; color: #444 }
.foot span:nth-child(2) { text-align: center }
.foot span:last-child { text-align: right }
.body { flex: 1; min-height: 0; display: grid; gap: 8mm }
.col { min-height: 0; overflow: hidden; display: flex; flex-direction: column; gap: 3.2mm }
.col > .stack { flex: 1 }
.stack { min-height: 0; display: grid; gap: 5mm }
figure { min-height: 0; display: flex; flex-direction: column }
figure.grow { flex: 1; min-height: 30mm }
.ph { flex: 1; min-height: 0; position: relative }
.fr { position: absolute; left: 0; top: 0; width: 100%; height: 100% }
.fr img { position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: contain }
.ldr { position: absolute; left: 0; top: 0; width: 100%; height: 100%; overflow: visible }
.ldr line { stroke: #141414; stroke-width: 1.3; vector-effect: non-scaling-stroke }
.ldr line.h { stroke: #fff; stroke-width: 3.6 }
.bdg { position: absolute; width: 6.2mm; height: 6.2mm; margin: -3.1mm 0 0 -3.1mm; border-radius: 50%;
  background: #141414; color: #fff; font-weight: bold; font-size: 9pt; line-height: 6.2mm; text-align: center;
  box-shadow: 0 0 0 0.5mm #fff }
.dot { position: absolute; width: 3.4mm; height: 3.4mm; margin: -1.7mm 0 0 -1.7mm; border-radius: 50%;
  border: 0.45mm solid #141414; box-shadow: 0 0 0 0.3mm #fff, inset 0 0 0 0.3mm #fff }
.bn { display: inline-block; width: 4.6mm; height: 4.6mm; border-radius: 50%; background: #141414; color: #fff;
  font-weight: bold; font-size: 7.6pt; line-height: 4.6mm; text-align: center }
table.parts td:first-child { text-align: center; width: 9mm }
figcaption { flex: none; font-size: 9pt; color: #333; margin-top: 1.6mm; line-height: 1.3 }
h2 { font-size: 12.5pt; line-height: 1.2; margin-bottom: 0.6mm }
h3 { font-size: 10.2pt; margin-bottom: 0.4mm }
p { margin: 0 }
ul { padding-left: 4.5mm }
ul li { margin-bottom: 0.9mm }
ol.steps { list-style: none; counter-reset: s }
ol.steps > li { counter-increment: s; position: relative; padding-left: 8.2mm; margin-bottom: 1.7mm }
ol.steps > li::before { content: counter(s); position: absolute; left: 0; top: -0.2mm; width: 5.4mm; height: 5.4mm;
  border: 0.35mm solid #141414; border-radius: 0.8mm; color: #141414; font-size: 8.4pt; font-weight: bold;
  line-height: 4.7mm; text-align: center }
table { border-collapse: collapse; width: 100%; font-size: 8.7pt; line-height: 1.28 }
th { text-align: left; border-bottom: 0.35mm solid #141414; padding: 1mm 2.2mm 1mm 0; vertical-align: bottom }
td { border-bottom: 0.15mm solid #d2d2d2; padding: 0.9mm 2.2mm 0.9mm 0; vertical-align: top }
td.n, th.n { text-align: right }
th + th, td + td { padding-left: 1.6mm }
.hw td:last-child, .hw th:last-child { padding-left: 3mm }
table.narrow { width: auto; align-self: flex-start }
table.narrow td, table.narrow th { padding-right: 7mm }
p, li, figcaption, .note, td { text-wrap: pretty }
td.nw, .nw { white-space: nowrap }
table.parts tbody tr:nth-child(even) td { background: #f6f6f6 }
.small { font-size: 8.5pt }
.note { background: #f3eee5; border-left: 1mm solid #8c6a42; padding: 2.4mm 3.4mm; font-size: 9.2pt }
.note.warn { border-left-color: #c0392b; background: #f8ece9 }
.formula { font-family: Consolas, "Courier New", monospace; font-size: 10pt; background: #f2f2f2;
  padding: 1.4mm 3mm; margin: 0.8mm 0 1.6mm }
.qbox { background: #f2f2f2; padding: 3mm 4mm }
ol.q { list-style: none; counter-reset: q }
ol.q > li { counter-increment: q; position: relative; padding-left: 10.5mm; margin-bottom: 1.5mm }
ol.q > li::before { content: "Q" counter(q); position: absolute; left: 0; color: #777; font-weight: bold }
code { font-family: Consolas, "Courier New", monospace; font-size: 8.6pt }
.k { font-weight: bold }
.cards { display: grid; grid-template-columns: repeat(5, 1fr); grid-template-rows: 1fr 1fr; gap: 5mm; min-height: 0 }
.card { border: 0.3mm solid #cfcfcf; display: flex; flex-direction: column; min-height: 0; overflow: hidden }
.card .ph { flex: none; height: 66mm; background: #fff; border-bottom: 0.3mm solid #e2e2e2 }
.card .ph img { position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: contain }
.card .txt { flex: 1; padding: 2.8mm 3.2mm; font-size: 9.6pt; line-height: 1.32; display: flex; flex-direction: column;
  gap: 1.4mm }
.card .num { display: inline-block; width: 6.4mm; height: 6.4mm; border: 0.35mm solid #141414; border-radius: 0.8mm;
  color: #141414; text-align: center; line-height: 5.7mm; font-weight: bold; font-size: 9pt; margin-right: 2mm }
.card h3 { font-size: 11pt; display: flex; align-items: center }
.card .files { color: #444; font-size: 9pt; margin-top: auto }
.card .note { font-size: 9.6pt }
.roomy .body { font-size: 11pt }
.roomy table { font-size: 9.8pt }
.roomy .small, .roomy .small table { font-size: 9.4pt }
.roomy h2 { font-size: 14pt; margin-bottom: 1mm }
.roomy code { font-size: 9.6pt }
.roomy .note { font-size: 10.4pt }
.big .body { font-size: 11.4pt }
.big table { font-size: 10.6pt }
.big .small, .big .small table { font-size: 10.2pt }
.big h2 { font-size: 14.5pt; margin-bottom: 1.2mm }
.big code { font-size: 10.2pt }
.big .note { font-size: 10.8pt }
.cover .body { grid-template-columns: 120mm 1fr }
.cover h1 { font-size: 40pt; line-height: 1.05; margin-bottom: 3mm }
.cover .sub { font-size: 17pt; margin-bottom: 9mm }
.toc td { font-size: 9.4pt; padding: 1mm 0 }
.flag { position: absolute; top: 2mm; left: 2mm; background: #c0392b; color: #fff; font: bold 14pt Arial;
  padding: 2mm 4mm; z-index: 9 }
"""

# 1. size every picture box to its image (so the part numbers sit on their parts) and report unused space;
# 2. overflow check: any column, card or page whose content is taller than its box
PAGE_JS = """
window.addEventListener('load', function () {
  var mm = 96 / 25.4, rep = [], bad = [];
  var pages = Array.prototype.slice.call(document.querySelectorAll('.page'));
  var boxes = Array.prototype.map.call(document.querySelectorAll('.ph[data-ar]'), function (ph) {
    return [ph, ph.clientWidth, ph.clientHeight];
  });
  boxes.forEach(function (b) {
    var ph = b[0], W = b[1], H = b[2], ar = parseFloat(ph.getAttribute('data-ar'));
    var w = Math.min(W, H * ar), h = w / ar, fr = ph.querySelector('.fr');
    ph.style.flex = 'none'; ph.style.height = h + 'px'; ph.parentNode.style.flex = 'none';
    fr.style.left = (W - w) / 2 + 'px'; fr.style.width = w + 'px'; fr.style.height = h + 'px';
    var sw = (W - w) / mm, sh = (H - h) / mm;
    if (sw > 8 || sh > 8) {
      rep.push('p' + (pages.indexOf(ph.closest('.page')) + 1) + ' ' + ph.querySelector('img').getAttribute('src').slice(4, 26) +
               (sw > 8 ? ' w+' + sw.toFixed(0) : '') + (sh > 8 ? ' h+' + sh.toFixed(0) : '') + 'mm');
    }
  });
  // leaders end at the ring around the part, not in its middle
  document.querySelectorAll('svg.ldr').forEach(function (s) {
    var vb = s.viewBox.baseVal, bb = s.getBoundingClientRect(), kx = bb.width / vb.width, ky = bb.height / vb.height;
    s.querySelectorAll('line').forEach(function (l) {
      var x1 = l.x1.baseVal.value, y1 = l.y1.baseVal.value, x2 = l.x2.baseVal.value, y2 = l.y2.baseVal.value;
      var d = Math.hypot((x2 - x1) * kx, (y2 - y1) * ky), r = 1.7 * mm;
      if (d > r) { l.setAttribute('x1', x1 + (x2 - x1) * r / d); l.setAttribute('y1', y1 + (y2 - y1) * r / d); }
    });
  });
  // the boxes now hug their pictures: let stacked pictures close up at the top and leave the rest below them
  document.querySelectorAll('.stack').forEach(function (st) {
    if (st.style.gridTemplateRows) {
      st.style.gridTemplateRows = 'none';
      st.style.alignContent = st.classList.contains('mid') ? 'center' : 'start';
    }
    if (st.parentNode.classList.contains('col')) { st.style.flex = 'none'; }
  });
  document.querySelectorAll('.col, .card, .page').forEach(function (el) {
    if (el.scrollHeight > el.clientHeight + 2) {
      var pg = el.closest('.page');
      var h = el.querySelector('h2');
      bad.push('page ' + (pages.indexOf(pg) + 1) + ' ' + el.className + (h ? ' "' + h.textContent + '"' : '') + ' +' +
               (el.scrollHeight - el.clientHeight) + 'px');
      var f = document.createElement('div'); f.className = 'flag'; f.textContent = 'OVERFLOW'; pg.appendChild(f);
    }
  });
  document.body.setAttribute('data-figs', rep.join(' | ') || 'none');
  document.body.setAttribute('data-overflow', bad.join(' | ') || 'none');
});
"""

CHANNEL_NOTE = ('<div class="note warn"><b>Channel parts go in from below,</b> before the module goes onto the robot '
                'table: plan them per setup first (page @P:setup@). On the table they slide along their channel but '
                'cannot be added or taken out.</div>')


# ---- pages --------------------------------------------------------------------------------------------------------
def p_system():
    setups = table(["Setup", "Job", "Where", "Inserts on the module", "Markers"], [
        ["<b>LJ1</b>", "One-sided work, cross-cuts on the overhang", "Robot cell", "Two V-cradles, ratchet straps", "0–5"],
        ["<b>LJ2</b>", "Machining all around, 15° steps", "Robot cell",
         "Two disc stands, the cartridge; V-supports for long logs and severing cuts", "0–5 (module 2: 10–15)"],
        ["<b>LJ2H</b>", "Machining all around, end B left rough", "Robot cell",
         "One disc stand, one LJ1 V-cradle on risers, a strap", "0–5"],
        ["<b>LJ3</b>", "Mount the discs, scan, prepare the next log", "Outside the cell, on trestles",
         "Two disc stands, V-supports for mounting; logs up to 872 mm between the discs", "20–25"]], nowrap=(0,))
    stages = table(["Build stage", "Adds", "Main parts"], [
        ["<b>LJ1</b>", "The first jig", "Module M1 (markers 0–5), two V-cradles, eight wedges"],
        ["<b>S1</b> robot cell", "LJ2 and the hybrid", "Two disc stands, one V-support, discs A and B with rim rings, "
         "seven risers"],
        ["<b>S2</b> station", "LJ3", "Station module (markers 20–25) on a rib frame, two stands, two V-supports, a "
         "second disc pair"],
        ["<b>S3</b> long logs", "A second module in the cell", "Module M2 (markers 10–15), splice plate, a second "
         "V-support, four optional marker posts"]], nowrap=(0,))
    words = bullets([
        '<b>Cartridge:</b> the log with its two lobed discs. It moves as one unit from LJ3 to LJ2. At index 0 its frame '
        'is the jig frame.',
        '<b>Jig frame:</b> origin at the top centre of module 1; +X from pin A to pin B, along the log; +Z up.',
        '<b>Index:</b> the number at 12 o\'clock on the rim ring, 0–23, in steps of 15°.',
        '<b>Inboard / outboard:</b> toward the log / away from it.',
        '<b>Stand block, V-block:</b> the four plates glued into one 84 mm block: cheek, saddle plate, saddle plate, '
        'cheek in a disc stand; four V-plates in a V-support.',
        '<b>Channel:</b> the 18.5 mm wide slot in the bottom layer under each 11 mm T-slot. Bolt heads, slot plates and '
        'nuts sit in it.',
        '<b>(A):</b> an assumption, not yet measured or tested. <b>Grey slab</b> in the pictures: a placeholder for '
        'the robot table, whose size is still open.'])
    left = ('<div class="col">' + vstack(
        fig("SYS_01_base_and_inserts", "The empty module (back) and one of each insert, from left to right: an LJ1 "
            "V-cradle (strap not shown), a disc stand with its lobed disc, a V-support on its four M10 rods, a marker "
            "post (optional)."),
        fig("SYS_02_cradles_on_system_base", "LJ1 is one insert of the system: its two V-cradles on the module, the log "
            "held by two ratchet straps.")) + '</div>')
    right = ('<div class="col">'
             '<p><span class="k">One module, several inserts.</span> The module is LJ1\'s base: 1400 × 700 × 42, two '
             'glued layers, T-slots at y ±150, holes for the locating pins A and B, probe holes P1–P3 and six marker '
             'tiles. Every insert is clamped through the T-slots: the stands with M10 bolts on slot plates, the '
             'V-supports on M10 rods with nuts in the channel, all with star knobs on top.</p>'
             '<h2>Setups</h2>' + setups + '<h2>Build stages</h2>' + stages +
             '<h2>Words used in this guide</h2>' + words + '</div>')
    page("system", "Overview", "The system: one module, several inserts", left + right,
         "grid-template-columns: 1.45fr 1fr")


def p_workflow():
    cards = [
        ("Order", "NEST_00_all_sheets",
         ["%d sheets of birch plywood %d mm, %d × %d." % (len(sheets), NEST["thickness"], *NEST["sheet"]),
          "The bought parts per build stage, with shop links in Spain.",
          "An 8 mm compression end mill and a 90° V-bit. Book the big CNC."], "hardware_list.xlsx", "@P:hardware@"),
        ("Print the marker tiles", "GUIDE_02_marker_tile_pocket",
         ["128 × 128 × 5 tiles, black and white PLA, six per module.",
          "18 tiles for the three modules; 12 more (IDs 6–9, 16–19, 26–29) only for the optional posts.",
          "Runs while the CNC cuts."], "aruco_markers/", "@P:module@"),
        ("Cut the six sheets", "GUIDE_08_sheet06_after_cutting",
         ["Per sheet: measure, origin, P1 fixing holes, screw down, P2.", "P3 (ring numbers) on sheet 6 only.",
          "About %.1f h of machining, plus setup." % (TOTAL_MIN / 60)], "nesting/cnc_raptor_xsl/</code> or <code>cnc_shopbot/",
         "@P:cutting@–@P:cnc@"),
        ("Parts out", "GUIDE_09_tabs_close_up",
         ["Pencil each part's code on it first (sheet plan). Cut the tabs, trim the stubs flush, sand.",
          "By hand: countersinks, the chamfer on the cheek scallops, R3 on every edge that hands touch."], "",
         "@P:cnc@"),
        ("Glue-ups", "GUIDE_01_module_glue_up",
         ["Modules: 12 fluted dowels 8 × 40 per module.", "Discs: rim ring on hub, 6 dowels 8 × 40.",
          "Stand blocks and V-blocks: four plates on two beech pins 8 × 80.", "Then the tiles into their pockets."], "",
         "@P:module@–@P:vsupport@"),
        ("Inserts", "GUIDE_03_disc_stand",
         ["Blocks on their feet, webs, lock pins, T-nuts in the discs, rods.",
          "Hard wax oil, then paste wax, on disc rims and seat teeth."], "", "@P:stand@–@P:frame@"),
        ("Set up", "SYS_00_overview",
         ["Channel parts in from below, then the module on the robot table (pins A and B, four bolts or clamps) or on "
          "the station frame.", "Inserts at their x positions: tape from the module centre."], "", "@P:setup@"),
        ("Register and check", "LJ2_06_empty_dock_frame",
         ["Probe P1–P3 with the 90° spike: 1040 ± 1 and 660 ± 1.", "Marker fit under 1 mm RMS; disc 558 ± 1 in the scan."],
         "", "@P:markers@"),
        ("Work cycle", "LJ3_03_cartridge_lifted",
         ["At LJ3: mount the discs at index 0, scan.", "Lock pins out, cartridge to LJ2, pins in.",
          "Turn and lock per index, cut."],
         "", "@P:turning@–@P:lj3@"),
    ]
    out = []
    for k, (title, im, lines, files, pages) in enumerate(cards, 1):
        USED[im] = (im, None)
        ref = ("Files: <code>%s</code> · " % files if files else "") + ("pages " if "–" in pages else "page ") + pages
        out.append('<div class="card"><div class="ph"><img src="img/%s.jpg" alt=""></div><div class="txt">'
                   '<h3><span class="num">%d</span>%s</h3>%s<div class="files">%s</div></div></div>'
                   % (im, k, title, bullets(lines), ref))
    test = ('<div class="card" style="border: none"><div class="txt" style="padding: 0; gap: 2.6mm">'
            '<div class="note"><b>The six sheets mix the stages,</b> so the least plywood is used: cut all six. '
            'LJ1\'s own parts (module M1, cradles, wedges) are on them too.</div>'
            '<div class="note"><b>Test first:</b> cut sheets 5, 6 and 4 first and dry-fit a stand block with a disc and its '
            'lock pin. Then sheets 1–3. Set up the hybrid with LJ1\'s cradle: turning force, lift, wear, pin fit, '
            'V-support and wedges. Then the second stand and disc, then cuts on a scrap log '
            '(page @P:before@).</div></div></div>')
    page("workflow", "Workflow", "From the order to the first cut", '<div class="cards">' + "".join(out) + test + "</div>",
         "grid-template-columns: 1fr")


def p_files():
    rows = [
        ["<code>guide/LJ_assembly_guide.pdf</code>", "This guide", "Print it for the workshop"],
        ["<code>README.md</code>", "The system: every part, number, load check, risk and open question",
         "Background and details"],
        ["<code>hardware_list.xlsx</code>", "Bought parts per build stage with shop links in Spain; a fabrication sheet "
         "with plywood, cutters, fixing screws and the CNC job list", "Ordering"],
        ["<code>nesting/nesting.json</code>", "Part list (codes, quantities per stage) and the placements on the six "
         "sheets", "The source of every sheet file"],
        ["<code>nesting/sheet01.dxf</code> … <code>sheet06.dxf</code>", "The six sheets, one layer per operation (00–09)",
         "CAM in other software"],
        [fn("nesting/LJ_system_sheets_RhinoCAM.3dm"), "All six sheets in one Rhino file, one layer per operation",
         "RhinoCAM"],
        ["<code>nesting/cnc_raptor_xsl/</code>", "13 G-code files for the CNC-STEP Raptor X-SL, a README with the run "
         "order, the check result (<code>cnc_check.txt</code>)", "Cutting"],
        ["<code>nesting/cnc_shopbot/</code>", "The same 13 programs for a ShopBot (<code>.sbp</code>), a README, the "
         "check result", "Cutting on a ShopBot"],
        ["<code>aruco_markers/</code>", "30 marker tiles as STEP files, face down: IDs 0–5, 10–15, 20–25 for the modules, "
         "the others for the optional posts", "3D printing"],
        ["<br>".join(fn(f) for f in ("LJ2_lobed_disc_dock_concept.3dm", "LJ2_two_modules_long_log_concept.3dm",
                                     "LJ3_scan_mount_dock_concept.3dm", "LJ2H_hybrid_disc_and_V_cradle_concept.3dm")),
         "Concept models in the jig frame", "Measuring, checking, the master script"],
        ["<code>images/</code>", "The Rhino captures used here", ""],
        ["<code>_build/</code>", "The scripts that build the models, sheets, machine files, images and this guide",
         "Changing the design"],
    ]
    progs = table(["Program", "File", "Tool", "What it does"], [
        ["P1", fn("sheetNN_P1_fixing_holes"), "End mill Ø8", "Fixing holes Ø8 through: the sheet is screwed "
         "down through them before anything else is cut"],
        ["P2", fn("sheetNN_P2_holes_pockets_profiles"), "End mill Ø8", "Holes, probe holes, pockets, inside "
         "profiles, the cut-outs cleared, the parts in the ring openings, the ring openings, the outside profiles with tabs"],
        ["P3", fn("sheet06_P3_engrave_ring_numbers"), "V-bit 90°", "The numbers 0–23 on the four rim rings, "
         "0.5 deep: the last job of sheet 6"]], nowrap=(0, 2), cols=(10, 31, 15, 44))
    txt = ('<div class="col"><h2>This folder</h2>' +
           table(["Where", "What", "Use it for"], rows, cols=(34, 44, 22)) + '</div>')
    side = ('<div class="col"><h2>Machine files: three programs</h2>' + progs +
            '<p class="small">NN = 01 … 06. Each program twice, with the same moves: <code>.nc</code> for the Raptor '
            'X-SL, <code>.sbp</code> for a ShopBot. All files start at X0 Y0 at the lower left corner of the sheet and Z0 '
            'on its top face, in mm.</p>'
            '<h2>Not in this folder</h2>' + bullets([
                'LJ1\'s own drawings, model, marker notes and generator: <code>jig/</code> in the course repository.',
                'The course scripts and the master definition (robot programs): the course repository.']) + '</div>')
    page("files", "Files", "What is where", txt + side, "grid-template-columns: 1.4fr 1fr", "big")


def p_cutting():
    rows, tot = [], [0, 0.0, 0.0, 0.0, 0]
    for s in sheets:
        p1, p2, p3 = CHECK[(s["name"], "P1")], CHECK[(s["name"], "P2")], CHECK.get((s["name"], "P3"))
        rows.append([s["name"][-2:], sheet_parts(s), "%d %%" % round(100 * s["fill"]), str(p1[2]["holes"]),
                     "%.1f" % p1[1], "%.1f" % p2[1], "%.1f" % p3[1] if p3 else "–", str(p2[2]["tabs"])])
        for k, v in enumerate((p1[2]["holes"], p1[1], p2[1], p3[1] if p3 else 0.0, p2[2]["tabs"])):
            tot[k] += v
    rows.append(["<b>All</b>", "", "", "<b>%d</b>" % tot[0]] + ["<b>%.1f</b>" % v for v in tot[1:4]] + ["<b>%d</b>" % tot[4]])
    tab = table(["Sheet", "Parts", "Fill", "Fixing holes", "P1 min", "P2 min", "P3 min", "Tabs"], rows, "small",
                nowrap=(2,), num=(2, 3, 4, 5, 6, 7))
    lays = table(["Layer", "What"], [["<code>%s</code>" % l[0], esc(l[2])] for l in NEST["layers"]], "small")
    left = ('<div class="col">' + vstack(
        fig("NEST_00_all_sheets", "The six sheets, 2500 × 1250, birch plywood 21 mm: 32 mm margin, 20 mm between the "
            "parts. The bottom layer of every module comes in two halves of 700 × 700.")) + '</div>')
    right = ('<div class="col"><h2>Layers in the DXF and Rhino files</h2>' + lays +
             '<p class="small">Times computed from the feeds and moves (rapids 15 m/min), without acceleration: about '
             '%d min in all on the Raptor (ShopBot about %d). Expect more on the machine.</p>' % (round(TOTAL_MIN), round(SBP_MIN)) +
             '<div class="note">One tool cuts all six sheets: the <b>8 mm end mill</b> (holes up to 8 mm are plunged with '
             'it). The <b>90° V-bit</b> only engraves the ring numbers at the very end of sheet 6. Two sets of the same '
             'programs: G-code <code>.nc</code> for the CNC-STEP Raptor X-SL at Pujades (KinetiC-NC control) and '
             '<code>.sbp</code> for a ShopBot, which needs a cutting area of at least 2500 × 1250.</div>'
             '<div class="note warn"><b>Test first:</b> cut sheets 5, 6 and 4 before sheets 1–3. They hold the cheeks, '
             'saddle plates, hubs and rim rings: dry-fit a stand block with a disc and its lock pin before the modules '
             'are cut.</div><h2>Per sheet</h2>' + tab + '</div>')
    page("cutting", "Cutting plan", "Six sheets, one end mill", left + right, "grid-template-columns: 1.4fr 1fr")


def p_cnc():
    tools = table(["Tool", "Programs", "Spindle", "Feed", "Plunge"], [
        ["T1: compression end mill Ø8, 2 flutes, cutting length 25 mm or more, stick-out 30 mm or more", "P1, P2",
         "18000 rpm", "3000 mm/min", "1000 mm/min"],
        ["V-bit 90° (P3 calls it T1 too)", "P3", "18000 rpm", "2000 mm/min", "600 mm/min"]], "small", nowrap=(1, 2, 3, 4))
    txt = ('<div class="col"><h2>Run order, per sheet</h2>' + steps([
        '<b>Measure the sheet</b> at the four corners and the middle. Sheets of 20.5–21.5 mm work: through cuts go to '
        'Z −22 and the tabs (3 mm on 21 mm) change by the difference. The rib notches (21.3) and the foot dados (84.5, '
        'four plates) are drawn for 21.0: on thicker sheets ease them by hand.',
        '<b>Origin.</b> The sheet against the stops. X0 Y0 at its lower left corner, Z0 on its top face. The cutter goes '
        'about 1 mm into the spoilboard, which stays on the machine. Hold the sheet still for P1 the way the lab staff do '
        '(clamps or weights at the edges): after P1 only the screws hold it.',
        '<b>P1, fixing holes</b> (end mill): 24–27 holes Ø8 through, 12 mm in from the edges and a few between the parts.',
        '<b>Screw the sheet down</b> through every P1 hole: 5 mm screws with a head of 12 mm or more (washer head, or '
        'pan head on a large M5 washer, DIN 9021 Ø15), at most 21 + spoilboard − 5 long (5 × 35 on a 19 mm spoilboard). They are reused from sheet to sheet. The cutter centre stays at least '
        '13 mm from every screw centre (closest: 16.2 mm).',
        '<b>P2</b> (end mill), in this order: holes Ø8, probe holes 5 deep, pockets 5 deep, inside profiles (no tabs), '
        'the cut-outs cleared through, the parts nested in the ring openings, the ring openings, the outside profiles '
        '(with tabs).',
        '<b>Sheet 6 only: P3.</b> Change to the 90° V-bit by hand: the file calls it T1 like the end mill, and its header '
        'says 6 mm. Set Z0 again on the top face. It engraves the ring numbers 0.5 deep while the parts still hang in '
        'their tabs.',
        '<b>Parts out.</b> First pencil each part\'s code on it (sheet plan, layer 00): A and B parts look alike. '
        'Clamp the part, cut the tabs (flush-cut saw or multi-tool) and trim the stubs flush: a router with a '
        'flush-trim bit whose bearing runs on the clean part of the edge, not on the stub, or a block plane; small '
        'parts: saw and sand. Disc rims: sand the stubs flush with the lobes.']) +
        '<div class="note warn"><b>Safety:</b> hearing, eye and dust protection, extraction on, hood closed. A sheet '
        'weighs about 45 kg: lift it with two people.</div>'
        '<div class="note"><b>First sheet: an air run.</b> Work offset Z +25 and feed override 25 %: watch one full '
        'pass, then set Z0 on the stock again.</div>' +
        '<h2>Tools and feeds</h2>' + tools +
        '<p class="small">Profiles in three passes of 7.33 mm; every move down into wood runs at the plunge feed. The '
        '30 mm stick-out clears the screw heads. The <code>.nc</code> files switch M7/M8 on and M9 off: ask what these '
        'do on the Raptor. <b>Feeds:</b> from the lab\'s tool library, set at the machine; these are starting values.</p>'
        '<h2>Tabs</h2>' + bullets([
            '3–8 per outside profile and ring opening, by the length of the contour: 3 mm of wood, 10 mm long at the '
            'cutter centre line (18 mm at the part edge), only on open, straight stretches.',
            'Inside cut-outs have no tabs. Where the waste would be wider than 1.5 mm (hand holds, channels, slots, '
            'pin holes, hub openings: %d in all), P2 clears it completely, innermost ring first.' % CLEARED])
        + '</div>')
    figs = vstack(
        fig("GUIDE_08_sheet06_after_cutting", "Sheet 6 as P1, P2 and P3 leave it, rebuilt from the G-code itself: every "
            "part still hangs in its tabs, the hub openings are cleared, the two tile pockets are 5 deep, the ring "
            "numbers are engraved, 24 screws hold the sheet down."),
        fig("GUIDE_09_tabs_close_up", "The lower left corner of sheet 6 with the waste hidden: each part stands on its "
            "tabs. Rim ring A has a splice plate and two clamp plates nested in its opening; they are cut free before "
            "the opening."))
    page("cnc", "On the CNC", "One sheet, step by step", figs + txt, "grid-template-columns: 1.3fr 1fr")


def p_module():
    tiles = table(["Tile k", "x", "y", "M1", "M2", "Station"], [
        [str(k), x, y, str(k), str(10 + k), str(20 + k)] for k, (x, y) in enumerate(
            [("−620", "−272"), ("0", "−272"), ("620", "−272"), ("620", "272"), ("0", "272"), ("−620", "272")])],
        "small narrow", num=(1, 2, 3, 4, 5))
    txt = ('<div class="col"><h2>For one module</h2>' + parts_box([
        ["1", "1", "Top layer 1400 × 700: pockets and probe holes on its top face (cut good face up)",
         "BT-M1, BT-M2, BT-ST"],
        ["2", "2", "Bottom halves 700 × 700, L and R", "BB-M1L/R, BB-M2L/R, BB-STL/R"],
        ["3", "12", "Fluted beech dowels 8 × 40", "H36"],
        ["4", "6", "Marker tiles 128 × 128 × 5", "<code>aruco_markers/</code>"],
        ["", "", "PVA wood glue D3, a roller, cauls and 16 clamps, weights", "H31"]]) +
        '<h2>Glue-up</h2>' + steps([
            'Dry run first, without glue: dowels in, top layer on. The holes are 8.0, plunged with the 8 mm end mill: a '
            'fluted dowel goes in tight, not forced.',
            'Lay the two bottom halves on a flat bench, edge to edge at x 0, and check the joint with a straight edge. The '
            'joint itself needs no glue.',
            'Tap the 12 dowels into the bottom halves with glue until 20 mm stand proud (a 20 mm block as gauge): '
            'centred, they end 1 mm inside both outer faces.',
            'Two people, quickly, every clamp and caul ready: roll slow-setting PVA thinly onto the bottom halves, 8 mm '
            'back from the channels and the holes; lower the top layer over the dowels from one end, pockets up, edges '
            'flush.',
            'Cauls across the module, clamped at the edges every 200 mm, weights in the middle; check that it is flat. '
            'Look into each channel through its slot and wipe out any glue with a thin stick. Once the glue has set, turn '
            'the module over, pare each channel clean along its whole length (16 mm chisel) and slide a slot plate to '
            'both ends.']) +
        '<h2>Marker tiles</h2>' + steps([
            'Module with pin hole A (Ø20) on your left: +X to the right, +Y away from you. Pencil each tile number k '
            'beside its pocket (table), and ID = first ID + k on the tile.',
            'Each tile face up into its pocket. The rounder corner (R13 on the tile, R12 in the pocket) lets it in one '
            'way only.',
            'Hold it with double-sided tape or a little glue, so a damaged tile can be replaced. A swapped tile breaks '
            'the registration: check the IDs in the first scan.'], start=6) + tiles +
        '<div class="note"><b>Agreed on 20.12.</b> Module M1 here differs from the LJ1 v1 files in three points: '
        'the bottom layer in two halves, the 12 dowel holes, and the probe holes P1–P3, Ø8 × 5 deep instead of Ø4. In '
        'a Ø8 hole the 90° touch spike stops 4.0 mm below the top face, not 2.0 (w = 4.0 in the definition); a 60° cone '
        'would bottom out and a Ø6 ball would not centre. A module cut from the LJ1 v1 files works the same in the '
        'system.</div></div>')
    figs = vstack(
        fig("GUIDE_01_module_glue_up", "The module pulled apart, numbers as in the parts list: the top layer with its "
            "pockets and probe holes, the bottom layer in two halves with the dowels standing in it, the six tiles above "
            "their pockets."),
        fig("GUIDE_02_marker_tile_pocket", "Tile 0 over its pocket, 5 deep. The rounder corner (R13 on the tile, R12 in "
            "the pocket; at the left here) lets the tile in one way only."))
    page("module", "Assembly 1", "Module: glue-up and marker tiles", figs + txt, "grid-template-columns: 1fr 1fr")


def p_stand():
    txt = ('<div class="col"><h2>For one disc stand</h2>' + parts_box([
        ["1", "1", "Foot 280 × 400 with a 5 mm dado on top", "SYS-SF"],
        ["2", "2", "Cheeks 520 × 264, relief pocket 5 deep on the inner face", "LJ2-SC"],
        ["3", "2", "Saddle plates 520 × 176 with the toothed seat", "LJ2-SS"],
        ["4", "2", "Webs 108 × 200", "LJ2-SW"],
        ["5", "2", "Beech pins 8 × 80, cut from the rod, ends chamfered", "H37"],
        ["6", "1", "Lock pin: hex bolt M12 × 120 plain shank, wing nut M12, 0.5 m cord", "H01–H03"],
        ["7", "4", "Hex bolts M10 × 70 on slot plates 40 × 18 × 4, large washers, star knobs M10", "H04–H06, H08"],
        ["", "8", "Screws 6 × 60, countersunk: 4 foot to block, 2 per web (not drawn)", "H18"],
        ["", "", "PVA wood glue D3, epoxy for the bolt heads, hard wax oil, paste wax", "H31, H39, H24, H25"]]) +
        '<h2>Build</h2>' + steps([
            '<b>Block, dry first:</b> cheek, saddle plate, saddle plate, cheek, the relief pockets of the cheeks facing '
            'in. Mark the order across the top edges.',
            'Tap the two pins into the first cheek until they sit 2 mm below its outer face (about 61 mm proud). They '
            'must slide in by hand or with light taps.',
            'Glue the faces only, not the holes. Lower saddle plate, saddle plate and cheek over the pins: they line up '
            'the two toothed seats exactly. Clamp, and wipe the glue out of the seat teeth and the lock holes before it '
            'sets.',
            'Block into the dado of the foot (84.5 wide: if the block is wider, pare the dado walls). Screw it from '
            'below: four 6 × 60 at y ±100 and ±185, two into each saddle plate. Pilots Ø4, 45 deep into the plate edges, '
            'through the Ø8 foot holes; countersink by hand.',
            'Webs between the outboard cheek and the foot: glue, and two 6 × 60 per web from below (clearance hole through '
            'the foot, countersink, pilot Ø4 into the web).',
            'By hand: a 3 × 45° chamfer on the cheek scallops (router, chamfer bit), R3 on the cheek tops. Hard wax oil, '
            'then paste wax, on the seat teeth.',
            '<b>Lock pin:</b> head outboard, through the lock holes Ø13 at z 81.5; the wing nut on its last turns of '
            'thread keeps it from falling out. Tie the cord to the head and to the stand, with the wing nut threaded on it so it cannot get '
            'lost.',
            '<b>T-slot bolts:</b> saw the slot plates 18 wide across the 40 × 4 bar, drill them Ø10.5, deburr: each '
            'must slide along a channel. Degrease and sand heads and plates; epoxy each M10 head to its plate (H39, '
            'gloves; let it cure) with two flats along the long edges, so it fits the 18.5 channel and cannot spin. '
            'Large washers and star knobs on the foot slots. A stand sits anywhere at |x| 163–457 on either half '
            'of a module.']) +
        '<p>Stands A and B are the same part, turned to face each other: webs and lock pin heads outboard.</p>' +
        CHANNEL_NOTE + '</div>')
    figs = vstack(
        fig("GUIDE_03_disc_stand", "The stand pulled apart, numbers as in the parts list: the four plates of the block "
            "spread out, the two pins drawn out along their axis, the foot with its dado. The screws are not drawn."),
        fig("LJ2_02_stand_A_outboard", "Stand A from outboard, assembled: the lobed disc at index 0 with its rim ring, "
            "the lock pin under the disc (hex head), the four hand slots in the hub."))
    page("stand", "Assembly 2", "Disc stand", figs + txt, "grid-template-columns: 0.78fr 1fr")


def p_disc():
    txt = ('<div class="col"><h2>For one disc</h2>' + parts_box([
        ["1", "1", "Hub Ø558 over the lobe tips: four hand slots, three screw circles, three T-nut holes, centre hole Ø8",
         "LJ2-DA or LJ2-DB"],
        ["2", "1", "Rim ring Ø558, open inside R226, numbers on its outer face", "LJ2-RA or LJ2-RB"],
        ["3", "6", "Fluted beech dowels 8 × 40", "H36"],
        ["", "3", "M12 bolts or straight Ø12 rods as glue-up pins (borrow the lock-pin bolts)", "H01"],
        ["", "3", "T-nuts M10 and hex bolts M10 × 80 (push bolts; not drawn)", "H13, H14"],
        ["", "6", "Structural screws 8 × 120 to the log end, reusable (not drawn)", "H12"],
        ["", "", "PVA wood glue D3, hard wax oil, paste wax", "H31, H24, H25"]]) +
        '<h2>Build</h2>' + steps([
            'Pair the parts by their pencilled codes: ring A on hub A, ring B on hub B. A and B are mirror images. '
            'Dry-fit first.',
            'Tap the six dowels with glue into the hub at R240 until about 20 mm stand proud of its outboard face: '
            'centred, they end 1 mm inside both outer faces.',
            'Glue the back of the ring (the face without numbers) and lay it on the outboard face of the hub, over the '
            'dowels. Push the three waxed pins through lock holes 120° apart while you clamp: all 24 '
            'lock holes Ø12.5 must line up.',
            'Clean the glue out of the lock holes before it sets; take the bolts out once it has.',
            '<b>T-nuts:</b> hammer the three T-nuts M10 into the holes at R60 from the log side. The push bolts bear on '
            'the log, so their reaction presses each flange into the hub: it cannot pull out.',
            'R3 on the rim and the hand slots. Hard wax oil, then paste wax, on the rim. Rub dark wax into the engraved '
            'numbers so they read from a distance.']) +
        '<h2>On the log</h2>' + bullets([
            'Both discs of a cartridge are mounted at LJ3, seated and pinned at index 0 (page @P:lj3@), so they are in '
            'phase. The hybrid\'s one disc is mounted in the cell (page @P:hybrid@).',
            'Six screws 8 × 120 on the largest screw circle with at least 30 mm of wood outside it; pilots Ø5, about '
            '100 deep, with a long bit.',
            'The push bolts bridge a gap of up to 15 mm between the disc and an end that is not square.']) + '</div>')
    left = ('<div class="col">' + vstack(
        fig("GUIDE_04_disc_glue_up", "Disc B pulled apart, seen from outboard, numbers as in the parts list: the rim ring "
            "with its numbers in front, the hub behind it (seen through the ring), the dowels between them.")) +
        '<h2>Check</h2>' + bullets([
            'Diameter over the lobe tips 558 ± 1, in two directions.',
            'The numbers 0–23 read from outboard; at index 0 the number 0 is at 12 o\'clock. Seen from outboard they '
            'rise counter-clockwise on disc A and clockwise on disc B.',
            'The disc drops into either seat under light hand pressure, and an M12 bolt passes through hub and ring in '
            'every lock hole.']) +
        '<div class="note warn"><b>Oily rags can self-ignite:</b> dry rags with hard wax oil flat outdoors, or keep '
        'them under water in a closed metal can.</div></div>')
    page("disc", "Assembly 3", "Lobed disc: hub and rim ring", left + txt, "grid-template-columns: 1.7fr 1fr")


def p_vsupport():
    txt = ('<div class="col"><h2>For one V-support</h2>' + parts_box([
        ["1", "1", "Foot 280 × 400 (the same part as under a stand)", "SYS-SF"],
        ["2", "4", "V-plates 400 × 185, 90° V", "SYS-VP"],
        ["3", "2", "Beech pins 8 × 80, cut from the rod", "H37"],
        ["4", "4", "Threaded rods M10, 240–250 long (four from a 1 m rod), each with 3 hex nuts, 3 washers and a "
         "star knob with through thread",
         "H07–H10"],
        ["", "4", "Screws 6 × 60, countersunk (not drawn)", "H18"],
        ["", "2", "Wedges (LJ1 part W, 200 long, 40 to 4; not drawn)", "LJ1-W"],
        ["", "", "PVA wood glue D3, hard wax oil", "H31, H24"]]) +
        '<p class="small">LJ1\'s eight wedges serve while its cradles are off. A second set, for V-supports in use '
        'at the same time as the cradles, is left out for now: cut it from offcuts if needed.</p>'
        '<h2>Build</h2>' + steps([
            '<b>V-block,</b> as the stand block: tap the two pins into the first V-plate (holes at y ±160, 110 above the '
            'lower edge) until they sit 2 mm below its outer face, glue the faces only, lower the other three plates '
            'over the pins. The V faces must line up. Clamp.',
            'Block into the dado of the foot (pare it if the block is wider than 84.5); screw it from below: four '
            '6 × 60, two into each middle plate (pilots Ø4, 45 deep; countersink by hand).',
            'R3 on the V flanks; hard wax oil.']) +
        '<h2>Set up and use</h2>' + steps([
            '<b>Channel nuts:</b> four M10 nuts, two in each channel of the half, go in from below before the module '
            'goes onto the table (page @P:setup@). A support sits at |x| 163–457 on either half, like a stand, or over '
            'the middle of a module (|x| ≤ 25: one nut in each of the four channels). Which fit: page @P:long@.',
            '<b>Rods:</b> mark each rod 29 mm from one end. Screw that end down into its nut until it stops on the table, '
            'then tighten a washer and the clamp nut on the module top, the rod held still by two nuts locked together on '
            'its top: the nut lifts up under the top layer and the mark meets the module top. At LJ3 hold the nut up from '
            'below.',
            '<b>Foot, before any log:</b> height nuts at lift 283 − 1.41 r (r = log radius at the support; a rule from '
            'the module top), washers on, the foot over the rods, washers and star knobs on top. With a log in the V '
            'the foot can neither go on nor come off: it stays on its rods while cartridges come and go.',
            '<b>Height:</b> with the log in, turn it once through its indices. Where the bark comes lowest over the V, '
            'set the V about 6 mm below it (a 6 mm hardboard strip as feeler): knobs loose, height nuts up (one turn '
            '1.5 mm; a thin 17 mm spanner), knobs tight.',
            '<b>Wedges, at each index:</b> one down each flank, thin end first, snug. Never drive one: it must not lift '
            'the log. A gap over 40 mm across a flank stays open. Wedges out before every turn, back in after it.',
            '<b>Log out:</b> wedges out. The V is 6 mm below the bark, so the cartridge lifts out of it; the support '
            'stays as it is. Reset the height nuts for the next log before its cartridge comes in.'], start=4) +
        '<p class="small">Lift: the height of the foot\'s underside above the module top. The V apex sits 51 mm higher '
        '(71–223 above the module top): lift 289 − 1.41 r touches a round log of radius r, 283 − 1.41 r leaves 6 mm. '
        'A support serves logs of r 78–186; thinner ones down to about r 45 are held by the wedges alone.</p></div>')
    figs = vstack(
        fig("GUIDE_05_V_support", "The V-support pulled apart above its module, numbers as in the parts list: the four "
            "V-plates spread out with the two pins drawn out, the foot on its four M10 rods, the star knobs lifted."),
        fig("SYS_05_V_support_section", "Section through a V-support of the long log, seen from −X. The log hangs "
            "between the discs; the V is set 6 mm below the lowest bark over a full turn. A wedge fills the left flank "
            "gap; the right one, 70 mm, stays open. Red: height nuts; black: star knobs."))
    page("vsupport", "Assembly 4", "V-support", figs + txt, "grid-template-columns: 0.9fr 1fr")


def p_frame_splice():
    txt = ('<div class="col"><h2>Station rib frame (LJ3)</h2>' + parts_box([
        ["1", "1", "Station module, glued as on page @P:module@ (markers 20–25)", "BT-ST, BB-STL/R"],
        ["2", "2", "Long ribs 1380 × 120, notched from the top at x ±200, ±600", "LJ3-RL"],
        ["3", "4", "Cross ribs 680 × 120, notched from below at y ±280", "LJ3-RC"],
        ["", "4", "Screws 6 × 80, countersunk: module to the long ribs", "H38"],
        ["", "2", "Workshop trestles, 400 kg together or more, and clamps to hold the frame on them", "–"]]) +
        '<p>The notches are 21.3 wide: they fit sheets up to about 21.2. On a thicker sheet ease them with a chisel '
        'first.</p>'
        '<h3>Build</h3>' + steps([
            'Slide the cross ribs down onto the long ribs. The half-laps hold them square; the dog-bones in the notch '
            'corners let them seat fully.',
            'Frame on the two trestles; clamp the ribs to the trestle beams. The trestles must stand firm: chock or '
            'brace them if they rock.',
            'Station module on top, centred (10 mm over the rib ends all round). Four countersunk 6 × 80 from the top into '
            'the long-rib edges at x ±300, y ±280: clearance holes Ø6.5 through the module, pilots Ø4 into the ribs. The '
            'clamp holes and pin holes stay unused.']) +
        '<div class="note warn"><b>No cutting on LJ3.</b> It is for mounting the discs and scanning only.</div>'
        '<h2>Splice plate: two modules end to end</h2>' + parts_box([
            ["1", "1", "Splice plate 160 × 300", "SYS-SP"],
            ["2", "8", "Screws 6 × 40, countersunk", "H19"]]) +
        '<h3>Build</h3>' + steps([
            'Module 2 at +1400, end to end with module 1.',
            'Line up the T-slots of both modules with a straight edge.',
            'Countersink the eight holes and screw the plate on top across the joint (pilots Ø4, 20 deep).']) +
        '<p class="small">The plate stays clear of pin B of module 1, pin A of module 2 and the tiles. It covers the two '
        'inner hand holds, which are not needed while the modules are joined. With two modules the optional posts go '
        'only at the two outer ends.</p></div>')
    figs = vstack(
        fig("GUIDE_06_station_rib_frame", "The station pulled apart, numbers as in the parts list: the station module "
            "above the two long ribs (notched from the top) and the four cross ribs (notched from below). Trestles not "
            "shown."),
        fig("GUIDE_07_splice_plate", "Two modules end to end; the splice plate lifted above the joint."))
    page("frame", "Assembly 5", "Station frame and splice plate", figs + txt, "grid-template-columns: 1fr 1fr")


def p_setup():
    per = table(["No.", "Insert in that half", "In each of the two channels of the half"], [
        ['<span class="bn">1</span>', "Disc stand; LJ1 V-cradle", "2 hex bolts M10 × 70, each epoxied to a slot plate"],
        ['<span class="bn">2</span>', "V-support", "2 hex nuts M10; the rods come from above later"],
        ["–", "Hybrid cradle on risers", "2 threaded rods M10 with thread-locked nuts"]], "small parts", nowrap=(0,))
    plan = table(["Setup", "Left half (x < 0)", "Right half (x > 0)"], [
        ["<b>LJ2, LJ3</b>", "Stand A", "Stand B"],
        ["<b>LJ2H</b>", "Stand A; the V-support for mounting", "The cradle on its risers"],
        ["<b>Two modules</b>", "Module 1: stand A. Module 2: a V-support", "Module 1: a V-support. Module 2: stand B"]],
        "small", nowrap=(0,)) + (
        '<p class="small">V-supports on one module: one over the middle for L 518–843 (one nut in each of the four '
        'channels), or one in each half, inboard of the stands, for L 844–872. On two modules: page @P:long@.</p>')
    left = ('<div class="col">' + vstack(
        fig("GUIDE_10_channels_from_below", "The module from below, the channel parts pulled out a little: on the left "
            "half the four bolts on slot plates of a stand (1), on the right half the four nuts for the rods of a "
            "V-support (2). Each half has its own two channels at y ±150, closed at both ends.")) +
        '<h2>What goes into the channels</h2>' + per +
        '<p class="small">LJ1: as its own README. Parts not in use can wait at a channel end.</p>'
        '<div class="note warn"><b>Lifting a module:</b> two people, at the hand holds, inserts off. Never lift it by a '
        'stand or a V-support.</div></div>')
    right = ('<div class="col"><h2>Setting up a module</h2>' + steps([
        '<b>Plan:</b> list the inserts per half for the setups you will use. A part slides along x in its channel but '
        'cannot pass another part or move to the other half: load the parts in the order along x that the setup needs.',
        '<b>Load from below:</b> the module top face down on two trestles (two people, 27 kg). Bolts: slot plate in the '
        'channel, shank through the slot. Nuts: in the channel under the slot. A paper strip along each channel, taped '
        'down on both sides: nothing falls out, and the parts lie on paper, not on tape, so they still slide. The '
        'strips stay under the module.',
        '<b>Onto the table:</b> turn the module over and lower it over pins A and B (A Ø20 at x −600, B in the slot at '
        'x 600). Fix it with four bolts or clamps through the clamp holes Ø13; the pattern depends on the robot table, '
        'which is still open.',
        '<b>Inserts:</b> stands onto their bolts, at their x positions (tape from the module centre), knobs tight. '
        'V-support rods into their nuts (page @P:vsupport@).',
        '<b>V-supports before the log:</b> each foot goes onto its rods before a log or a cartridge is in, set for that '
        'log (page @P:vsupport@). It stays there while cartridges come and go: with the wedges out the V is 6 mm below '
        'the bark.',
        '<b>At LJ3</b> the module lies on the rib frame: between the cross ribs the channels are open from below, so '
        'parts can be added there, and a part slides over a rib (the ribs at x ±200 cross the channels). Hold a channel '
        'nut up from below while its rod finds it.']) + '<h2>Which insert on which half</h2>' + plan + '</div>')
    page("setup", "Set-up", "Setting up: channel parts, module, inserts", left + right, "grid-template-columns: 2fr 1fr", "roomy")


def p_turning():
    txt = ('<div class="col"><h2>How it works</h2>' + bullets([
        'Each log end is screwed to a lobed disc: 24 round lobes on its rim (tips R279, roots R271). Two discs and the log '
        'are the cartridge.',
        'Each disc drops into a stand. The toothed seat is the disc\'s own rim plus 0.5 mm over ±30°: five lobes sit in it. '
        'The axis runs at y 0, z 340 above the module top.',
        'Every lobe has a lock hole at R258. The lock pin goes through cheek, the lobe at 6 o\'clock and cheek, in both '
        'stands. The teeth find the position; the pins keep the disc from lifting or turning under cutting loads.',
        'At each step the disc rides 8.5 mm up over the teeth and drops into the next position: each step can be felt '
        'and heard. Let it down gently.']) +
        '<h2>Turning procedure</h2>' + steps([
            'Robot stopped and locked out (as the cell\'s rules say: an emergency stop is not a lockout) while anyone '
            'turns a log by hand. Wing nuts off; wedges out of the V-supports, if any. Pull lock pin B, then lock pin A.',
            'Turn by hand at the hand slots, one step at a time, and count. Two people: one at each disc, turning '
            'together.',
            'At the planned index: lock pin A in, then lock pin B, wing nuts on, wedges back in. Finish every turn in the '
            'same direction.',
            'Both discs show the same number at 12 o\'clock, the planned one. Before cutting, the touch spike touches one '
            'witness point.']) +
        '<h2>Who turns</h2>' + table(["Log (+ 8.2 kg discs)", "At the rim, one person", "Two people, one at each disc"], [
            ["25 kg", "115–195 N", "55–100 N each"], ["60 kg", "235–400 N", "115–200 N each"],
            ["145 kg", "525–905 N", "265–450 N each"]], "small") +
        '<p class="small">Hand calculation with friction μ 0.25 (A). Up to about 25 kg one person, up to about 60 kg two. '
        'Heavier logs: more people lift the log a little at both discs and turn it together, about one person per 25 kg '
        '(A). At the hand slots the forces are about 1.4 times those at the rim.</p>'
        '<div class="note warn" style="margin-bottom: 4mm">Never leave a log with both lock pins out and nobody at the discs.</div>' +
        hrow(fig("LJ2_07_toothed_seat", "The toothed seat in the two saddle plates; outboard cheek and webs left out, "
                 "cartridge lifted 60 mm.", crop=(500, 430, 1300, 960)),
             fig("LJ2_03_index2_pin_pulled", "Turned to index 2 (30°): the number 2 at 12 o'clock, the lock pin "
                 "pulled.")) + '</div>')
    figs = vstack(
        fig("LJ2_01_dock_perspective", "LJ2 on the robot table (grey placeholder): stand A (front left) at x −455, "
            "stand B at x 447, 860 mm of log between the discs."),
        fig("LJ2_04_end_view_lobes_swing", "End view. Red: the largest swing radius between the stands, 310 mm. Dark: "
            "the sample log, 167 mm."))
    page("turning", "How it works 1", "Turning and indexing (LJ2)", figs + txt, "grid-template-columns: 1.15fr 1fr")


def p_lj3():
    txt = ('<div class="col"><p>LJ3 is one station module: it takes logs up to 872 mm between the discs. Longer logs '
           'need a second station module or mounting at LJ2: still open (page @P:before@).</p>'
           '<h2>Mounting a log</h2>' + steps([
        'Cross-cut both ends roughly square (gap under 15 mm); the log is 260 mm longer than the part. End radius over '
        '175 mm: the hand slots are covered (turn at the rim). Over 220 mm: the end does not fit between the cheeks.',
        'Set the stands to the log length. Both discs in their seats, pinned at index 0: <b>mount discs only this way</b>, '
        'so both are in phase and the lock pins fit at every index.',
        'Mark the centre of each end (largest inscribed circle, hardboard template) and drill it Ø12, about 30 deep.',
        'V-support feet on their rods first, at lift 289 − 1.41 r, where the V touches the log (r = log radius at the '
        'support): two fit from L 844, one over the module middle from L 518; a shorter log rests on stacked offcuts. '
        'Lay the log on them and roll it so that any bow points up or down. A 60 mm piece of the 8 mm beech rod (H37) '
        'goes through the centre hole of each disc into the end hole: adjust the height nuts until both pins enter. An '
        'end that stays more than a few mm off: trim it or choose another log.',
        'Push the log against disc A, then slide stand B up until disc B touches the other end; tighten its knobs.',
        'Set the push bolts where there is a gap. Drive six screws 8 × 120 per disc from outboard, through the cheek '
        'opening: pilots Ø5, about 100 deep, with a long bit. The centring pins stay in.',
        'Fix three witness points (cup washers, screws 4 × 30) on the log. Lower each V-support 6 mm (four turns of '
        'each height nut): the log hangs from the discs for the scan, and the cartridge later lifts out of the V.']) +
        '<p><span class="k">Scanning:</span> a phone orbit at two heights, or three partial scans at index 0, 8 and 16. '
        'Register each to the module markers, turn it back by its index and merge. The lowered V-supports hide part '
        'of the underside at each index, not at all three.</p>'
        '<h2>Transfer to LJ2</h2>' + bullets([
            'Up to 50 kg: two people. Heavier: a hoist with two round slings (250 kg or more each), choked around the log '
            'about 150 mm inboard of each disc.',
            '<b>Before lifting:</b> back to index 0, wing nuts off, pull lock pin B, then A.',
            'At LJ2: any V-supports on their rods first, set for this log (page @P:vsupport@). Stand A at its x position (tape from '
            'the module centre: there is no engraved scale), stand B\'s knobs loose. Disc A into stand A, then disc B into '
            'stand B. Lock pins in at index 0, wing nuts on.',
            'Push the cartridge toward stand A. Slide stand B up until it just touches disc B, back it off 0.5 mm, '
            'tighten. Then set the height and the wedges of each V-support (page @P:vsupport@).',
            'Park a cartridge on two notched blocks, never on the disc rims alone.']) +
        '</div>')
    figs = vstack(
        fig("LJ3_01_scan_dock", "LJ3: the station module on its rib frame on two trestles (blue placeholders). Stands "
            "and discs are the LJ2 parts; markers 20–25. V-supports (lowered under the log) not shown."),
        hrow(fig("LJ3_02_mounting_on_supports", "Mounting: the log on two V-supports while the discs, seated and pinned "
                 "at index 0, are screwed to its ends."),
             fig("LJ3_03_cartridge_lifted", "The cartridge, log and two discs, lifted out of the stands: it moves as one "
                 "unit to LJ2.")))
    page("lj3", "How it works 2", "Mounting and scanning at LJ3, transfer to LJ2", figs + txt,
         "grid-template-columns: 1.15fr 1fr", "roomy")


def p_long():
    lengths = table(["Modules", "Possible lengths between the discs (mm)"], [
        ["One", "238–252 or 284–872"], ["Two", "238–252, 284–1032, 1064–1652 or 1684–2272"],
        ["Three", "238–252, 284–1032, 1064–1652, 1684–2432, 2464–3052 or 3084–3672"]], "small")
    vfit = table(["Modules", "V-supports that fit between the stands"], [
        ["One", "none under L 518; one, over the middle of the module, for 518–843; two for 844–872"],
        ["Two", "one for 873–1003; two or more from 1004"]], "small")
    c1 = ('<div class="col"><h2>Two modules</h2>' + bullets([
        'Module 2 at +1400, joined by the splice plate (page @P:frame@). Stand A on module 1, stand B on module 2.',
        'A stand or a V-support sits anywhere at |x| 163–457 on either half of a module; a V-support also fits over '
        'the middle of a module (|x| ≤ 25).',
        'V-supports near the third points, where the rods find the T-slots (page @P:vsupport@).']) + lengths +
        '<p class="small">The 32 mm gaps in the lengths come from the step between two module halves: trim the log to '
        'fit.</p></div>')
    c2 = ('<div class="col"><h2>Why the V-supports</h2>' + bullets([
        'Between the discs the log hangs free and sags. Turning flips the sag: a scan at index 0 and a cut at index 12 '
        'can differ by twice the sag.',
        'Short logs on one module need no support. Long or thin logs need one, and so do side loads from the cutter, '
        'vibration and every severing cut.',
        'The bark is not round, so one height cannot serve all 24 indices: the sample long log needs two settings per '
        'support per full turn.']) + '<h2>How many fit</h2>' + vfit + '</div>')
    c3 = ('<div class="col"><h2>Weights and saw limits</h2>' + bullets([
        'The sample log (2.2 m, mean radius about 130 mm) weighs about 110 kg (A): too heavy to turn by hand; how is '
        'still open (page @P:before@).',
        'Logs over 145 kg need a check first (seat, turning, hoist). A green log Ø350 × 2.3 m weighs about 200 kg (A).',
        'Deep or severing cuts only with a V-support and its wedges beside the cut. The chainsaw stays simulation-only '
        'until a test on a scrap log.']) + '</div>')
    top = ('<div class="stack" style="grid-column: 1 / -1">' +
           fig("SYS_04_two_modules_long_log", "Two modules end to end, 2.2 m of log between the discs: stand A on module "
               "1, stand B on module 2, two V-supports at the third points, the splice plate across the joint.") +
           '</div>')
    page("long", "How it works 3", "Long logs on two modules", top + c1 + c2 + c3,
         "grid-template-columns: 1fr 1fr 1fr; grid-template-rows: minmax(0, 1fr) auto")


def p_hybrid():
    txt = ('<div class="col"><h2>How it works</h2><p>One end turns and indexes as in LJ2; the other end lies in LJ1\'s V-cradle under a strap. '
           'One stand and one disc instead of two, and end B needs no square cut.</p>' + bullets([
               '<b>End A:</b> stand A, disc A, lock pin and index exactly as in LJ2.',
               '<b>End B:</b> LJ1\'s right cradle on a stack of 21 mm risers and a shim, so that the section in the V sits '
               'on the turning axis. M10 threaded rods (length = risers + shim + cradle foot + 61) with thread-locked '
               'nuts in the channels replace the cradle\'s foot bolts.',
               '<b>Height:</b> risers + shim = 269 − 1.41 r for a log of radius r at the cradle; the shims (1.5, 3, 6, '
               '12 mm) give 1.5 mm steps.',
               '<b>Distance:</b> at least 800 mm from disc A to the cradle: stand A at x −455, the cradle at x 345–405 '
               '(800–860 mm).']) +
           '<h2>Mounting</h2>' + steps([
               'Measure the girth at the cradle (r = girth / 2π); stack risers and shim. The rods with their locked nuts '
               'go into the channels from below (page @P:setup@): cut them for the highest stack of the batch; LJ1\'s '
               'knobs have through threads. Stand A on one half, the cradle on the other, cradle knobs loose.',
               'Disc A in its seat, pinned at index 0.',
               'Log in the V, end A on a V-support inboard of stand A (its foot on the rods before the log). Set the V so '
               'the end centre meets the centre hole of disc A. The log top at the cradle stands 340 + r above the module top (±2 mm).',
               'Drive the six screws, with the push bolts where there is a gap.',
               'Push the log toward stand A. Tighten the cradle knobs, ratchet the strap; lower the V-support 6 mm (it '
               'stays on its rods). Fix three witness points and scan.']) +
           '<h2>Turning</h2>' + steps([
               'Robot locked out. Slacken the strap only as far as the log needs to turn, cradle knobs a turn loose; wing '
               'nut off, pull the lock pin. Logs over about 60 kg: more people lift and turn (page @P:turning@).',
               'Turn by hand at disc A while a second person holds the log at the V end.',
               'Push toward stand A, lock pin in, wing nut on, knobs and strap tight.'], start=6) +
           '<div class="note warn"><b>Measure again after every turn</b> (three witness points or a scan): the cradle '
           'slides across with the log, so the V end is not an exact bearing.</div></div>')
    figs = vstack(
        fig("HYB_01_disc_and_V_cradle", "The hybrid on one module: stand A with its disc at x −455 turns end A; end B "
            "lies in LJ1's V-cradle at x 400 on four risers and a shim, under a ratchet strap."),
        fig("HYB_02_V_end_risers_strap", "The V end: LJ1's cradle, unchanged, on its riser stack; star knobs clamp it on "
            "four M10 rods that run down to nuts in the channels."))
    page("hybrid", "How it works 4", "Hybrid LJ2H: one disc, one V-cradle", figs + txt, "grid-template-columns: 1.6fr 1fr")


def p_markers():
    ids = table(["Module", "Tiles on the module", "Optional posts"], [
        ["Robot cell, module 1 (= LJ1)", "0–5", "6–9"], ["Robot cell, module 2", "10–15", "16–19"],
        ["Station (LJ3)", "20–25", "26–29"]], "small")
    c1 = ('<div class="col"><h2>Markers</h2>' + bullets([
        'ArUco DICT_4X4_50, 96 mm squares on 128 mm printed tiles in 5 mm pockets. All tiles face +Z; a stand never '
        'covers a tile, wherever it sits.']) + ids +
        '<p class="small">Optional posts: only if a scan shows a scale or tilt error. Four posts are cut; their tiles are '
        'swapped per module (IDs 6–9, 16–19 or 26–29). They stand on the table against the module end faces; nothing of '
        'them sits on the module top.</p>'
        '<h2>Keep-outs for the tool</h2>' + bullets([
            '130 mm next to each disc: it holds the screws in the log ends, so the log is 260 mm longer than the part.',
            'The V-blocks and their wedges; in the hybrid the cradle and the strap (x ±71 around the cradle).']) + '</div>')
    c2 = ('<div class="col"><h2>Registration</h2>' + steps([
        '<b>Dock frame:</b> probe P1 (−520, −330), P2 (520, −330) and P3 (−520, 330) with the 90° touch spike, as on '
        'LJ1. The probe holes are Ø8 × 5 here: the spike tip stops 4.0 mm below the top face (LJ1 v1: Ø4, 2.0 mm). '
        'Check 1040 ± 1 and 660 ± 1. With two modules the jig frame stays on module 1.',
        '<b>Scan:</b> best fit on the module markers under 1 mm RMS. Disc over the tips 558 ± 1, vertical and '
        'horizontal. Merged partial scans: overlap mismatch under 1.5 mm median.',
        '<b>Before each job</b> the spike touches one witness point. Up to 2 mm: go. 2–4 mm: touch all three and apply '
        'a rigid correction. More: scan again.',
        '<b>Once per dock:</b> touch a witness point on a test log at 0°, 90°, 180° and 270°, fit the circle, store '
        'the measured axis.']) + '</div>')
    c3 = ('<div class="col"><h2>Index transform</h2>'
          '<p>Turning axis through a = (0, 0, 340), along +X. Index k turns the cartridge by θ = k × 15° about it.</p>'
          '<p>A log point p at index k, in the jig frame:</p><div class="formula">p<sub>J</sub> = Rx(θ) · (p − a) + a</div>'
          '<p>A scan taken at index k, back to the log frame:</p><div class="formula">p = Rx(−θ) · (p<sub>scan</sub> − a) + a</div>'
          '<p class="small">Rx(θ) is the rotation about +X by θ. At index 0 the log frame is the jig frame.</p></div>')
    top = ('<div class="stack" style="grid-column: 1 / -1">' + hrow(
        fig("LJ2_06_empty_dock_frame", "The jig frame (X red, Y green, Z blue, origin at the top centre of the module) "
            "and the turning axis, shown as a grey rod at z 340."),
        fig("LJ2_05_top_view", "Top view: in red the 130 mm keep-out next to each disc."),
        fig("SYS_03_removable_marker_post", "Optional marker posts against the module end faces; one slid off its two "
            "dowels.")) + '</div>')
    page("markers", "How it works 5", "Markers, registration and keep-outs", top + c1 + c2 + c3,
         "grid-template-columns: 1fr 1fr 1fr; grid-template-rows: 72mm minmax(0, 1fr)", "big")


def fmt(v):
    return "–" if not v else ("%g" % round(v, 2))


def p_hardware():
    units = {"pcs": "pieces"}
    rows = []
    for iid, item, spec, use, need, unit in HW:
        spec = re.sub(r"(?<=\w) x (?=\d)", " × ", spec)
        rows.append([iid, "<b>%s</b>, %s" % (esc(item), esc(spec)) if spec else "<b>%s</b>" % esc(item),
                     esc(re.sub(r"(?<=\w) x (?=\d)", " × ", use))]
                    + [fmt(v) for v in need] + [fmt(sum(need)), esc(units.get(unit, unit))])
    head = ["ID", "Item", "Used for", "LJ1", "S1", "S2", "S3", "Shared", "Total", "Unit"]
    num = (3, 4, 5, 6, 7, 8)
    half = (len(rows) + 1) // 2
    t1 = table(head, rows[:half], "small hw", num=num, nowrap=(0,))
    t2 = table(head, rows[half:], "small hw", num=num, nowrap=(0,))
    fab = table(["Fabrication", "Qty"], [
        ["Birch plywood %d mm, %d × %d" % (NEST["thickness"], *NEST["sheet"]), "%d sheets" % len(sheets)],
        ["Compression end mill Ø8, 2 flutes, cutting length 25 mm or more (H32; a spare is wise)", "1"],
        ["V-bit 90° (H33)", "1"],
        ["Fixing screws 5 mm, head 12 mm or more (washer head, or pan head on a DIN 9021 washer), at most 21 + spoilboard − 5 "
         "long (H34): reused from sheet to sheet, %d holes "
         "in all, %d at most on one sheet" % (n_screws, max_screws), "%d" % (max_screws + 3)]], "small", num=(1,),
        nowrap=(1,))
    page("hardware", "Shopping list", "Hardware per build stage",
         '<div class="col">' + t1 + fab + '</div><div class="col">' + t2 +
         '<p class="small">Shops, packs and prices: <code>hardware_list.xlsx</code> (links found 20.12.2026; check spec, '
         'pack and price before ordering). LJ1 = the first jig; S1 robot cell; S2 station; S3 long logs; shared = '
         'consumables. H17 (steel dowels) gave way to H37; H32–H34 are the cutters and fixing screws above. H26–H29 '
         'are LJ1\'s own parts: the locating pins in the robot table and the M16 tie rods of its cradles.</p></div>',
         "grid-template-columns: 1fr 1fr", "roomy")


def p_before():
    c1 = ('<div class="col"><h2>Status</h2>' + bullets([
        'Ready to cut: nothing has been cut, built or tested yet. Loads are hand calculations; values marked (A) are '
        'assumptions.',
        'The 26 machine files (13 <code>.nc</code>, 13 <code>.sbp</code>) passed an independent check '
        '(<code>_build/check_cnc.py</code>): words, spindle, feeds, plunges, safe height, depth, no cut into a part, '
        'holes, pockets, freed and cleared cut-outs, tabs, screw clearance, order and the V-bit paths; each '
        '<code>.sbp</code> makes the same moves as its <code>.nc</code>. Deliberately broken copies were all caught.',
        'Not checked: the controls themselves (KinetiC-NC, ShopBot), the acceleration of the machines, real cutting '
        'forces. The feeds are starting values.']) +
        '<h2>Checklist: before the first cut</h2>' + steps([
            'Robot table surveyed before any module is cut: its size, where pins A and B go (1200 apart), and the bolt or '
            'clamp pattern for four fixings per module.',
            'Plywood measured at four corners and the middle: 20.5–21.5 mm. Over 21.1: pare the foot dados; over 21.2: '
            'also ease the rib notches.',
            'Spoilboard thickness known; fixing screws at most 21 + spoilboard − 5 long.',
            'Feeds from the lab\'s tool library, the compression end mill, and what M7/M8 do on the Raptor checked with '
            'the lab staff; on a ShopBot, a cutting area of at least 2500 × 1250. An air run on the first sheet.',
            'A few Ø8 holes plunged in an offcut: a fluted dowel 8 × 40 goes in tight, not forced; a piece of the beech '
            'rod slides in by hand or with light taps. A T-nut M10 driven into a Ø12 hole (as in the hub) holds.']) +
          '<h2>Workshop tools</h2>' + bullets([
              '<b>Gluing:</b> 16 clamps (opening 100 mm or more), cauls, a roller; gloves for the epoxy.',
              '<b>Drilling:</b> bits Ø4, Ø5 × 150, Ø6.5, Ø8 and Ø12, a countersink, Torx bits.',
              '<b>Shaping:</b> a router with chamfer, round-over (R3) and flush-trim bits; a flush-cut saw, a block '
              'plane, a 16 mm chisel.',
              '<b>Fitting:</b> a hammer, a rubber mallet, spanners 17 (one thin) and 19, a tape measure, a straight '
              'edge, a hardboard template.',
              '<b>Slot plates:</b> a hacksaw, a file, a vice, a metal drill Ø10.5.',
              '<b>Logs:</b> lifting straps and enough people for heavy logs; two notched blocks to park a cartridge.']) +
          '</div>')
    c2 = ('<div class="col"><h2>Test first</h2>'
          '<p>Cut sheets 5, 6 and 4 first. Glue a stand block and dry-fit a disc and its lock pin: the disc seats under '
          'light hand pressure and the pin slides through. Then sheets 1–3; try the block in a foot dado as soon as '
          'sheet 2 or 3 is cut: it goes in by hand. Build one module, one stand, one disc and '
          'one V-support and set them up as the hybrid with LJ1\'s cradle: turning force, lift, wear, pin fit, V-support '
          'and wedges. Then the second stand and disc, then cuts on a scrap log.</p>' +
          fig("HYB_01_disc_and_V_cradle", "The test setup: the hybrid on one module, one stand and one disc at end A, "
              "LJ1's V-cradle on risers at end B.", "grow") +
          '<h2>Risks to watch</h2>' + table(["Risk", "Response"], [
              ["Turning force higher than estimated", "Test one disc and stand first; oil and wax; two people; limit the "
               "weight"],
              ["Lobe and tooth wear, crushed edges", "Hard wax oil; spare discs; measure the axis again after the workshop"],
              ["Cutter meets a screw", "Keep-out marked on the log and as a red volume in the master"],
              ["Wrong index", "Engraved numbers; both discs must read the same; touch before each job"],
              ["Hybrid: the V end shifts when the log turns", "Measure after every turn; cradle on a round, knot-free "
               "section"]], "small") + '</div>')
    c3 = ('<div class="col"><h2>Open questions</h2><div class="qbox"><ol class="q">%s</ol></div>' % "".join(
        "<li>%s</li>" % q for q in [
            'Robot table: do one or two modules fit, and does the robot reach along 2.8 m?',
            'Which log lengths and weights are planned: how many over 2.3 m, over 60 kg, over 145 kg?',
            'LJ3 takes logs up to 872 mm between the discs. Longer logs: a second station module (markers 30–35 are '
            'reserved; not nested) on a longer rib frame, or mount and scan at LJ2 with the robot locked out?',
            'ShopBot: which model? The sheets need a cutting area of at least 2500 × 1250; a PRSalpha 96-48 cuts about '
            '2413 × 1194.',
            'Is there a hoist at the cell and at the scan area?',
            'Which chainsaw, and are deep or severing cuts planned?',
            'How many logs are in process at once (disc pairs)?',
            'Lock pin: the plain M12 bolt (up to ±0.23°) or a shoulder screw ISO 7379 Ø12 in Ø12.2 holes reamed through '
            'the glued stand (about ±0.05°)?',
            'Hybrid or LJ2 as the standard setup in the cell?',
            'Raptor X-SL: what do M7 and M8 switch? Spoilboard thickness, for the screw length?']) +
        '<h2>Answered 20.12.</h2>' + bullets([
            'Module M1: two bottom halves, dowel holes and Ø8 probe holes, as drawn.',
            'Robot table hole pattern: later; pins and clamp holes as drawn.',
            'Logs over about 60 kg: more people lift and turn them.',
            'Second set of wedges: left out for now.',
            'Machines: ShopBot files as well; feeds set at the machine or from the lab\'s tool library; the spoilboard '
            'stays on the machine, the sheet is held by the P1 screws.']) + '</div>')
    page("before", "Checks", "Before the first cut", c1 + c2 + c3, "grid-template-columns: 1fr 1fr 1fr", "roomy")


def p_cover(toc):
    left = ('<div class="col" style="justify-content: space-between">'
            '<div><img src="iaac_logo.svg" alt="IAAC" style="height: 11mm; margin-bottom: 14mm">'
            '<div class="kicker">MAA01 Digital Woodcraft</div>'
            '<h1>Log jig system</h1><div class="sub">Fabrication and assembly guide</div>'
            '<p style="font-size: 11pt; margin-bottom: 4mm">One base module and several inserts: machining all around a log '
            'in 15° steps, straight logs from about 0.25 to 2.25 m between the discs on two modules, and a scan station '
            'outside the robot cell.</p>'
            '<p style="font-size: 11pt">21 mm birch plywood cut on the CNC, and bought standard hardware: no bearings, no '
            'turned or welded parts.</p></div>'
            '<div>' + table(["Contents", ""], toc, "toc", num=(1,)) +
            '<div class="note" style="margin-top: 5mm">Status %s: <b>ready to cut.</b> The machine files (Raptor X-SL and ShopBot) are checked by script; '
            'nothing has been cut, built or tested yet. Values marked (A) are assumptions.</div></div></div>' % STATUS)
    right = vstack(cls="mid", *[fig("SYS_00_overview", "The same module three times. Front left: LJ1's V-cradles. Front right: LJ2, "
                       "the lobed disc dock in the robot cell. Back: LJ3, the scan and mounting station on trestles "
                       "(blue: placeholders).")])
    return ("cover", "", "", left + right, "", "cover")


# ---- build --------------------------------------------------------------------------------------------------------
for f in (p_system, p_workflow, p_files, p_cutting, p_cnc, p_module, p_stand, p_disc, p_vsupport, p_frame_splice,
          p_setup, p_turning, p_lj3, p_long, p_hybrid, p_markers, p_hardware, p_before):
    f()
toc = [[t, str(k + 2)] for k, (_, _, t, _, _, _) in enumerate(PAGES)]
PAGES.insert(0, p_cover(toc))
REFS = {p[0]: str(k + 1) for k, p in enumerate(PAGES)}
doc = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Log jig system: fabrication and assembly '
       'guide</title><style>%s</style><script>%s</script></head><body>%s</body></html>'
       % (CSS, PAGE_JS, "".join(render_page(k + 1, *p) for k, p in enumerate(PAGES))))
doc = re.sub(r"@P:(\w+)@", lambda m: REFS[m.group(1)], doc)
assert "@P:" not in doc and "@F@" not in doc
for ref in re.findall(r'src="img/([^"]+)\.jpg"', doc):
    assert ref in USED and os.path.exists(os.path.join(IMAGES, USED[ref][0] + ".png")), ref

tmp = tempfile.mkdtemp(prefix="lj_guide_")
try:
    os.makedirs(os.path.join(tmp, "img"))
    for key, (name, crop) in sorted(USED.items()):
        im = Image.open(os.path.join(IMAGES, name + ".png")).convert("RGB")
        (im.crop(crop) if crop else im).save(os.path.join(tmp, "img", key + ".jpg"), quality=88, optimize=True)
    shutil.copy(os.path.join(HERE, "iaac_logo.svg"), tmp)
    src = os.path.join(tmp, "guide.html")
    open(src, "w", encoding="utf-8").write(doc)
    url = "file:///" + src.replace("\\", "/")
    base = [CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions",
            "--user-data-dir=" + os.path.join(tmp, "profile"), "--virtual-time-budget=8000"]
    dom = subprocess.run(base + ["--dump-dom", url], capture_output=True, text=True, encoding="utf-8", timeout=180).stdout
    m, mf = re.search(r'data-overflow="([^"]*)"', dom), re.search(r'data-figs="([^"]*)"', dom)
    assert m and mf, "the layout script did not run"
    over, figs_report = html.unescape(m.group(1)), html.unescape(mf.group(1))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    subprocess.run(base + ["--no-pdf-header-footer", "--print-to-pdf-no-header", "--print-to-pdf=" + OUT, url],
                   capture_output=True, timeout=300)
    assert os.path.exists(OUT) and os.path.getsize(OUT) > 100000, "no PDF written"
    if "--keep-html" in sys.argv:
        keep = os.path.join(os.path.dirname(OUT), "_html")
        shutil.rmtree(keep, ignore_errors=True)
        shutil.copytree(tmp, keep, ignore=shutil.ignore_patterns("profile"))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("%s: %d pages, %d images, %.1f MB" % (OUT, len(PAGES), len(USED), os.path.getsize(OUT) / 1e6))
print("pictures with more than 8 mm unused:", figs_report)
print("overflow:", over)
assert over == "none", "text overflows its box: shorten it or change the grid"
