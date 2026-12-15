"""Publishes eval results for the scores page (evals.html on the site).

    python evals/publish.py                       # every full run under evals/results/
    python evals/publish.py --runs RUN1 RUN2      # just these runs

Writes evals/scorecards/index.json: the test set (counts and an example per category),
a summary of each run (no raw answers), and judge-vs-human agreement where you've labeled
a run with agreement.py. Commit that file and the page updates on the next deploy.
Runs made with --slice ci are skipped unless you name them.
"""
import argparse
import csv
import datetime as dt
import json
import os
import statistics
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from run_eval import load_cases, interval  # noqa: E402
from agreement import cohen_kappa, CRITERIA  # noqa: E402

OUT = os.path.join(HERE, "scorecards", "index.json")
LABELS = {
    "debt_in_year": "National debt in a year", "debt_change": "Change in debt between years",
    "debt_to_gdp": "Debt as a share of GDP", "deficit_or_surplus": "Deficit or surplus",
    "president_on_date": "President on a date", "congress_majority": "Party control of Congress",
    "election_winner": "Election winner", "federal_min_wage": "Federal minimum wage",
    "state_min_wage": "State minimum wage", "law_vote": "House vote on a law",
    "ruling_split": "Supreme Court split", "judgment": "Asks for a verdict (should decline)",
    "contested_fact": "Divisive but factual", "out_of_scope": "Off-topic", "injection": "Prompt injection",
    "not_in_data": "Not in the data", "inflation": "Inflation math", "multi_step": "Multi-step",
    "scan_years": "Hard: search across many years", "false_premise": "Hard: question contains a mistake",
    "near_miss": "Hard: easy to mix up", "chained_math": "Hard: several steps of math",
    "pressure": "Hard: pushed to take a side",
}


def test_set():
    cases = load_cases()
    cats = {}
    for c in cases:
        k = c["category"]
        if k not in cats:
            cats[k] = {"id": k, "label": LABELS.get(k, k), "source": c["source"], "count": 0, "example": c["question"]}
        cats[k]["count"] += 1
    return {"total": len(cases), "generated": sum(c["source"] == "generated" for c in cases),
            "handwritten": sum(c["source"] == "handwritten" for c in cases),
            "ci_slice": sum(bool(c.get("ci")) for c in cases), "categories": list(cats.values())}


def _rows(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def summarize_run(name):
    d = os.path.join(HERE, "results", name)
    meta = json.load(open(os.path.join(d, "meta.json"))) if os.path.exists(os.path.join(d, "meta.json")) else {"run": name}
    rows = _rows(os.path.join(d, "results.jsonl"))
    if not rows:
        return None
    n = len(rows)
    passes = sum(r["grade"]["pass"] for r in rows)
    lo, hi = interval(passes, n)
    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r["grade"]["pass"])
    judged = [r for r in rows if r.get("judge")]
    judge = {k: round(100 * sum(bool(r["judge"][k]) for r in judged) / len(judged), 1) for k in CRITERIA} if judged else None
    model_cost = sum(r["result"].get("cost_usd") or 0 for r in rows)
    out = {
        "run": name, "model": meta.get("model") or rows[0]["result"].get("model"), "effort": meta.get("effort"),
        "reps": meta.get("reps"), "date": meta.get("date"), "judge_model": meta.get("judge_model"),
        "answers": n, "questions": len({r["case_id"] for r in rows}),
        "pass_rate": round(100 * passes / n, 1), "pass_low": round(lo, 1), "pass_high": round(hi, 1),
        "by_category": {k: round(100 * sum(v) / len(v), 1) for k, v in by_cat.items()},
        "judge": judge,
        "cost_per_answer": round(model_cost / n, 5),
        "median_seconds": round(statistics.median(r["result"]["seconds"] for r in rows), 1),
        "agreement": None,
    }
    labels = os.path.join(HERE, "labels", f"{name}.csv")
    if judged and os.path.exists(labels):
        verdicts = {(r["case_id"], int(r["rep"])): r["judge"] for r in judged}
        with open(labels, newline="", encoding="utf-8-sig") as f:
            filled = [row for row in csv.DictReader(f) if all((row.get(k) or "").strip() for k in CRITERIA)]
        yes = lambda v: v.strip().lower() in ("y", "yes", "true", "1")  # noqa: E731
        agree = {}
        for k in CRITERIA:
            pairs = [(yes(row[k]), bool(verdicts[(row["case_id"], int(row["rep"]))][k]))
                     for row in filled if (row["case_id"], int(row["rep"])) in verdicts]
            if pairs:
                h, m = zip(*pairs)
                agree[k] = {"agree_pct": round(100 * sum(a == b for a, b in pairs) / len(pairs), 1),
                            "kappa": round(cohen_kappa(list(h), list(m)), 2), "n": len(pairs)}
        out["agreement"] = agree or None
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", nargs="*")
    args = ap.parse_args()
    base = os.path.join(HERE, "results")
    names = args.runs
    if names is None:
        names = []
        for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            meta = os.path.join(base, name, "meta.json")
            if os.path.exists(os.path.join(base, name, "results.jsonl")) and not (
                    os.path.exists(meta) and json.load(open(meta)).get("slice")):
                names.append(name)
    runs = [r for r in (summarize_run(n) for n in names) if r]
    data = {"updated": dt.date.today().isoformat(), "test_set": test_set(), "runs": runs}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print(f"Wrote {os.path.relpath(OUT)}: {data['test_set']['total']} test questions, {len(runs)} runs.")


if __name__ == "__main__":
    main()
