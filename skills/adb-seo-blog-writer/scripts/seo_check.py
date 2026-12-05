#!/usr/bin/env python3
"""SEO post self check.
Usage: python3 seo_check.py post.md --client clients/<name>
Exits 1 on any BANNED hit, a missing required condition, or (if the client bans
dashes) any DASH hit. REVIEW hits need a human read but don't fail."""
import argparse, json, os, re, sys

ap = argparse.ArgumentParser()
ap.add_argument("post")
ap.add_argument("--client", help="client folder holding config.json")
a = ap.parse_args()

cfg = {}
if a.client:
    p = os.path.join(a.client, "config.json")
    if not os.path.exists(p):
        sys.exit(f"No config.json in {a.client}")
    cfg = json.load(open(p, encoding="utf-8"))
else:
    print("WARNING: no --client given; running universal checks only")

t = open(a.post, encoding="utf-8").read()

def where(i):
    line = t.count("\n", 0, i) + 1
    s = t.rfind("\n", 0, i) + 1
    e = t.find("\n", i); e = len(t) if e < 0 else e
    return f"L{line}: {t[s:e].strip()[:90]}"

# ---------- dashes (client setting) ----------
dashes, okhy = [], []
if cfg.get("ban_dashes"):
    def blank(m): return re.sub(r"[^\n]", " ", m.group(0))
    body = re.sub(r"\]\([^)]*\)", blank, t)          # link targets (link text still checked)
    phones = [re.escape(x) for x in cfg.get("phone_numbers_ok", [])] or [r"\b\d{3}-\d{3}-\d{4}\b"]
    strip = [
        r'https?://[^\s)>\]"\']+',
        r'\b(?:www\.)?[a-z0-9.-]+\.(?:com|org|gov|net|edu|us)(?:/[^\s)>\]"\']*)?',
        r'(?<![\w.])/[A-Za-z0-9_\-/#.?=&%]+',
        *phones,
        r'(?m)^\s*[-*+]\s',
        r'(?m)^\s*\|?[\s:|-]*-{3,}[\s:|-]*\|?\s*$',
        r'(?m)^\s*-{3,}\s*$',
    ]
    for p in strip:
        body = re.sub(p, blank, body, flags=re.I)
    ok_words = cfg.get("hyphenated_proper_nouns_ok", [])
    for m in re.finditer(r"[-‐-―−﹘﹣－]", body):
        i = m.start()
        if any(t.find(w, max(0, i - len(w)), i + len(w)) >= 0 for w in ok_words):
            okhy.append(where(i)); continue
        dashes.append(where(i))

# ---------- banned words (universal + client) ----------
BANNED = {
    "revolutionary": r"\brevolutionary\b",
    "best in class": r"\bbest\W{1,3}in\W{1,3}class\b",
    "seamless": r"\bseamless\b",
    "elevate": r"\belevat(?:e|es|ed|ing)\b",
    "unlock": r"\bunlock(?:s|ing)?\b",
    "game changer": r"\bgame\W{0,3}changers?\b",
    "delve": r"\bdelv(?:e|es|ed|ing)\b",
    "look no further": r"\blook no further\b",
    "in today's fast paced world": r"\bin today.s fast\W{0,3}paced world\b",
    "it's important to note": r"\b(?:it.s|it is) important to note\b",
    "whether you're X or Y": r"\bwhether you(?:.re| are)\b",
    **cfg.get("extra_banned", {}),
}
REVIEW = {
    "unlocked (fine for doors, not for 'unlocked savings')": r"\bunlocked\b",
    "seamlessly": r"\bseamlessly\b",
    **cfg.get("review", {}),
}
def hits(d):
    out = {k: [where(m.start()) for m in re.finditer(p, t, re.I)] for k, p in d.items()}
    return {k: v for k, v in out.items() if v}
banned, review = hits(BANNED), hits(REVIEW)

# ---------- offers that must carry their condition ----------
missing = []
for rule in cfg.get("must_appear_near", []):
    w = rule.get("window_chars", 250)
    for m in re.finditer(rule["trigger"], t, re.I):
        seg = t[max(0, m.start() - w): m.end() + w]
        if not re.search(rule["needs"], seg, re.I):
            missing.append(f'{rule["message"]} -> {where(m.start())}')

prose = " ".join(l for l in t.splitlines() if l.strip() and not l.lstrip().startswith("#"))
opener_q = "?" in " ".join(prose.split()[:60])

print("CLIENT:", cfg.get("client", "(none)"))
if cfg.get("ban_dashes"):
    print("DASHES:", len(dashes)); [print("  ", d) for d in dashes[:30]]
    if okhy: print("HYPHENATED PROPER NOUNS (allowed):", len(okhy))
print("BANNED:", {k: len(v) for k, v in banned.items()})
for k, v in banned.items(): [print(f"   [{k}] {x}") for x in v[:5]]
print("MISSING CONDITIONS:", len(missing)); [print("  ", x) for x in missing]
print("REVIEW:", {k: len(v) for k, v in review.items()})
for k, v in review.items(): [print(f"   [{k}] {x}") for x in v[:3]]
print("QUESTION IN OPENING 60 WORDS:", opener_q)
print("WORDS:", len(t.split()))
print("PLACEHOLDERS:", re.findall(r"\[(?:CONFIRM|ADD[^\]]*)[^\]]*\]", t))
sys.exit(1 if dashes or banned or missing else 0)
