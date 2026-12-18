"""Builds assets/budget-data.js (window.BUDGET) for The Budget page from data/budget.py and data/raw/budget/.
Run from the project root:  python3 data/build_budget_data.py   (then python3 data/build_budget.py for the page)

Data is organised by level: BUDGET.levels.us today. A state can be added later as BUDGET.levels.<abbr> with the same
shape (history, revenue, projection), so the page code doesn't change.

History of spending by function and revenue by source:
  - FY2014-FY2026: Treasury Monthly Statement Table 9 (data/raw/budget/mts_table9_september.json). Each year's figure
    comes from the latest September statement that reports it (the following year's "prior year" column, which
    carries Treasury's revisions and current classification).
  - Earlier years, optional: data/raw/budget/omb_history.csv with lines "year,key,millions" for the same keys
    (OMB Historical Tables 3.1 for outlays by function and 2.1/2.4/2.5 for receipts). If present, those years are
    added before 2014. See BUDGET_HANDOFF.md.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import budget as B

ROOT = os.path.join(os.path.dirname(__file__), "..")
RAW = os.path.join(ROOT, "data", "raw")
BRAW = os.path.join(RAW, "budget")


def series(name):
    out = {}
    for line in open(os.path.join(RAW, name)):
        line = line.strip()
        if line and not line.startswith("#"):
            y, v = line.split(",")
            out[int(y)] = float(v)
    return out


def mts_history():
    d = json.load(open(os.path.join(BRAW, "mts_table9_september.json")))
    lines = d["lines"]
    by_year = {}
    for rec_year in sorted(d["records"], key=int):         # later records overwrite earlier ones
        r = d["records"][rec_year]
        by_year[int(rec_year)] = dict(zip(lines, r["current"]))
        by_year[int(rec_year) - 1] = dict(zip(lines, r["prior"]))
    # checks: sources add up to the totals Treasury prints
    for y, v in by_year.items():
        rec = sum(v[c] for c in (20, 30, 50, 60, 70, 80, 90, 100, 110))
        out = sum(v[c] for c in lines if 140 <= c <= 330)
        assert abs(rec - v[120]) < 1 and abs(out - v[340]) < 1, f"MTS {y} doesn't add up"
    return by_year


def build():
    mts = mts_history()
    years = sorted(mts)
    out_hist = {k: [round(mts[y][line] / 1e9, 3) for y in years] for k, line, *_ in B.FUNCTIONS}
    rev_hist = {k: [round(sum(mts[y][l] for l in lines) / 1e9, 3) for y in years] for k, lines, *_ in B.REVENUES}
    tot_out = [round(mts[y][340] / 1e9, 3) for y in years]
    tot_rev = [round(mts[y][120] / 1e9, 3) for y in years]
    source = {y: "treasury" for y in years}

    omb = os.path.join(BRAW, "omb_history.csv")
    if os.path.exists(omb):
        rows = {}
        for line in open(omb):
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("year"):
                continue
            y, k, v = line.split(",")
            rows.setdefault(int(y), {})[k] = float(v) / 1e3
        early = sorted(y for y in rows if y < years[0])
        fk = [f[0] for f in B.FUNCTIONS]
        rk = [r[0] for r in B.REVENUES]
        for y in reversed(early):
            r = rows[y]
            for k in fk:
                out_hist[k].insert(0, round(r.get(k, 0.0), 3))
            for k in rk:
                rev_hist[k].insert(0, round(r.get(k, 0.0), 3) if k in r else None)
            tot_out.insert(0, round(sum(r.get(k, 0.0) for k in fk), 3))
            tot_rev.insert(0, round(sum(r.get(k, 0.0) for k in rk), 3))
            source[y] = "omb"
        years = early + years

    gdp, cpi, pop, debt = series("gdp_dollars.csv"), series("cpi.csv"), series("population.csv"), series("debt.csv")
    cy = B.CBO_YEARS
    gdp_b = {y: round(gdp[y] / 1e9, 1) for y in years if y in gdp}
    gdp_est = {}
    for y in years:
        if y not in gdp_b and y in cy:
            gdp_b[y] = B.CBO["gdp"][cy.index(y)]
            gdp_est[y] = True
    debt_total = {y: round(v / 1e9, 1) for y, v in debt.items() if y >= 1900}
    debt_total[2026] = round(B.DEBT_2026["total"] / 1e9, 1)

    # ---------------- 10-year baseline (CBO), by function and revenue source ----------------
    def program_path(p):
        pts = B.CBO_PROGRAMS[p]
        grp = "discretionary" if p in ("defense", "nondefense") else "mandatory"
        tot = dict(zip(cy, B.CBO[grp]))
        s27, s36 = pts[2027] / tot[2027], pts[2036] / tot[2036]
        res = {}
        for y in cy:
            if y in pts:
                res[y] = pts[y]
            else:            # 2028-2035: share of its group moves in a straight line from 2027 to 2036
                res[y] = tot[y] * (s27 + (s36 - s27) * (y - 2027) / 9)
        return res
    paths = {p: program_path(p) for p in B.CBO_PROGRAMS}
    pyears = list(range(2026, 2037))
    base26 = {k: mts[2026][line] / 1e9 for k, line, *_ in B.FUNCTIONS}
    proj_out = {k: [] for k in base26}
    for y in pyears:
        if y == 2026:
            for k in base26:
                proj_out[k].append(round(base26[k], 2))
            continue
        raw = {}
        for k, line, code, label, grp, cbo in B.FUNCTIONS:
            if cbo == "interest":
                continue
            raw[k] = base26[k] * paths[cbo][y] / paths[cbo][2026]
        target = B.CBO["outlays"][cy.index(y)] - B.CBO["interest"][cy.index(y)]
        f = target / sum(raw.values())
        for k in base26:
            proj_out[k].append(round(B.CBO["interest"][cy.index(y)] if k == "interest" else raw[k] * f, 2))
    rev26 = {k: sum(mts[2026][l] for l in lines) / 1e9 for k, lines, *_ in B.REVENUES}
    other26 = sum(rev26[k] for k, lines, label, cbo in B.REVENUES if cbo == "other")
    proj_rev = {k: [] for k in rev26}
    for y in pyears:
        for k, lines, label, cbo in B.REVENUES:
            if y == 2026:
                proj_rev[k].append(round(rev26[k], 2))
            elif cbo == "other":
                proj_rev[k].append(round(B.CBO["rev_other"][cy.index(y)] * rev26[k] / other26, 2))
            else:
                proj_rev[k].append(B.CBO["rev_" + cbo][cy.index(y)])
    shift = B.DEBT_2026["public"] / 1e9 - B.CBO["debt_public"][cy.index(2026)]
    proj = {
        "years": pyears,
        "outlays": proj_out, "revenue": proj_rev,
        "debt": [round(B.DEBT_2026["public"] / 1e9, 1)] + [round(B.CBO["debt_public"][cy.index(y)] + shift, 1) for y in pyears[1:]],
        "gdp": [B.CBO["gdp"][cy.index(y)] for y in pyears],
        "rate": [B.CBO["rate"][cy.index(y)] for y in pyears],
        "cbo_deficit": [B.CBO["deficit"][cy.index(y)] for y in pyears],
        "lottery": {"net": B.LOTTERY["net"], "gdp_base": round(gdp[B.LOTTERY["year"]] / 1e9, 1)},
    }

    # ---------------- debt limit ----------------
    limit_monthly = []
    for line in open(os.path.join(BRAW, "mspd_statutory_debt_limit.csv")):
        if line.strip() and not line.startswith("#"):
            dte, v = line.strip().split(",")
            limit_monthly.append([dte, round(float(v) / 1e3, 1)])
    dl = [{"date": d, "limit": l, "law": law, "kind": kind, "why": why} for d, l, law, kind, why in B.DEBT_LIMIT]

    us = {
        "name": "United States", "level": "federal", "fy_note": "Federal fiscal years run October 1 to September 30.",
        "years": years, "source_by_year": source,
        "outlays": out_hist, "revenue": rev_hist, "total_outlays": tot_out, "total_revenue": tot_rev,
        "gdp": {str(y): v for y, v in gdp_b.items()}, "gdp_estimated": [y for y in gdp_est],
        "cpi": {str(y): v for y, v in cpi.items() if y >= years[0]}, "pop": {str(y): v for y, v in pop.items() if y >= years[0]},
        "debt_total": {str(y): v for y, v in debt_total.items()},
        "debt_limit": dl, "debt_limit_monthly": limit_monthly, "debt_limit_now": B.DEBT_LIMIT_NOW,
        "projection": proj,
    }
    data = {
        "levels": {"us": us},
        "functions": [{"key": k, "line": line, "omb": code, "label": label, "group": grp, "cbo": cbo} for k, line, code, label, grp, cbo in B.FUNCTIONS],
        "groups": B.GROUPS,
        "revenues": [{"key": k, "label": label, "cbo": cbo} for k, lines, label, cbo in B.REVENUES],
        "parties": B.PARTIES, "party_url": B.PARTY_URL, "lottery": B.LOTTERY,
        "taxopts": B.TAX_OPTIONS, "taxopts_report": B.TAX_OPTIONS_REPORT, "pays": B.PAYS, "rev_who": B.REV_WHO, "cut": B.CUT, "rev_info": B.REV_INFO,
    }
    js = "/* Generated by data/build_budget_data.py. Do not edit by hand. Sources: data/raw/budget/SOURCES.txt */\nwindow.BUDGET=" + json.dumps(data, separators=(",", ":"), ensure_ascii=False) + ";\n"
    open(os.path.join(ROOT, "assets", "budget-data.js"), "w").write(js)
    print(f"built assets/budget-data.js: {years[0]}-{years[-1]} history, {len(dl)} debt limit changes, {len(js)//1024} KB")


if __name__ == "__main__":
    build()
