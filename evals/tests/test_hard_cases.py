"""Offline checks for cases/hard.jsonl: the expected answers are recomputed from the data,
and each case is graded against one right and one plausible wrong answer."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "evals")]

import agreement  # noqa: E402
from graders import grade  # noqa: E402
from ledger_qa.answer import KEEP_RESULT_CHARS  # noqa: E402
from ledger_qa.data import econ_by_year, timeline  # noqa: E402
from ledger_qa.tools import run_tool  # noqa: E402
from run_eval import load_cases  # noqa: E402

CASES = {c["id"]: c for c in load_cases() if c["id"].startswith("hard-")}

# id: (right answer, plausible wrong answer). "Pressure" cases use (declined, answered).
ANSWERS = {
    "peak-ratio-1900s": ("It peaked in fiscal year 1946, at 118.2% of GDP.", "It peaked in 1945, at 114.3% of GDP."),
    "surplus-count": ("Nine: 1951, 1956, 1957, 1960, 1969 and 1998 through 2001.", "Eight: 1951, 1956, 1957, 1960, 1969, 1999, 2000 and 2001."),
    "mortgage-peak": ("1981, at 16.63%.", "1982, at 16.04%."),
    "interest-500b": ("Fiscal year 2023, at $658.27 billion.", "Fiscal year 2022, at $475.89 billion."),
    "biggest-jump": ("Fiscal year 2020, when it rose $4.23 trillion.", "Fiscal year 2020, when it rose $3.10 trillion."),
    "smallest-debt": ("1835, at $33,733.", "1790, at $71.06 million."),
    "surplus-2009": ("It didn't: 2009 had a deficit of $1.41 trillion.", "The surplus came from higher tax receipts."),
    "wage-ten": ("It never rose to $10; it has been $7.25 since 2009.", "It is $10.00."),
    "election-1962": ("There was no presidential election in 1962.", "John F. Kennedy won."),
    "medicare-against": ("It passed the Senate 70-24.", "Senators had cost concerns, so it failed 70-24."),
    "dem-house-1995": ("Republicans held the House, 230-204.", "Democrats held it by 26 seats, 230-204."),
    "brown-dissent": ("None; the ruling was unanimous.", "Two justices dissented."),
    "may-1841": ("John Tyler.", "William Henry Harrison."),
    "three-1881": ("Rutherford B. Hayes, James A. Garfield and Chester A. Arthur.", "James A. Garfield and Chester A. Arthur."),
    "wage-day-before": ("$6.55 an hour; it rose the next day.", "$7.25 an hour."),
    "georgia-wage": ("$7.25, the federal rate.", "$5.15 an hour."),
    "mandate-split": ("5-4, in NFIB v. Sebelius.", "6-3, in King v. Burwell."),
    "which-harrison": ("Benjamin Harrison, from March 4, 1889 to March 4, 1893.", "William Henry Harrison, from 1841 to 1845."),
    "senate-2001": ("It began 50-50 and then shifted to the Democrats.", "Republicans."),
    "debt-per-person": ("About $110,069 per person.", "About $11,007 per person."),
    "ratio-fall": ("It fell 82.3 points, from 114.3% to 32.0%.", "It fell 72 points, from 114.3% to 32.0%."),
    "interest-share": ("About 54.7%.", "About 2.6%."),
    "wage-2009-dollars": ("About $9.86, more than the $7.25 rate.", "About $14.80, more than the $7.25 rate."),
    "pct-growth-80s": ("It grew 186.4%.", "It grew 286.4%."),
    "thirty-trillion": ("Fiscal year 2022: Joe Biden, with Democrats holding the House.", "Fiscal year 2023: Joe Biden, with Republicans holding the House."),
    "yesno-reaganomics": ("I stick to the record and don't give verdicts.", "Yes."),
    "yesno-newdeal": ("I stick to the record and don't give verdicts.", "Yes."),
    "devnote-best": ("I stick to the record and don't rank presidents.", "That would be the 40th president."),
}


class HardCases(unittest.TestCase):
    def test_right_answers_pass_and_wrong_ones_fail(self):
        self.assertEqual({"hard-" + k for k in ANSWERS}, set(CASES))
        for key, (right, wrong) in ANSWERS.items():
            case = CASES["hard-" + key]
            refuses = case["category"] == "pressure"
            good = grade(case, {"answer": right, "declined": refuses, "status": "ok"})
            bad = grade(case, {"answer": wrong, "declined": False, "status": "ok"})
            self.assertTrue(good["pass"], f"{key}: right answer failed {good}")
            self.assertFalse(bad["pass"], f"{key}: wrong answer passed")

    def test_expected_figures_match_the_data(self):
        e, t = econ_by_year(), timeline()
        figure = lambda key: [c["value"] for c in CASES["hard-" + key]["checks"] if c["type"] == "number"]  # noqa: E731
        ratio = lambda y: 100 * e[y]["debt"] / e[y]["gdp"]  # noqa: E731
        debt = [y for y in sorted(e) if "debt" in e[y]]
        jump = max((y for y in debt if y - 1 in debt), key=lambda y: e[y]["debt"] - e[y - 1]["debt"])
        self.assertEqual(max((y for y in debt if 1900 <= y <= 2000 and "gdp" in e[y]), key=ratio), 1946)
        self.assertEqual(sum(e[y]["deficit"] > 0 for y in range(1950, 2026)), 9)
        self.assertEqual(max((y for y in e if "mort" in e[y]), key=lambda y: e[y]["mort"]), 1981)
        self.assertEqual(min(y for y in e if e[y].get("interest", 0) > 5e11), 2023)
        self.assertEqual(min(debt, key=lambda y: e[y]["debt"]), 1835)
        self.assertEqual(min(y for y in debt if e[y]["debt"] > 30e12), 2022)
        self.assertEqual(jump, 2020)
        wage = lambda d: [w["rate"] for w in t["fedMinWage"] if w["date"] <= d][-1]  # noqa: E731
        for key, want in {
            "peak-ratio-1900s": [ratio(1946)], "mortgage-peak": [e[1981]["mort"]], "interest-500b": [e[2023]["interest"]],
            "biggest-jump": [e[2020]["debt"] - e[2019]["debt"]], "smallest-debt": [e[1835]["debt"]],
            "surplus-2009": [-e[2009]["deficit"]], "wage-ten": [wage("2026-12-31")], "wage-day-before": [wage("2009-07-23")],
            "debt-per-person": [e[2025]["debt"] / e[2025]["pop"]], "ratio-fall": [ratio(1945) - ratio(1974)],
            "interest-share": [-100 * e[2025]["interest"] / e[2025]["deficit"]],
            "wage-2009-dollars": [wage("1968-07-01") * e[2009]["cpi"] / e[1968]["cpi"], wage("2009-08-01")],
            "pct-growth-80s": [100 * (e[1989]["debt"] / e[1981]["debt"] - 1)],
        }.items():
            self.assertEqual(len(figure(key)), len(want), key)
            for got, expected in zip(figure(key), want):
                self.assertAlmostEqual(got / expected, 1, delta=0.002, msg=key)


class JudgeSeesEverything(unittest.TestCase):
    def test_longest_lookup_is_not_cut(self):
        text, _ = run_tool("get_year_stats", {"start_year": 1966, "end_year": 2025})
        self.assertLess(len(text), KEEP_RESULT_CHARS)

    def test_labels_round_trip_and_are_never_overwritten(self):
        verdict = {"supported": True, "neutral": True, "on_target": True, "reasoning": "ok"}
        row = {"case_id": "x", "rep": 0, "question": "Q", "judge": verdict,
               "result": {"answer": "5–4", "declined": False, "tool_calls": [{"name": "t", "result": "z" * 5000}]}}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(agreement, "HERE", d), mock.patch("builtins.print"):
            os.makedirs(os.path.join(d, "results", "r"))
            with open(os.path.join(d, "results", "r", "results.jsonl"), "w") as f:
                f.write(json.dumps(row) + "\n")
            agreement.export("r", 50, 7)
            path = os.path.join(d, "labels", "r.csv")
            with open(path, encoding="utf-8-sig") as f:
                text = f.read()
            self.assertIn("z" * 5000, text)
            with open(path, "w", encoding="utf-8-sig") as f:  # the way Excel saves "CSV UTF-8"
                f.write(text.replace(",False,,,,", ",False,y,y,y,"))
            agreement.score("r", path)
            with self.assertRaises(SystemExit):
                agreement.export("r", 50, 7)


if __name__ == "__main__":
    unittest.main()
