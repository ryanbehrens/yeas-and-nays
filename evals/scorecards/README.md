# Scorecards

`index.json` feeds the scores page (`evals.html`). Regenerate it with `python evals/publish.py`
after a full run and commit it. It holds summaries only, never raw answers.

`preview.json` holds made-up numbers so the page's results layout can be seen before any real
run: open `evals.html?preview`. The page labels it as a preview.
