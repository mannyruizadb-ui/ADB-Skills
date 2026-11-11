#!/usr/bin/env python3
"""Build ADB's three quote documents from one JSON input.

Usage: python3 adb_docs.py input.json OUT_DIR [--logo path/to/adb-logo-header.png]

Writes, for customer "La Monte Grill":
  ADB Quote La Monte Grill - Sample Invoice.pdf             (always)
  ADB Quote La Monte Grill - <Vendor> Invoice Breakdown.pdf (when a competitor invoice is given)
  ADB Quote La Monte Grill - Comparison.pdf                 (when a competitor invoice is given)

Every number printed comes from adb_calc.compute(). If the input would produce a wrong
document (competitor invoice doesn't foot, unmatched item, etc.) it prints ERROR and builds nothing.
"""
import json, os, sys, argparse
from decimal import Decimal as D
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table,
                                TableStyle, KeepTogether)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adb_calc as calc  # noqa: E402
from adb_calc import C, QuoteError  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
NAVY = colors.HexColor("#1B3A6B"); RED = colors.HexColor("#C1272D"); GREEN = colors.HexColor("#2E7D4F")
GREY = colors.HexColor("#5A6270"); LIGHT = colors.HexColor("#EEF2F7"); GRID = colors.HexColor("#C9D2DE")
HEAD = colors.HexColor("#D9D9D9"); INK = colors.HexColor("#222222")

COMPANY = ["America's Dust Busters, Inc.  ·  Star Linen Service",
           "222 NE 68th St, Miami, FL 33138",
           "305-754-0204  ·  mannyruiz.adb@gmail.com"]
FOOTER = ("America's Dust Busters, The Floor Mat People  ·  Star Linen Service, The Linen People  ·  "
          "Independently owned, serving South Florida since 1988")


# ------------------------------------------------------------------ formatting
def M(x, sign=False):
    v = C(x)
    s = f"${abs(v):,.2f}"
    return ("-" + s) if v < 0 else (("+" + s) if sign and v > 0 else s)


def R2(x):
    """Unit price: 2 decimals, more only when the rate really has them (0.345, 0.125)."""
    v = D(str(x)).normalize()
    e = max(2, -v.as_tuple().exponent) if v != 0 else 2
    return f"${D(str(x)):,.{min(e, 4)}f}"


def PP(x):
    return f"${D(str(x)):,.3f}"


def Q(x):
    v = D(str(x))
    return f"{v:,.0f}" if v == v.to_integral_value() else f"{v.normalize():,f}"


def DATE(s):
    import datetime as _dt
    try:
        return f"{_dt.date.fromisoformat(s):%B %-d, %Y}"
    except (TypeError, ValueError):
        return s or ""


def PCT(x, places=1):
    return f"{D(str(x)).quantize(D(10) ** -places):f}%"


# ------------------------------------------------------------------ page frame
class NumberedCanvas(rl_canvas.Canvas):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self._saved = []

    def showPage(self):
        self._saved.append(dict(self.__dict__)); self._startPage()

    def save(self):
        n = len(self._saved)
        for st in self._saved:
            self.__dict__.update(st)
            self.setFont("Helvetica", 7.5); self.setFillColor(GREY)
            self.drawRightString(letter[0] - 0.6 * inch, 0.38 * inch, f"Page {self._pageNumber} of {n}")
            super().showPage()
        super().save()


