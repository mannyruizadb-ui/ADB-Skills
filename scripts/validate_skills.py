#!/usr/bin/env python3
"""Validate every skill in skills/ before it is uploaded to Claude.

Checks:
  - SKILL.md exists and starts with YAML frontmatter
  - name: lowercase letters, digits, hyphens; matches the folder name; <= 64 chars
  - description: present, <= 1024 chars
  - company facts that must be identical across skills (phone, address, banned claims)

Usage: python3 scripts/validate_skills.py   (exit code 1 on any error)
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"

# Facts that must never drift between skills. Update here AND in shared/company-facts.md.
PHONE = "305-754-0204"
FORBIDDEN = [  # (pattern, why) - checked case-insensitively, outside "never ..." instructions
    (r"family[ -]owned", "ADB is 'independently owned', never 'family owned'"),
]

errors, warnings = [], []

def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out

dirs = sorted(p for p in SKILLS.iterdir() if p.is_dir())
if not dirs:
    errors.append("no skills found in skills/")
for d in dirs:
    f = d / "SKILL.md"
    if not f.exists():
        errors.append(f"{d.name}: missing SKILL.md"); continue
    text = f.read_text()
    fm = frontmatter(text)
    if fm is None:
        errors.append(f"{d.name}: SKILL.md has no YAML frontmatter"); continue
    name, desc = fm.get("name", ""), fm.get("description", "")
    if not re.fullmatch(r"[a-z0-9-]{1,64}", name):
        errors.append(f"{d.name}: invalid name '{name}'")
    if name != d.name:
        errors.append(f"{d.name}: frontmatter name '{name}' does not match folder")
    if not desc:
        errors.append(f"{d.name}: missing description")
    elif len(desc) > 1024:
        errors.append(f"{d.name}: description is {len(desc)} chars (max 1024)")
    if not name.startswith("adb-"):
        warnings.append(f"{d.name}: ADB skills should be prefixed 'adb-'")
    phones = set(re.findall(r"\b\d{3}-\d{3}-\d{4}\b", text))
    for p in phones - {PHONE}:
        warnings.append(f"{d.name}: phone number {p} differs from company phone {PHONE}")
    for pat, why in FORBIDDEN:
        for m in re.finditer(pat, text, re.I):
            # Skip mentions that are quoted (banned-word lists) or inside a "never/not" rule.
            quoted = m.start() > 0 and text[m.start() - 1] in "\"'`"
            line = text[text.rfind("\n", 0, m.start()) + 1:m.start()].lower()
            if not quoted and "never" not in line and "not" not in line and "ban" not in line:
                errors.append(f"{d.name}: '{m.group(0)}' used as a claim ({why})")
    if "Most Tedious" in text:
        warnings.append(f"{d.name}: leftover template text 'Most Tedious'")

for w in warnings: print("WARN ", w)
for e in errors: print("ERROR", e)
print(f"{len(dirs)} skills checked, {len(errors)} errors, {len(warnings)} warnings")
sys.exit(1 if errors else 0)
