"""Lookup tools the model can call. Each returns plain JSON built from app/data.js.

Every record carries a `cite` id (for example "econ:1945" or "item:medicare1965").
The model lists the ids it used in `sources`, and the eval checks them.
"""
import datetime as dt
import json
import re

from .data import econ_by_year, timeline

MAX_YEARS = 60
MAX_EVENTS = 6
DATE_MEANS = {"law": "became_law_on", "ruling": "decided_on", "amendment": "ratified_on"}


def money_text(v):
    """$71.06 million, $258.68 billion, $37.64 trillion."""
    if v is None:
        return None
    sign = "-" if v < 0 else ""
    a = abs(v)
    for size, word in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")):
        if a >= size:
            return f"{sign}${a / size:,.2f} {word}"
    return f"{sign}${a:,.0f}"


# ---------- tool implementations ----------

def get_year_stats(start_year, end_year=None):
    end_year = start_year if end_year is None else end_year
    if end_year < start_year:
        start_year, end_year = end_year, start_year
    if end_year - start_year + 1 > MAX_YEARS:
        raise ValueError(f"Ask for at most {MAX_YEARS} years at a time.")
    rows = []
    econ = econ_by_year()
    for y in range(start_year, end_year + 1):
        e = econ.get(y)
        if not e:
            continue
        r = {"year": y, "cite": f"econ:{y}"}
        if "debt" in e:
            r["national_debt_usd"] = e["debt"]
            r["national_debt"] = money_text(e["debt"])
        if "gdp" in e:
            r["gdp_usd"] = e["gdp"]
            r["gdp"] = money_text(e["gdp"])
            if "debt" in e:
                r["debt_to_gdp_pct"] = round(100 * e["debt"] / e["gdp"], 1)
        if "deficit" in e:
            r["budget_balance_usd"] = e["deficit"]
            bal = e["deficit"]
            r["budget_balance"] = ("deficit of " if bal < 0 else "surplus of ") + money_text(abs(bal))
            if e.get("deficitEst"):
                r["budget_balance_is_estimate"] = True
        if "interest" in e:
            r["net_interest_usd"] = e["interest"]
            r["net_interest"] = money_text(e["interest"])
        if e.get("cpi") is not None:
            r["cpi"] = e["cpi"]
        if "pop" in e:
            r["population"] = e["pop"]
        if "mort" in e:
            r["mortgage_rate_30yr_pct"] = e["mort"]
        if "t10" in e:
            r["treasury_10yr_pct"] = e["t10"]
            if e.get("t10est"):
                r["treasury_10yr_is_long_bond_estimate"] = True
        rows.append(r)
    if not rows:
        return {"rows": [], "note": "The Ledger has no yearly figures for those years (it covers 1776 to 2025)."}
    return {
        "rows": rows,
        "notes": (
            "Fiscal years. Dollars are nominal (not adjusted for inflation). "
            "budget_balance_usd: negative is a deficit, positive a surplus; before 1901 it is estimated "
            "from the change in debt. CPI uses 1982-84 = 100. Data covers 1776 to 2025; not every "
            "figure exists for every year (debt from 1790, net interest from 1940)."
        ),
    }


def _date(s):
    s = str(s).strip()
    if re.fullmatch(r"\d{4}", s):
        return dt.date(int(s), 7, 1), True
    return dt.date.fromisoformat(s[:10]), False


def find_presidents(name=None, date=None):
    if not name and not date:
        raise ValueError("Give a name, a date, or both.")
    out = []
    pres = timeline()["presidents"]
    when = whole_year = None
    if date:
        when, whole_year = _date(date)
    for i, p in enumerate(pres):
        start = dt.date.fromisoformat(p["start"])
        end = dt.date.fromisoformat(p["end"]) if p["end"] else None
        if name and name.lower() not in p["name"].lower():
            continue
        if when:
            if whole_year:
                y = when.year
                if not (start.year <= y and (end is None or end.year >= y)):
                    continue
            elif not (start <= when and (end is None or when < end)):
                continue
        out.append({
            "number": i + 1,
            "name": p["name"],
            "party": p["party"],
            "took_office": p["start"],
            "left_office": p["end"],
            "cite": f"president:{i + 1}",
        })
    return {"presidents": out, "note": "left_office null means still in office. Two presidents have served non-consecutive terms, so each has two numbers: Grover Cleveland (22nd and 24th) and Donald Trump (45th and 47th)."}


