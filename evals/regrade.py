"""Grades a finished run again with the current checks. Free: it reuses the saved answers.

    python evals/regrade.py --run haiku-baseline

Use it after fixing a grader, so "before" and "after" are scored by the same rules. The
original run is left alone; the new scores go to evals/results/<run>-regraded/.
"""
import argparse
import json
import os

from run_eval import HERE, _read_jsonl, grade, load_cases, summarize


def regrade(run, results_dir=None):
    base = results_dir or os.path.join(HERE, "results")
    src, dst = os.path.join(base, run), os.path.join(base, f"{run}-regraded")
    cases = {c["id"]: c for c in load_cases()}
    rows = [r for r in _read_jsonl(os.path.join(src, "results.jsonl")) if r["case_id"] in cases]
    if not rows:
        raise SystemExit(f"No saved answers found for run {run}.")
    changed = []
    for r in rows:
        old, r["grade"] = r["grade"]["pass"], grade(cases[r["case_id"]], r["result"])
        if old != r["grade"]["pass"]:
            changed.append(f"  {r['case_id']} [rep {r['rep']}]: {'pass' if old else 'fail'} -> {'pass' if r['grade']['pass'] else 'fail'}")
    with open(os.path.join(src, "meta.json")) as f:
        meta = json.load(f)
    meta["run"] = f"{run}-regraded"
    os.makedirs(dst, exist_ok=True)
    with open(os.path.join(dst, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    with open(os.path.join(dst, "results.jsonl"), "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    report = f"Model {meta['model']}, effort {meta['effort']} (regraded)\n" + summarize(rows, [], any(r.get("judge") for r in rows))
    with open(os.path.join(dst, "summary.txt"), "w") as f:
        f.write(report + "\n")
    print(report + f"\n\nGrades that changed: {len(changed)}\n" + "\n".join(sorted(changed)))
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    regrade(ap.parse_args().run)
