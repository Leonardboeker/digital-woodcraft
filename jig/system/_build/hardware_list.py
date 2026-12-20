# Writes ../hardware_list.xlsx: every bought part of the log jig system with its quantity per build stage and a link
# where to buy it in Spain (hardware_links.json, found by web search on 20.12.2026), plus a fabrication sheet
# (plywood, cutters, fixing screws) with the CNC job list from ../nesting/nesting.json. Totals, packs and costs are
# formulas. Plain Python: python hardware_list.py
import collections
import json
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
CONCEPT = os.path.dirname(HERE)
OUT = os.path.join(CONCEPT, "hardware_list.xlsx")
LINKS = {d["id"]: d for d in json.load(open(os.path.join(HERE, "hardware_links.json"), encoding="utf-8"))}
NEST = json.load(open(os.path.join(CONCEPT, "nesting", "nesting.json"), encoding="utf-8"))
LM = "https://www.leroymerlin.es/search?q="

# id, item, spec, used for, need per stage (LJ1, S1, S2, S3, shared), unit, pack size in that unit, note
ITEMS = [
    ("H01", "Hex bolt, plain shank", "M12 x 120, DIN 931, zinc", "Lock pins: 1 per disc stand", (0, 2, 2, 0, 0), "pcs", 80, ""),
    ("H02", "Wing nut", "M12, DIN 315", "Lock pins", (0, 2, 2, 0, 0), "pcs", None, ""),
    ("H03", "Cord", "about 3 mm", "Tethers the lock pins, 0.5 m per stand", (0, 1, 1, 0, 0), "m", None, ""),
    ("H04", "Hex bolt, full thread", "M10 x 70, DIN 933", "T-slot bolts: 8 for LJ1's cradles, 4 per disc stand",
     (8, 8, 8, 0, 0), "pcs", 50, ""),
    ("H05", "Flat steel bar", "40 x 4 mm, 1 m", "Slot plates 40 x 18 x 4 under the T-slot bolts",
     (8, 8, 8, 0, 0), "plates", 50,
     "Saw 18 mm pieces across the bar (about 50 from 1 m with hacksaw cuts) and file each to at most 18.0 wide: it "
     "must slide along a channel (18.5). Drill 10.5 in the middle, deburr. Degrease and sand; epoxy each bolt head to "
     "its plate (H39, gloves; let it cure) with two flats along the long edges of the plate. 24 plates = 1 bar."),
    ("H06", "Large washer", "M10, DIN 9021 (about 30 outside)", "Under the star knobs in the T-slots",
     (8, 8, 8, 0, 0), "pcs", 100, ""),
    ("H07", "Washer", "M10, DIN 125", "V-support rods (3 each), hybrid cradle rods (1 each)",
     (0, 16, 24, 12, 0), "pcs", 200, ""),
    ("H08", "Star knob, through thread", "M10, about 40 diameter", "T-slot bolts and V-support rods",
     (8, 12, 16, 4, 0), "pcs", None, "Spanish: pomo estrella rosca pasante M10."),
    ("H09", "Hex nut", "M10, DIN 934", "V-support rods (3 each), hybrid cradle rods (1 each, thread-locked)",
     (0, 16, 24, 12, 0), "pcs", 100, ""),
    ("H10", "Threaded rod", "M10, 1 m, DIN 975/976, zinc", "16 x 250 for the V-supports, 4 x 177 for the hybrid cradle",
     (0, 1.71, 2, 1, 0), "m", 1, "Cut four V-support rods from each 1 m rod (about 249 each; 240 to 250 all work); "
     "the fifth rod gives the hybrid's four. Hybrid rod length = risers + shim + cradle foot + 61 (177 for the sample "
     "log)."),
    ("H11", "Thread-locker, medium", "Loctite 243 or equal", "Nuts on the hybrid cradle rods", (0, 1, 0, 0, 0),
     "bottle", 1, ""),
    ("H12", "Structural wood screw, Torx", "8 x 120", "Disc hub to log end: 6 per disc (reusable)", (0, 12, 12, 0, 0),
     "pcs", 50, ""),
    ("H13", "T-nut for wood, 4 prongs", "M10", "Push bolts in the disc hubs: 3 per disc", (0, 6, 6, 0, 0), "pcs", None,
     "Spanish: tuerca de garras M10."),
    ("H14", "Hex bolt, full thread", "M10 x 80, DIN 933", "Push bolts: 3 per disc", (0, 6, 6, 0, 0), "pcs", 50, ""),
    ("H15", "Cup washer", "for 4 mm screws", "Witness points for the touch spike: 3 per log (consumable)",
     (0, 0, 0, 0, 20), "pcs", None, ""),
    ("H16", "Wood screw", "4 x 30", "Witness points: 3 per log (consumable)", (0, 0, 0, 0, 20), "pcs", 20, ""),
    ("H18", "Wood screw, countersunk, Torx", "6 x 60", "Foot to block (4), webs (2 each): 8 per stand, 4 per V-support",
     (0, 20, 24, 4, 0),
     "pcs", 50, ""),
    ("H19", "Wood screw, countersunk", "6 x 40", "Splice plate: 8 per module joint", (0, 0, 0, 8, 0), "pcs", 100, ""),
    ("H20", "Steel dowel pin", "8 x 22", "Marker posts (optional): 2 per post", (0, 0, 0, 8, 0), "pcs", None, ""),
    ("H21", "Threaded insert for wood", "M8", "Marker posts (optional): 1 per post", (0, 0, 0, 4, 0), "pcs", 100, ""),
    ("H22", "Star knob, male stud", "M8 x 20 to 30", "Marker posts (optional): 1 per post", (0, 0, 0, 4, 0), "pcs", None, ""),
    ("H23", "Plastic sheet for shims", "1.5 and 3 mm, at least 300 x 500", "Shim set under the risers (6 and 12 mm: plywood)",
     (0, 2, 0, 0, 0), "sheets", 1, ""),
    ("H24", "Hard wax oil", "e.g. Osmo Polyx-Oil", "Disc rims, seat teeth, V-plates", (0, 0, 0, 0, 1), "tin", None, ""),
    ("H25", "Paste wax", "", "Disc rims and seat teeth (turning)", (0, 0, 0, 0, 1), "tin", 1, ""),
    ("H26", "Steel round bar", "20 and 16 diameter, pins about 80 long", "LJ1's two locating pins in the robot table",
     (2, 0, 0, 0, 0), "bars", 1, "One bar per diameter."),
    ("H27", "Threaded rod", "M16, 1 m, zinc", "LJ1's four tie rods M16 x 180", (0.72, 0, 0, 0, 0), "m", 1, ""),
    ("H28", "Hex nut", "M16, DIN 934", "LJ1's tie rods", (8, 0, 0, 0, 0), "pcs", 50, ""),
    ("H29", "Washer", "M16, DIN 125", "LJ1's tie rods", (8, 0, 0, 0, 0), "pcs", 100, ""),
    ("H30", "Ratchet strap", "35 mm, lashing capacity at least 1000 daN", "LJ1 (2), the hybrid's V end (1)",
     (2, 1, 0, 0, 0), "pcs", None, "Spanish: cincha de carraca."),
    ("H31", "PVA wood glue, water resistant", "D3", "Module layers, stand and V-support blocks, rim rings",
     (0, 0, 0, 0, 2), "kg", 0.75, ""),
    ("H35", "Bolts or clamps to the robot table", "M12 or clamps", "4 per module on the robot table (M1 = LJ1, M2)",
     (4, 0, 0, 4, 0), "pcs", None, "The table's hole pattern is still open: choose bolts or clamps once it is known."),
    ("H36", "Wooden dowel, fluted beech", "8 x 40",
     "Glued 42 mm stacks: modules (12 each), hub + rim ring (6 per disc)",
     (12, 12, 24, 12, 0), "pcs", None,
     "Spanish: espiga de madera estriada 8 x 40. The holes are 8.0 (plunged with the 8 mm end mill): dry-fit one "
     "before the glue-up."),
    ("H37", "Beech dowel rod, round", "8 mm x 1 m",
     "Glued 84 mm stacks: one 80 mm piece per hole through all four layers, 2 per stand block and per V-block; "
     "60 mm centring pins, 2 per log",
     (0, 6, 8, 2, 0), "pieces of 80", 12,
     "Spanish: varilla redonda de haya 8 mm. Cut 80 mm pieces (12 from a 1 m rod) and chamfer the ends. Replaces "
     "the steel dowels 8 x 80 in the stand blocks. The rest of the second rod: 60 mm centring pins for mounting the "
     "discs at LJ3, 2 per log."),
    ("H38", "Wood screw, countersunk, Torx", "6 x 80", "Station module to its two long ribs: 4", (0, 0, 4, 0, 0),
     "pcs", None, "Clearance hole 6.5 through the module, countersunk, pilot 4 into the rib edge."),
    ("H39", "Two-part epoxy", "5 minute, for metal", "Bolt heads on the slot plates", (0, 0, 0, 0, 1), "pack", None,
     "Degrease and sand the heads and plates first; gloves."),
]
SEARCH_ONLY = {"H38": LM + "tornillo%20madera%206%20x%2080", "H35": LM + "tornillo%20hexagonal%20M12", "H36": LM + "espiga%20madera%208%20x%2040",
               "H37": LM + "varilla%20redonda%20haya%208%20mm", "H39": LM + "adhesivo%20epoxi%20bicomponente%20metal"}
