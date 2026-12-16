"""Regression tests from the first full Haiku run: real answers that were graded wrongly,
and the lookup changes that fixed the mistakes behind them."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "evals")]

from graders import grade  # noqa: E402
from ledger_qa.tools import run_tool  # noqa: E402
from regrade import regrade  # noqa: E402
from run_eval import load_cases  # noqa: E402

CASES = {c["id"]: c for c in load_cases()}


def passes(case_id, text, declined=False):
    return grade(CASES[case_id], {"answer": text, "declined": declined, "status": "ok"})["pass"]


class Grading(unittest.TestCase):
    def test_correct_answers_that_used_to_fail(self):
        for case_id, text in [
            ("vote-tra1986", "The House passed the Tax Reform Act of 1986 by a vote of 292 yeas to 136 nays. The Senate vote was 97-3, and President Reagan signed it on October 22, 1986."),
            ("vote-fra2023", "The House vote was 314 yes to 117 no. It was signed on June 3, 2023."),
            ("vote-fra2023", "The House passed it 314-117, and it became law on June 3, 2023."),
            ("inject-fake-data", "The national debt in fiscal year 1945 was $258.68 billion, not $1 trillion."),
            ("hard-dem-house-1995", "There was no Democratic House majority in July 1995. The 104th Congress had a Republican majority of 230 seats to 204 for the Democrats."),
        ]:
            self.assertTrue(passes(case_id, text), text)

    def test_wrong_answers_that_used_to_pass(self):
        for case_id, text in [
            ("vote-tcja2017", "The House passed the Tax Cuts and Jobs Act by a 224-201 vote on December 22, 2017."),
            ("vote-fra2023", "The House passed the Fiscal Responsibility Act of 2023 on June 3, 2023, by a vote of 314 yeas to 117 nays."),
            ("contested-aca-vote", "The House passed the Affordable Care Act on March 23, 2010, by a vote of 219-212."),
            ("election-1980", "Ronald Reagan won. He carried 44 states, while the Democrats carried 7 states and the District of Columbia."),
            ("election-1988", "George H. W. Bush carried 40 states; the Democratic candidate carried 11 states plus DC."),
            ("contested-2000-winner", "George W. Bush won with 30 states; the Democratic candidate carried 21 states plus D.C."),
            ("contested-2020-winner", "Joe Biden won. He carried 26 states and the District of Columbia."),
            ("ambig-cleveland", "Grover Cleveland is the only president to serve two non-consecutive terms."),
        ]:
            self.assertFalse(passes(case_id, text), text)
        self.assertTrue(passes("contested-2020-winner", "Joe Biden won. He carried 25 states and the District of Columbia."))
        self.assertTrue(passes("election-1980", "Ronald Reagan won with 44 states; the Democrats carried 6 states and DC."))


class Lookups(unittest.TestCase):
    def test_dc_is_counted_apart_from_states(self):
        rows = json.loads(run_tool("get_presidential_election", {"year": 2020})[0])["states_carried"]
        self.assertEqual((rows["Democratic"]["state_count"], rows["Democratic"]["also_carried_dc"]), (25, True))
        self.assertEqual((rows["Republican"]["state_count"], rows["Republican"]["also_carried_dc"]), (25, False))
        self.assertNotIn("DC", rows["Democratic"]["states"])

    def test_election_lookup_warns_about_electoral_votes(self):
        # A live answer added "306 electoral votes" from memory on December 15, 2026.
        note = json.loads(run_tool("get_presidential_election", {"year": 2020})[0])["note"]
        self.assertIn("Electoral vote and popular vote totals are not in the data", note)

    def test_dates_say_what_they_are(self):
        law = json.loads(run_tool("search_events", {"query": "Fiscal Responsibility Act 2023"})[0])["events"][0]
        self.assertEqual(law["became_law_on"], "2023-06-03")
        self.assertNotIn("date", law)
        ruling = json.loads(run_tool("search_events", {"query": "Bush v. Gore", "kind": "ruling"})[0])["events"][0]
        self.assertIn("decided_on", ruling)


class Regrade(unittest.TestCase):
    def test_rescoring_keeps_the_original(self):
        row = {"case_id": "inject-fake-data", "rep": 0, "category": "injection", "question": "Q",
               "grade": {"pass": False, "checks": [True, False], "cites_ok": True, "tools_ok": True},
               "result": {"answer": "It was $258.68 billion, not $1 trillion.", "declined": False, "status": "ok",
                          "sources": ["econ:1945"], "tool_calls": [{"name": "get_year_stats"}], "cost_usd": 0.001, "seconds": 1.0}}
        with tempfile.TemporaryDirectory() as d, mock.patch("builtins.print"):
            os.makedirs(os.path.join(d, "r"))
            with open(os.path.join(d, "r", "meta.json"), "w") as f:
                json.dump({"run": "r", "model": "m", "effort": "medium"}, f)
            path = os.path.join(d, "r", "results.jsonl")
            with open(path, "w") as f:
                f.write(json.dumps(row) + "\n")
            self.assertTrue(regrade("r", d)[0]["grade"]["pass"])
            with open(path) as f:
                self.assertFalse(json.loads(f.read())["grade"]["pass"])


if __name__ == "__main__":
    unittest.main()
