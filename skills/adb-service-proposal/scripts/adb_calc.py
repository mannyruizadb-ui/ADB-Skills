#!/usr/bin/env python3
"""ADB quote math. Pure functions, no PDF code, so it can be tested on its own.

Rules (the PDFs only print what this module computes):
  * All money is Decimal, rounded half-up to the cent per line, then summed.
  * ADB replacement pieces = delivered qty x pct, rounded UP to a whole piece,
    billed at the per-piece price Manny sets for that item.
  * Monthly = weekly x 52 / 12. Annual = weekly x 52. Savings rows = vendor column - ADB column.
  * Competitor invoice must foot exactly (lines -> subtotal -> tax -> total) or nothing is built.
  * A competitor item ADB does not provide must be marked "adb_offers": false. It is shown
    separately and removed from the comparison, together with its share of the competitor's
    service charge and fees and its tax, so savings are never counted on a service ADB drops.
"""
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_CEILING
import datetime as dt

CENT = D("0.01")


class QuoteError(Exception):
    """Input that would make a document wrong. Nothing is built."""


def C(x):
    return D(str(x)).quantize(CENT, ROUND_HALF_UP)


def N(x):
    return D(str(x))


def monthly(weekly):
    return C(N(weekly) * 52 / 12)


def annual(weekly):
    return C(N(weekly) * 52)


def pct(part, whole, places="0.1"):
    if not whole:
        return D(0)
    return (N(part) / N(whole) * 100).quantize(D(places), ROUND_HALF_UP)


# ---------------------------------------------------------------- ADB side
def adb_side(d):
    a = d["adb"]
    tax_rate = N(d.get("tax_rate", "0.07"))
    if not (0 <= tax_rate < D("0.2")):
        raise QuoteError(f"tax_rate must be a fraction like 0.07, got {tax_rate}.")
    items, repl = [], []
    keys = set()
    for it in a["items"]:
        if it.get("key"):
            if it["key"] in keys:
                raise QuoteError(f"ADB item key '{it['key']}' is used twice.")
            keys.add(it["key"])
        q, r = N(it["qty"]), N(it["rate"])
        if -r.normalize().as_tuple().exponent > 4:
            raise QuoteError(f"ADB rate for '{it['name']}' has more than 4 decimals ({it['rate']}); the invoice prints 4.")
        if q < 0 or r < 0:
            raise QuoteError(f"ADB item '{it['name']}' has a negative qty or rate.")
        row = {**it, "qty": q, "rate": r, "amount": C(q * r)}
        items.append(row)
        if it.get("repl_pct") is not None:
            p = N(it["repl_pct"])
            if p <= 0 or p >= 1:
                raise QuoteError(f"Replacement pct for '{it['name']}' must be a fraction like 0.04, got {p}.")
            if it.get("repl_rate") is None:
                raise QuoteError(f"Item '{it['name']}' has repl_pct but no repl_rate ($ per piece). Ask Manny.")
            raw = q * p
            pcs = raw.to_integral_value(rounding=ROUND_CEILING)
            rr = N(it["repl_rate"])
            repl.append({"item_idx": len(items) - 1, "name": f"A - {it['name']} ({(p * 100).normalize():f}%)", "parent": it["name"],
                         "key": it.get("key"), "raw": raw, "qty": pcs, "rate": rr, "pct": p,
                         "amount": C(pcs * rr)})
    fees = [{**f, "amount": C(f["amount"])} for f in a.get("fees", [])]
    sub = sum((x["amount"] for x in items), D(0)) + sum((x["amount"] for x in repl), D(0)) \
        + sum((x["amount"] for x in fees), D(0))
    tax = C(sub * tax_rate)
    total = sub + tax
    return {"items": items, "repl": repl, "fees": fees, "sub": sub, "tax": tax, "total": total,
            "tax_rate": tax_rate, "repl_total": sum((x["amount"] for x in repl), D(0)),
            "fees_total": sum((x["amount"] for x in fees), D(0))}


# ---------------------------------------------------------- competitor side
TYPES = {"rental", "inventory", "damaged", "service", "fee"}


