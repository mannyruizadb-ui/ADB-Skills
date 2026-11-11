#!/usr/bin/env python3
"""ADB SEO post self-check. Usage: python3 seo_check.py post.md
Exit 1 if any DASH or BANNED hit; REVIEW hits need a human look but don't fail."""
import re, sys

t = open(sys.argv[1], encoding="utf-8").read()

# Allowed hyphen carriers, blanked with spaces so line/col positions survive.
STRIP = [
    r'\[[^\]]*\]\([^)]*\)',                      # markdown link: keep text check below
    r'https?://[^\s)>\]"\']+',                    # full URLs
    r'\b(?:www\.)?[a-z0-9.-]+\.(?:com|org|gov|net|edu|us)(?:/[^\s)>\]"\']*)?',  # bare domains
    r'(?<![\w.])/[A-Za-z0-9_\-/#.?=&%]+',          # site-relative paths, anchors, no trailing slash needed
    r'\b\d{3}-\d{3}-\d{4}\b',                     # phone numbers (305-754-0204 is required in the CTA)
    r'(?m)^\s*[-*+]\s',                           # markdown bullet markers
    r'(?m)^\s*\|?[\s:|-]*-{3,}[\s:|-]*\|?\s*$',   # markdown table separator rows
    r'(?m)^\s*-{3,}\s*$',                         # markdown horizontal rule
]
def blank(m): return re.sub(r'[^\n]', ' ', m.group(0))
body = t
# keep markdown link TEXT checked, blank only the (target)
body = re.sub(r'\]\([^)]*\)', blank, body)
for p in STRIP[1:]:
    body = re.sub(p, blank, body, flags=re.I)

# Proper nouns whose official spelling has a hyphen: reported, not failed.
HYPHEN_OK = ['Miami-Dade']
DASH = r'[-‐-―−﹘﹣－]'   # ASCII hyphen, unicode hyphens, en/em dash, minus

def where(i):
    line = t.count('\n', 0, i) + 1
    s = t.rfind('\n', 0, i) + 1
    e = t.find('\n', i); e = len(t) if e < 0 else e
    return f'L{line}: {t[s:e].strip()[:90]}'

dashes, okhy = [], []
for m in re.finditer(DASH, body):
    i = m.start()
    if any(t[max(0, i-len(w)):i+len(w)].find(w) >= 0 for w in HYPHEN_OK):
        okhy.append(where(i)); continue
    dashes.append(where(i))

BANNED = {  # word-boundary patterns; elevator, unlocked, etc. are NOT matched
    'family owned': r'\bfamily\W{0,3}owned\b',
    'revolutionary': r'\brevolutionary\b',
    'best in class': r'\bbest\W{1,3}in\W{1,3}class\b',
    'seamless': r'\bseamless\b',
    'elevate': r'\belevat(?:e|es|ed|ing)\b',
    'unlock': r'\bunlock(?:s|ing)?\b',
    'game changer': r'\bgame\W{0,3}changers?\b',
    'delve': r'\bdelv(?:e|es|ed|ing)\b',
    'look no further': r'\blook no further\b',
    "in today's fast paced world": r"\bin today.s fast\W{0,3}paced world\b",
    "it's important to note": r"\b(?:it.s|it is) important to note\b",
    "whether you're X or Y": r"\bwhether you(?:.re| are)\b",
    'TRSA': r'\bTRSA\b', 'HLAC': r'\bHLAC\b',
}
REVIEW = {  # legitimate in some contexts; confirm by reading
    'hotel (do not TARGET hotels; a passing contrast may be fine)': r'\bhotels?\b',
    'unlocked (fine for doors, not for "unlocked savings")': r'\bunlocked\b',
    'seamlessly': r'\bseamlessly\b',
}
banned = {k: [where(m.start()) for m in re.finditer(p, t, re.I)] for k, p in BANNED.items()}
banned = {k: v for k, v in banned.items() if v}
review = {k: [where(m.start()) for m in re.finditer(p, t, re.I)] for k, p in REVIEW.items()}
review = {k: v for k, v in review.items() if v}

# rhetorical question opener: a '?' in the first 60 words of prose (skip headings)
prose = ' '.join(l for l in t.splitlines() if l.strip() and not l.lstrip().startswith('#'))
opener_q = '?' in ' '.join(prose.split()[:60])

print('DASHES:', len(dashes)); [print('  ', d) for d in dashes[:30]]
if okhy: print('HYPHENATED PROPER NOUNS (allowed):', len(okhy))
print('BANNED:', {k: len(v) for k, v in banned.items()})
for k, v in banned.items(): [print(f'   [{k}] {x}') for x in v[:5]]
print('REVIEW:', {k: len(v) for k, v in review.items()})
print('QUESTION IN OPENING 60 WORDS:', opener_q)
print('WORDS:', len(t.split()))
print('PLACEHOLDERS:', re.findall(r'\[(?:CONFIRM|ADD[^\]]*)\]', t))
sys.exit(1 if dashes or banned else 0)
