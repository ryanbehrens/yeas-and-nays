# Handoff: The Budget section (federal spending, revenue and debt)

**Branch:** `federal-budget` (work in progress, not merged).
**Started:** 2026-12-17, in a Claude cloud session. Keep this file updated as work moves on, and delete it (and its README link) in the PR that finishes the feature.

If you're Claude on Ryan's desktop: read this whole file, run `git checkout federal-budget && git pull`, then pick up at **Next steps**. Ask Ryan about anything under **Choices for Ryan** before building it a different way.

## What Ryan asked for (his words, Dec 17 2026)

> For yay and nays app. Im thinking we can push this . Lets create a section to track usa annual spending. But get detailed, give graphs with filters. Track what was spent and on what in the past too. And give a overall breakdown too with filters and optional date constraints. Track debt ceiling increases and for what. I incision this to have an interactive section too( toggle?) to let the user "spend" current budget and future to see if we can manage the debt better than our government can hypothetically. And see if we can get the graphs , debt etc under control. Have another toggle to show how republicans envision it traditionally vs democrats. Have a checklist to include what we spend money on( employment, military, social programs etc) and let us create our own check boxes and let us uncheck some( if uncheck maybe put that money in a pool- interactive). Can we include certain taxes etc, tarrifs. Lottery. My next idea is to do the same via selected states

### Spec, broken out
1. **Spending history**: federal outlays every year, by budget function (defense, Social Security, Medicare, health, income security, veterans, education/training/employment, transportation, net interest, ...), as far back as the data goes. Graphs with filters: pick categories, a from/to year range, and units ($ nominal, inflation-adjusted, % of GDP, % of total, per person).
2. **Overall breakdown**: one year's spending split by category (bars or treemap), with the same filters and an optional date range (sum or average over a span).
3. **Revenue**: where the money comes from: individual income tax, payroll (social insurance) taxes, corporate income tax, excise, estate and gift, **customs duties (tariffs)**, miscellaneous. Same filters.
4. **Debt ceiling**: every change to the statutory debt limit, with date, new limit, the law, and what was going on (war, recession, a budget deal). Chart of the limit against actual debt. Note in the page: raising the limit pays for spending Congress already approved; it doesn't approve new spending by itself.
5. **Your budget (toggle)**: users "spend" the current budget and the next 10 years and see the deficit, debt and debt-to-GDP compared with the official projection (CBO baseline).
   - A **checklist** of spending categories. Unchecking one moves its money into a **pool**; the user can send the pool to paying down debt, to other categories, or to tax cuts.
   - Users can **add their own checkboxes** (custom programs with a dollar amount).
   - **Revenue levers**: tax rates by type, tariffs, and a lottery option (see Lottery below).
6. **Party toggle**: a "typical Republican" and a "typical Democratic" setting that loads each party's traditional priorities into the sandbox. Even-handed: drawn from each party's own platforms and stated positions, labeled as typical/traditional positions, no verdict on which is better.
7. **Later, not now:** the same thing for selected states. Build the data and page so a state can be added without rewriting (data keyed by level, e.g. `BUDGET.levels.us`, state files later).

### Lottery (accuracy note)
The federal government runs no lottery. Lotteries are state money (about 45 states plus DC). The federal government only taxes winnings, and that sits inside individual income taxes, not reported on its own. Plan: say this plainly on the page; show lottery in the future state view; in the sandbox offer a clearly labeled **hypothetical national lottery** lever whose size is pegged to what all state lotteries together send their governments each year (Census, Annual Survey of State Government Finances), not a made-up number.

## Data sources (all recorded in `data/budget.py` and `data/raw/budget/SOURCES.txt`)
| What | Source | Status |
|---|---|---|
| Outlays by function and receipts by source, FY2014 to FY2026 | Treasury Fiscal Data API, Monthly Treasury Statement Table 9, September record of each year | **Done:** `data/raw/budget/mts_table9_september.json`. Every year's categories add up to Treasury's totals to the cent. FY2026: outlays $7,395.8B, receipts $5,403.3B, tariffs $173.2B (FY2025 $194.9B, FY2024 $77.0B). No September 2014 record exists, so history starts at FY2014. |
| Outlays by function and receipts by source before FY2014 | OMB Historical Tables FY2027 (Tables 3.2, 2.1, 2.5) in `https://www.whitehouse.gov/wp-content/uploads/2026/04/hist_fy2027.zip` | **Not done.** The cloud session can't download from whitehouse.gov or read xlsx. **Do this on desktop:** export to `data/raw/budget/omb_history.csv` with columns `year,key,millions` (keys as in `FUNCTIONS`/`REVENUES` in `data/budget.py`); `build_budget_data.py` already adds those years ahead of 2014. |
| 10-year projections | CBO, Budget and Economic Outlook 2026 to 2036 (Feb 2026), Tables 1-1 and 1-3, typed into `CBO` and `CBO_PROGRAMS` in `data/budget.py` | **Done.** CBO's program split is only given for 2025, 2026, 2027 and 2036; 2028-2035 shares are interpolated in a straight line. Optional upgrade on desktop: replace with CBO's 10-year projections spreadsheet from `https://www.cbo.gov/data/budget-economic-data`. |
| Debt limit history | OMB Table 7.3 (FY2006 Budget, govinfo) for 1940-2005; the laws for later changes, checked against Treasury's Monthly Statement of the Public Debt (`data/raw/budget/mspd_statutory_debt_limit.csv`) | **Done:** 105 changes, 1917 to the July 4, 2025 law ($41.104T). Room left on Nov 30, 2026: $399.5B. |
| Debt held by the public, FY2026 end | Treasury Debt to the Penny, 2026-09-30 | **Done:** $32.43T (total debt $40.17T). |
| Party positions | 2024 Republican and Democratic platforms (American Presidency Project, UCSB) | **Done:** quotes in `PARTIES` in `data/budget.py`. Sizes are illustrative and chosen by this site (see Choices for Ryan). |
| State lotteries | Census, Annual Survey of State Government Finances, FY2024 | **Done:** sales $104.7B, prizes $70.2B, kept $34.5B, 45 states. |

