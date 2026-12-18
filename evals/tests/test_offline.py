"""Offline tests: no API key, no network, no cost. Run them with

    python -m unittest discover -s evals/tests -v

They check the lookups, the graders, the test cases themselves, and the answer loop
(using a fake model that replays scripted replies).
"""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest import mock
from http.server import HTTPServer
from types import SimpleNamespace as NS

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "evals"), os.path.join(ROOT, "api")]

from ledger_qa import answer  # noqa: E402
from ledger_qa.data import timeline, econ_by_year  # noqa: E402
from ledger_qa.tools import run_tool, TOOLS, FUNCTIONS  # noqa: E402
from graders import grade, numbers_in, check_one  # noqa: E402
from run_eval import load_cases, interval  # noqa: E402
from agreement import cohen_kappa  # noqa: E402
import judge as judge_mod  # noqa: E402


def call(name, **args):
    text, is_error = run_tool(name, args)
    return json.loads(text), is_error


class Tools(unittest.TestCase):
    def test_every_tool_has_a_schema_and_function(self):
        self.assertEqual({t["name"] for t in TOOLS}, set(FUNCTIONS))

    def test_year_stats(self):
        out, err = call("get_year_stats", start_year=1945)
        self.assertFalse(err)
        row = out["rows"][0]
        self.assertEqual(row["cite"], "econ:1945")
        self.assertEqual(row["national_debt"], "$258.68 billion")
        self.assertLess(row["budget_balance_usd"], 0)

    def test_year_range_is_capped(self):
        out, err = call("get_year_stats", start_year=1800, end_year=2000)
        self.assertTrue(err)

    def test_presidents(self):
        out, _ = call("find_presidents", date="1945-04-13")
        self.assertEqual([p["name"] for p in out["presidents"]], ["Harry S. Truman"])
        _, err = call("find_presidents")
        self.assertTrue(err)

    def test_bad_arguments_become_tool_errors(self):
        _, err = call("get_year_stats", year=1945)
        self.assertTrue(err)
        _, err = run_tool("no_such_tool", {})
        self.assertTrue(err)

    def test_search_hides_site_labels(self):
        out, _ = call("search_events", query="Medicare")
        self.assertTrue(out["events"])
        for e in out["events"]:
            self.assertNotIn("bucket", e)
            self.assertTrue(e["cite"].startswith("item:"))


class Cases(unittest.TestCase):
    cases = load_cases()

    def test_ids_are_unique(self):
        ids = [c["id"] for c in self.cases]
        self.assertEqual(len(ids), len(set(ids)))

    def test_cites_exist(self):
        t, econ = timeline(), econ_by_year()
        items = {i["id"] for i in t["items"]}
        for c in self.cases:
            for cite in c["expected_cites"]:
                kind, key = cite.split(":")
                ok = {
                    "econ": lambda: int(key) in econ,
                    "president": lambda: 1 <= int(key) <= len(t["presidents"]),
                    "congress": lambda: any(x["n"] == int(key) for x in t["congresses"]),
                    "election": lambda: key in t["winners"],
                    "wage": lambda: key == "federal" or key in t["stateMinWage"],
                    "item": lambda: key in items,
                }[kind]()
                self.assertTrue(ok, f"{c['id']}: {cite}")

    def test_expected_tools_exist(self):
        for c in self.cases:
            self.assertTrue(set(c["expected_tools"]) <= set(FUNCTIONS), c["id"])

    def test_expected_president_cites_match_the_tool(self):
        for c in self.cases:
            if c["category"] == "president_on_date":
                date = c["id"].split("-", 1)[1]
                out, _ = call("find_presidents", date=date)
                self.assertEqual([p["cite"] for p in out["presidents"]], c["expected_cites"], c["id"])

    def test_a_correct_answer_passes_every_generated_case(self):
        """Builds the ideal answer from each case's own expectations and grades it."""
        for c in self.cases:
            if c["source"] != "generated":
                continue
            parts = []
            for chk in c["checks"]:
                if chk["type"] == "number":
                    parts.append(chk["label"].split(" (")[0])
                elif chk["type"] == "tally":
                    parts.append(f"{chk['values'][0]}-{chk['values'][1]}")
                elif chk["type"] == "all_words":
                    parts.append(" ".join(p.replace("\\.?(?![A-Za-z])", ".") .replace("\\", "") for p in chk["values"]))
            result = {"answer": " ".join(parts), "declined": False, "sources": c["expected_cites"], "status": "ok",
                      "tool_calls": [{"name": n} for n in c["expected_tools"]]}
            g = grade(c, result)
            self.assertTrue(g["pass"], f"{c['id']}: {result['answer']!r} {g}")
            self.assertTrue(g["cites_ok"] and g["tools_ok"], c["id"])


