---
name: "adb-service-proposal"
description: "Build ADB's standard priced quote PDF, with or without a line-by-line comparison against the prospect's current vendor invoice. Use for build a proposal, quote, mock invoice, price this account, or compare us to their invoice."
---

# ADB Service Proposal and Competitor Comparison

Every quote ADB sends must look identical (same layout, same sections, same order, same file naming) and the math must be exact. Only the customer, items, quantities and prices change. A pricing error either loses margin for a year or kills trust. Same engine, same layout, every time.

## 1. Inputs

Required before building (ask in ONE message for whatever is missing, never invent a price):
- Prospect name (address if known; never guess an address from a listing site without saying so)
- Each ADB line: item, weekly qty, unit price. Manny sets prices per customer on every quote (they change with the account and the competitor). Use exactly what he gives. Never suggest, default, or comment on a price.
- Replacement terms per item: either % of delivered qty at $/piece (standard: 2% napkins and towels, 4% aprons, billed at $1.00/piece) or a fixed weekly dollar line Manny names
- Service charge (ADB standard is $15.95/week; include it unless Manny says otherwise, and say you included it)

Optional:
- Competitor invoice (photo, PDF, or typed lines). If given, ALSO run the invoice breakdown (section 3) and build the comparison page.
- Contact name and title, delivery frequency (default weekly), start date, county (for tax)

## 2. Fixed business rules

- Sender: America's Dust Busters, Inc. · Star Linen Service · 222 NE 68 St., Miami, FL 33138 · 305-754-0204 · amerdust@comcast.net. Prepared by Manny Ruiz, CFO.
- Say "independently owned," never "family owned."
- Never claim TRSA or HLAC certification. Never name ADB's suppliers.
- ADB bills replacement on what it DELIVERS, not on total inventory assigned. That is a real difference from the nationals; state it once on the quote, plainly.
- Every quote includes ADB's first month of service free (default first bullet under What's included). Drop it only if Manny says so for that customer.
- Sales tax: Florida 6% + county surtax. Miami-Dade and Broward are 7% total. For Palm Beach or any other county, look up the current surtax before building (do not assume). Linen and mat rental is taxable. ALWAYS show subtotal, tax, and total as separate lines on BOTH sides of a comparison. A comparison whose columns don't foot to the totals looks padded.
- Monthly = weekly × 52 ÷ 12. Annual = weekly × 52. Never 4 weeks per month.
- Do not disparage competitors. Facts from their own invoice only. No "overcharged," no "rip-off."
- Do not expose ADB's internal replacement formula per line on the client document. Show the replacement total as one line; the policy sentence explains it.
- Default quote number: ADB-YYYY-MMDD-INITIALS of prospect. Valid 30 days. State both as placeholders you set.

## 3. Competitor invoice breakdown (run whenever an invoice is provided)

Load the adb-competitor-invoice-breakdown skill if available and follow it. If it is not available, at minimum:
1. Transcribe every line exactly as billed: item, qty, rate, amount, plus every fee, surcharge, tax and the invoice total.
2. Recompute qty × rate for every line. Any mismatch goes in "billed" with the invoice amount and gets flagged.
3. Rebuild the invoice total. If it does not match, a line is missing. Find it before building anything.
4. Classify each fee: per-delivery rental, inventory-based (% of Inv, ARC, Inventory Maintenance, Loss Protection, Min Bill), percentage fee (service %, loss protection %), or flat (service, energy, environmental, admin, stop minimum).
5. Compute the competitor's effective cost per DELIVERED piece by item (internal only).

## 4. Build the PDF (always PDF, always this engine)

1. Logo: ADB's refreshed vector logo lives on artifact https://claude.ai/artifact/3sHCm927tNoLzHiZRPcyjD as asset 522f974ce1af0a3f173947ceb6576d78. Fetch it with the Artifact tool (action read, url, path = that asset id), then render: `rsvg-convert -w 1200 <svg> -o logo_t.png`. Never crop a logo from a screenshot. Never ask Manny for the logo. Logo goes in BOTH top corners.
2. Write the engine below to the scratchpad as adb_quote.py (only if not already there). Install reportlab if missing.
3. Write the input JSON (schema below) and run: `python3 adb_quote.py input.json logo_t.png "ADB Quote <Customer Name>.pdf"`. The file name is ALWAYS exactly `ADB Quote <Customer Name>.pdf` (e.g. `ADB Quote La Frontera.pdf`), with the customer name as Manny says it. Nothing else in the name changes: no dates, versions, underscores or suffixes. A revised quote overwrites the same name.
4. Read every WARNING line. Each one goes into the internal notes.
5. Render page 1 (and 2 if present) with `pdftoppm -r 70 -png` and look at it. Page 1 must be exactly one page. Fix overflow before sending.
6. Send the PDF with SendUserFile. Not a doc, not an artifact, unless Manny asks.

