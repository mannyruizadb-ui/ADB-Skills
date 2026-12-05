#!/usr/bin/env python3
"""Build the sellable skill zip: the engine plus a blank client template,
with NO real client data. Run from anywhere:
  python3 scripts/package.py [--name seo-blog-writer] [--out DIR] [--client NAME]
--client NAME also builds a per-client install zip containing only that client.
"""
import argparse, os, re, shutil, sys, tempfile, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument("--name", default="seo-blog-writer")
ap.add_argument("--out", default=os.getcwd())
ap.add_argument("--client", help="also build an install zip for this client folder")
a = ap.parse_args()

DESC = ("Research and write SEO blog posts, or find new topics, for a local business "
        "using its knowledge base in clients/. Use for write a blog post, SEO blog, next post, "
        "content calendar, topic research, or a keyword.")

def build(name, clients, desc):
    tmp = tempfile.mkdtemp()
    dst = os.path.join(tmp, name)
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git", "*.zip"))
    cdir = os.path.join(dst, "clients")
    for c in os.listdir(cdir):
        if c not in clients:
            shutil.rmtree(os.path.join(cdir, c))
    sk = os.path.join(dst, "SKILL.md")
    s = open(sk, encoding="utf-8").read()
    s = re.sub(r'^name: ".*?"$', f'name: "{name}"', s, count=1, flags=re.M)
    s = re.sub(r'^description: ".*?"$', f'description: "{desc}"', s, count=1, flags=re.M)
    if "_template" in clients and len(clients) == 1:
        s = re.sub(r"Default client is [^.]*?\)\. ", "", s)
    open(sk, "w", encoding="utf-8").write(s)
    # leak check: no real client folder name or obvious client data in a sellable build
    if clients == ["_template"]:
        leaks = []
        for r, _, fs in os.walk(dst):
            for f in fs:
                txt = open(os.path.join(r, f), encoding="utf-8", errors="ignore").read()
                for w in LEAK_WORDS:
                    if w.lower() in txt.lower():
                        leaks.append(f"{os.path.relpath(os.path.join(r, f), dst)}: {w}")
        if leaks:
            sys.exit("LEAK CHECK FAILED, not packaged:\n  " + "\n  ".join(leaks))
    out = os.path.join(a.out, f"{name}.skill")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for r, _, fs in os.walk(dst):
            for f in fs:
                full = os.path.join(r, f)
                z.write(full, os.path.relpath(full, tmp))
    shutil.rmtree(tmp)
    return out

# words that must never ship in the sellable build: each real client's
# config.json "leak_words", gathered before client folders are removed
LEAK_WORDS = []
for c in os.listdir(os.path.join(ROOT, "clients")):
    cp = os.path.join(ROOT, "clients", c, "config.json")
    if c != "_template" and os.path.exists(cp):
        import json
        LEAK_WORDS += json.load(open(cp, encoding="utf-8")).get("leak_words", [])

print("sellable:", build(a.name, ["_template"], DESC))
if a.client:
    print("client install:", build(f"{a.name}-{a.client}", [a.client, "_template"], DESC))