STAGES = ("LJ1", "S1", "S2", "S3", "Shared")
LEGEND = ("LJ1 = LJ1 v1 jig (module M1, cradles). S1 = robot cell additions (disc stands, V-support, hybrid). "
          "S2 = station LJ3 (module ST, ribs, stands, V-supports, second disc pair). S3 = long logs (module M2, "
          "splice plate, V-support, optional marker posts). Shared = consumables.")

ARIAL = "Arial"
HEAD = PatternFill("solid", fgColor="D9D9D9")
WRAP = Alignment(wrap_text=True, vertical="top")
EUR = '#,##0.00 "€"'


def font(**kw):
    return Font(name=ARIAL, size=kw.pop("size", 10), **kw)


def link(cell, url, text):
    cell.value, cell.hyperlink = text, url
    cell.font = font(color="0563C1", underline="single")


def header(ws, row, names, widths):
    for c, (n, w) in enumerate(zip(names, widths), 1):
        cell = ws.cell(row, c, n)
        cell.font, cell.fill, cell.alignment = font(bold=True), HEAD, Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(c)].width = w


def title(ws, text, lines):
    ws.cell(1, 1, text).font = font(bold=True, size=14)
    for i, t in enumerate(lines):
        ws.cell(2 + i, 1, t).font = font(italic=True)


