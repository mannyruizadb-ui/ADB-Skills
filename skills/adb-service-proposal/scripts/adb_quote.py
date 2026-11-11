#!/usr/bin/env python3
"""ADB quote + competitor comparison PDF builder.
Usage: python3 adb_quote.py input.json logo.png out.pdf
All money math uses Decimal, rounded half-up to cents per line, then summed.
"""
import json, sys
from decimal import Decimal as D, ROUND_HALF_UP
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, NextPageTemplate,
                                Paragraph, Spacer, Table, TableStyle, KeepTogether, PageBreak)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch

C = lambda x: D(str(x)).quantize(D("0.01"), ROUND_HALF_UP)
M = lambda x: ("-" if C(x) < 0 else "") + f"${abs(C(x)):,.2f}"
# Unit price: at least 2 decimals, more when the rate has sub-cent precision (0.125 -> $0.125, never $0.12)
def RT(x):
    r = D(str(x)).normalize(); e = max(2, -r.as_tuple().exponent)
    return f"${D(str(x)):,.{e}f}"
# Tax label: 0.07 -> 7%, 0.065 -> 6.5%, 0.0675 -> 6.75%
def PCT(t):
    v = (D(str(t)) * 100).normalize(); return f"{v:f}%"
NAVY = colors.HexColor("#15325C"); RED = colors.HexColor("#C8202E")
LIGHT = colors.HexColor("#EEF2F7"); GRID = colors.HexColor("#C9D2DE")
GREEN_TXT = colors.HexColor("#15325C")

