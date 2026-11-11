# ADB Company Facts (source of truth)

Every skill in `skills/` that states a company fact must match this file. Claude skills are uploaded
one at a time and cannot read each other's files, so each skill carries its own copy of the facts it
needs. When a fact changes, change it here first, then update every skill that uses it
(`grep -rn "<old value>" skills/`), then run `python3 scripts/validate_skills.py`.

## Identity
- Legal name: America's Dust Busters, Inc. ("The Floor Mat People")
- Linen program: Star Linen Service
- Ownership: independently owned. Never "family owned."
- Serving South Florida since 1988
- Address: 222 NE 68th St, Miami, FL 33138
- Phone: 305-754-0204
- Email: **UNRESOLVED**, see Open conflicts
- Prepared-by on quotes: Manny Ruiz, CFO
- Website: americasdustbusters.com

## Operations
- Own laundry plant and delivery fleet in Miami
- Service area: Miami-Dade, Broward, Palm Beach
- Plant equipment: 4× ADC AD-200 dryers, 5× Milnor washers, 1× Chicago Dryer King Edge ironer, 1× Skyline folder
- Fleet: Ford E-450 delivery trucks (includes Trucks 2, 4, 11; full list not yet recorded)
- Mechanics: Manlito (in-house lead), Dex (also bills as an independent vendor), Pa, David, Hassan

## Products
Floor mats (3x5, 4x6, 3x10, scraper, custom logo), napkins, tablecloths, kitchen towels, bar mops,
aprons, chef coats, dust mops, wet mops, microfiber mops.

## Commercial terms
- First month of service free for new accounts
- Per-unit pricing; mats from $6.00 per mat per week (public figure used in marketing)
- Service charge: $15.95/week standard
- Replacement billed on pieces DELIVERED, not on inventory assigned. Standard: 2% napkins and towels,
  4% aprons, at $1.00/piece
- Terms: handshake, month to month, or 12 to 60 month agreements
- Same driver weekly; same-day fix for short deliveries; callback within one business day; no hidden fees
- Insured and bonded
- Sales tax: FL 6% + county surtax (Miami-Dade and Broward 7% total; look up others)

## Audiences
Restaurants, condominium associations (LCAMs), healthcare, grocery, offices, schools, local government.
Do not target hotels.

## Never
- Claim TRSA or HLAC certification
- Name, describe or hint at ADB's suppliers
- Name a client without Manny's OK
- Disparage competitors ("overcharged", "rip-off", "scam"). State what their own invoice shows.

## Open conflicts (decide, then update the skills)
1. **Public email.** `adb-service-proposal` prints `amerdust@comcast.net` on every quote.
   `adb-seo-blog-writer` says `info@americasdustbusters.com` is the public site email, and its
   site audit flags a *personal* email exposed in site schema. Pick one for customer-facing documents.
2. **Hyphen style.** The SEO skill bans all hyphens and dashes in blog text ("month to month").
   The proposal PDF prints "month-to-month". Decide whether the no-dash rule is blog-only or brand-wide.