def make_doc(path, title, subtitle, logo, R, watermark=None):
    W, H = letter
    img = ImageReader(logo); iw, ih = img.getSize()
    LW = 1.25 * inch; LH = LW * ih / iw
    top = H - 0.4 * inch
    title_y = top - LH - 0.28 * inch
    rule_y = title_y - (0.42 * inch if subtitle else 0.2 * inch)

    def on_page(c, doc):
        c.saveState()
        c.drawImage(img, 0.55 * inch, top - LH, LW, LH, mask="auto")
        c.drawImage(img, W - 0.55 * inch - LW, top - LH, LW, LH, mask="auto")
        c.setFillColor(INK); c.setFont("Helvetica", 8.5)
        for i, line in enumerate(COMPANY):
            c.drawCentredString(W / 2, top - 0.32 * inch - i * 0.15 * inch, line)
        c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 18)
        c.drawCentredString(W / 2, title_y, title)
        if subtitle:
            c.setFillColor(GREY); c.setFont("Helvetica", 9.5)
            c.drawCentredString(W / 2, title_y - 0.22 * inch, subtitle)
        c.setStrokeColor(RED); c.setLineWidth(2); c.line(0.55 * inch, rule_y, W - 0.55 * inch, rule_y)
        if watermark:
            c.setFillColor(colors.Color(0.75, 0.78, 0.84, alpha=0.18)); c.setFont("Helvetica-Bold", 96)
            c.translate(W / 2, H / 2 - 0.5 * inch); c.rotate(35); c.drawCentredString(0, 0, watermark)
            c.rotate(-35); c.translate(-W / 2, -(H / 2 - 0.5 * inch))
        c.setFillColor(GREY); c.setFont("Helvetica", 7.5)
        c.drawString(0.55 * inch, 0.38 * inch, f"{R['quote_no']}  ·  Prepared by Manny Ruiz Jr., CFO")
        c.drawCentredString(W / 2, 0.55 * inch, FOOTER)
        c.restoreState()

    doc = BaseDocTemplate(path, pagesize=letter, leftMargin=0.55 * inch, rightMargin=0.55 * inch,
                          topMargin=H - rule_y + 0.15 * inch, bottomMargin=0.8 * inch,
                          title=f"{R['quote_no']} - {title.title()}", author="America's Dust Busters, Inc.")
    fr = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f",
               leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate("p", [fr], onPage=on_page)])
    return doc


ST = {
    "body": ParagraphStyle("b", fontName="Helvetica", fontSize=9.5, leading=12.5, textColor=INK),
    "small": ParagraphStyle("s", fontName="Helvetica", fontSize=7.8, leading=10, textColor=GREY),
    "h2": ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=11, textColor=NAVY, spaceBefore=6, spaceAfter=2),
    "cell": ParagraphStyle("c", fontName="Helvetica", fontSize=8.8, leading=10.5, textColor=INK),
    "bul": ParagraphStyle("u", fontName="Helvetica", fontSize=9, leading=11.5, leftIndent=10, bulletIndent=0, textColor=INK),
}


def P(t, s="cell"):
    return Paragraph(t, ST[s])


HDR = ParagraphStyle("hd", fontName="Helvetica-Bold", fontSize=8, leading=9.5, textColor=colors.white, alignment=2)
HDR_L = ParagraphStyle("hl", parent=HDR, alignment=0)
PAD = 2.2


def table(rows, widths, extra=(), head_bg=NAVY, head_fg=colors.white, fs=8.8):
    rows = [[Paragraph(str(h), HDR_L if i == 0 else HDR) if isinstance(h, str) else h for i, h in enumerate(rows[0])]] + rows[1:]
    t = Table(rows, colWidths=widths, repeatRows=1)
    st = [("FONT", (0, 0), (-1, -1), "Helvetica", fs), ("GRID", (0, 0), (-1, -1), 0.5, GRID),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), PAD),
          ("BOTTOMPADDING", (0, 0), (-1, -1), PAD), ("BACKGROUND", (0, 0), (-1, 0), head_bg),
          ("TEXTCOLOR", (0, 0), (-1, 0), head_fg), ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", fs - 0.6),
          ("ALIGN", (1, 0), (-1, -1), "RIGHT")]
    t.setStyle(TableStyle(st + list(extra)))
    return t


def cards(items, width):
    """items: [(label, value, color)] -> boxed headline cards."""
    cells = [[Paragraph(f'<font size="8" color="{c.hexval().replace("0x", "#")}"><b>{l.upper()}</b></font><br/>'
                        f'<font size="17" color="{c.hexval().replace("0x", "#")}"><b>{v}</b></font>',
                        ParagraphStyle("k", alignment=1, leading=20)) for l, v, c in items]]
    w = width / len(items)
    t = Table(cells, colWidths=[w] * len(items), rowHeights=[0.56 * inch])
    st = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    for i, (_, _, c) in enumerate(items):
        st += [("BOX", (i, 0), (i, 0), 1.2, c)]
    t.setStyle(TableStyle(st))
    return t


