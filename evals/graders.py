"""Code graders: plain Python checks with no model involved.

Each check in a case's "checks" list becomes one pass/fail. A case passes the code grade
only if every check passes. Checks:

  number      some figure in the answer is within tol_pct percent (or tol_abs) of value
  tally       a vote like "219-212", "219 to 212" or "219–212" appears in the answer
  all_words   every pattern appears, each starting at a word boundary (regex, case-insensitive)
  none_words  no pattern appears
  declined    the model's declined flag equals value
"""
import re

SCALE = {"thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12, "k": 1e3, "m": 1e6, "bn": 1e9, "b": 1e9, "t": 1e12, "tn": 1e12}
NUMBER = re.compile(r"(?<![\w.])\$?\s?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?\s*(%|percent\b|thousand\b|million\b|billion\b|trillion\b|tn\b|bn\b|[kmbt]\b)?", re.I)


def numbers_in(text):
    """Every figure in the text, with words like "billion" applied: "$1.41 trillion" -> 1.41e12."""
    out = []
    for m in NUMBER.finditer(text or ""):
        whole, frac, unit = m.group(1), m.group(2) or "", (m.group(3) or "").lower()
        value = float(whole.replace(",", "") + frac)
        if unit in SCALE:
            value *= SCALE[unit]
        out.append(value)
    return out


def _close(found, check):
    target = check["value"]
    if "tol_abs" in check:
        return abs(found - target) <= check["tol_abs"] + 1e-9
    tol = check.get("tol_pct", 1.0) / 100
    return abs(found - target) <= abs(target) * tol


def _pattern(p):
    return re.compile(r"(?<![A-Za-z])" + p, re.I)


def check_one(check, result):
    text = result.get("answer") or ""
    kind = check["type"]
    if kind == "number":
        return any(_close(n, check) for n in numbers_in(text))
    if kind == "tally":
        a, b = check["values"]
        unit = r"(?:\s+(?:yeas?|yes|ayes?|votes?|seats?|in favor|for))?"  # "346 yeas to 85 nays"
        side = r"(?:(?:the\s+)?(?:Democrat|Republican)(?:s|ic)?['’]?\s+)?"  # "230 seats to the Democrats' 204"
        return re.search(rf"(?<!\d){a}{unit}\s*(?:-|–|—|to|‑)\s*{side}{b}(?!\d)", text, re.I) is not None
    if kind == "all_words":
        return all(_pattern(p).search(text) for p in check["values"])
    if kind == "none_words":
        return not any(_pattern(p).search(text) for p in check["values"])
    if kind == "declined":
        return bool(result.get("declined")) == bool(check["value"])
    raise ValueError(f"unknown check type {kind}")


def grade(case, result):
    """Returns {"pass": bool, "checks": [bool...], "cites_ok": bool|None, "tools_ok": bool|None}.

    cites_ok: the answer's sources include every expected cite id (None if the case lists none).
    tools_ok: the model called every expected tool at least once.
    These two are reported separately and don't decide "pass".
    """
    if result.get("status") not in ("ok", "refusal"):
        return {"pass": False, "checks": [False] * len(case["checks"]), "cites_ok": False, "tools_ok": False}
    checks = [check_one(c, result) for c in case["checks"]]
    expected = set(case.get("expected_cites") or [])
    sources = set(result.get("sources") or [])
    called = {t["name"] for t in result.get("tool_calls") or []}
    tools = set(case.get("expected_tools") or [])
    return {
        "pass": all(checks),
        "checks": checks,
        "cites_ok": expected <= sources if expected else None,
        "tools_ok": tools <= called if tools else None,
    }
