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

- Sender: America's Dust Busters, Inc. · Star Linen Service · 222 NE 68 St., Miami, FL 33138 · 305-754-0204 · mannyruiz.adb@gmail.com. Prepared by Manny Ruiz Jr., CFO.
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
2. Copy `scripts/adb_quote.py` from this skill's folder to the scratchpad (only if not already there). Install reportlab if missing. Never retype or edit the engine; it is tested in the ADB-Skills repo.
3. Write the input JSON (schema below) and run: `python3 adb_quote.py input.json logo_t.png "ADB Quote <Customer Name>.pdf"`. The file name is ALWAYS exactly `ADB Quote <Customer Name>.pdf` (e.g. `ADB Quote La Frontera.pdf`), with the customer name as Manny says it. Nothing else in the name changes: no dates, versions, underscores or suffixes. A revised quote overwrites the same name.
4. Read every WARNING line. Each one goes into the internal notes.
5. Render every page with `pdftoppm -r 70 -png` and look at it. Page 1 must be exactly one page. The engine automatically rebuilds in compact mode if page 1 spills; if it still prints `PAGE 1 OVERFLOWS`, shorten `included` or combine lines (ask Manny which), then rebuild.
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
- Competitor item names must match ADB item names (or set "match" on the competitor line to the ADB name) so rows line up. An ADB item with no competitor line still gets its own row on page 2; a second competitor line matched to the same ADB item shows "incl. above". Each case prints a WARNING; read it.
- Use "billed" only when the invoice amount differs from qty × rate.
- Set competitor "tax" to the exact tax on their invoice if shown (0 if their invoice shows no tax); otherwise the engine applies tax_rate to their side too.
- Omit "competitor" for a straight quote; the engine drops the savings columns and page 2.
- Comparison notes: 2 to 4 bullets, each a fact from their invoice, e.g. "Your invoice bills replacement on 600 towels in inventory; ADB bills on the 200 delivered." No adjectives.
- Optional keys (leave out unless needed): `floor` on an ADB item (minimum rate; a WARNING fires if the quoted rate is below it), `included` (replaces the What's included bullets), `replacement_label`, `doc_title` (default SERVICE QUOTE), `include_comparison_page` (default true), `compact` (force compact rows), `logo_aspect` (normally read from the PNG; don't set it).

What the engine guarantees (tested in the repo, `tests/adb-service-proposal/`):
- Every column on both pages foots to its subtotal, tax and total.
- Unit prices print at full precision ($0.125, never a rounded $0.12 beside a total computed at $0.125); the tax label shows the exact rate (6.5%, 7%).
- Savings rows are the vendor column minus the ADB column, so they foot to the cent. If ADB is not cheaper, the savings sentence is dropped, the column reads "Difference", and a WARNING fires. Never send that quote without Manny's review.
- Replacement pieces = delivered qty × % rounded half-up per item (can round to 0). The console prints a `REPLACEMENT (internal):` line per item and warns when rounding moves it 10% or more or to 0. These lines are internal only.
- Annual figures assume 52 paid weeks and do not subtract the free first month. If Manny wants first-year figures net of the free month, say so in the internal notes; don't change the PDF.

## 5. Reply format (in chat, after sending the PDF)

One line on what was sent and the weekly total. Then **Internal notes for Manny** (never in the PDF):
- Weekly / monthly / annual ADB total; savings $ and % if compared
- Assumptions set (quote no., validity, tax county, service charge, replacement terms)
- Every engine WARNING and REPLACEMENT line, rewritten in plain English
- Competitor effective cost per delivered piece for the 2 to 3 biggest items, vs ADB's all-in price
- Red flags: quantities that don't fit the prospect's size, quantities from a verbal estimate rather than a par count or invoice, a contact name missing
- If a contract is in play: its end date, renewal length, notice window and estimated cancellation charge, if known (see the breakdown skill). Net first-year savings after any cancellation charge and signing bonus.

Keep it short. No recap of steps.