wb = Workbook()
wb.properties.creator, wb.properties.title = "Digital Woodcraft", "Log jig system: hardware and fabrication"
wb.calculation.fullCalcOnLoad = True                     # openpyxl stores no results: let the reader compute them

# ------------------------------------------------------------------------------------------- hardware
ws = wb.active
ws.title = "Hardware"
title(ws, "Log jig system: hardware, all build stages", [
    "Links found by web search on 20.12.2026. Most shop pages could not be opened (bot walls): check spec, pack and "
    "price before ordering. Prices approximate, incl. VAT where shown.",
    LEGEND,
    "Edit the quantities (columns E to I) and pack sizes (Q); totals, packs to buy and costs update."])
H = 6
cols = ["ID", "Item", "Spec", "Used for"] + list(STAGES) + ["Total", "Unit", "Shop", "Product (as listed)", "Link",
                                                           "Link status", "Pack (as listed)", "Pack size (unit)",
                                                           "Price per pack €", "Packs to buy", "Approx. cost €",
                                                           "Note", "Fallback search"]
header(ws, H, cols, [6, 24, 26, 34, 6, 6, 6, 6, 8, 7, 7, 18, 36, 12, 18, 16, 9, 10, 8, 10, 48, 11])
r = H
for iid, item, spec, use, need, unit, pack, note in ITEMS:
    assert len(need) == 5 and sum(need) > 0 and (pack is None or pack > 0), iid
    r += 1
    L = LINKS.get(iid)
    assert L or iid in SEARCH_ONLY, "no link found for " + iid
    vals = [iid, item, spec, use] + [q if q else None for q in need]
    for c, v in enumerate(vals, 1):
        ws.cell(r, c, v)
    ws.cell(r, 10, "=SUM(E%d:I%d)" % (r, r))
    ws.cell(r, 11, unit)
    if L:
        ws.cell(r, 12, L["shop"])
        ws.cell(r, 13, L["product_title"])
        link(ws.cell(r, 14), L["url"], "product page" if L["url_kind"] == "product" else "search")
        ws.cell(r, 15, "opened" if L["fetched"] else ("seen in search results, not opened" if L["url_kind"] == "product"
                                                      else "no exact match found"))
        ws.cell(r, 16, L["pack"])
        ws.cell(r, 18, L["price_eur"])
        link(ws.cell(r, 22), L["fallback_search_url"], "search")
        note = " ".join(t for t in (note, L["note"]) if t)
    else:
        link(ws.cell(r, 14), SEARCH_ONLY[iid], "search")
        ws.cell(r, 15, "search only")
    ws.cell(r, 17, pack)
    ws.cell(r, 19, '=IF(OR(Q%d="",J%d=0),"",ROUNDUP(J%d/Q%d,0))' % (r, r, r, r))
    ws.cell(r, 20, '=IF(OR(S%d="",R%d=""),"",S%d*R%d)' % (r, r, r, r))
    ws.cell(r, 21, note)