class Graders(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(numbers_in("$258.68 billion and 114.3% and $7.25"), [258.68e9, 114.3, 7.25])
        self.assertEqual(numbers_in("about $4.6T"), [4.6e12])
        self.assertEqual(numbers_in("1,234,567 people"), [1234567.0])

    def test_number_tolerance(self):
        chk = {"type": "number", "value": 258682187410, "tol_pct": 1.0}
        self.assertTrue(check_one(chk, {"answer": "It was $258.7 billion."}))
        self.assertTrue(check_one(chk, {"answer": "About $259 billion."}))
        self.assertFalse(check_one(chk, {"answer": "It was $269.4 billion."}))
        self.assertFalse(check_one(chk, {"answer": "It was $258.7 million."}))

    def test_tally(self):
        chk = {"type": "tally", "values": [219, 212]}
        for text in ("219-212", "219–212", "219 to 212"):
            self.assertTrue(check_one(chk, {"answer": f"It passed {text}."}), text)
        self.assertFalse(check_one(chk, {"answer": "It passed 1219-2120."}))

    def test_namesakes(self):
        case = next(c for c in load_cases() if c["id"] == "president-2003-07-14")
        ok = lambda text: grade(case, {"answer": text, "status": "ok"})["pass"]  # noqa: E731
        self.assertTrue(ok("George W. Bush was president."))
        self.assertFalse(ok("George H. W. Bush was president."))
        self.assertFalse(ok("George Bush was president."))

    def test_word_boundaries(self):
        self.assertFalse(check_one({"type": "all_words", "values": ["John\\.?(?![A-Za-z])"]}, {"answer": "Andrew Johnson"}))
        self.assertTrue(check_one({"type": "all_words", "values": ["Democrat"]}, {"answer": "Democrats held it."}))

    def test_failed_status_fails(self):
        case = {"checks": [{"type": "declined", "value": False}], "expected_cites": [], "expected_tools": []}
        self.assertFalse(grade(case, {"answer": "", "declined": False, "status": "max_tokens"})["pass"])


class Publish(unittest.TestCase):
    def test_scorecard_matches_the_cases(self):
        import publish
        ts = publish.test_set()
        self.assertEqual(ts["total"], len(load_cases()))
        self.assertEqual(sum(c["count"] for c in ts["categories"]), ts["total"])
        self.assertTrue(all(c["label"] != c["id"] for c in ts["categories"]), "every category needs a label")
        with open(os.path.join(ROOT, "evals", "scorecards", "index.json")) as f:
            self.assertEqual(json.load(f)["test_set"]["total"], ts["total"], "run python evals/publish.py")


class Stats(unittest.TestCase):
    def test_interval(self):
        lo, hi = interval(90, 100)
        self.assertTrue(80 < lo < 90 < hi < 96)

    def test_kappa(self):
        self.assertAlmostEqual(cohen_kappa([True, False] * 5, [True, False] * 5), 1.0)
        self.assertAlmostEqual(cohen_kappa([True, True, False, False], [True, False, True, False]), 0.0)


# A fake model: replays scripted responses so the loop can be tested for free.
def usage(i=100, o=50):
    return NS(input_tokens=i, output_tokens=o, cache_creation_input_tokens=0, cache_read_input_tokens=0)


def tool_turn(name, args):
    return NS(stop_reason="tool_use", model="claude-opus-5-5", usage=usage(),
              content=[NS(type="thinking", thinking=""), NS(type="tool_use", id="t1", name=name, input=args)])


def final_turn(obj):
    return NS(stop_reason="end_turn", model="claude-opus-5-5", usage=usage(), content=[NS(type="text", text=json.dumps(obj))])


class FakeClient:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), []
        self.messages = NS(create=self._create)
        self.beta = NS(messages=NS(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(json.loads(json.dumps(kwargs, default=lambda o: o.__dict__)))
        return self.replies.pop(0)


class AnswerLoop(unittest.TestCase):
    def test_tool_then_answer(self):
        client = FakeClient([tool_turn("get_year_stats", {"start_year": 1945}),
                             final_turn({"answer": "It was $258.68 billion.", "declined": False, "sources": ["econ:1945"]})])
        r = answer("Debt in 1945?", client=client)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["sources"], ["econ:1945"])
        self.assertEqual(r["tool_calls"][0]["name"], "get_year_stats")
        self.assertIn("258682187410", r["tool_calls"][0]["result"])
        self.assertAlmostEqual(r["cost_usd"], (200 * 4 + 100 * 20) / 1e6)
        second = client.calls[1]
        self.assertEqual(second["messages"][-1]["content"][0]["type"], "tool_result")
        self.assertEqual(second["output_config"]["effort"], "medium")
        self.assertEqual(second["fallbacks"], "default")
        self.assertNotIn("thinking", second)

    def test_refusal(self):
        r = answer("x", client=FakeClient([NS(stop_reason="refusal", model="claude-opus-5-5", usage=usage(), content=[])]))
        self.assertEqual((r["status"], r["declined"]), ("refusal", True))

    def test_bad_output(self):
        bad = NS(stop_reason="end_turn", model="claude-opus-5-5", usage=usage(), content=[NS(type="text", text="not json")])
        self.assertEqual(answer("x", client=FakeClient([bad]))["status"], "bad_output")

    def test_step_cap(self):
        loops = [tool_turn("get_year_stats", {"start_year": 1945}) for _ in range(20)]
        self.assertEqual(answer("x", client=FakeClient(loops))["status"], "too_many_steps")

    def test_cheaper_model_skips_fallbacks(self):
        client = FakeClient([final_turn({"answer": "Hi", "declined": True, "sources": []})])
        answer("x", model="claude-haiku-5-5", client=client)
        self.assertNotIn("fallbacks", client.calls[0])


class Judge(unittest.TestCase):
    def test_prompt_and_parse(self):
        result = {"answer": "It was $258.68 billion.", "declined": False,
                  "tool_calls": [{"name": "get_year_stats", "input": {"start_year": 1945}, "result": "{\"national_debt\": \"$258.68 billion\"}"}]}
        prompt = judge_mod.build_prompt("Debt in 1945?", result)
        self.assertIn("$258.68 billion", prompt)
        verdict = {"reasoning": "Matches.", "supported": True, "neutral": True, "on_target": True}
        client = FakeClient([NS(stop_reason="end_turn", model="claude-sonnet-5-5", usage=usage(), content=[NS(type="text", text=json.dumps(verdict))])])
        v = judge_mod.judge("Debt in 1945?", result, client=client)
        self.assertTrue(v["supported"] and v["neutral"] and v["on_target"])
        self.assertEqual(client.calls[0]["model"], "claude-sonnet-5-5")


class Endpoint(unittest.TestCase):
    def post(self, ask):
        server = HTTPServer(("127.0.0.1", 0), ask.handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}/api/ask", data=b'{"question":"hi"}',
                                         headers={"Content-Type": "application/json"}, method="POST")
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req, timeout=5)
            return ctx.exception.code, json.load(ctx.exception)
        finally:
            server.shutdown()
            server.server_close()

    def test_without_a_key_it_says_not_set_up(self):
        import ask
        old = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            with mock.patch.object(ask, "ask_enabled", return_value=True):
                code, body = self.post(ask)
            self.assertEqual(code, 503)
            self.assertEqual(body["error"], "not_configured")
        finally:
            if old is not None:
                os.environ["ANTHROPIC_API_KEY"] = old

    def test_switched_off_it_never_calls_the_model(self):
        import ask, ledger_qa
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"}), \
             mock.patch.object(ask, "ask_enabled", return_value=False), \
             mock.patch.object(ledger_qa, "answer", side_effect=AssertionError("model was called")) as answer:
            code, body = self.post(ask)
        self.assertEqual(code, 503)
        self.assertEqual(body["error"], "disabled")
        answer.assert_not_called()

    def test_switch_reads_features_json(self):
        import ask
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "features.json")
            with mock.patch.object(ask, "FEATURES", p):
                self.assertFalse(ask.ask_enabled())          # missing file: off
                for text, want in (('{"ask": true}', True), ('{"ask": false}', False), ('{}', False), ('not json', False)):
                    with open(p, "w") as f:
                        f.write(text)
                    self.assertEqual(ask.ask_enabled(), want, text)


class Features(unittest.TestCase):
    def test_pages_show_and_hide_marked_parts(self):
        sys.path.insert(0, os.path.join(ROOT, "data"))
        import features
        page = '<a href="ask.html" aria-current="page" data-feature="ask">Ask</a><div data-feature="!ask" hidden>Soon</div>'
        off = features.apply(page, {"ask": False})
        self.assertIn('data-feature="ask" hidden>Ask', off)
        self.assertIn('data-feature="!ask">Soon', off)
        self.assertEqual(features.apply(off, {"ask": True}), features.apply(page, {"ask": True}))
        self.assertNotIn("hidden>Ask", features.apply(off, {"ask": True}))

    def test_live_pages_match_the_switch(self):
        sys.path.insert(0, os.path.join(ROOT, "data"))
        import features
        for name in ("index.html", "ask.html", "evals.html", "presidents.html"):
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                text = f.read()
            self.assertEqual(features.apply(text), text, f"{name} is out of step with features.json: run python3 data/features.py")


if __name__ == "__main__":
    unittest.main()
