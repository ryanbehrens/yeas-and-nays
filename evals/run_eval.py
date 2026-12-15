"""Runs the eval: asks every test question, grades the answers, and prints a scorecard.

    python evals/run_eval.py --slice ci                 # ~33 cases, the pull-request check
    python evals/run_eval.py --reps 3 --judge           # full run, 3 tries per question
    python evals/run_eval.py --model claude-haiku-5-5   # same test, cheaper model

Each answer is saved to evals/results/<run>/results.jsonl as soon as it comes back, so a run
that stops partway picks up where it left off when you run the same command again. API errors
go to errors.jsonl and are left out of the score (they are counted and shown).

This calls the Claude API and costs money. It needs ANTHROPIC_API_KEY (or `ant auth login`).
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import json
import math
import os
import sys
import threading
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from ledger_qa import answer, DEFAULT_MODEL  # noqa: E402
from graders import grade  # noqa: E402

CASE_FILES = [os.path.join(HERE, "cases", name) for name in ("golden.jsonl", "handwritten.jsonl", "hard.jsonl")]


def load_cases(slice_name=None, limit=None, only=None):
    cases = []
    for path in CASE_FILES:
        with open(path) as f:
            cases += [json.loads(line) for line in f if line.strip()]
    if slice_name == "ci":
        cases = [c for c in cases if c.get("ci")]
    if only:
        cases = [c for c in cases if c["category"] in only or c["id"] in only]
    return cases[:limit] if limit else cases


def interval(passes, n):
    """95% Wilson interval for a pass rate, as (low, high) percentages."""
    if n == 0:
        return (0.0, 0.0)
    p, z = passes / n, 1.96
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (100 * (centre - half), 100 * (centre + half))


def _read_jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def summarize(rows, errors, judged):
    lines = []
    n = len(rows)
    passes = sum(r["grade"]["pass"] for r in rows)
    lo, hi = interval(passes, n)
    lines.append(f"Code-graded pass rate: {passes}/{n} = {100 * passes / max(n, 1):.1f}%  (95% range {lo:.0f}% to {hi:.0f}%)")
    if judged:
        jrows = [r for r in rows if r.get("judge")]
        for k in ("supported", "neutral", "on_target"):
            ok = sum(bool(r["judge"].get(k)) for r in jrows)
            lines.append(f"Judge {k:<10} {ok}/{len(jrows)} = {100 * ok / max(len(jrows), 1):.1f}%")
        both = sum(r["grade"]["pass"] and all(r["judge"].get(k) for k in ("supported", "neutral", "on_target")) for r in jrows)
        lines.append(f"Passes code checks and all judge checks: {both}/{len(jrows)}")
    cites = [r["grade"]["cites_ok"] for r in rows if r["grade"]["cites_ok"] is not None]
    tools = [r["grade"]["tools_ok"] for r in rows if r["grade"]["tools_ok"] is not None]
    if cites:
        lines.append(f"Cited the expected records: {sum(cites)}/{len(cites)}   Used the expected tools: {sum(tools)}/{len(tools)}")
    statuses = defaultdict(int)
    for r in rows:
        statuses[r["result"]["status"]] += 1
    lines.append("Statuses: " + ", ".join(f"{k} {v}" for k, v in sorted(statuses.items())) + (f", API errors {len(errors)}" if errors else ""))

    lines.append("")
    lines.append(f"{'category':<20} {'pass':>9} {'rate':>7}")
    by_cat = defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r["grade"]["pass"])
    for cat in sorted(by_cat):
        v = by_cat[cat]
        lines.append(f"{cat:<20} {sum(v):>4}/{len(v):<4} {100 * sum(v) / len(v):>6.0f}%")

    # Consistency: with several tries per question, how often did a question pass every time?
    by_case = defaultdict(list)
    for r in rows:
        by_case[r["case_id"]].append(r["grade"]["pass"])
    if any(len(v) > 1 for v in by_case.values()):
        flaky = [k for k, v in by_case.items() if 0 < sum(v) < len(v)]
        lines.append("")
        lines.append(f"Questions that passed some tries and failed others: {len(flaky)} of {len(by_case)}")

    cost = sum(r["result"].get("cost_usd") or 0 for r in rows) + sum((r.get("judge") or {}).get("cost_usd") or 0 for r in rows)
    secs = sorted(r["result"]["seconds"] for r in rows)
    calls = [len(r["result"]["tool_calls"]) for r in rows]
    if secs:
        lines.append("")
        lines.append(f"Cost: ${cost:.2f} total, ${cost / n:.4f} per answer (judge included)")
        lines.append(f"Time per answer: median {secs[len(secs) // 2]:.1f}s, slowest 5% {secs[int(len(secs) * 0.95)]:.1f}s; lookups per answer: {sum(calls) / n:.1f}")

    fails = [r for r in rows if not r["grade"]["pass"]][:15]
    if fails:
        lines.append("")
        lines.append("First failures (read these: error analysis starts here):")
        for r in fails:
            lines.append(f"  {r['case_id']} [rep {r['rep']}]: {r['result']['answer'][:160]!r}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default=os.environ.get("LEDGER_MODEL", DEFAULT_MODEL))
    ap.add_argument("--effort", default=os.environ.get("LEDGER_EFFORT", "medium"))
    ap.add_argument("--reps", type=int, default=1, help="tries per question (3 gives a steadier score)")
    ap.add_argument("--slice", choices=["ci"], help="only the cases marked for the pull-request check")
    ap.add_argument("--only", nargs="*", help="only these categories or case ids")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--judge", action="store_true", help="also grade with the AI judge (adds cost)")
    ap.add_argument("--judge-model", default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--run", help="run name (folder under evals/results); same name resumes")
    ap.add_argument("--min-pass", type=float, default=None, help="exit 1 if the code-graded pass rate is below this percent")
    args = ap.parse_args()

    cases = load_cases(args.slice, args.limit, args.only)
    run = args.run or f"{dt.date.today().isoformat()}-{args.model}-{args.effort}" + ("-ci" if args.slice else "")
    out_dir = os.path.join(HERE, "results", run)
    os.makedirs(out_dir, exist_ok=True)
    results_path, errors_path = os.path.join(out_dir, "results.jsonl"), os.path.join(out_dir, "errors.jsonl")

    with open(os.path.join(out_dir, "meta.json"), "w") as f:
        json.dump({"run": run, "model": args.model, "effort": args.effort, "reps": args.reps, "slice": args.slice,
                   "judge_model": (args.judge_model or os.environ.get("JUDGE_MODEL", "claude-sonnet-5-5")) if args.judge else None,
                   "date": dt.date.today().isoformat()}, f, indent=2)

    done = {(r["case_id"], r["rep"]) for r in _read_jsonl(results_path)}
    todo = [(c, rep) for c in cases for rep in range(args.reps) if (c["id"], rep) not in done]
    print(f"Run {run}: {len(cases)} questions x {args.reps} tries; {len(done)} already done, {len(todo)} to go.", flush=True)

    judge_fn = None
    if args.judge:
        from judge import judge as judge_fn  # noqa: E402

    lock = threading.Lock()

    def work(case, rep):
        try:
            result = answer(case["question"], model=args.model, effort=args.effort)
            row = {"case_id": case["id"], "rep": rep, "category": case["category"], "question": case["question"],
                   "result": result, "grade": grade(case, result)}
            if judge_fn:
                row["judge"] = judge_fn(case["question"], result, model=args.judge_model)
            with lock, open(results_path, "a") as f:
                f.write(json.dumps(row) + "\n")
            return row
        except Exception as exc:  # keep going; record it
            with lock, open(errors_path, "a") as f:
                f.write(json.dumps({"case_id": case["id"], "rep": rep, "error": f"{type(exc).__name__}: {exc}"}) + "\n")
            print(f"  error on {case['id']}: {type(exc).__name__}: {exc}", flush=True)
            return None

    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(work, c, rep) for c, rep in todo]
        for i, fut in enumerate(cf.as_completed(futures), 1):
            row = fut.result()
            mark = "error" if row is None else ("pass" if row["grade"]["pass"] else "FAIL")
            if row is not None and (not row["grade"]["pass"] or i % 10 == 0):
                print(f"  [{i}/{len(todo)}] {mark} {row['case_id'] if row else ''}", flush=True)

    wanted = {c["id"] for c in cases}
    rows = [r for r in _read_jsonl(results_path) if r["case_id"] in wanted and r["rep"] < args.reps]
    got = {(r["case_id"], r["rep"]) for r in rows}
    errors = [e for e in _read_jsonl(errors_path) if e["case_id"] in wanted and (e["case_id"], e["rep"]) not in got]
    report = f"Model {args.model}, effort {args.effort}\n" + summarize(rows, errors, bool(judge_fn))
    with open(os.path.join(out_dir, "summary.txt"), "w") as f:
        f.write(report + "\n")
    print("\n" + report)

    if args.min_pass is not None and rows:
        rate = 100 * sum(r["grade"]["pass"] for r in rows) / len(rows)
        if rate < args.min_pass:
            print(f"\nPass rate {rate:.1f}% is below the {args.min_pass}% bar.")
            sys.exit(1)


if __name__ == "__main__":
    main()