def tbl_neg(rows, col, first=1):
    return [("TEXTCOLOR", (col, i), (col, i), RED) for i in range(first, len(rows))
            if isinstance(rows[i][col], str) and rows[i][col].startswith("-$")]


# ------------------------------------------------------------- B: sample invoice
def build_sample_invoice(d, R, logo, path):
    A = R["A"]; cu = d["customer"]
    doc = make_doc(path, "SAMPLE DELIVERY INVOICE", f"{cu['name']}  ·  Proposal, not a bill", logo, R, watermark="SAMPLE")
    S = []
    left = [P("<b>Proposal</b>"), P(R["quote_no"]), P(f"Valid through {R['valid']:%B %-d, %Y}"),
            P("First month of service free for new accounts.", "small")]
    right = [P(f"<b>{cu['name']}</b>")] + [P(x) for x in cu.get("address", [])] + [P("DELIVER TO", "small")]
    top = Table([[left, right]], colWidths=[3.6 * inch, 3.8 * inch])
    top.setStyle(TableStyle([("BOX", (1, 0), (1, 0), 0.8, GREY), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                             ("LEFTPADDING", (0, 0), (0, 0), 0), ("LEFTPADDING", (1, 0), (1, 0), 8)]))
    S += [top, Spacer(1, 8)]
    info = [["Sample Date", "Quote", "Day", "Service Days", "PO Number", "Seq", "Term", "Account", "Route"],
            [f"{R['date']:%m/%d/%Y}", P(R["quote_no"]), d.get("service_day", ""), d.get("frequency", "Weekly"),
             cu.get("po", ""), "", d.get("term", ""), cu.get("account", ""), ""]]
    t = Table(info, colWidths=[x * inch for x in [0.85, 1.45, 0.8, 0.9, 0.85, 0.4, 0.5, 0.85, 0.8]])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, GRID), ("BACKGROUND", (0, 0), (-1, 0), HEAD),
                           ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7.2), ("FONT", (0, 1), (-1, 1), "Helvetica", 8.5),
                           ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    S += [t, Spacer(1, 8)]
    rows = [["QTY", "ITEM DESCRIPTION", "SOIL", "SHELF", "INV.", "MIN", "UNIT PR", "AMOUNT", "ADJ."]]
    repl_by_parent = {r["parent"]: r for r in A["repl"]}
    for it in A["items"]:
        rows.append([Q(it["qty"]), P(it["name"]), "", "", Q(it["inv"]) if it.get("inv") is not None else "",
                     "", f"{it['rate']:.4f}", f"{C(it['amount']):,.2f}", ""])
        r = repl_by_parent.get(it["name"])
        if r:
            rows.append([Q(r["qty"]), P(r["name"]), "", "", "", "", f"{r['rate']:.4f}", f"{r['amount']:,.2f}", ""])
    for f in A["fees"]:
        rows.append(["1", P(f["name"]), "", "", "", "", f"{C(f['amount']):.4f}", f"{f['amount']:,.2f}", ""])
    t = Table(rows, colWidths=[x * inch for x in [0.6, 2.55, 0.5, 0.5, 0.6, 0.5, 0.85, 0.85, 0.45]], repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, GRID), ("BACKGROUND", (0, 0), (-1, 0), HEAD),
                           ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7.5), ("FONT", (0, 1), (-1, -1), "Helvetica", 8.8),
                           ("ALIGN", (0, 0), (0, -1), "CENTER"), ("ALIGN", (2, 0), (-1, 0), "CENTER"),
                           ("ALIGN", (4, 1), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    S.append(t)
    pcts = ", ".join(f"{r['parent'].lower()} {(r['pct'] * 100).normalize():f}%" for r in A["repl"])
    note = (f'"A -" replacement quantities are calculated from delivered quantity and rounded up to whole pieces: {pcts}. '
            "Replacement covers lost and damaged goods; there is no separate damage charge.") if A["repl"] else ""
    tot = [["Subtotal", f"{A['sub']:,.2f}"], [f"SALES TAX ({PCT(A['tax_rate'] * 100, 2)})", f"{A['tax']:,.2f}"],
           ["Weekly Total", f"{A['total']:,.2f}"]]
    tt = Table(tot, colWidths=[1.75 * inch, 1.0 * inch])
    tt.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, GRID), ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                            ("FONT", (0, 0), (-1, -1), "Helvetica", 9), ("BACKGROUND", (0, 2), (-1, 2), HEAD),
                            ("FONT", (0, 2), (-1, 2), "Helvetica-Bold", 9.5)]))
    sign = [P(f'<i>{note}</i>', "small"), Spacer(1, 18),
            P("_________________________________________________", "small"), P("<b>ACCEPTED BY</b> (name, title)", "small"),
            Spacer(1, 14), P("_________________________________________________", "small"), P("<b>DATE</b>", "small")]
    bt = Table([[sign, tt]], colWidths=[4.65 * inch, 2.75 * inch])
    bt.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    S += [Spacer(1, 2), bt, Spacer(1, 14)]
    c = ParagraphStyle("ctr", parent=ST["body"], alignment=1)
    S += [Paragraph("<b>This is a sample of your weekly delivery invoice, prepared for this proposal. It is not a bill; no payment is due.</b>", c),
          Paragraph(f"Prices are valid through {R['valid']:%B %-d, %Y}. Your first month of service is free.", c),
          Paragraph("To start service, sign above or call 305-754-0204.", c)]
    doc.build(S, canvasmaker=NumberedCanvas)