Input JSON schema:
```json
{"quote_no":"ADB-2026-1110-CGSC","date":"November 10, 2026","valid_through":"December 10, 2026",
 "prospect":{"name":"","contact":"Name, Title","address":""},
 "frequency":"Weekly delivery","tax_rate":0.07,
 "adb_items":[{"name":"Napkins","qty":1200,"rate":0.11,"repl_pct":0.02,"repl_rate":1.00},
              {"name":"Floor mats (3x10)","qty":4,"rate":8.00}],
 "adb_fees":[{"name":"Service charge","amount":15.95}],
 "replacement_note":"Replacement is billed on pieces ADB delivers each week, not on total inventory assigned to your account.",
 "competitor":{"name":"Alsco","invoice_total":616.49,
   "items":[{"name":"Floor mats (3x10)","qty":4,"rate":15.05,"billed":60.18}],
   "fees":[{"name":"Inventory maintenance (billed on par)","amount":23.40}]},
 "competitor_invoice_date":"Oct 28, 2026",
 "comparison_notes":["Plain one-line facts a manager can verify on their own invoice."]}
```
- Competitor item names must match ADB item names (or set "match") so rows line up.
- Use "billed" only when the invoice amount differs from qty × rate.
- Set competitor "tax" to the exact tax on their invoice if shown; otherwise the engine applies tax_rate.
- Omit "competitor" for a straight quote; the engine drops the savings columns and page 2.
- Comparison notes: 2 to 4 bullets, each a fact from their invoice, e.g. "Your invoice bills replacement on 600 towels in inventory; ADB bills on the 200 delivered." No adjectives.

