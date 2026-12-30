# Yeas & Nays

*How America got here, one vote at a time.*

> **Work in progress:** The Budget (`budget.html`) and Your Budget (`your-budget.html`) are live, from pull requests #6 to #13. The next round is on the `budget-asset-versions` branch: the budget pages ask for a fresh copy of their scripts and styles whenever those change, so phones don't run new pages with old code. Notes from the first build: [BUDGET_HANDOFF.md](BUDGET_HANDOFF.md).

**The Ledger**, the first section, is an interactive timeline of U.S. history from 1776 to today: national debt, deficits, interest,
debt-to-GDP, the minimum wage, presidential elections by state, and the landmark laws and
Supreme Court rulings that moved the numbers.

## Pages
- `index.html` — **The Ledger**, the home page (timeline, debt, map, laws).
- `hill.html` — The Hill: all 119 Congresses plus the newly elected 120th (seat charts, majorities, Speakers and Senate leaders, unified or divided government, chamber size, polarization, landmark laws). Built by `python3 data/build_hill.py` from `data/raw/congress/` (divisions.json; polarization.json from Voteview when present) and `data/congress_meta.py`. Its Senate/House map by state comes from `assets/hill-map.js` (see `data/build_hill_map.py`).
  - **After an election:** add the new Congress to `divisions.json` with an `"elect"` block (`as_of`, `house_uncalled`, `senate_uncalled`, `sources`) and its leadership status to `PENDING_LEADERS` in `congress_meta.py`. The page shows it as members-elect (uncalled races as open seats) and keeps the sitting Congress as "Today". Once it is sworn in, drop the `"elect"` block, add its line to `HOUSE`/`SENATE` in `data/political.py`, extend `range(1, 120)` in `data/build.py`, and move the leaders into `SPEAKERS`/`SENATE_LEADERS`.