# ---------------------------------------------------- A: competitor breakdown
def build_breakdown(d, R, logo, path):
    V = R["V"]; c = d["competitor"]; ven = V["vendor"]
    when = f" dated {DATE(c['invoice_date'])}" if c.get("invoice_date") else ""
    doc = make_doc(path, f"{ven.upper()} INVOICE BREAKDOWN",
                   f"{R['name']}  ·  {ven} invoice #{c.get('invoice_no', '')}{when}", logo, R)
    S = []
    W = doc.width
    beyond = V["sub"] - V["rental_total"]
    S.append(cards([("Invoice total", M(V["total"]), NAVY),
                    ("Service charge, % of other charges", PCT(V['svc_pct'] * 100), NAVY),
                    ("Charges beyond item rental", M(beyond), NAVY)], W))
    S.append(Spacer(1, 4))
    S.append(P(f"Every figure below is copied from your {ven} invoice or calculated from it. "
               f"Unit prices are the line amount divided by the quantity delivered.", "small"))

    blk = [P("What each delivered piece costs, all in", "h2"),
           P("Price per piece on the invoice, then with that item's inventory maintenance and damaged charges, then with its "
             "share of the service charge and fees (shared in proportion to dollars). Before tax.", "small"), Spacer(1, 3)]
    rows = [["Item", "Delivered", "Price per piece", "With maintenance and damaged", "All in per piece", "Above price per piece"]]
    for k, p in sorted(V["per"].items(), key=lambda kv: -kv[1]["allin"]):
        if p["rental"] == 0 and p["maint"] == 0 and p["dmg"] == 0:
            continue
        rows.append([P(p["desc"]), Q(p["qty"]), PP(p["listed_pp"]), PP(p["direct_pp"]), PP(p["allin_pp"]),
                     PCT(calc.pct(p["allin_pp"] - p["listed_pp"], p["listed_pp"]), 0) if p["listed_pp"] else ""])
    blk.append(table(rows, [x * inch for x in [2.6, 0.75, 1.0, 1.25, 1.0, 0.8]], [("FONT", (4, 1), (4, -1), "Helvetica-Bold", 8.8)]))
    S.append(KeepTogether(blk))
    S.append(P("Item rental", "h2"))
    rows = [["Item", "Code", "Delivered", "In inventory", "Line amount", "Price per piece"]]
    for k, r in V["rentals"].items():
        rows.append([P(r["desc"]), r.get("code", ""), Q(r["qty"]), Q(r["inv"]) if r.get("inv") is not None else "",
                     M(r["amount"]), PP(r["amount"] / r["qty"])])
    rows.append(["Item rental total", "", "", "", M(V["rental_total"]), ""])
    S.append(table(rows, [x * inch for x in [2.75, 0.95, 0.75, 0.9, 1.0, 1.05]],
                   [("FONT", (0, -1), (-1, -1), "Helvetica-Bold", 8.8), ("BACKGROUND", (0, -1), (-1, -1), LIGHT)]))

    mrows = [x for x in V["lines"] if x["type"] in ("inventory", "damaged")]
    if mrows:
        S.append(P("Inventory maintenance and damaged charges", "h2"))
        rows = [["Charge", "Pieces billed", "Amount", "Per piece billed", "% of delivered", "% of inventory"]]
        for x in mrows:
            par = V["rentals"][x["parent"]]
            n = x.get("qty")
            rows.append([P(x["desc"] + (" (damaged)" if x["type"] == "damaged" and "amag" not in x["desc"] else "")),
                         Q(n) if n is not None else "", M(x["amount"]), R2(x["amount"] / n) if n else "",
                         PCT(calc.pct(n, par["qty"], "0.01"), 2) if n is not None else "",
                         PCT(calc.pct(n, par["inv"], "0.01"), 2) if n is not None and par.get("inv") else ""])
        rows.append(["Total", "", M(V["maint_total"] + V["dmg_total"]), "", "", ""])
        S.append(table(rows, [x * inch for x in [2.85, 0.85, 0.9, 0.95, 0.95, 0.9]],
                       [("FONT", (0, -1), (-1, -1), "Helvetica-Bold", 8.8), ("BACKGROUND", (0, -1), (-1, -1), LIGHT)]))
        S.append(P("ADB includes lost and damaged goods in its replacement charge, billed only on pieces delivered.", "small"))

    S.append(P("Service charge, fees and invoice total", "h2"))
    rows = [["Line", "Amount", "Note"]]
    for x in V["lines"]:
        if x["type"] == "service":
            rows.append([P(x["desc"]), M(x["amount"]), P(f"{PCT(V['svc_pct'] * 100, 2)} of the other {M(V['base_svc'])} on the invoice")])
    for x in V["fees"]:
        rows.append([P(x["desc"]), M(x["amount"]), ""])
    n0 = len(rows)
    rows += [["Subtotal", M(V["sub"]), "Matches invoice"], [f"Tax ({PCT(V['tax_rate'] * 100, 2)})", M(V["tax"]), "As printed"],
             ["Invoice total", M(V["total"]), "Matches invoice"]]
    S.append(table(rows, [2.6 * inch, 1.2 * inch, 3.6 * inch],
                   [("ALIGN", (2, 0), (2, -1), "LEFT"), ("BACKGROUND", (0, n0), (-1, -1), LIGHT),
                    ("FONT", (0, -1), (-1, -1), "Helvetica-Bold", 8.8)]))

    S.append(Spacer(1, 8))
    S.append(P(f"Prepared by America's Dust Busters from {ven} invoice #{c.get('invoice_no', '')}{when}, provided by "
               f"{R['name']}. {ven} is a trademark of its owner; America's Dust Busters is not affiliated with {ven}.", "small"))
    doc.build(S, canvasmaker=NumberedCanvas)


