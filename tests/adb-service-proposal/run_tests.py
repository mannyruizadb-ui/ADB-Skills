#!/usr/bin/env python3
"""Regression tests for the ADB quote documents.
Builds variants of fuego.json, checks every total foots, and checks bad input is refused.
Usage: python3 tests/adb-service-proposal/run_tests.py   (needs reportlab and pdfinfo)"""
import copy, json, pathlib, subprocess, sys, tempfile
from decimal import Decimal as D
HERE = pathlib.Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1] / "skills/adb-service-proposal/scripts"
sys.path.insert(0, str(SCRIPTS))
import adb_calc as c

BASE = json.load(open(HERE / "fuego.json"))
fails = 0


def variant(fn):
    d = copy.deepcopy(BASE); fn(d); return d


def check_math(R):
    p = []
    A = R["A"]
    if sum(x["amount"] for x in A["items"] + A["repl"] + A["fees"]) != A["sub"]: p.append("ADB subtotal")
    if A["sub"] + A["tax"] != A["total"]: p.append("ADB total")
    for r in A["repl"]:
        if r["qty"] != r["raw"].to_integral_value(rounding="ROUND_CEILING") or r["qty"] < r["raw"]: p.append("repl not rounded up")
        if r["amount"] != c.C(r["qty"] * r["rate"]): p.append("repl amount")
    if "S" in R:
        S, V = R["S"], R["V"]
        v = S["v"]
        if v["rental"] + v["repl"] + v["svc"] + v["fee"] != v["sub"]: p.append("vendor column subtotal")
        if v["sub"] + v["tax"] != v["total"]: p.append("vendor column total")
        if v["total"] + S["ex"]["total"] != V["total"]: p.append("comparable + excluded != invoice")
        if sum(r["a_amt"] for r in S["rows"]) != S["a"]["rental"]: p.append("ADB item rows")
        if sum(r["diff"] for r in S["rows"]) != v["rental"] - S["a"]["rental"]: p.append("difference column")
        if S["save_wk"] != v["total"] - A["total"]: p.append("weekly savings")
        if S["save_mo"] != S["v_mo"] - S["a_mo"] or S["v_mo"] != c.C(v["total"] * 52 / 12): p.append("monthly")
        if S["save_yr"] != S["v_yr"] - S["a_yr"] or S["v_yr"] != c.C(v["total"] * 52): p.append("annual")
        if S["free_value"] != S["a_mo"] * R["free_months"]: p.append("free value")
        if S["save_yr1"] != S["save_yr"] + S["free_value"]: p.append("first year")
        for k, x in V["per"].items():
            share = sum(y["allin"] for y in V["per"].values())
        if abs(share - V["sub"]) > D("0.000001"): p.append(f"all-in shares {share} != vendor subtotal {V['sub']}")
    return p