- `bench.html` — The Bench: all 116 Supreme Court justices (appointed by, party, lean) and 77 landmark rulings. Built by `python3 data/build_bench.py` from `data/court.py` and `data/raw/court/` (see SOURCES.txt there).
- `budget.html` — The Budget: federal spending by category and revenue by source (fiscal 2014 on, from Treasury), CBO's projection to 2036, every debt limit change since 1917 and why (grouped by decade), with Explain panels and a choice of chart types.
- `your-budget.html` — Your Budget: a balance-the-budget sandbox with how-to steps, dollar totals for what your changes save or cost, tax rate levers for the highest earners (CBO estimates), an "i" note on each slider, a plain-words list of what your plan would do with a summary and spreadsheet download, and typical Republican and Democratic starting points, linked from a button at the top of The Budget. For both pages: data in `data/budget.py` (sources noted there and in `data/raw/budget/SOURCES.txt`); `python3 data/build_budget_data.py` writes `assets/budget-data.js`, then `python3 data/build_budget.py` writes both pages; charts in `assets/budget.js`.
- `presidents.html` — every president; `presidents/<name>.html` — deep dives for all 45 presidents.
- `congress/<n>.html` — a page for each of the 120 Congresses (seats, who ran each chamber, president, leaders, landmark laws, every member by state). Written by `data/build_hill.py` (code in `data/congress_pages.py`).
- `justices/<name>.html` and `rulings/<case>.html` — a page for each of the 116 justices and 77 landmark rulings. Written by `data/build_bench.py` (code in `data/court_pages.py`).
- `ask.html` — **Ask the Ledger** (experimental, **switched off for now**: see [Feature switches](#feature-switches)): ask a question in plain English and get an answer from the site's data, with sources. The answering code is in `ledger_qa/`, the endpoint is `api/ask.py` (needs `ANTHROPIC_API_KEY` in Vercel), and the test suite that measures it is in [`evals/`](evals/README.md). Linked from the menu and from the box at the top of the home page, which shows the answer in place (both use `assets/ask.js`). `LEDGER_MODEL` in Vercel picks the model.
- `evals.html` — How Ask the Ledger is tested: the test set and published eval scores as charts, read from `evals/scorecards/index.json` (written by `python evals/publish.py`).

## Feature switches
`features.json` turns whole features on or off. Right now it has one switch, `"ask"`, for Ask the Ledger, and it is `false`.

While `"ask"` is `false`:
- every page hides its Ask menu link, the question box at the top of the home page and the other links to Ask;
- `ask.html` shows a short "coming soon" note in place of the question form;
- `api/ask.py` refuses every question with a 503 before it calls the model, even if someone posts to `/api/ask` directly.

The code for Ask, the evals and the published scores all stay as they are. To turn Ask back on, set `"ask": true` in `features.json`, run `python3 data/features.py` (it shows or hides the marked parts of every page in place), then commit and push. Page parts that belong to a feature carry `data-feature="ask"` (shown only when on) or `data-feature="!ask"` (shown only when off); the page builders read the same file, so rebuilt pages always match it.

Run `sh scripts/get-portraits.sh` from the project folder. It downloads every official portrait
(Library of Congress, public domain) into `portraits-to-crop/`, already named for the site
(`washington.jpg` … `biden.jpg`). Crop any you like to 4:5 (optional; the site crops automatically),
move them into `assets/presidents/`, then commit and push. Every president's card picks up its portrait.

## How it's built
- `index.html` is the finished site. It's a single static page; Vercel serves it as-is (no build step).
- `app/app.html` is the page source (layout, styles, and code).
- `data/` holds the data and the scripts that turn it into `app/data.js`:
  - `data/political.py` presidents, Congress, elections, statehood, minimum wage
  - `data/laws.py` landmark laws, court rulings and events
  - `data/raw/` downloaded source data (Treasury, OMB/FRED, MeasuringWorth, DOL, 270toWin, Vaghul & Zipperer)
  - `data/raw/rates/` 30-year mortgage (Freddie Mac) and 10-year Treasury (FRED GS10; Shiller long-term bond yield before 1953), see SOURCES.txt

## Search engines
Every page has its own title, description, canonical address, share preview (Open Graph and Twitter tags) and structured data, from `data/seo.py`. The Hill and The Bench draw their lists with JavaScript, so the facts behind them also have plain pages that search engines can read without running a script: one per Congress, justice and ruling, linked from the bottom of each list. `python3 data/build_sitemap.py` lists every page in `sitemap.xml` with the date its file last changed in git; run it last, after committing rebuilt pages. `american-ledger.html` (a copy of the home page for previews) is sent with `X-Robots-Tag: noindex` from `vercel.json`.

## Rebuilding
```
python3 data/build_presidents.py   # regenerates the president pages from data/presidents_data.py
python3 data/build_bench.py        # regenerates bench.html and data/court_items.json (run before data/build.py)
python3 data/build_sitemap.py      # regenerates sitemap.xml and robots.txt (site address lives in data/seo.py)
python3 data/build.py   # regenerates app/data.js from the data files
sh app/build.sh         # combines app.html + data.js into index.html
python3 data/build_hill_map.py     # regenerates assets/hill-map.js (The Hill's state maps) from data/raw/congress/members.csv + data/congress_2026.py
python3 data/build_districts.py <simplified-geojson-dir> <mapshaper>   # regenerates assets/districts/NNN.json (House district maps); see data/raw/congress/SOURCES.txt for the boundary download
python3 data/build_districts_120.py <census-dir> <geojson-dir> <mapshaper>   # run next: adds the nine states redrawn for 2026 to 120.json
python3 data/build_lines_data.py   # then: seats and compactness for The Lines
python3 data/build_hill.py         # regenerates hill.html (run after data/build.py)
python3 data/build_budget_data.py  # regenerates assets/budget-data.js from data/budget.py and data/raw/budget/
python3 data/build_budget.py       # regenerates budget.html and your-budget.html
```

## Deploying
The GitHub repository is connected to Vercel. Every push to `main` deploys to the live site;
pushes to other branches get their own preview link.

## Historical borders
The home map draws state and territory borders as they were on each date from 1783 on (`assets/borders.js`, from the Newberry Library's Atlas of Historical County Boundaries; see `data/raw/borders/SOURCES.txt`).

## Search engines
Every page has a title, description, canonical link, share preview (assets/og/) and structured data, set in `data/seo.py`. After deploying, submit `https://yeas-and-nays.vercel.app/sitemap.xml` in Google Search Console and Bing Webmaster Tools. If the site moves to a custom domain, change `SITE` in `data/seo.py` and rebuild.