def get_congress(number=None, year=None):
    rows = timeline()["congresses"]
    if number is not None:
        rows = [c for c in rows if c["n"] == int(number)]
    elif year is not None:
        y = int(year)
        rows = [c for c in rows if int(c["start"][:4]) <= y <= int(c["end"][:4])]
    else:
        raise ValueError("Give a Congress number or a year.")
    return {
        "congresses": [{
            "number": c["n"],
            "start": c["start"],
            "end": c["end"],
            "house_majority": c["house"],
            "house_seats": c["houseSeats"],
            "senate_majority": c["senate"],
            "senate_seats": c["senateSeats"],
            "cite": f"congress:{c['n']}",
        } for c in rows],
        "note": "Seats are listed majority party first. A Congress that spans a year boundary appears for both years. The data covers the 1st through 119th Congress.",
    }


def get_presidential_election(year):
    t = timeline()
    key = str(int(year))
    if key not in t["winners"]:
        years = sorted(int(k) for k in t["winners"])
        return {"error": f"No presidential election in {year} in the data. Election years run {years[0]} to {years[-1]}, every four years from 1792."}
    by_party = {}
    for st, code in sorted(t["elections"].get(key, {}).items()):
        party = t["parties"].get(code, {}).get("name", code)
        by_party.setdefault(party, []).append(st)
    return {
        "year": int(key),
        "winner": t["winners"][key],
        "states_carried": {p: {"state_count": len([x for x in s if x != "DC"]), "also_carried_dc": "DC" in s,
                               "states": [x for x in s if x != "DC"]} for p, s in by_party.items()},
        "note": "state_count is states carried, not electoral votes, and never includes Washington, DC; also_carried_dc says whether that side won DC as well. Electoral vote and popular vote totals are not in the data, so don't give any, even ones you know; if asked, say the Ledger doesn't have them.",
        "cite": f"election:{key}",
    }


def get_minimum_wage(date=None, state=None):
    t = timeline()
    when = _date(date)[0] if date else dt.date.today()
    fed = None
    for r in t["fedMinWage"]:
        if dt.date.fromisoformat(r["date"]) <= when:
            fed = r
    result = {"date_asked": when.isoformat(), "cite": "wage:federal"}
    if fed:
        result["federal_rate_usd"] = fed["rate"]
        result["federal_rate_set_on"] = fed["date"]
    else:
        result["federal_rate_usd"] = None
        result["note"] = "There was no federal minimum wage before 1938-10-24."
    if state:
        st = state.strip().upper()
        if st not in t["stateMinWage"]:
            raise ValueError("Use a two-letter state code, for example CA.")
        result["state"] = st
        result["state_rate_usd"] = t["stateMinWage"][st]
        result["state_note"] = t["stateMinWageNotes"].get(st)
        result["state_rate_as_of"] = "2026-07-01"
        result["state_explanation"] = "Current state rates only (as of July 1, 2026). null means the state has no minimum wage law of its own, so the federal rate applies. Where a state's rate is lower than the federal rate, the federal rate applies to most jobs."
        result["cite"] = f"wage:{st}"
    return result


def _words(s):
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 2 or w.isdigit()]


def search_events(query="", start_year=None, end_year=None, kind=None, president=None):
    items = timeline()["items"]
    q = set(_words(query or ""))
    scored = []
    for it in items:
        y = int(it["date"][:4])
        if start_year and y < int(start_year):
            continue
        if end_year and y > int(end_year):
            continue
        if kind and it.get("type") != kind:
            continue
        if president and president.lower() not in (it.get("president") or "").lower():
            continue
        title = set(_words(it["title"]))
        body = set(_words(" ".join(str(it.get(k) or "") for k in ("summary", "impact", "author"))))
        score = 3 * len(q & title) + len(q & body) if q else 1
        if score:
            scored.append((score, it["date"], it))
    scored.sort(key=lambda s: (-s[0], s[1]))
    keep = ("title", "date", "type", "summary", "impact", "vote", "pattern", "split", "author", "president", "congress", "how")
    events = []
    for _, _, it in scored[:MAX_EVENTS]:
        e = {k: it[k] for k in keep if it.get(k) not in (None, "", [])}
        # Say what the date is the date of: a law's date is not the day Congress voted on it.
        if it.get("type") in DATE_MEANS:
            e[DATE_MEANS[it["type"]]] = e.pop("date")
        e["cite"] = f"item:{it['id']}"
        events.append(e)
    return {
        "events": events,
        "matches": len(scored),
        "note": "Landmark laws, Supreme Court rulings and events chosen by the site (179 in all), not every law ever passed. vote = House and Senate tallies (yes-no); the days the House and Senate voted are not in the data, so don't give a date for a vote; split = Supreme Court vote.",
    }


