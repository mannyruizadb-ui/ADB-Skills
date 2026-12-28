# ADB Company Facts (source of truth)

Every skill in `skills/` that states a company fact must match this file. Claude skills are uploaded
one at a time and cannot read each other's files, so each skill carries its own copy of the facts it
needs. When a fact changes, change it here first, then update every skill that uses it
(`grep -rn "<old value>" skills/`), then run `python3 scripts/validate_skills.py`.

## Identity
- Two companies, one operation:
  - America's Dust Busters, Inc. — "The Floor Mat People" (floor mats, mops)
  - Star Linen Service — "The Linen People" (linen)
- Ownership: independently owned. Never "family owned."
- Serving South Florida since 1988
- Address: 222 NE 68th St, Miami, FL 33138
- Phone: 305-754-0204 (office). Manny's direct line, for emails he signs: 305-218-6111
- Email: mannyruiz.adb@gmail.com (decided Nov 11, 2026) for quotes and agreements. Blog posts use info@americasdustbusters.com (decided Dec 5, 2026: matches the website domain).
- CFO (prepared-by on quotes): Manny Ruiz (Dec 5, 2026: no "Jr." anywhere). Blog byline: "Manny A. Ruiz, CFO of America's Dust Busters" (Dec 5, 2026; no "Jr.").
- Size claim (Dec 4, 2026): "the largest independently owned floor mat and linen company in South Florida" (backed by mat purchase volume).
- Website: americasdustbusters.com

## Operations
- Own laundry plant and delivery fleet in Miami
- Service area: Miami-Dade, Broward, Palm Beach

## Products
Floor mats (2x3, 3x5, 4x6, 3x10, 5x7, scraper, custom logo), napkins, tablecloths, kitchen towels, bar mops,
aprons, chef coats, dust mops, wet mops, microfiber mops, shop towels (mechanic towels).

## Commercial terms
- First month of service free for new accounts **on a service agreement (the 60-month agreement only, never month to month)** (quotes show it separately as "a $X value" = one month of ADB's price). Public wording: "New accounts on a service agreement get their first month of service free." Never pair it with "no long contract" or "nothing to sign", and never use the words "long term" (Dec 4, 2026).
- Per-unit pricing; mats start at $4 a week (Dec 4, 2026; never name a size with that price)
- Service charge: $15.95/week standard
- Replacement billed on pieces DELIVERED, not on inventory assigned, rounded up to whole pieces. Lost and
  damaged goods are covered by replacement; no separate damage charge. % and $/piece are set by Manny per
  quote (example: towels 4% at $1.25, aprons 4% at $2.95, napkins 2% at $1.00)
- Terms: handshake, month to month, or 12 to 60 month agreements
- Same driver weekly; same-day fix for short deliveries; callback within one business day; no hidden fees
- Insured and bonded
- Sales tax: FL 6% + county surtax (Miami-Dade and Broward 7% total; look up others)

## Audiences (the skills' list is the target list; the website's industry pages should be brought in line)
Restaurants, condominium associations (LCAMs), healthcare, grocery, offices, schools, local government.
Do not target hotels.

## Documents
- Every file ADB produces has the official logo (master: `shared/brand/adb-logo.pdf`; header cut: `shared/brand/adb-logo-header.png`) in both top corners with the title
  centered below them.
- Quote numbers: `ADB Quote <Customer>` (e.g. ADB Quote La Monte Grill).

## Never
- Claim TRSA or HLAC certification
- Name, describe or hint at ADB's suppliers
- Name a client without Manny's OK
- Disparage competitors ("overcharged", "rip-off", "scam"). State what their own invoice shows.

## Open items
1. **Website still shows other emails.** Footer and /contact-us/ show info@americasdustbusters.com; the
   Organization schema shows mannyruiz@americasdustbusters.com. Update the site to mannyruiz.adb@gmail.com.
2. **Not yet on the website:** mats from $4.50, mat sizes 3x5/4x6/3x10, three-county service area.
3. **Since 1988.** Business started 1988, formally opened April 8, 1993. Don't imply the plant has run since 1988.