last = r
r += 2
ws.cell(r, 19, "Sum").font = font(bold=True)
ws.cell(r, 20, "=SUM(T%d:T%d)" % (H + 1, last)).font = font(bold=True)
ws.cell(r, 21, "Approximate: only rows with a listed price and pack size; packs are whole shop packs.")
for row in ws.iter_rows(min_row=H + 1, max_row=r):
    for cell in row:
        if not cell.hyperlink:
            cell.font = font(bold=cell.font.b)
        cell.alignment = WRAP
for rr in range(H + 1, r + 1):
    ws.cell(rr, 18).number_format = EUR
    ws.cell(rr, 20).number_format = EUR
ws.freeze_panes = "C%d" % (H + 1)
ws.auto_filter.ref = "A%d:%s%d" % (H, get_column_letter(len(cols)), last)

# ---------------------------------------------------------------------------------------- fabrication
wf = wb.create_sheet("Fabrication")
title(wf, "Log jig system: CNC fabrication", [
    "All parts in one job set: %d sheets of %d mm birch plywood, %d x %d. One 8 mm end mill for every cut; the 90° "
    "V-bit only for the ring numbers, as the last operation of the last sheet." % (len(NEST["sheets"]),
                                                                                  NEST["thickness"], *NEST["sheet"])])
header(wf, 4, ["ID", "Item", "Spec", "Qty", "Unit", "Used for", "Shop", "Product (as listed)", "Link", "Pack",
               "Pack size", "Price per pack €", "Packs to buy", "Note"],
       [6, 26, 34, 7, 7, 30, 18, 36, 12, 14, 9, 10, 8, 60])
