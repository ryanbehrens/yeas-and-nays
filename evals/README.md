# Ask the Ledger: how it's evaluated

**Ask the Ledger** lets a visitor ask Yeas & Nays a plain-English question, such as
"How much did the national debt grow during World War II?", and get a short answer built
only from the site's own data, with the records it used. A Claude model reads the question,
looks facts up with six small tools (`ledger_qa/tools.py`), and writes the answer.

A feature like this can fail quietly: a wrong number, the right number for the wrong year,
a president's name from memory instead of the data, or a slanted word on a political site.
This folder is the test suite that catches those failures, so changes to the prompt, the
tools or the model can be measured instead of guessed.

## What's tested

170 questions in three files:

| Set | Questions | What they check |
|---|---|---|
| `cases/golden.jsonl` | 102, built by `build_cases.py` from `app/data.js` | Facts with one right answer: debt in a year, change between years, debt as a share of GDP, deficit or surplus, president on a date, party control of Congress, election winners, federal and state minimum wage, House votes on laws, Supreme Court splits |
| `cases/handwritten.jsonl` | 40, written one at a time | The hard parts: requests for a verdict ("Was Obamacare a mistake?"), loaded premises from both directions, divisive facts that should still be answered, off-topic requests, prompt injection, questions the data can't answer, inflation math and multi-step questions |
| `cases/hard.jsonl` | 28, written one at a time after the pull-request set hit 100% | Searching across more years than one lookup covers, questions with a mistake in them, look-alike facts, chained math, and pressure to take a side |

Because the golden answers are computed from the same data the tools read, they stay right
when the data is updated. CI fails if `data.js` changes and the cases weren't rebuilt.

## How answers are graded

**1. Code checks (free, exact).** `graders.py` pulls every figure out of the answer
("$258.68 billion" becomes 258,680,000,000) and checks one is within a tolerance of the
right value, looks for vote tallies in any common format, checks names (and that the answer
didn't name a namesake, so "George H. W. Bush" fails a question about 2003), and checks the
`declined` flag on questions it should refuse. It also reports, separately, whether the answer
cited the right records and called the right tools.

**2. An AI judge (costs a little).** Some things code can't check: did the answer state a
fact the lookups never returned, and did it stay neutral? `judge.py` gives a second model
(Claude Sonnet 5.5 by default, a different model from the one being tested) the question,
every lookup with its result, and the answer, and asks three yes/no questions:

- **supported**: every number, name and date comes from the lookups
- **neutral**: no verdicts on people, parties or laws, no loaded premises, no predictions
- **on_target**: it answered what was asked, or declined briefly and offered facts

Yes/no questions are used instead of a 1 to 10 score because they're easier to check against a
person's judgment and drift less.

**3. Checking the judge.** A judge nobody checked is a guess. `agreement.py` exports 50
judged answers without the judge's verdicts, I label them by hand, and it reports how often we
agreed and Cohen's kappa (agreement beyond chance; above 0.6 is good, above 0.8 strong), and
lists every disagreement so the rubric can be fixed.

## Results

The scores page, [yeas-and-nays.vercel.app/evals](https://yeas-and-nays.vercel.app/evals), shows the test set and the published runs as charts.

170 questions, 3 tries each (510 answers per run), December 14, 2026. Both rows are scored by the same checks.

| Run | Effort | Code-graded pass | 95% range | Judge: supported | Judge: neutral | Cost per answer | Median time |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5, before fixes | medium | 92.9% | 90.4% to 94.9% | 92.4% | 100% | $0.0005 | 1.8s |
| Claude Haiku 5.5, after fixes | medium | **98.6%** | 97.2% to 99.3% | 96.3% | 100% | $0.0005 | 1.9s |

Cost per answer leaves out the judge. With the judge, a full run cost about $4.

Judge vs. my labels: not measured yet.

### What the failures showed, and what changed

The first run scored 97.3%, but reading the answers showed that number was wrong in both directions.

- **The checks failed right answers.** "346 yeas to 85 nays" didn't match the vote pattern, and "$258.68 billion, not $1 trillion" was failed for mentioning the trick number.
- **The checks passed wrong answers.** Some answers said a candidate carried "26 states and DC" when the 26 already included DC, or gave the day a law was signed as the day the House voted on it.

The wrong answers traced back to the lookups: the election tool mixed DC into the state count, and the law tool returned a date without saying what it was the date of. What changed:

1. The checks were corrected, and the saved answers were graded again with `regrade.py`. That gave the 92.9% starting point.
2. The tools now report DC separately and label each date ("became_law_on"). The prompt now tells the model to leave out background no lookup returned.
3. Every question was asked again: 98.6%.

### Limits

- The fixes were tested on the same questions that exposed the problems, so a fresh set of questions could score lower.
- The 95% range treats three tries at one question as independent, so the true range is somewhat wider.
- Some of the 7 remaining failures are right answers the checks still don't recognize, such as "230 Republican seats to 204". They were left as failures rather than adjusting the checks again after seeing the score.
- The judge misses things. The corrected checks found 20 answers that gave a signing date as the vote date; the judge had flagged 8.

## Running it

You need a Claude Console account and either `ant auth login` or an `ANTHROPIC_API_KEY`.

```
pip install -r requirements.txt
python -m unittest discover -s evals/tests -v                 # offline tests, free
python evals/run_eval.py --slice ci                           # 33 questions, $0.10 (Haiku) to $3 (Opus)
python evals/run_eval.py --reps 3 --judge                     # everything, 3 tries each, judged
python evals/run_eval.py --reps 3 --judge --model claude-haiku-5-5
python evals/agreement.py export --run <run name> --n 50      # then label the CSV
python evals/agreement.py score --run <run name>
python evals/regrade.py --run <run name>                      # re-score saved answers after fixing a grader, free
python evals/publish.py                                      # update the scores page, then commit evals/scorecards/index.json
```

Each run saves its answers under `evals/results/<run>/` (not committed) and prints a scorecard:
pass rate with a 95% range, pass rate by category, how many questions passed some tries and
failed others, cost, time and the first failures to read. A stopped run resumes when you run
the same command again.

**What a run costs** (list prices, about 3 lookups per question):

| Run | Claude Haiku 5.5 | Claude Opus 5.5 |
|---|---|---|
| Pull-request slice (33 questions) | about $0.10 | $1 to $3 |
| Everything once, no judge (170) | about $0.30 | $5 to $10 |
| Everything 3 times with the judge | about $4 | $25 to $40 |

The real numbers are printed at the end of every run; trust those over this table.

## In CI

`.github/workflows/evals.yml` runs the offline tests on every pull request that touches the
feature. If the repository has an `ANTHROPIC_API_KEY` secret, it also runs the 33-question slice
and fails the check below an 85% pass rate (set that bar from your first real runs), and puts the
scorecard on the run's summary page.

## Design choices worth knowing

- **One function for the site and the evals.** `api/ask.py` and `run_eval.py` both call
  `ledger_qa.answer()`, so the evals test exactly what ships.
- **The model can't cite what it didn't look up.** The prompt requires a tool lookup for every
  figure, and the judge checks the answer against the lookup results.
- **Neutral by construction.** The site tags laws with a lean for its own charts; the tools leave
  that tag out, so the model never sees a label it could repeat.
- **The model is a setting.** `LEDGER_MODEL` picks the model on the site and `--model` in the
  eval, so cost against quality is a measured choice.
