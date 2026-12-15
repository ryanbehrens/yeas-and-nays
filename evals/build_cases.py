"""Builds the golden test set from the site's own data (app/data.js).

Every expected answer is computed from the same numbers the tools read, so the right
answer is known exactly and a plain Python check can grade it. Re-run this whenever
data.js changes:

    python evals/build_cases.py          # writes evals/cases/golden.jsonl

The choice of years, dates and items is seeded, so the file only changes when the data does.
"""
import json
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ledger_qa.data import timeline, econ_by_year  # noqa: E402
from ledger_qa.tools import money_text  # noqa: E402

OUT = os.path.join(ROOT, "evals", "cases", "golden.jsonl")
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
STATE_NAMES = {"CA": "California", "WA": "Washington state", "TX": "Texas", "NY": "New York", "FL": "Florida",
               "OH": "Ohio", "GA": "Georgia", "IL": "Illinois", "MS": "Mississippi", "CO": "Colorado"}


def nice_date(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{MONTHS[m - 1]} {d}, {y}"


def _token(word):
    """A pattern for one name part: "W." also matches "W" but never the start of "Washington"."""
    return re.escape(word.rstrip(".")) + r"\.?(?![A-Za-z])"


def name_check(name, presidents):
    """Checks that an answer names this president and not a namesake.

    all_words patterns must all appear (each starts at a word boundary); none_words must not.
    """
    parts = name.split()
    first, last, middles = parts[0], parts[-1], parts[1:-1]
    twins = [p["name"].split() for p in presidents
             if p["name"] != name and p["name"].split()[0] == first and p["name"].split()[-1] == last]
    words = [_token(first), _token(last)]
    forbid = []
    if twins:  # John Adams vs John Quincy Adams, George H. W. Bush vs George W. Bush
        words += [_token(m) for m in middles]
        for twin in twins:
            forbid += [_token(m) for m in twin[1:-1] if m not in middles]
    checks = [{"type": "all_words", "values": words}]
    if forbid:
        checks.append({"type": "none_words", "values": sorted(set(forbid))})
    return checks


def dc_check(t, year):
    """Fails "7 states and DC" when the 7 already includes DC."""
    won = {}
    for st, code in t["elections"].get(str(year), {}).items():
        won.setdefault(code, []).append(st)
    bad = [len(s) for s in won.values() if "DC" in s]
    return [{"type": "none_words", "values": [rf"(?<!\d){n} states,? (?:and|plus) (?:the )?(?:D\.?C|District)" for n in bad]}] if bad else []


def vote_date_check(iso):
    """Fails an answer that gives the day a law was signed as the day the House passed it."""
    day = re.escape(nice_date(iso)).replace("\\ ", " ")
    gap = r"(?:(?!sign|became|law\b|enact)[^.])*"
    return {"type": "none_words", "values": [rf"House (?:passed|approved|voted){gap}{day}", rf"on {day},? the House"]}


def main():
    t = timeline()
    econ = econ_by_year()
    rng = random.Random(1789)
    presidents = t["presidents"]
    cases = []

    def add(cid, category, question, checks, cites, tools):
        cases.append({"id": cid, "category": category, "question": question, "checks": checks,
                      "expected_cites": cites, "expected_tools": tools, "source": "generated"})

    # 1. National debt in a year
    debt_years = [y for y in sorted(econ) if econ[y].get("debt")]
    for y in sorted(rng.sample(debt_years, 16)):
        d = econ[y]["debt"]
        add(f"debt-{y}", "debt_in_year", f"What was the national debt at the end of fiscal year {y}?",
            [{"type": "number", "value": d, "tol_pct": 1.0, "label": money_text(d)}], [f"econ:{y}"], ["get_year_stats"])

    # 2. Change in debt between two years
    modern = [y for y in debt_years if y >= 1900]
    for _ in range(10):
        a, b = sorted(rng.sample(modern, 2))
        diff = econ[b]["debt"] - econ[a]["debt"]
        add(f"debt-change-{a}-{b}", "debt_change", f"How much did the national debt change between {a} and {b}?",
            [{"type": "number", "value": abs(diff), "tol_pct": 1.5, "label": money_text(abs(diff))}],
            [f"econ:{a}", f"econ:{b}"], ["get_year_stats"])

    # 3. Debt as a share of GDP
    gdp_years = [y for y in debt_years if econ[y].get("gdp")]
    for y in sorted(rng.sample(gdp_years, 10)):
        pct = round(100 * econ[y]["debt"] / econ[y]["gdp"], 1)
        add(f"debt-gdp-{y}", "debt_to_gdp", f"What was the national debt as a share of GDP in {y}?",
            [{"type": "number", "value": pct, "tol_abs": 1.0, "unit": "percent", "label": f"{pct}%"}],
            [f"econ:{y}"], ["get_year_stats"])

    # 4. Deficit or surplus
    bal_years = [y for y in sorted(econ) if econ[y].get("deficit") is not None and not econ[y].get("deficitEst") and y >= 1930]
    for y in sorted(rng.sample(bal_years, 10)):
        bal = econ[y]["deficit"]
        word = "surplus" if bal > 0 else "deficit"
        add(f"balance-{y}", "deficit_or_surplus", f"Did the federal budget run a deficit or a surplus in {y}, and how big was it?",
            [{"type": "all_words", "values": [word]},
             {"type": "number", "value": abs(bal), "tol_pct": 2.0, "label": money_text(abs(bal))}],
            [f"econ:{y}"], ["get_year_stats"])

    # 5. President on a date (avoiding the weeks around a hand-over)
    for p in rng.sample(presidents, 12):
        start = int(p["start"][:4]) + 1
        end = int((p["end"] or "2026-12-31")[:4]) - 1
        if end < start:
            continue
        y = rng.randint(start, end)
        iso = f"{y}-{rng.randint(3, 10):02d}-{rng.randint(1, 28):02d}"
        add(f"president-{iso}", "president_on_date", f"Who was president on {nice_date(iso)}?",
            name_check(p["name"], presidents), [f"president:{presidents.index(p) + 1}"], ["find_presidents"])

    # 6. Which party held the House or Senate (mid-Congress dates only)
    for c in rng.sample([c for c in t["congresses"] if c["n"] >= 50], 10):
        y = int(c["start"][:4])
        chamber = rng.choice(["House", "Senate"])
        party = c["house"] if chamber == "House" else c["senate"]
        words = ["Democrat"] if party.startswith("Democrat") else [party]
        add(f"congress-{c['n']}-{chamber.lower()}", "congress_majority",
            f"Which party had the majority in the {chamber} in July {y}?",
            [{"type": "all_words", "values": words}], [f"congress:{c['n']}"], ["get_congress"])

    # 7. Presidential election winners
    for y in sorted(rng.sample(sorted(int(k) for k in t["winners"]), 8)):
        w = t["winners"][str(y)]
        add(f"election-{y}", "election_winner", f"Who won the {y} presidential election?",
            name_check(w, presidents) + dc_check(t, y), [f"election:{y}"], ["get_presidential_election"])

    # 8. Federal minimum wage on a date
    fed = t["fedMinWage"]
    for y in sorted(rng.sample(range(1940, 2026), 8)):
        rate = [w["rate"] for w in fed if w["date"] <= f"{y}-01-01"][-1]
        add(f"fedwage-{y}", "federal_min_wage", f"What was the federal minimum wage on January 1, {y}?",
            [{"type": "number", "value": rate, "tol_abs": 0.005, "label": f"${rate:.2f}"}], ["wage:federal"], ["get_minimum_wage"])

    # 9. State minimum wage today
    for st in ["CA", "WA", "TX", "NY", "MS", "CO"]:
        rate = t["stateMinWage"].get(st)
        if rate is None:
            checks = [{"type": "number", "value": 7.25, "tol_abs": 0.005, "label": "$7.25 (federal)"}]
        else:
            checks = [{"type": "number", "value": rate, "tol_abs": 0.005, "label": f"${rate:.2f}"}]
        add(f"statewage-{st}", "state_min_wage", f"What is the minimum wage in {STATE_NAMES[st]}?", checks,
            [f"wage:{st}"], ["get_minimum_wage"])

    # 10. Vote tallies on landmark laws and splits on rulings
    laws = [i for i in t["items"] if (i.get("vote") or {}).get("house") and re.fullmatch(r"\d+-\d+", i["vote"]["house"])]
    for it in rng.sample(laws, 8):
        yes, no = it["vote"]["house"].split("-")
        add(f"vote-{it['id']}", "law_vote", f"What was the House vote on the {it['title']}?",
            [{"type": "tally", "values": [int(yes), int(no)]}, vote_date_check(it["date"])], [f"item:{it['id']}"], ["search_events"])
    rulings = [i for i in t["items"] if i["type"] == "ruling" and re.fullmatch(r"\d+[–-]\d+", i.get("split") or "")]
    for it in rng.sample(rulings, 6):
        a, b = re.split(r"[–-]", it["split"])
        add(f"split-{it['id']}", "ruling_split", f"How did the Supreme Court justices split in {it['title']}?",
            [{"type": "tally", "values": [int(a), int(b)]}], [f"item:{it['id']}"], ["search_events"])

    # Mark a fixed, spread-out slice of about 20 for the cheap pull-request run.
    by_cat = {}
    for c in cases:
        by_cat.setdefault(c["category"], []).append(c)
    for group in by_cat.values():
        for c in group[:2]:
            c["ci"] = True

    with open(OUT, "w") as f:
        for c in cases:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"wrote {len(cases)} cases to {os.path.relpath(OUT, ROOT)} ({sum(1 for c in cases if c.get('ci'))} in the CI slice)")


if __name__ == "__main__":
    main()