def competitor_side(d):
    c = d["competitor"]
    lines = []
    rentals = {}
    for i, ln in enumerate(c["lines"]):
        t = ln.get("type")
        if t not in TYPES:
            raise QuoteError(f"Competitor line {i + 1} '{ln.get('desc')}' has type '{t}'; use one of {sorted(TYPES)}.")
        row = {**ln, "amount": C(ln["amount"])}
        if ln.get("qty") is not None:
            row["qty"] = N(ln["qty"])
        if ln.get("inv") is not None:
            row["inv"] = N(ln["inv"])
        if t == "rental":
            k = ln.get("key")
            if not k:
                raise QuoteError(f"Competitor rental line '{ln['desc']}' needs a 'key'.")
            if k in rentals:
                raise QuoteError(f"Competitor key '{k}' is used twice; give each rental line its own key.")
            if row.get("qty") is None or row["qty"] <= 0:
                raise QuoteError(f"Competitor rental line '{ln['desc']}' needs the delivered qty.")
            if ln.get("rate") is not None:
                calc = C(row["qty"] * N(ln["rate"]))
                if calc != row["amount"]:
                    row["rate_note"] = f"{row['qty']} x ${N(ln['rate'])} = ${calc}, invoice shows ${row['amount']}"
            rentals[k] = row
        lines.append(row)
    for row in lines:
        if row["type"] in ("inventory", "damaged"):
            p = row.get("parent")
            if p not in rentals:
                raise QuoteError(f"Competitor {row['type']} line '{row['desc']}' must have 'parent' set to a rental key "
                                 f"(one of {sorted(rentals)}).")
    if sum(1 for x in lines if x["type"] == "service") > 1:
        raise QuoteError("More than one 'service' line. Keep the vendor's percentage service charge as 'service' and enter "
                         "other charges (delivery, energy, fuel...) as type 'fee'.")
    if not c.get("invoice_no"):
        raise QuoteError("Enter the vendor's invoice number ('invoice_no') exactly as printed.")
    sub = sum((x["amount"] for x in lines), D(0))
    if "subtotal" not in c or C(c["subtotal"]) != sub:
        raise QuoteError(f"Competitor lines add to ${sub} but the invoice subtotal is ${c.get('subtotal')}. "
                         "A line is missing or mistyped. Re-read the invoice; never adjust a number to make it fit.")
    tax = C(c["tax"]) if "tax" in c else None
    if tax is None:
        raise QuoteError("Enter the competitor's tax exactly as printed on the invoice ('tax': 0 if none).")
    if "total" not in c or sub + tax != C(c["total"]):
        raise QuoteError(f"Competitor subtotal ${sub} + tax ${tax} = ${sub + tax}, but the invoice total is ${c.get('total')}.")
    tax_rate = (tax / sub) if sub else D(0)

    # Service charge and flat fees: share them across all other lines in proportion to dollars.
    svc = sum((x["amount"] for x in lines if x["type"] == "service"), D(0))
    fee = sum((x["amount"] for x in lines if x["type"] == "fee"), D(0))
    base_svc = sub - svc                       # what the service charge is a % of
    svc_pct = (svc / base_svc) if base_svc else D(0)
    item_lines = [x for x in lines if x["type"] in ("rental", "inventory", "damaged")]
    item_dollars = sum((x["amount"] for x in item_lines), D(0))
    fee_rate = (fee / item_dollars) if item_dollars else D(0)

    per = {}
    for k, r in rentals.items():
        maint = sum((x["amount"] for x in lines if x["type"] == "inventory" and x.get("parent") == k), D(0))
        dmg = sum((x["amount"] for x in lines if x["type"] == "damaged" and x.get("parent") == k), D(0))
        maint_pcs = sum((x.get("qty") or D(0) for x in lines if x["type"] == "inventory" and x.get("parent") == k), D(0))
        dmg_pcs = sum((x.get("qty") or D(0) for x in lines if x["type"] == "damaged" and x.get("parent") == k), D(0))
        direct = r["amount"] + maint + dmg
        fee_share = direct * fee_rate
        svc_share = (direct + fee_share) * svc_pct
        allin = direct + fee_share + svc_share
        q = r["qty"]
        per[k] = {"key": k, "desc": r["desc"], "qty": q, "inv": r.get("inv"), "rental": r["amount"],
                  "maint": maint, "dmg": dmg, "maint_pcs": maint_pcs, "dmg_pcs": dmg_pcs,
                  "listed_pp": r["amount"] / q, "direct_pp": direct / q,
                  "allin": allin, "allin_pp": allin / q,
                  "adb_offers": r.get("adb_offers", True)}
    return {"vendor": c["vendor"], "lines": lines, "rentals": rentals, "per": per, "sub": sub, "tax": tax,
            "total": sub + tax, "tax_rate": tax_rate, "svc": svc, "svc_pct": svc_pct, "base_svc": base_svc,
            "fees": [x for x in lines if x["type"] == "fee"], "fee": fee, "fee_rate": fee_rate,
            "rental_total": sum((x["amount"] for x in rentals.values()), D(0)),
            "maint_total": sum((x["amount"] for x in lines if x["type"] == "inventory"), D(0)),
            "dmg_total": sum((x["amount"] for x in lines if x["type"] == "damaged"), D(0))}