def compute(d):
    tax = D(str(d.get("tax_rate", 0.07)))
    out = {"tax_rate": tax, "warnings": []}
    # ADB side
    adb = []
    for it in d["adb_items"]:
        q, r = D(str(it["qty"])), D(str(it["rate"]))
        adb.append({**it, "amount": C(q * r)})
    fees = []
    # Replacement billed on DELIVERED qty: items may carry repl_pct (e.g. 0.02) and repl_rate ($/piece).
    # Pieces = qty x pct rounded half-up to whole pieces, minimum 0.
    rp = D(0)
    for it in adb:
        if "repl_pct" in it:
            pcs = (D(str(it["qty"])) * D(str(it["repl_pct"]))).quantize(D("1"), ROUND_HALF_UP)
            raw = D(str(it["qty"])) * D(str(it["repl_pct"]))
            it["repl_pcs"] = int(pcs); it["repl_amt"] = C(pcs * D(str(it.get("repl_rate", 1))))
            rp += it["repl_amt"]
            out.setdefault("repl_detail", []).append(
                f"{it['name']}: {it['qty']} x {D(str(it['repl_pct']))*100:f}% = {raw:f} -> {pcs} pcs x {RT(it.get('repl_rate', 1))} = {M(it['repl_amt'])}")
            if pcs == 0 or abs(raw - pcs) >= raw * D("0.1"):   # only flag rounding that moves the bill materially
                out["warnings"].append(f"Replacement for '{it['name']}' is {raw:f} pieces/week, rounded half-up to {pcs} "
                                       f"({'NO replacement billed' if pcs == 0 else 'billed'}). Confirm with Manny.")
    if rp:
        fees.append({"name": d.get("replacement_label", "Replacement (lost/damaged goods)"), "amount": C(rp)})
    for f in d.get("adb_fees", []):            # fixed replacement lines, service charge
        fees.append({**f, "amount": C(f["amount"])})
    sub = sum(x["amount"] for x in adb) + sum(x["amount"] for x in fees)
    out.update(adb=adb, adb_fees=fees, adb_sub=sub, adb_tax=C(sub * tax),
               adb_total=sub + C(sub * tax))
    # Competitor side (as billed)
    comp = d.get("competitor")
    if comp:
        lines = []
        for it in comp["items"]:
            q, r = D(str(it["qty"])), D(str(it["rate"]))
            calc = C(q * r)
            billed = C(it.get("billed", calc))
            if billed != calc:
                out["warnings"].append(
                    f"{comp['name']} line '{it['name']}': {q} x ${r} = {M(calc)} but invoice shows {M(billed)} "
                    f"(diff {M(billed - calc)}). Using the invoice amount; confirm rate is rounded on their invoice.")
            lines.append({**it, "amount": billed})
        cfees = [{**f, "amount": C(f["amount"])} for f in comp.get("fees", [])]
        csub = sum(x["amount"] for x in lines) + sum(x["amount"] for x in cfees)
        ctax = C(comp["tax"]) if "tax" in comp else C(csub * tax)
        ctotal = csub + ctax
        if "invoice_total" in comp and C(comp["invoice_total"]) != ctotal:
            out["warnings"].append(
                f"{comp['name']} rebuilt total {M(ctotal)} does not match invoice total {M(comp['invoice_total'])}. "
                "A line, fee or tax is missing; find it before sending.")
        anames = {x["name"] for x in adb}
        matched = [it.get("match", it["name"]) for it in lines]
        for it in lines:
            m = it.get("match", it["name"])
            if m not in anames:
                out["warnings"].append(f"{comp['name']} item '{it['name']}' has no ADB match; ADB columns show a dash for it.")
            else:
                a = next(x for x in adb if x["name"] == m)
                if D(str(a["qty"])) != D(str(it["qty"])):
                    out["warnings"].append(f"Qty differs on '{m}': {comp['name']} {it['qty']} vs ADB {a['qty']}. Page 2 shows both.")
        for x in adb:
            if x["name"] not in matched:
                out["warnings"].append(f"ADB item '{x['name']}' has no {comp['name']} line; it is listed on page 2 with dashes on their side.")
        for m in set(matched):
            if matched.count(m) > 1 and m in anames:
                out["warnings"].append(f"{matched.count(m)} {comp['name']} lines match ADB '{m}'; ADB amount is shown once.")
        out.update(comp=lines, comp_fees=cfees, comp_sub=csub, comp_tax=ctax, comp_total=ctotal,
                   comp_name=comp["name"])
    out.update(adb_mo=C(out["adb_total"] * 52 / 12), adb_yr=C(out["adb_total"] * 52))
    if comp:
        out.update(comp_mo=C(out["comp_total"] * 52 / 12), comp_yr=C(out["comp_total"] * 52))
        # Savings = current vendor column minus ADB column, so every row of the table foots.
        wk = ctotal - out["adb_total"]
        out.update(save_wk=wk, save_mo=out["comp_mo"] - out["adb_mo"], save_yr=out["comp_yr"] - out["adb_yr"],
                   save_pct=(wk / ctotal * 100).quantize(D("0.1"), ROUND_HALF_UP) if ctotal else D(0))
        if wk <= 0:
            out["warnings"].append(f"ADB is NOT cheaper: ADB weekly {M(out['adb_total'])} vs {comp['name']} {M(ctotal)} "
                                   f"(difference {M(wk)}). The savings sentence is omitted and the column is labeled Difference. "
                                   "Review pricing with Manny before sending.")
    # Floor-price check
    for it in adb:
        fl = it.get("floor")
        if fl is not None and D(str(it["rate"])) < D(str(fl)):
            out["warnings"].append(f"ADB rate for '{it['name']}' ${it['rate']} is below the ${fl} floor.")
    return out

def build(d, R, logo, path):
    """Build once; if page 1 overflows, rebuild in compact mode; if it still overflows, warn."""
    for compact in ((False, True) if not d.get("compact") else (True,)):
        p1 = _build(d, R, logo, path, compact)
        if p1 == 1:
            if compact: R["warnings"].append("Page 1 was too long at normal size; rebuilt in compact mode (smaller rows). Check the render.")
            return
    R["warnings"].append("PAGE 1 OVERFLOWS onto a second page even in compact mode. Shorten 'included' or combine lines before sending.")