Engine (copy exactly):
```python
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
M = lambda x: f"${C(x):,.2f}"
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
            it["repl_pcs"] = int(pcs); it["repl_amt"] = C(pcs * D(str(it.get("repl_rate", 1))))
            rp += it["repl_amt"]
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
        out.update(comp=lines, comp_fees=cfees, comp_sub=csub, comp_tax=ctax, comp_total=ctotal,
                   comp_name=comp["name"])
        wk = ctotal - out["adb_total"]
        out.update(save_wk=wk, save_mo=C(wk * 52 / 12), save_yr=C(wk * 52),
                   save_pct=(wk / ctotal * 100).quantize(D("0.1")) if ctotal else D(0))
    out.update(adb_mo=C(out["adb_total"] * 52 / 12), adb_yr=C(out["adb_total"] * 52))
    if comp:
        out.update(comp_mo=C(out["comp_total"] * 52 / 12), comp_yr=C(out["comp_total"] * 52))
    # Floor-price check
    for it in adb:
        fl = it.get("floor")
        if fl is not None and D(str(it["rate"])) < D(str(fl)):
            out["warnings"].append(f"ADB rate for '{it['name']}' ${it['rate']} is below the ${fl} floor.")
    return out

def build(d, R, logo, path):
    W, H = letter; LW = 1.15 * inch; LH = LW * d.get("logo_aspect", 0.66)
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
        c.drawCentredString(W / 2, top - 0.86 * inch, "305-754-0204  ·  amerdust@comcast.net")
        c.setStrokeColor(RED); c.setLineWidth(2)
        c.line(0.6 * inch, top - LH - 0.12 * inch, W - 0.6 * inch, top - LH - 0.12 * inch)
        c.setFont("Helvetica", 8); c.setFillColor(colors.HexColor("#777777"))
        c.drawCentredString(W / 2, 0.42 * inch,
            "America's Dust Busters  ·  Independently owned, serving South Florida since 1988  ·  Page %d" % doc.page)
        c.restoreState()
    body = ParagraphStyle("b", fontName="Helvetica", fontSize=10, leading=13.5)
    small = ParagraphStyle("s", parent=body, fontSize=8.5, leading=11, textColor=colors.HexColor("#555555"))
    h2 = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=12, textColor=NAVY, spaceBefore=6, spaceAfter=2)
    cell = ParagraphStyle("c", fontName="Helvetica", fontSize=9.5, leading=12)
    bul = ParagraphStyle("bl", parent=body, fontSize=9.5, leading=12, leftIndent=12, bulletIndent=2)
    def ts(extra=(), head=True):
        s = [("FONT", (0, 0), (-1, -1), "Helvetica", 9.5), ("GRID", (0, 0), (-1, -1), 0.5, GRID),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
        if head:
            s += [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                  ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9.5)]
        return TableStyle(s + list(extra))
    p = d["prospect"]; S = []
    det = [["Quote no.", d["quote_no"], "Date issued", d["date"]],
           ["Prepared for", Paragraph("<br/>".join(x for x in [p["name"], p.get("contact", ""), p.get("address", "")] if x), cell),
            "Valid through", d["valid_through"]],
           ["Prepared by", "Manny Ruiz, CFO", "Service", d.get("frequency", "Weekly delivery")]]
    t = Table(det, colWidths=[1.0 * inch, 3.35 * inch, 1.0 * inch, 1.95 * inch])
    t.setStyle(ts([("BACKGROUND", (0, 0), (0, -1), LIGHT), ("BACKGROUND", (2, 0), (2, -1), LIGHT),
                   ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 9.5), ("FONT", (2, 0), (2, -1), "Helvetica-Bold", 9.5)], head=False))
    S.append(t)
    S.append(Paragraph("Weekly service pricing", h2))
    rows = [["Item", "Weekly qty", "Unit price", "Weekly total"]]
    for it in R["adb"]:
        rows.append([it["name"], f"{it['qty']:,}", f"${D(str(it['rate'])):,.2f}", M(it["amount"])])
    for f in R["adb_fees"]:
        rows.append([f["name"], "—", "—", M(f["amount"])])
    n = len(rows)
    rows += [["Subtotal", "", "", M(R["adb_sub"])],
             [f"Sales tax ({R['tax_rate']*100:.0f}%)", "", "", M(R["adb_tax"])],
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
        blk.append(Paragraph(f"Switching to ADB saves <b>{M(R['save_yr'])} a year ({R['save_pct']}%)</b> against current service.", body))
        rows = [["Period", "Current vendor", "ADB", "Savings"],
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
    rows = [["", p["name"], "America's Dust Busters, Inc."], ["Name / Title", "", "Manny Ruiz, CFO"], ["Signature", "", ""], ["Date", "", ""]]
    t = Table(rows, colWidths=[1.1 * inch, 3.1 * inch, 3.1 * inch], rowHeights=[None, 19, 28, 19])
    t.setStyle(ts([("BACKGROUND", (0, 1), (0, -1), LIGHT), ("FONT", (0, 1), (0, -1), "Helvetica-Bold", 9.5)]))
    acc.append(t); S.append(KeepTogether(acc))
    # Page 2: line-by-line comparison
    if "comp" in R and d.get("include_comparison_page", True):
        S.append(NextPageTemplate("comp")); S.append(PageBreak())
        S.append(Paragraph(f"Line-by-line: {R['comp_name']} invoice vs. ADB", h2))
        rows = [["Item", "Qty", f"{R['comp_name']} rate", f"{R['comp_name']} amount", "ADB rate", "ADB amount"]]
        amap = {x["name"]: x for x in R["adb"]}
        for c in R["comp"]:
            a = amap.get(c.get("match", c["name"]))
            rows.append([Paragraph(c["name"], cell), f"{c['qty']:,}", f"${D(str(c['rate'])):,.2f}", M(c["amount"]),
                         f"${D(str(a['rate'])):,.2f}" if a else "—", M(a["amount"]) if a else "—"])
        for f in R["comp_fees"]:
            rows.append([Paragraph(f["name"] + f" ({R['comp_name']})", cell), "", "", M(f["amount"]), "", "—"])
        for f in R["adb_fees"]:
            rows.append([Paragraph(f["name"] + " (ADB)", cell), "", "", "—", "", M(f["amount"])])
        n = len(rows)
        rows += [["Subtotal", "", "", M(R["comp_sub"]), "", M(R["adb_sub"])],
                 [f"Sales tax ({R['tax_rate']*100:.0f}%)", "", "", M(R["comp_tax"]), "", M(R["adb_tax"])],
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
    tm = 0.45 * inch + LH + 0.25 * inch
    doc = BaseDocTemplate(path, pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch,
                          topMargin=tm, bottomMargin=0.6 * inch,
                          title=f"{title.title()} - {p['name']}", author="America's Dust Busters, Inc.")
    fr = lambda: Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate("quote", [fr()], onPage=lambda c, dd: header(c, dd)),
                          PageTemplate("comp", [fr()], onPage=lambda c, dd: header(c, dd, "COST COMPARISON"))])
    doc.build(S)

if __name__ == "__main__":
    d = json.load(open(sys.argv[1])); R = compute(d)
    build(d, R, sys.argv[2], sys.argv[3])
    print(json.dumps({k: str(v) for k, v in R.items() if k.startswith(("adb_sub", "adb_tax", "adb_total", "comp_sub",
          "comp_tax", "comp_total", "save", "adb_mo", "adb_yr"))}, indent=1))
    for w in R["warnings"]: print("WARNING:", w)
```

## 5. Reply format (in chat, after sending the PDF)

One line on what was sent and the weekly total. Then **Internal notes for Manny** (never in the PDF):
- Weekly / monthly / annual ADB total; savings $ and % if compared
- Assumptions set (quote no., validity, tax county, service charge, replacement terms)
- Every engine WARNING, rewritten in plain English
- Competitor effective cost per delivered piece for the 2 to 3 biggest items, vs ADB's all-in price
- Red flags: quantities that don't fit the prospect's size, quantities from a verbal estimate rather than a par count or invoice, a contact name missing
- If a contract is in play: its end date, renewal length, notice window and estimated cancellation charge, if known (see the breakdown skill). Net first-year savings after any cancellation charge and signing bonus.

Keep it short. No recap of steps.