CASES = [
    ("fuego as sent", lambda d: None, "ok"),
    ("no competitor (sample invoice only)", lambda d: d.pop("competitor"), "ok"),
    ("ADB more expensive overall", lambda d: [it.update(rate=it["rate"] * 3) for it in d["adb"]["items"]], "ok"),
    ("extra ADB item Alsco doesn't have", lambda d: d["adb"]["items"].append({"key": "kt", "name": "Kitchen Towel", "qty": 50, "rate": 0.2}), "ok"),
    ("flat energy fee on vendor invoice", lambda d: (d["competitor"]["lines"].append({"type": "fee", "desc": "Energy Surcharge", "amount": 12.50}),
                                                      d["competitor"].update(subtotal=1644.92, tax=115.14, total=1760.06)), "ok"),
    ("no exclusions", lambda d: (d["competitor"].update(lines=[l for l in d["competitor"]["lines"] if l.get("adb_offers") is not False]),
                                 d["competitor"].update(subtotal=1618.38, tax=113.29, total=1731.67)), "ok"),
    ("12 more ADB items, 19 total (one page via compact mode)", lambda d: d["adb"]["items"].extend(
        {"key": f"x{i}", "name": f"Extra item {i}", "qty": 10, "rate": 1} for i in range(12)), "ok"),
    ("OVERSIZE 27 items must warn, not split silently", lambda d: d["adb"]["items"].extend(
        {"key": f"x{i}", "name": f"Extra item {i}", "qty": 10, "rate": 1} for i in range(20)), "ok"),
    ("fractional rounding 30 aprons x 4% (no competitor)", lambda d: (d.pop("competitor"), d["adb"]["items"][4].update(qty=30)), "ok"),
    ("two ADB items with the same name", lambda d: d["adb"]["items"][4].update(name="Towel - Bar - White"), "ok"),
    ("slash, ampersand and <angle> in names", lambda d: (d["customer"].update(name="Bar 1/2 & <Grill>"),
                                                         d["adb"]["items"][0].update(name="3x5 Mat <Black> & Grey")), "ok"),
    ("long vendor name", lambda d: d["competitor"].update(vendor="Cintas Corporation No. 2 Uniform Rental"), "ok"),
    ("first month free turned off", lambda d: d.update(first_month_free=False), "ok"),
    ("two free months", lambda d: d.update(free_months=2), "ok"),
    ("free months not a whole number", lambda d: d.update(free_months=1.5), "error"),
    # must be refused
    ("invoice line mistyped", lambda d: d["competitor"]["lines"][0].update(amount=67.00), "error"),
    ("tax missing", lambda d: d["competitor"].pop("tax"), "error"),
    ("total wrong", lambda d: d["competitor"].update(total=1746.70), "error"),
    ("vendor item with no ADB line and no flag", lambda d: d["adb"]["items"].pop(), "error"),
    ("maintenance line without parent", lambda d: d["competitor"]["lines"][1].pop("parent"), "error"),
    ("repl_pct without price", lambda d: d["adb"]["items"][3].pop("repl_rate"), "error"),
    ("repl_pct as whole number", lambda d: d["adb"]["items"][3].update(repl_pct=4), "error"),
    ("ADB qty differs from vendor qty", lambda d: d["adb"]["items"][3].update(qty=800), "error"),
    ("second service line", lambda d: (d["competitor"]["lines"].append({"type": "service", "desc": "Delivery", "amount": 25}),
                                        d["competitor"].update(subtotal=1657.42, tax=116.02, total=1773.44)), "error"),
    ("date not YYYY-MM-DD", lambda d: d["competitor"].update(invoice_date="11/03/2025"), "error"),
    ("tax rate as 7", lambda d: d.update(tax_rate=7), "error"),
    ("rate with 5 decimals", lambda d: d["adb"]["items"][3].update(rate=0.12345), "error"),
    ("biweekly frequency", lambda d: d.update(frequency="Every other week"), "error"),
    ("missing invoice number", lambda d: d["competitor"].pop("invoice_no"), "error"),
]

for name, fn, want in CASES:
    d = variant(fn)
    try:
        R = c.compute(d); got = "ok"
    except c.QuoteError as e:
        R = None; got = "error"; msg = str(e)
    probs = []
    if got != want:
        probs.append(f"expected {want}, got {got}" + (f": {msg}" if got == "error" else ""))
    if R:
        probs += check_math(R)
        with tempfile.TemporaryDirectory() as t:
            j = pathlib.Path(t) / "in.json"; json.dump(d, open(j, "w"))
            r = subprocess.run([sys.executable, str(SCRIPTS / "adb_docs.py"), str(j), t], capture_output=True, text=True)
            if r.returncode: probs.append("build failed: " + (r.stdout + r.stderr)[-300:])
            if "runs 2 pages" in r.stdout and "OVERSIZE" not in name: probs.append("unexpected page warning")
            texts = {p.name: subprocess.run(["pdftotext", "-raw", str(p), "-"], capture_output=True, text=True).stdout
                     for p in pathlib.Path(t).glob("*.pdf")}
            sample = next((v for k, v in texts.items() if "Sample Invoice" in k), "")
            amounts = [D(m) for m in __import__("re").findall(r"^\s*[\d,.]+\s+.+?\s(\d[\d,]*\.\d{4})\s+([\d,]+\.\d\d)\s*$", sample, __import__("re").M) for m in [m[1].replace(",", "")]]
            if sample and sum(amounts) != R["A"]["sub"]: probs.append(f"sample invoice lines add to {sum(amounts)}, subtotal {R['A']['sub']}")
            if ("First month free" in sample) != (R["free_months"] == 1): probs.append("first month free text wrong")
            comp = next((v for k, v in texts.items() if "Comparison" in k), "")
            if comp and R["free_months"] and f"VALUE" not in comp: probs.append("free month callout missing")
            if "<Black>" in json.dumps(d) and "<Black>" not in sample: probs.append("angle-bracket text dropped")
            for pdf in pathlib.Path(t).glob("*.pdf"):
                pages = int([l for l in subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout.splitlines()
                             if l.startswith("Pages")][0].split()[-1])
                limit = 1
                if pages > limit and "OVERSIZE" not in name: probs.append(f"{pdf.name} has {pages} pages (must be 1)")
    print(("FAIL " if probs else "ok   ") + name + ("  " + "; ".join(probs) if probs else ""))
    fails += bool(probs)
print(f"{fails} failing"); sys.exit(1 if fails else 0)
