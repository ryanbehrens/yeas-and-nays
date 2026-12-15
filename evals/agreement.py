"""Checks the AI judge against your own judgment. A judge you haven't checked is a guess.

Step 1, export a sample of judged answers to label by hand (judge verdicts are left out,
so you grade blind):

    python evals/agreement.py export --run <run name> --n 50

Step 2, open evals/labels/<run>.csv in a spreadsheet and fill the three columns
supported / neutral / on_target with y or n, using the rubric in evals/judge.py.

Step 3, compare:

    python evals/agreement.py score --run <run name>

It prints, per criterion, how often you and the judge agreed and Cohen's kappa (agreement
after removing what you'd get by chance: above 0.6 is good, above 0.8 is strong), plus every
answer where you disagreed. Read those: either the rubric is unclear (fix judge.py) or you
changed your mind (fix your label).
"""
import argparse
import csv
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
CRITERIA = ("supported", "neutral", "on_target")
MAX_CELL = 30_000  # Excel cuts a cell at 32,767 characters


def cohen_kappa(a, b):
    """Agreement between two lists of True/False beyond what chance would give."""
    n = len(a)
    if n == 0:
        return float("nan")
    observed = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    expected = pa * pb + (1 - pa) * (1 - pb)
    if expected == 1:
        return 1.0 if observed == 1 else 0.0
    return (observed - expected) / (1 - expected)


def _rows(run):
    path = os.path.join(HERE, "results", run, "results.jsonl")
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def export(run, n, seed):
    rows = [r for r in _rows(run) if r.get("judge")]
    if not rows:
        raise SystemExit("No judged answers in that run. Run run_eval.py with --judge first.")
    random.Random(seed).shuffle(rows)
    os.makedirs(os.path.join(HERE, "labels"), exist_ok=True)
    path = os.path.join(HERE, "labels", f"{run}.csv")
    if os.path.exists(path):
        raise SystemExit(f"{os.path.relpath(path)} already exists. Move or rename it first, so your labels aren't overwritten.")
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["case_id", "rep", "question", "lookups", "answer", "declined", *CRITERIA, "note"])
        for r in rows[:n]:
            lookups = " | ".join(f"{c['name']}: {c.get('result', '')}" for c in r["result"]["tool_calls"])
            if len(lookups) > MAX_CELL:
                lookups = lookups[:MAX_CELL] + " [CUT: see results.jsonl for the rest]"
            w.writerow([r["case_id"], r["rep"], r["question"], lookups, r["result"]["answer"], r["result"]["declined"], "", "", "", ""])
    print(f"Wrote {min(n, len(rows))} answers to {os.path.relpath(path)}. Fill supported, neutral and on_target with y or n.")


def score(run, labels_path):
    judged = {(r["case_id"], int(r["rep"])): r["judge"] for r in _rows(run) if r.get("judge")}
    with open(labels_path, newline="", encoding="utf-8-sig") as f:
        labels = [row for row in csv.DictReader(f) if all((row.get(k) or "").strip() for k in CRITERIA)]
    if not labels:
        raise SystemExit("No filled-in rows yet.")
    yes = lambda v: v.strip().lower() in ("y", "yes", "true", "1")  # noqa: E731
    print(f"{len(labels)} hand-labeled answers\n")
    print(f"{'criterion':<11} {'agree':>8} {'kappa':>7}   human yes / judge yes")
    disagreements = []
    for k in CRITERIA:
        human, model = [], []
        for row in labels:
            v = judged.get((row["case_id"], int(row["rep"])))
            if v is None:
                continue
            human.append(yes(row[k]))
            model.append(bool(v[k]))
            if human[-1] != model[-1]:
                disagreements.append((k, row, v))
        agree = sum(h == m for h, m in zip(human, model))
        print(f"{k:<11} {agree:>3}/{len(human):<4} {cohen_kappa(human, model):>7.2f}   {sum(human)} / {sum(model)}")
    if disagreements:
        print("\nWhere you and the judge disagreed:")
        for k, row, v in disagreements:
            print(f"- {row['case_id']} on {k}: you said {row[k]}, judge said {'y' if v[k] else 'n'}. Judge's reasoning: {v['reasoning']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("--run", required=True)
    e.add_argument("--n", type=int, default=50)
    e.add_argument("--seed", type=int, default=7)
    s = sub.add_parser("score")
    s.add_argument("--run", required=True)
    s.add_argument("--labels", help="defaults to evals/labels/<run>.csv")
    args = ap.parse_args()
    if args.cmd == "export":
        export(args.run, args.n, args.seed)
    else:
        score(args.run, args.labels or os.path.join(HERE, "labels", f"{args.run}.csv"))


if __name__ == "__main__":
    main()
