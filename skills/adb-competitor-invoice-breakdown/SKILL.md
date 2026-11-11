---
name: "adb-competitor-invoice-breakdown"
description: "Decode a prospect's current linen or mat invoice or contract (Alsco, Cintas, UniFirst, Aramark, ImageFirst) line by line, find inventory-based and hidden charges, and compute true cost per delivered piece."
---

# Competitor Invoice Breakdown

Use when Manny shares a competitor invoice, says "break down this invoice" or "what are they paying," or before any comparison quote.

Goal: turn a national vendor's invoice into (1) an exact, footing transcript, (2) the true cost per piece the customer actually receives, and (3) the facts Manny can say out loud and defend. Everything here is internal analysis; the client-facing output is the comparison page built by adb-service-proposal.

## 1. Transcribe exactly
- Read the invoice image or PDF. Capture: vendor, invoice date, account/route number, service frequency, every line (item code, description, qty, rate, amount), every fee or surcharge, tax, total.
- Note columns that reveal billing basis: "Inv", "Inventory", "Par", "Min Bill", "Min Inv.", "ARC", "%", asterisks (**) next to a quantity.
- If anything is unreadable, list it and ask. Never guess a number.

## 2. Verify the math
- Recompute qty × rate per line. Report every mismatch with the difference. Rates are often rounded on the invoice; say so, don't accuse.
- Sum lines + fees + tax and compare to the printed total. If it doesn't match, find the missing piece before going further.
- Check whether percentage fees are computed on a subtotal that already includes other fees (fee stacking).

## 3. Classify every charge

| Type | What it looks like on the invoice | How it is calculated |
|---|---|---|
| Rental | item lines | delivered or billed qty × rate |
| Inventory-based replacement | "Auto Replacement", "ARC", "X% of Inv @ $Y", "Lost Replacement" | assigned inventory × % × replacement value, every cycle |
| Inventory maintenance | "Inventory Maintenance", "Linen Management" | per piece held in inventory (Alsco example ≈ $0.077/piece/week) |
| Loss/damage protection | "Loss Protection", "Linen Protection" | % of weekly linen charge (one South Florida vendor: 25%) |
| Minimum billing | "Min Bill", "Min Inv", asterisked qty, "deficit" | bills at least 50 to 100% of assigned inventory even if fewer soiled pieces return |
| Lost/damaged at replacement value | "Lost", "Damaged", "Unreturned" | pieces × full replacement value (mats can be $68 to $155) |
| Percentage fee | "Service Fee 5%" | % of invoice subtotal |
| Flat fees | Service, Energy, Environmental, Admin, Fuel, DEFE, Delivery, Stop minimum | per invoice or per delivery |
| Garment extras | Prep, Emblem, Make-up, Size change | per garment |

Inventory is typically 3 to 5 times weekly usage (pieces at the customer, on the truck, in the plant). That is why a small % on inventory costs far more than it sounds.

## 4. Back out the true cost per delivered piece
For each item:
1. Inventory = inventory-based charge ÷ (% × replacement value), or ÷ maintenance rate per piece. If the invoice shows the inventory count, use it.
2. Allocate flat and percentage fees across items by their share of rental dollars.
3. Effective rate = (rental + its inventory charges + its share of fees) ÷ pieces actually delivered.
4. Compare to ADB's all-in rate for the same item (ADB rate + ADB replacement per piece + share of ADB service charge).

Worked example (Alsco 2025 published rates): 200 bar towels delivered at $0.20 = $40.00. Inventory 600. Replacement 3% × 600 × $0.78 = $14.04. Service fee 5% of $54.04 = $2.70. Total $56.74 ÷ 200 = $0.284 per delivered towel, 42% above the quoted $0.20.

Run all of this in Python with Decimal, not mental math.

## 5. Contract exposure (if Manny has the agreement or the customer knows its terms)
Pull: start or installation date, term, auto-renewal length, notice window and method (usually certified mail), cancellation formula, buyout of logo mats and custom items.
Known patterns from public contracts (verify against the actual agreement every time):
- Cintas: 60-month term on recent forms; cancellation for convenience = weeks of rental by contract age, e.g. 50 weeks in months 1 to 12, 36 in 13 to 18, 23 in 19 to 24, 10 after 24; logo mats bought back at replacement value.
- Alsco: 2 to 5 year terms, 5-year forms auto-renew without 90 days written notice; early termination about half of the remaining term's charges; damages often based on average weekly charges before termination.
- Aramark: 36 months, yearly auto-renew with 60 days notice; damages 25% of avg monthly charges × months remaining; 5% yearly increases allowed.
- ImageFirst: 60 months, 90 days notice; 40% × weeks remaining.
- Florida's renewal-notice statute (s. 501.165) covers consumers only. For businesses, the contract governs.
Compute: latest notice date, estimated cancellation charge, net first-year savings = annual savings − cancellation charge + ADB signing bonus (only if Manny states one). Say clearly this is not legal advice and the customer should have counsel read the contract.

## 6. Red flags to report (facts only)
1. Charges based on inventory or par instead of deliveries, and any sign the par was raised after a busy week.
2. Minimum-bill top-ups: billed qty above soil count.
3. Items billed that were not delivered.
4. Stacked fees: service + energy + environmental + admin on one invoice; % fees calculated on a subtotal with fees.
5. Rate increases between contract anniversaries, or new item codes with no service change.
6. Replacement charges above the contract's stated replacement value.
7. Multiple invoices: compare rates week to week and flag any creep.

## 7. Output
In chat, internal only:
- **Transcript table** with a ✓ or the difference on each line, and the rebuilt total vs printed total
- **Charge map**: each fee, its type, its basis, weekly $ and annual $
- **True cost per delivered piece** for each item vs ADB's all-in price
- **Contract exposure** (if available)
- **What Manny can say**: 2 to 4 one-line facts the prospect can verify on their own invoice
- **Questions to ask the prospect**: inventory/par count, last 4 to 8 invoices, signed agreement and amendments, contract end date
Then offer to build the comparison quote with adb-service-proposal, and hand it the transcribed lines ready for the "competitor" JSON block.

Language rules: never "overcharged," "scam," or "rip-off." State what the invoice shows. Allegations from lawsuits or press (e.g. City of Laurel v. Cintas, the Alsco Aspen counterclaim) are allegations; only mention them if Manny asks, and label them as such.