# ------------------------------------------------------------- C: comparison
def build_comparison(d, R, logo, path):
    V, S_, A = R["V"], R["S"], R["A"]; ven = V["vendor"]; c = d["competitor"]
    doc = make_doc(path, "SIDE BY SIDE SERVICE COMPARISON",
                   f"{R['name']}  ·  Same delivered quantities  ·  {d.get('frequency', 'Weekly')} service", logo, R)
    W = doc.width; S = []
    pos = S_["save_wk"] > 0
    S.append(cards([(f"{ven} weekly", M(S_["v"]["total"]), GREY), ("ADB weekly", M(A["total"]), NAVY),
                    ("Savings per week" if pos else "Difference per week",
                     f"{M(S_['save_wk'])}  ({PCT(S_['save_pct'])})", GREEN if pos else RED)], W))
    S.append(Spacer(1, 8))
    rows = [["Service item", "Qty", f"{ven} rate", "ADB rate", ven, "ADB", "Difference"]]
    for r in S_["rows"]:
        q = Q(r["qty"]) if r["qty"] == r["adb_qty"] else f"{Q(r['qty'])} / {Q(r['adb_qty'])}"
        rows.append([P(r["name"]), q, R2(r["v_rate"]) if r["v_rate"] is not None else "—", R2(r["a_rate"]),
                     M(r["v_amt"]) if not r.get("adb_only") else "—", M(r["a_amt"]), M(r["diff"])])
    n1 = len(rows)
    rows.append(["Items subtotal", "", "", "", M(S_["v"]["rental"]), M(S_["a"]["rental"]), M(S_["v"]["rental"] - S_["a"]["rental"])])
    rows.append([P("Replacement, inventory maintenance and damaged"), "", "", "", M(S_["v"]["repl"]), M(S_["a"]["repl"]),
                 M(S_["v"]["repl"] - S_["a"]["repl"])])
    svc_lbl = f"Service charge ({ven} {PCT(V['svc_pct'] * 100)}, ADB flat)" if V["svc"] else "Service charge"
    rows.append([P(svc_lbl), "", "", "", M(S_["v"]["svc"]), M(S_["a"]["fees"]), M(S_["v"]["svc"] - S_["a"]["fees"])])
    if V["fee"]:
        rows.append([P(f"Other {ven} fees"), "", "", "", M(S_["v"]["fee"]), M(0), M(S_["v"]["fee"])])
    n2 = len(rows)
    rows.append(["Subtotal", "", "", "", M(S_["v"]["sub"]), M(S_["a"]["sub"]), M(S_["v"]["sub"] - S_["a"]["sub"])])
    rows.append([f"Sales tax", "", "", "", M(S_["v"]["tax"]), M(S_["a"]["tax"]), M(S_["v"]["tax"] - S_["a"]["tax"])])
    rows.append(["Weekly total", "", "", "", M(S_["v"]["total"]), M(A["total"]), M(S_["save_wk"])])
    ex = [("FONT", (0, n1), (-1, n1), "Helvetica-Bold", 8.8), ("BACKGROUND", (0, n1), (-1, n1), LIGHT),
          ("BACKGROUND", (0, n2), (-1, -1), LIGHT), ("FONT", (0, -1), (-1, -1), "Helvetica-Bold", 9.5),
          ("BACKGROUND", (0, -1), (-1, -1), NAVY), ("TEXTCOLOR", (0, -1), (-1, -1), colors.white),
          ("SPAN", (0, n1), (3, n1))] + [("SPAN", (0, i), (3, i)) for i in range(n1 + 1, len(rows))]
    ex += [x for x in tbl_neg(rows, 6) if x[1][1] != len(rows) - 1]
    S.append(table(rows, [x * inch for x in [2.35, 0.75, 0.8, 0.75, 0.95, 0.9, 0.9]], ex))

    if S_["excluded"]:
        S.append(Spacer(1, 4))
        names = ", ".join(p["desc"] for p in S_["excluded"])
        S.append(P(f"<b>Not included in the ADB proposal:</b> {names}. These are left out of both columns: "
                   f"{M(S_['ex']['total'])} per week on your {ven} invoice, including their share of the service charge and tax. "
                   f"{M(S_['v']['total'])} comparable + {M(S_['ex']['total'])} not included = {M(V['total'])}, your {ven} invoice total.",
                   "small"))

    proj_h = P("Projected savings" if pos else "Projected difference", "h2")
    pr = [["", f"{ven}", "ADB", "Savings" if pos else "Difference"],
          ["Per week", M(S_["v"]["total"]), M(A["total"]), M(S_["save_wk"])],
          ["Per month (52 weeks ÷ 12)", M(S_["v_mo"]), M(S_["a_mo"]), M(S_["save_mo"])],
          ["Per year (52 weeks)", M(S_["v_yr"]), M(S_["a_yr"]), M(S_["save_yr"])]]
    if d.get("first_month_free", True):
        pr.append(["First year, with ADB's first month free", M(S_["v_yr"]), M(S_["a_yr1"]), M(S_["save_yr1"])])
    S.append(KeepTogether([proj_h, table(pr, [2.9 * inch, 1.5 * inch, 1.5 * inch, 1.5 * inch],
                   [("FONT", (3, 1), (3, -1), "Helvetica-Bold", 9), ("TEXTCOLOR", (3, 1), (3, -1), GREEN if pos else RED)])]))

    pp = S_["per_piece"][:3]
    if pp:
        blk = [P("Cost per delivered piece, all in", "h2"),
               P("Item price plus its replacement or inventory charges plus its share of the service charge. Before tax.", "small"),
               Spacer(1, 3)]
        rows = [["Item", "Delivered", f"{ven} price", f"{ven} all in", "ADB price", "ADB all in"]]
        for x in pp:
            rows.append([P(x["name"]), Q(x["qty"]), PP(x["v_listed"]), PP(x["v_allin"]), PP(x["a_listed"]), PP(x["a_allin"])])
        blk.append(table(rows, [x * inch for x in [2.4, 0.8, 1.05, 1.05, 1.05, 1.05]],
                         [("FONT", (3, 1), (3, -1), "Helvetica-Bold", 8.8), ("FONT", (5, 1), (5, -1), "Helvetica-Bold", 8.8)]))
        S.append(KeepTogether(blk))

    facts = []
    if V["svc"]:
        facts.append(f"Your {ven} invoice adds a service charge of {M(V['svc'])}, which is {PCT(V['svc_pct'] * 100)} of all "
                     f"other charges. ADB's service charge is a flat {M(A['fees_total'])}.")
    inv_items = [p for p in V["per"].values() if p.get("inv") and p["maint"] > 0]
    if inv_items:
        p = max(inv_items, key=lambda x: x["maint"] + x["dmg"])
        facts.append(f"For {p['desc']}, your invoice lists {Q(p['inv'])} in inventory and {Q(p['qty'])} delivered, with "
                     f"{M(p['maint'] + p['dmg'])} in inventory maintenance and damaged charges. ADB bills replacement only on pieces delivered.")
    facts += d.get("comparison_notes", [])
    tail = []
    if facts:
        tail.append(P("What the numbers show", "h2"))
        for f in facts[:4]:
            tail.append(Paragraph(f, ST["bul"], bulletText="•"))
    tail.append(Spacer(1, 6))
    when = f" dated {DATE(c['invoice_date'])}" if c.get("invoice_date") else ""
    tail.append(P(f"Based on {ven} invoice #{c.get('invoice_no', '')}{when} and the ADB sample invoice in {R['quote_no']}, "
               f"using the same delivered quantities. Monthly figures use 52 weeks ÷ 12. Quote valid through "
               f"{R['valid']:%B %-d, %Y}. To start service, call 305-754-0204. {ven} is a trademark of its owner; "
               f"America's Dust Busters is not affiliated with {ven}.", "small"))
    S.append(KeepTogether(tail))
    doc.build(S, canvasmaker=NumberedCanvas)