def _build(d, R, logo, path, compact=False):
    from reportlab.lib.utils import ImageReader
    iw, ih = ImageReader(logo).getSize()
    W, H = letter; LW = 1.15 * inch; LH = LW * d.get("logo_aspect", ih / iw)   # true aspect: never stretch the logo
    HB = max(LH, LW * 0.66)   # header block never shorter than the original layout, so a wide logo can't push the rule through the address lines
    title = d.get("doc_title", "SERVICE QUOTE")
    def header(c, doc, label=None):
        c.saveState(); top = H - 0.45 * inch
        c.drawImage(logo, 0.6 * inch, top - LH, LW, LH, mask="auto")
        c.drawImage(logo, W - 0.6 * inch - LW, top - LH, LW, LH, mask="auto")
        c.setFillColor(NAVY); c.setFont("Helvetica-Bold", 20)
        c.drawCentredString(W / 2, top - 0.36 * inch, label or title)
        c.setFont("Helvetica", 8.5); c.setFillColor(colors.HexColor("#444444"))
        c.drawCentredString(W / 2, top - 0.58 * inch, "America's Dust Busters, Inc.  ·  Star Linen Service")
        c.drawCentredString(W / 2, top - 0.72 * inch, "222 NE 68 St., Miami, FL 33138")
        c.drawCentredString(W / 2, top - 0.86 * inch, "305-754-0204  ·  mannyruiz.adb@gmail.com")
        c.setStrokeColor(RED); c.setLineWidth(2)
        c.line(0.6 * inch, top - HB - 0.12 * inch, W - 0.6 * inch, top - HB - 0.12 * inch)
        c.setFont("Helvetica", 8); c.setFillColor(colors.HexColor("#777777"))
        c.drawCentredString(W / 2, 0.42 * inch,
            "America's Dust Busters  ·  Independently owned, serving South Florida since 1988  ·  Page %d" % doc.page)
        c.restoreState()
    body = ParagraphStyle("b", fontName="Helvetica", fontSize=10, leading=13.5)
    small = ParagraphStyle("s", parent=body, fontSize=8.5, leading=11, textColor=colors.HexColor("#555555"))
    h2 = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=12, textColor=NAVY, spaceBefore=6, spaceAfter=2)
    cell = ParagraphStyle("c", fontName="Helvetica", fontSize=9.5, leading=12)
    bul = ParagraphStyle("bl", parent=body, fontSize=9.5, leading=12, leftIndent=12, bulletIndent=2)
    pad = 0.5 if compact else 2
    def ts(extra=(), head=True):
        s = [("FONT", (0, 0), (-1, -1), "Helvetica", 9.5), ("GRID", (0, 0), (-1, -1), 0.5, GRID),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), pad),
             ("BOTTOMPADDING", (0, 0), (-1, -1), pad)]
        if head:
            s += [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                  ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9.5)]
        return TableStyle(s + list(extra))
    p = d["prospect"]; S = []
    det = [["Quote no.", d["quote_no"], "Date issued", d["date"]],
           ["Prepared for", Paragraph("<br/>".join(x for x in [p["name"], p.get("contact", ""), p.get("address", "")] if x), cell),
            "Valid through", d["valid_through"]],
           ["Prepared by", "Manny Ruiz Jr., CFO", "Service", d.get("frequency", "Weekly delivery")]]
    t = Table(det, colWidths=[1.0 * inch, 3.35 * inch, 1.0 * inch, 1.95 * inch])
    t.setStyle(ts([("BACKGROUND", (0, 0), (0, -1), LIGHT), ("BACKGROUND", (2, 0), (2, -1), LIGHT),
                   ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 9.5), ("FONT", (2, 0), (2, -1), "Helvetica-Bold", 9.5)], head=False))
    S.append(t)
    S.append(Paragraph("Weekly service pricing", h2))
    rows = [["Item", "Weekly qty", "Unit price", "Weekly total"]]
    for it in R["adb"]:
        rows.append([it["name"], f"{it['qty']:,}", RT(it["rate"]), M(it["amount"])])
    for f in R["adb_fees"]:
        rows.append([f["name"], "—", "—", M(f["amount"])])
    n = len(rows)
    rows += [["Subtotal", "", "", M(R["adb_sub"])],
             [f"Sales tax ({PCT(R['tax_rate'])})", "", "", M(R["adb_tax"])],
             ["Weekly total", "", "", M(R["adb_total"])]]
    t = Table(rows, colWidths=[3.4 * inch, 1.2 * inch, 1.2 * inch, 1.5 * inch])
    t.setStyle(ts([("ALIGN", (1, 0), (-1, -1), "RIGHT"), ("FONT", (0, n), (-1, n), "Helvetica-Bold", 9.5),
                   ("BACKGROUND", (0, n), (-1, n + 1), LIGHT), ("BACKGROUND", (0, n + 2), (-1, n + 2), RED),
                   ("TEXTCOLOR", (0, n + 2), (-1, n + 2), colors.white), ("FONT", (0, n + 2), (-1, n + 2), "Helvetica-Bold", 10.5)]))
    S.append(t)
    if d.get("replacement_note"):
        S.append(Spacer(1, 2)); S.append(Paragraph(d["replacement_note"], small))
    blk = [Paragraph("Monthly and annual cost", h2)]
    if "comp" in R:
        if R["save_wk"] > 0:
            blk.append(Paragraph(f"Switching to ADB saves <b>{M(R['save_yr'])} a year ({R['save_pct']}%)</b> against current service.", body))
        rows = [["Period", "Current vendor", "ADB", "Savings" if R["save_wk"] > 0 else "Difference"],
                ["Weekly", M(R["comp_total"]), M(R["adb_total"]), M(R["save_wk"])],
                ["Monthly (52 wks ÷ 12)", M(R["comp_mo"]), M(R["adb_mo"]), M(R["save_mo"])],
                ["Annual (52 wks)", M(R["comp_yr"]), M(R["adb_yr"]), M(R["save_yr"])]]
        cw = [2.5 * inch, 1.6 * inch, 1.6 * inch, 1.6 * inch]
    else:
        rows = [["Period", "ADB"], ["Weekly", M(R["adb_total"])],
                ["Monthly (52 wks ÷ 12)", M(R["adb_mo"])], ["Annual (52 wks)", M(R["adb_yr"])]]
        cw = [3.65 * inch, 3.65 * inch]
    t = Table(rows, colWidths=cw); t.setStyle(ts([("ALIGN", (1, 0), (-1, -1), "RIGHT")]))
    blk += [Spacer(1, 3), t, Spacer(1, 1), Paragraph("All figures include sales tax.", small)]
    S.append(KeepTogether(blk))
    inc = d.get("included") or [
        "First month of service free",
        "Weekly pickup and delivery by the same driver each week",
        "Laundered in ADB's own Miami plant, independently owned since 1988",
        "Par levels set with you and adjusted as volume changes",
        "Same-day fix for any short delivery; callback within one business day",
        "Per-unit pricing with no hidden fees; replacement billed on what we deliver",
        "Flexible terms: month-to-month or a 12 to 60 month agreement"]
    ic = [Paragraph(x, bul, bulletText="•") for x in inc]
    if len(ic) % 2: ic.append(Paragraph("", bul))
    it2 = Table([ic[i:i + 2] for i in range(0, len(ic), 2)], colWidths=[3.65 * inch, 3.65 * inch])
    it2.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                             ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    S.append(KeepTogether([Paragraph("What's included", h2), it2]))
    acc = [Paragraph("Acceptance", h2), Paragraph("Sign below to accept this quote and we'll schedule your first delivery.", body), Spacer(1, 4)]
    rows = [["", p["name"], "America's Dust Busters, Inc."], ["Name / Title", "", "Manny Ruiz Jr., CFO"], ["Signature", "", ""], ["Date", "", ""]]
    t = Table(rows, colWidths=[1.1 * inch, 3.1 * inch, 3.1 * inch], rowHeights=[None, 19, 28, 19])
    t.setStyle(ts([("BACKGROUND", (0, 1), (0, -1), LIGHT), ("FONT", (0, 1), (0, -1), "Helvetica-Bold", 9.5)]))
    acc.append(t); S.append(KeepTogether(acc))
    from reportlab.platypus.flowables import Flowable
    end1 = {}
    class _Mark(Flowable):
        def wrap(self, *a): return (0, 0)
        def draw(self): end1["page"] = self.canv.getPageNumber()
    S.append(_Mark())
    # Page 2: line-by-line comparison
    if "comp" in R and d.get("include_comparison_page", True):
        S.append(NextPageTemplate("comp")); S.append(PageBreak())
        S.append(Paragraph(f"Line-by-line: {R['comp_name']} invoice vs. ADB", h2))
        rows = [["Item", "Qty", f"{R['comp_name']} rate", f"{R['comp_name']} amount", "ADB rate", "ADB amount"]]
        amap = {x["name"]: x for x in R["adb"]}; shown = set()
        for c in R["comp"]:
            k = c.get("match", c["name"]); a = amap.get(k)
            q = f"{c['qty']:,}"
            if a and D(str(a["qty"])) != D(str(c["qty"])) and k not in shown:
                q = Paragraph(f"{c['qty']:,}<br/><font size=7>ADB {a['qty']:,}</font>", ParagraphStyle("q", parent=cell, alignment=2))
            if a and k in shown:      # second competitor line for the same ADB item: don't count ADB twice
                ar, aa = "", "incl. above"
            else:
                ar, aa = (RT(a["rate"]), M(a["amount"])) if a else ("—", "—")
            rows.append([Paragraph(c["name"], cell), q, RT(c["rate"]), M(c["amount"]), ar, aa])
            if a: shown.add(k)
        for a in R["adb"]:            # ADB items with no competitor line must still appear so the ADB column foots
            if a["name"] not in shown:
                rows.append([Paragraph(a["name"], cell), f"{a['qty']:,}", "—", "—", RT(a["rate"]), M(a["amount"])])
        for f in R["comp_fees"]:
            rows.append([Paragraph(f["name"] + f" ({R['comp_name']})", cell), "", "", M(f["amount"]), "", "—"])
        for f in R["adb_fees"]:
            rows.append([Paragraph(f["name"] + " (ADB)", cell), "", "", "—", "", M(f["amount"])])
        n = len(rows)
        rows += [["Subtotal", "", "", M(R["comp_sub"]), "", M(R["adb_sub"])],
                 [f"Sales tax ({PCT(R['tax_rate'])})", "", "", M(R["comp_tax"]), "", M(R["adb_tax"])],
                 ["Weekly total", "", "", M(R["comp_total"]), "", M(R["adb_total"])]]
        t = Table(rows, colWidths=[2.45 * inch, 0.6 * inch, 1.0 * inch, 1.15 * inch, 0.9 * inch, 1.2 * inch])
        t.setStyle(ts([("ALIGN", (1, 0), (-1, -1), "RIGHT"), ("FONT", (0, n), (-1, n), "Helvetica-Bold", 9.5),
                       ("BACKGROUND", (0, n), (-1, n + 1), LIGHT), ("BACKGROUND", (0, n + 2), (-1, n + 2), NAVY),
                       ("TEXTCOLOR", (0, n + 2), (-1, n + 2), colors.white), ("FONT", (0, n + 2), (-1, n + 2), "Helvetica-Bold", 10)]))
        S.append(t)
        if d.get("comparison_notes"):
            S.append(Paragraph("How to read this", h2))
            for x in d["comparison_notes"]:
                S.append(Paragraph(x, bul, bulletText="•"))
        S.append(Spacer(1, 4))
        S.append(Paragraph(f"{R['comp_name']} figures are taken from the invoice you provided"
                           f"{' dated ' + d['competitor_invoice_date'] if d.get('competitor_invoice_date') else ''}.", small))
    tm = 0.45 * inch + HB + 0.25 * inch
    doc = BaseDocTemplate(path, pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch,
                          topMargin=tm, bottomMargin=0.6 * inch,
                          title=f"{title.title()} - {p['name']}", author="America's Dust Busters, Inc.")
    fr = lambda: Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate("quote", [fr()], onPage=lambda c, dd: header(c, dd)),
                          PageTemplate("comp", [fr()], onPage=lambda c, dd: header(c, dd, "COST COMPARISON"))])
    doc.build(S)
    return end1.get("page")

if __name__ == "__main__":
    d = json.load(open(sys.argv[1])); R = compute(d)
    build(d, R, sys.argv[2], sys.argv[3])
    print(json.dumps({k: str(v) for k, v in R.items() if k.startswith(("adb_sub", "adb_tax", "adb_total", "comp_sub",
          "comp_tax", "comp_total", "comp_mo", "comp_yr", "save", "adb_mo", "adb_yr"))}, indent=1))
    for x in R.get("repl_detail", []): print("REPLACEMENT (internal):", x)
    for w in R["warnings"]: print("WARNING:", w)
