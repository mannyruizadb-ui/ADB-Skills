# ADB-Skills

Claude skills for America's Dust Busters, Inc. / Star Linen Service.

| Skill | What it does |
|---|---|
| `adb-service-proposal` | Builds the quote set: sample delivery invoice, current vendor invoice breakdown, side by side comparison |
| `adb-competitor-invoice-breakdown` | Decodes a competitor linen/mat invoice and computes true cost per delivered piece (internal) |
| `adb-rental-agreement` | Fills Manny's 60-month Rental Service Agreement PDF from a customer's quote (only on his green light) |
| `adb-seo-blog-writer` | Weekly topic research, story interview and local SEO blog posts for americasdustbusters.com. Engine plus `clients/adb` knowledge base; `scripts/package.py` builds a sellable copy with no ADB data |
| `adb-institution-finder` | Institutional outreach 1 of 4: lists every city, school, hospital, airport and venue buyer in the Airtable Institutions table |
| `adb-institution-research` | 2 of 4: current mat/mop vendor, contract end date, buyer, open bids; also the weekly bid scan |
| `adb-institution-outreach` | 3 of 4: intro emails in Manny's voice saved as Gmail drafts. Never sends; cone of silence rule built in |
| `adb-institution-replies` | 4 of 4: logs replies, moves live ones into ADB HQ with tasks and deadlines |
| `inbox-report` | ADB Systems product (base tier). Runs ~6 AM, noon, 6 PM: sorts the inbox, files vendor invoices and AI/software receipts to Drive, logs AI spend, adds meetings and due dates to Google Calendar, pushes a phone report. ADB is client #1 |
| `ap-inbox-autopilot` | ADB Systems product (add-on for clients with QuickBooks Online). Filed invoices → approval sheet → approved bills posted to QBO; past-due alerts at 15 and 30 days. Never pays or moves money |

## Layout
- `skills/<name>/SKILL.md` — one folder per skill, uploaded as-is
- `shared/company-facts.md` — source of truth for company facts every skill must match
- `skills/<name>/scripts/` — code bundled with a skill (quote document engine + logo, SEO self-check)
- `tests/adb-service-proposal/run_tests.py` — regression tests: every quote total must foot, bad input must be refused
- `scripts/validate_skills.py` — checks frontmatter and fact consistency
- `tools/adb-blog-uploader/` — Mac mini uploader: turns queued blog packages into WordPress drafts (never publishes); see its README
- `scripts/package_skills.sh` — validates, then zips each skill into `dist/` for upload at claude.ai > Settings > Capabilities > Skills

## Changing a skill
1. Edit `skills/<name>/SKILL.md` (and `shared/company-facts.md` if a fact changed)
2. `python3 scripts/validate_skills.py` and, if you touched the quote engine, `python3 tests/adb-service-proposal/run_tests.py`
3. `scripts/package_skills.sh` and re-upload the zip