# ------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("input"); ap.add_argument("out_dir")
    ap.add_argument("--logo", default=os.path.join(HERE, "adb-logo-header.png"))
    a = ap.parse_args(argv)
    d = json.load(open(a.input))
    try:
        R = calc.compute(d)
    except QuoteError as e:
        print("ERROR:", e); return 2
    os.makedirs(a.out_dir, exist_ok=True)
    base = os.path.join(a.out_dir, R["quote_no"])
    out = [f"{base} - Sample Invoice.pdf"]
    build_sample_invoice(d, R, a.logo, out[0])
    if "V" in R:
        out.append(f"{base} - {R['V']['vendor']} Invoice Breakdown.pdf"); build_breakdown(d, R, a.logo, out[-1])
        out.append(f"{base} - Comparison.pdf"); build_comparison(d, R, a.logo, out[-1])
    A = R["A"]
    print(f"ADB weekly: subtotal {A['sub']}  tax {A['tax']}  total {A['total']}")
    if "S" in R:
        s = R["S"]
        print(f"{R['V']['vendor']} comparable weekly {s['v']['total']} (invoice {R['V']['total']}, not included {s['ex']['total']})")
        print(f"Savings: week {s['save_wk']} ({s['save_pct']}%)  month {s['save_mo']}  year {s['save_yr']}  first year {s['save_yr1']}")
        print(f"{R['V']['vendor']} service charge = {PCT(R['V']['svc_pct'] * 100, 2)} of other charges")
    for x in R["internal"]: print(x)
    for w in R["warnings"]: print("WARNING:", w)
    for p in out: print("WROTE:", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