## How the code is laid out
- `data/budget.py`: all hand-entered data with sources (categories, CBO baseline, debt limit list, party presets, lottery).
- `data/build_budget_data.py` → `assets/budget-data.js` (`window.BUDGET = {levels: {us: {...}}, functions, groups, revenues, parties, party_url, lottery}`). Builds the 2026-2036 projection: each category grows at its CBO group's rate, scaled so totals match CBO; revenue follows CBO's lines; debt starts at Treasury's actual FY2026 debt and follows CBO's path.
- `data/build_budget.py` → `budget.html` (uses `head()`/`FOOT` from `data/build_presidents.py`).
- `assets/budget.js`: every chart and the sandbox (d3 7.9.0 from cdnjs). Styles at the end of `assets/site.css` under `/* The Budget */`.
- "The Budget" is in the menu of every page (`head()` in `data/build_presidents.py`, plus the hand-written pages: index.html, app/app.html, ask.html, evals.html, american-ledger.html).
- Sitemap, `sw.js` cache (v6) and README updated.
- **States later:** everything in `budget.js` reads one level (`const LV = B.levels.us`). A state needs `B.levels.<code>` with the same shape plus a picker that sets `LV`; its own lottery goes in its revenue.

### Sandbox math
Plan years are FY2027-2036. Slider % applies to each year's current-law amount. Unchecked programs go to a pool, which pays for the user's own items first (items are in today's dollars and grow with GDP); the user splits what's left between tax cuts and paying down debt. Extra interest each year = CBO's average interest rate × the extra debt at the end of the year before, so savings and borrowing compound. National lottery lever = $34.5B × GDP that year ÷ GDP in 2024. No economic feedback is modeled (said on the page). Party presets show a plain description of their result, not a "better/worse" grade, because their sizes are this site's illustration.

## Where it stands
- [x] Repo read; stack and page pattern understood.
- [x] Data files in `data/raw/budget/` and `data/budget.py`
- [x] `build_budget_data.py` and `assets/budget-data.js`
- [x] Tiles, Where the money goes, Spending over time
- [x] Revenue section with tariffs called out, and the lottery note
- [x] Debt limit chart, tiles and searchable list
- [x] Your budget sandbox, pool, custom items, revenue levers, national lottery, party presets
- [x] Nav, sitemap, service worker, README
- [x] Tested in a headless DOM (jsdom): no script errors, every control redraws, sandbox numbers check out. **Not yet looked at in a real browser.**
- [ ] Pull request for Ryan to review (see the PR on the `federal-budget` branch once opened)

## Next steps
1. Open the Vercel preview of the branch (or `npx serve .`) and look at `budget.html` on a phone and a desktop: chart sizes, label overlap, the sandbox layout.
2. On desktop, add `data/raw/budget/omb_history.csv` from the OMB zip so history goes back to 1940, then rerun `python3 data/build_budget_data.py && python3 data/build_budget.py`.
3. Settle the choices below, then merge and delete this file and its README link.

## Choices for Ryan
- Section name and nav label: "The Budget" (placed after The Lines).
- Party presets: sizes (e.g. military +5%, education −15% for Republicans; corporate taxes +25%, tariffs −40% for Democrats) are this site's illustration of each platform's direction. With these sizes the Republican preset ends 2036 at 118% debt-to-GDP and the Democratic one at 122% (current law 121%), and the sizes are what decide that. Options: keep, tie sizes to documented proposals (Treasury Green Book, Republican Study Committee budget), or make the presets direction-only.
- The hypothetical national lottery lever: keep, or leave lottery to the future state pages only.
- History starts in FY2014 until the OMB file is added.
