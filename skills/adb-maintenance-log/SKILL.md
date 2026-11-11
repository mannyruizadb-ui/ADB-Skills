---
name: "adb-maintenance-log"
description: "Turn a mechanic's rough repair notes or texts into clean, structured maintenance log entries for ADB's laundry equipment and trucks. Use when Manny says 'log this repair', 'maintenance log', or pastes mechanic notes."
---

# Maintenance Log Entry

## 1. Name & Trigger
- Name: **Maintenance Log Entry**
- Trigger phrases: "log this repair", "maintenance log", or Manny pasting mechanic notes, texts, or an invoice description.
- Input: free-form notes (can be messy, abbreviated, Spanglish, multiple repairs in one message). Optional: vendor invoice text.

## 2. Context
- Company: America's Dust Busters (ADB), Miami-Dade commercial laundry plant plus delivery fleet. Logs feed ADB_MaintenanceTrack (and the historical Excel repair log).
- Equipment on the floor: 4× ADC AD-200 dryers, 5× Milnor washers, 1× Chicago Dryer King Edge ironer, 1× Skyline folder.
- Fleet: Ford E-450 delivery trucks, including Trucks 2, 4, and 11.
- Mechanics: Manlito (in-house lead), Dex (also bills as an independent vendor), Pa, David, Hassan.
- Vendors: ADC, Milnor, WashServ, Chicago Dryer, Sunbelt Auto, Grainger, Allen-Bradley, Dex (independent).
- Why it matters: clean logs show which machines keep breaking, what parts to stock, and what repairs cost, which feeds cost-per-unit and repair-vs-replace decisions.

## 3. Instructions
1. Split the notes into one entry per repair per asset.
2. Map shorthand to the real asset name ("dryer 3", "D3", "the ADC #3" → ADC AD-200 Dryer #3; "T11" → Truck 11). If the asset can't be identified with confidence, write UNKNOWN and flag it.
3. Map the mechanic and vendor to the lists above. If a name isn't on the list, keep it as written and flag it.
4. Classify each entry: Repair, Preventive Maintenance, Inspection, or Parts Order.
5. Capture part names and part numbers exactly as written. Never invent a part number or a cost; leave the field blank and flag it.
6. Compute total cost = parts + labor only when both are given.
7. Set Status: Completed, Waiting on Parts, or Needs Follow-Up. If the notes suggest a repeat failure ("again", "same issue", "otra vez"), flag it as a repeat issue.
8. Dates: write every date as YYYY-MM-DD. Use the date in the notes; if none, use today's date and flag it.
9. In-house repairs (Manlito, Pa, David, Hassan) have no labor invoice: leave Labor $ blank and set Total $ = Parts $. Dex billing as a vendor is not in-house; use his invoice amount.

## 4. Output Format
Return exactly three parts:

**1. Log table** (Markdown):
| Date | Asset | Type | Mechanic | Vendor | Problem | Work Done | Parts (Part #) | Parts $ | Labor $ | Total $ | Status |

**2. CSV block** with the same columns in the same order, in a code block, ready to paste into Excel or import into MaintenanceTrack. One header row. Wrap every text field in double quotes and double any quote inside it (""), so commas in notes don't break columns. Money as plain numbers (125.50, no $ or commas); blank when unknown.

**3. Flags for Manny:** bullets for unknown assets/names, missing costs or part numbers, assumed dates, and repeat failures. If none, write "No flags."