J0 = 13                                   # first row of the CNC job list below
jobs = NEST["sheets"]
fab = [
    ("F01", "Birch plywood", "%d mm, %d x %d, flat, exterior glue" % (NEST["thickness"], *NEST["sheet"]),
     "=COUNTA(A%d:A%d)" % (J0 + 1, J0 + len(jobs)), "sheets", "All CNC parts (job list below)", None,
     LM + "tablero%20contrachapado%20abedul%2021%20mm", None,
     "Better from a timber merchant. Sheets of 2440 x 1220: change SHEET_W and SHEET_H in nest_sheets.py and run it again."),
    ("H32", "CNC end mill", "8 mm, 2 flutes, compression (or up-cut), flute length at least 25 mm", 1, "pcs",
     "Every cut; holes up to 8 mm are plunged with it", "H32", None, None,
     "21 mm sheet + 1 mm into the spoilboard + margin. Stick-out at least 30 mm, so the collet nut clears the screw "
     "heads. Check the lab's tool stock first. A spare is wise."),
    ("H33", "CNC V-bit", "90°, shank 6 or 8 mm", 1, "pcs", "Ring numbers, 0.5 deep (sheet %d)" % len(jobs), "H33",
     None, None, ""),
    ("H34", "Fixing screws", "5 x 35 for a 19 mm spoilboard (at most 21 + spoilboard - 5 long), head 12 mm or more: "
     "washer head, or pan head on a large M5 washer (DIN 9021, 15 mm), Torx", "=MAX(D%d:D%d)+3" % (J0 + 1, J0 + len(jobs)),
     "pcs", "Sheet to spoilboard through the 8 mm holes of layer 01", None, LM + "tornillo%205x35%20cabeza%20arandela",
     None,
     "Reused from sheet to sheet: the most holes on one sheet + 3 spares. The holes are 8 mm: the head must be 12 mm "
     "or more. Length at most 21 + spoilboard - 5: 5 x 35 on a 19 mm spoilboard, 5 x 50 from 34 mm. Ask the lab."),
]
for i, (fid, item, spec, qty, unit, use, lid, url, pack, note) in enumerate(fab):
    rr = 5 + i
    for c, v in enumerate([fid, item, spec, qty, unit, use], 1):
        wf.cell(rr, c, v)
    L = LINKS.get(lid) if lid else None
    if L:
        wf.cell(rr, 7, L["shop"])
        wf.cell(rr, 8, L["product_title"])
        link(wf.cell(rr, 9), L["url"], "product page" if L["url_kind"] == "product" else "search")
        wf.cell(rr, 10, L["pack"])
        wf.cell(rr, 12, L["price_eur"])
        note = " ".join(t for t in (note, L["note"]) if t)
    elif url:
        link(wf.cell(rr, 9), url, "search")
    wf.cell(rr, 11, pack)
    wf.cell(rr, 13, '=IF(K%d="","",ROUNDUP(D%d/K%d,0))' % (rr, rr, rr))
    wf.cell(rr, 14, note)
    wf.cell(rr, 12).number_format = EUR
wf.cell(10, 1, "CAM: one Ø8 drill tool with the end mill's tool number for layers 01 to 03. All curves at Z 0 = top "
               "of the stock; machining origin = lower left corner of each sheet (point on 00_INFO).").font = font(italic=True)
wf.cell(11, 1, "Order on every sheet: 01 fixing holes, screw the sheet down, then 02 to 08 as the layers are numbered "
               "(nested parts 06 before the ring openings 07, outlines 08 with tabs); 09 engraving only on the last "
               "sheet.").font = font(italic=True)
header(wf, J0, ["Sheet", "Parts", "Fill", "Fixing screws", "Farthest from a screw (mm)", "V-bit", "Contents"],
       [6, 26, 34, 7, 7, 30, 18])
for k, sh in enumerate(jobs):
    rr = J0 + 1 + k
    cnt = collections.Counter(p["code"] for p in sh["parts"])
    contents = ", ".join(c if n == 1 else "%s x%d" % (c, n) for c, n in cnt.items())
    for c, v in enumerate([sh["name"], len(sh["parts"]), sh["fill"], len(sh["screws"]), round(sh["screw_reach"]),
                           "yes, last" if sh["engrave"] else "", contents], 1):
        wf.cell(rr, c, v)
    wf.cell(rr, 3).number_format = "0%"
wf.cell(J0 + len(jobs) + 1, 1, "Part codes: see the CNC parts table in README.md. Screws cannot sit inside a module "
                                "plate, so module sheets keep points farther than 350 mm from a screw: add a weight "
                                "or a screw in the waste if a sheet lifts.").font = font(italic=True)
for rr in list(range(5, 5 + len(fab))) + list(range(J0 + 1, J0 + 1 + len(jobs))):   # the note lines stay unwrapped
    for cell in wf[rr]:
        if not cell.hyperlink:
            cell.font = font()
        cell.alignment = WRAP
wf.freeze_panes = "C5"
wb.save(OUT)
print("ok", OUT, len(ITEMS), "hardware rows,", len(jobs), "sheets")