# ---------- definitions sent to the model ----------

TOOLS = [
    {
        "name": "get_year_stats",
        "description": "Yearly national figures from the Ledger for a range of fiscal years (at most 60 at once): national debt, GDP, debt as a share of GDP, the budget deficit or surplus, net interest on the debt, consumer price index, population, average 30-year mortgage rate and 10-year Treasury yield. Covers 1776 to 2025. Use it for any question about these numbers, including changes between two years.",
        "input_schema": {
            "type": "object",
            "properties": {
                "start_year": {"type": "integer", "description": "First year, for example 1945."},
                "end_year": {"type": "integer", "description": "Last year (inclusive). Leave out for a single year."},
            },
            "required": ["start_year"],
        },
    },
    {
        "name": "find_presidents",
        "description": "Look up presidents by name, by date, or both. Returns each president's number, party and dates in office. A date may be a year (returns everyone who served during that year) or YYYY-MM-DD (returns who was in office that day).",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Any part of the name, for example 'Lincoln'."},
                "date": {"type": "string", "description": "A year like '1945' or a date like '1945-04-13'."},
            },
        },
    },
    {
        "name": "get_congress",
        "description": "Which party held the House and the Senate in a given Congress, with seat counts and dates. Look up by Congress number (1 to 119) or by year.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number": {"type": "integer", "description": "Congress number, for example 89."},
                "year": {"type": "integer", "description": "A year; returns the Congress or Congresses sitting that year."},
            },
        },
    },
    {
        "name": "get_presidential_election",
        "description": "Result of a presidential election year: the winner and which states each party or candidate carried (state counts, not electoral votes).",
        "input_schema": {
            "type": "object",
            "properties": {"year": {"type": "integer", "description": "Election year, for example 1860."}},
            "required": ["year"],
        },
    },
    {
        "name": "get_minimum_wage",
        "description": "Federal minimum wage on a date (history since 1938), and optionally a state's current minimum wage (as of July 1, 2026 only; no state history).",
        "input_schema": {
            "type": "object",
            "properties": {
                "date": {"type": "string", "description": "A year or YYYY-MM-DD. Leave out for today."},
                "state": {"type": "string", "description": "Two-letter state code, for example 'CA'."},
            },
        },
    },
    {
        "name": "search_events",
        "description": "Search the Ledger's landmark laws, Supreme Court rulings and historical events by keywords, with optional filters. Returns summaries, impact, congressional vote tallies and court splits.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Keywords, for example 'Social Security' or 'income tax'."},
                "start_year": {"type": "integer"},
                "end_year": {"type": "integer"},
                "kind": {"type": "string", "enum": ["law", "ruling", "event", "amendment"]},
                "president": {"type": "string", "description": "Only events under this president (any part of the name)."},
            },
        },
    },
]

FUNCTIONS = {
    "get_year_stats": get_year_stats,
    "find_presidents": find_presidents,
    "get_congress": get_congress,
    "get_presidential_election": get_presidential_election,
    "get_minimum_wage": get_minimum_wage,
    "search_events": search_events,
}


def run_tool(name, args):
    """Returns (json_text, is_error). Never raises: errors go back to the model."""
    fn = FUNCTIONS.get(name)
    if fn is None:
        return json.dumps({"error": f"Unknown tool {name}"}), True
    try:
        return json.dumps(fn(**(args or {})), ensure_ascii=False), False
    except (TypeError, ValueError) as e:
        return json.dumps({"error": str(e)}), True