def free_months(d):
    """Months of free service for a new account. Default 1; 'first_month_free': false means 0."""
    n = d.get("free_months", 1 if d.get("first_month_free", True) else 0)
    if not isinstance(n, int) or not 0 <= n <= 12:
        raise QuoteError(f"free_months must be a whole number from 0 to 12, got {n!r}.")
    return n


# ---------------------------------------------------------------- comparison
def compare(d, A, V):
    warnings = []
    akeys = {it.get("key"): it for it in A["items"] if it.get("key")}
    rows = []
    for k, p in V["per"].items():
        if not p["adb_offers"]:
            if k in akeys:
                raise QuoteError(f"Competitor item '{p['desc']}' is marked adb_offers=false but ADB quotes key '{k}'.")
            continue
        if k not in akeys:
            raise QuoteError(f"Competitor item '{p['desc']}' (key '{k}') has no ADB line. Either quote it with the same key, "
                             "or mark it \"adb_offers\": false if ADB does not provide it.")
        a = akeys[k]
        if a["qty"] != p["qty"]:
            raise QuoteError(f"Quantity differs on '{a['name']}': {V['vendor']} delivered {p['qty']}, ADB quotes {a['qty']}. "
                            "The comparison should use the same delivered quantities.")
        rows.append({"name": a.get("compare_name") or a["name"], "qty": p["qty"], "adb_qty": a["qty"],
                     "v_rate": p["listed_pp"], "a_rate": a["rate"], "v_amt": p["rental"], "a_amt": a["amount"],
                     "diff": p["rental"] - a["amount"], "key": k})
    vk = set(V["per"])
    for it in A["items"]:
        if it.get("key") not in vk:
            rows.append({"name": it.get("compare_name") or it["name"], "qty": it["qty"], "adb_qty": it["qty"],
                         "v_rate": None, "a_rate": it["rate"], "v_amt": D(0), "a_amt": it["amount"],
                         "diff": -it["amount"], "key": it.get("key"), "adb_only": True})
            warnings.append(f"ADB item '{it['name']}' has no {V['vendor']} line; it is shown with a dash on their side.")

    if not rows or all(r.get("adb_only") for r in rows):
        raise QuoteError("No vendor item is matched to an ADB item, so there is nothing to compare.")
    # Remove items ADB does not offer: their own line, linked maint/damaged, their share of fees and service, their tax.
    excl = [p for p in V["per"].values() if not p["adb_offers"]]
    ex_direct = sum((p["rental"] + p["maint"] + p["dmg"] for p in excl), D(0))
    ex_fee = C(ex_direct * V["fee_rate"])
    ex_svc = C((ex_direct + ex_fee) * V["svc_pct"])
    ex_sub = C(ex_direct) + ex_fee + ex_svc
    ex_tax = C(ex_sub * V["tax_rate"])
    ex_total = ex_sub + ex_tax

    v_rental = sum((r["v_amt"] for r in rows), D(0))
    v_repl = sum((p["maint"] + p["dmg"] for p in V["per"].values() if p["adb_offers"]), D(0))
    v_svc = V["svc"] - ex_svc
    v_fee = V["fee"] - ex_fee
    v_sub = v_rental + v_repl + v_svc + v_fee
    v_tax = V["tax"] - ex_tax
    v_total = v_sub + v_tax
    if v_sub + ex_sub != V["sub"] or v_total + ex_total != V["total"]:
        raise QuoteError("Internal check failed: comparable + not-included does not rebuild the invoice.")

    a_rental = sum((r["a_amt"] for r in rows), D(0))
    if a_rental != sum((x["amount"] for x in A["items"]), D(0)):
        raise QuoteError("Internal check failed: ADB item rows do not add to the ADB items.")
    out = {
        "rows": rows, "warnings": warnings, "excluded": excl,
        "ex": {"sub": ex_sub, "tax": ex_tax, "total": ex_total, "svc": ex_svc, "fee": ex_fee, "direct": C(ex_direct)},
        "v": {"rental": v_rental, "repl": v_repl, "svc": v_svc, "fee": v_fee, "sub": v_sub, "tax": v_tax, "total": v_total},
        "a": {"rental": a_rental, "repl": A["repl_total"], "fees": A["fees_total"], "sub": A["sub"], "tax": A["tax"],
              "total": A["total"]},
    }
    s = out
    s["save_wk"] = v_total - A["total"]
    s["save_pct"] = pct(s["save_wk"], v_total)
    s["v_mo"], s["a_mo"] = monthly(v_total), monthly(A["total"])
    s["v_yr"], s["a_yr"] = annual(v_total), annual(A["total"])
    s["save_mo"] = s["v_mo"] - s["a_mo"]
    s["save_yr"] = s["v_yr"] - s["a_yr"]
    # Free service offer: its value is what those months of ADB service would cost. Shown on its own,
    # never folded into the regular savings.
    s["free_months"] = free_months(d)
    s["free_value"] = s["a_mo"] * s["free_months"]
    s["a_yr1"] = s["a_yr"] - s["free_value"]
    s["save_yr1"] = s["v_yr"] - s["a_yr1"]
    if s["save_wk"] <= 0:
        warnings.append(f"ADB is NOT cheaper overall: ADB ${A['total']} vs {V['vendor']} ${v_total} per week. "
                        "The savings headline is replaced by 'Difference'. Review pricing with Manny before sending.")
    for r in rows:
        if r["diff"] < 0 and not r.get("adb_only"):
            warnings.append(f"ADB is higher on '{r['name']}' by ${-r['diff']}/week (fine if the overall total is lower).")

    # All-in per delivered piece, both sides, for items quoted by both.
    a_items = A["items"]
    a_item_total = sum((x["amount"] for x in a_items), D(0)) + A["repl_total"]
    a_fee_rate = (A["fees_total"] / a_item_total) if a_item_total else D(0)
    pp = []
    for r in rows:
        if r.get("adb_only"):
            continue
        p = V["per"][r["key"]]
        a = akeys[r["key"]]
        a_repl = sum((x["amount"] for x in A["repl"] if x.get("key") == r["key"]), D(0))
        a_direct = a["amount"] + a_repl
        a_allin = a_direct * (1 + a_fee_rate)
        pp.append({"name": r["name"], "qty": p["qty"], "v_listed": p["listed_pp"], "v_allin": p["allin_pp"],
                   "a_listed": a["rate"], "a_allin": a_allin / a["qty"] if a["qty"] else D(0),
                   "v_dollars": p["allin"]})
    pp.sort(key=lambda x: -x["v_dollars"])
    s["per_piece"] = pp
    return s


