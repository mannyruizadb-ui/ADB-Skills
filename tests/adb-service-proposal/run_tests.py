#!/usr/bin/env python3
"""Regression tests for skills/adb-service-proposal/scripts/adb_quote.py.
For every tests/*.json: build the PDF, then check that page 1 and page 2 columns foot to the printed totals.
Usage: python3 tests/adb-service-proposal/run_tests.py   (needs reportlab and pdftotext)"""
import json, pathlib, re, subprocess, sys, tempfile
from decimal import Decimal as D
HERE = pathlib.Path(__file__).resolve().parent
ENGINE = HERE.parents[1] / "skills/adb-service-proposal/scripts/adb_quote.py"
sys.path.insert(0, str(ENGINE.parent)); import adb_quote as q
fails = 0
for j in sorted(HERE.glob("*.json")):
    d = json.load(open(j)); R = q.compute(d)
    probs = []
    # ADB side foots
    if sum(x["amount"] for x in R["adb"]) + sum(x["amount"] for x in R["adb_fees"]) != R["adb_sub"]: probs.append("ADB subtotal")
    if R["adb_sub"] + R["adb_tax"] != R["adb_total"]: probs.append("ADB total")
    if "comp" in R:
        if R["comp_sub"] + R["comp_tax"] != R["comp_total"]: probs.append("competitor total")
        for k in ("wk", "mo", "yr"):
            a = {"wk": (R["comp_total"], R["adb_total"])}.get(k) or (R[f"comp_{k}"], R[f"adb_{k}"])
            if a[0] - a[1] != R[f"save_{k}"]: probs.append(f"savings {k} doesn't foot")
    with tempfile.TemporaryDirectory() as t:
        out = pathlib.Path(t) / "q.pdf"
        r = subprocess.run([sys.executable, str(ENGINE), str(j), str(HERE / "placeholder_logo.png"), str(out)], capture_output=True, text=True)
        if r.returncode: probs.append("engine crashed: " + r.stderr[-200:])
        else:
            txt = subprocess.run(["pdftotext", "-layout", str(out), "-"], capture_output=True, text=True).stdout
            pages = txt.split("\f")
            if "comp" in R and len(pages) > 1:
                p2 = next((p for p in pages if "COST COMPARISON" in p), "")
                rows = [l for l in p2.splitlines() if re.search(r"\$[\d,]+\.\d\d\s*$", l)]
                body = rows[:[i for i, l in enumerate(rows) if l.strip().startswith("Subtotal")][0]] if any(l.strip().startswith("Subtotal") for l in rows) else []
                last = sum(D(re.findall(r"-?\$([\d,]+\.\d\d)\s*$", l)[0].replace(",", "")) for l in body if not l.rstrip().endswith("—"))
                # last column holds ADB amounts; rows ending in a dash have none
                if body and last != R["adb_sub"]: probs.append(f"page 2 ADB column {last} != subtotal {R['adb_sub']}")
    print(("FAIL " if probs else "ok   ") + j.name + ("  " + "; ".join(probs) if probs else ""))
    fails += bool(probs)
print(f"{fails} failing"); sys.exit(1 if fails else 0)
