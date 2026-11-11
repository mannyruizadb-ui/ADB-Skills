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
- Email: mannyruiz.adb@gmail.com (decided Nov 11, 2026; used on quotes and all customer documents)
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
1. **Website email (resolved for skills, open for the site).** Company email is now mannyruiz.adb@gmail.com.
   The live site still shows `info@americasdustbusters.com` (footer, /contact-us/) and
   `mannyruiz@americasdustbusters.com` (Organization schema). Update the site or forward those addresses.
2. **Address format.** The site and SEO skill say "222 NE 68th St"; the proposal PDF prints "222 NE 68 St.".
3. **Hyphen style.** The SEO skill bans hyphens in blog text ("month to month"); the proposal PDF prints
   "month-to-month". Decide whether the no-dash rule is blog-only or brand-wide.
4. **Unconfirmed on the live site** (true per Manny, but a pricing post would publish them first):
   mats from $6.00/mat/week; mat sizes 3x5, 4x6, 3x10; Miami-Dade, Broward, Palm Beach as the stated area.
5. **Audiences.** The skills target condos, offices and local government; the site's 16 industry pages
   list massage clinics, country clubs, assisted living, schools, bars and others, never condos.
6. **Since 1988.** The About page says the business started in a backyard in 1988 and formally opened
   April 8, 1993. "Since 1988" is defensible; don't imply the plant has run since 1988.
7. **Tagline.** Skills use "The Floor Mat People"; site schema uses "The Linen People". The site shows both.
8. **Byline.** The About page names Manny Ruiz (founder) and Manny Ruiz Jr. Confirm which is CFO on quotes and posts.