# ---------------------------------------------------------------- top level
def compute(d):
    for k in ("customer", "adb"):
        if k not in d:
            raise QuoteError(f"Missing '{k}' in the input.")
    name = d["customer"]["name"].strip()
    if str(d.get("frequency", "Weekly")).strip().lower() != "weekly":
        raise QuoteError("Only weekly service is supported: every total is labelled weekly and projected x52.")
    def _date(s, what):
        try:
            return dt.date.fromisoformat(s)
        except (TypeError, ValueError):
            raise QuoteError(f"{what} '{s}' must be YYYY-MM-DD.")
    date = _date(d.get("date") or dt.date.today().isoformat(), "date")
    valid = date + dt.timedelta(days=int(d.get("valid_days", 30)))
    R = {"quote_no": f"ADB Quote {name}", "name": name, "date": date, "valid": valid,
         "A": adb_side(d), "warnings": []}
    R["free_months"] = free_months(d)
    if valid < dt.date.today():
        R["warnings"].append(f"This quote's valid-through date ({valid}) has already passed. Update 'date' before sending.")
    if d.get("competitor"):
        R["V"] = competitor_side(d)
        R["S"] = compare(d, R["A"], R["V"])
        R["warnings"] += R["S"]["warnings"]
        for ln in R["V"]["lines"]:
            if ln.get("rate_note"):
                R["warnings"].append(f"{R['V']['vendor']} line '{ln['desc']}': {ln['rate_note']} (rounded rate on their invoice; invoice amount used).")
        inv_date = d["competitor"].get("invoice_date")
        if inv_date:
            age = (date - _date(inv_date, "invoice_date")).days
            if age > 60:
                R["warnings"].append(f"The {R['V']['vendor']} invoice is {age} days older than this quote. Ask for their latest "
                                     "invoice; rates may have changed.")
    R["internal"] = []
    for r in R["A"]["repl"]:
        rounded = f"{r['raw'].normalize():f} rounded up to " if r["raw"] != r["qty"] else ""
        R["internal"].append(f"REPLACEMENT: {r['parent']}: {rounded}{r['qty']} pieces x ${C(r['rate'])} = ${r['amount']}")
    return R
