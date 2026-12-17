# Handoff: The Budget section (federal spending, revenue and debt)

**Branch:** `federal-budget` (work in progress, not merged; no pull request yet).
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

## Data sources (official, record each in code and in `data/raw/budget/SOURCES.txt`)
| What | Source | Status |
|---|---|---|
| Outlays by function and receipts by source, FY2015 to FY2026 | Treasury Fiscal Data API, Monthly Treasury Statement Table 9 (`mts_table_9`), September record of each year, `current_fytd_rcpt_outly_amt`. Example: `https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/mts/mts_table_9?filter=record_date:eq:2025-09-30&page[size]=100` | Reachable. FY2025 read: outlays $7,009.97B, receipts $5,234.62B, customs duties $194.87B (FY2024: $77.04B). |
| Outlays by function back to 1940 | OMB Historical Tables FY2027, Table 3.1 `https://www.whitehouse.gov/wp-content/uploads/2026/04/hist03z1_fy2027.xlsx` (and 3.2 for subfunctions) | Not downloadable from the cloud session (network blocks whitehouse.gov; xlsx can't be read through the web reader). **Download on desktop.** |
| Receipts by source back to 1934 | OMB Table 2.1 `.../hist02z1_fy2027.xlsx`; excise and customs detail in 2.4 and 2.5 | Same: download on desktop. |
| Totals, deficits | OMB Table 1.1 `.../hist01z1_fy2027.xlsx`; the repo already has `data/raw/deficit_millions.csv`, `debt.csv`, `gdp_dollars.csv`, `cpi.csv`, `population.csv` (used by the Ledger) | Repo data present through 2025. |
| Debt limit history | OMB Table 7.3 "Statutory limits on federal debt: 1940-current" `.../hist07z3_fy2027.xlsx`; recent changes from Treasury's debt limit page and the laws (Fiscal Responsibility Act 2023; the July 4, 2025 reconciliation act raised it by $5 trillion) | Download 7.3 on desktop; check recent changes against the laws. |
| 10-year projections | CBO, The Budget and Economic Outlook: 2026 to 2036, data files at `https://www.cbo.gov/data/budget-economic-data` (10-year budget projections, revenue projections) | Download on desktop. |
| Party positions | 2024 Republican Party platform; 2024 Democratic Party platform; for magnitudes, documented proposals (e.g. Treasury Green Book estimates for Democratic tax proposals, Republican Study Committee budget for Republican spending proposals) | To read and cite. |
| State lotteries | Census, Annual Survey of State Government Finances (lottery proceeds) | To fetch. |

All OMB links are listed on `https://www.whitehouse.gov/omb/budget/historical-tables/`. The whole set is one zip: `https://www.whitehouse.gov/wp-content/uploads/2026/04/hist_fy2027.zip`.

## Plan for the code (matches how the repo builds other sections)
- `data/build_budget.py` writes `budget.html` with `head()`/`FOOT` from `data/build_presidents.py`, like `data/build_lines.py` does for The Lines.
- `data/build_budget_data.py` reads `data/raw/budget/` (OMB xlsx or CSVs exported from them, plus the Fiscal Data JSON) and writes `assets/budget-data.js` (`window.BUDGET = {levels: {us: {...}}, sources: [...]}`).
- `assets/budget.js`: charts with d3 7.9.0 from cdnjs (same as lines.js), styles appended to `assets/site.css` under `/* The Budget */`.
- Add "The Budget" to the nav in `head()` (data/build_presidents.py) and to `app/app.html`, rebuild every page that uses the nav, add the page to `data/build_sitemap.py` and `sw.js` (bump the cache version).
- Sections on the page: tiles (latest year spending, revenue, deficit, debt, debt limit); Where the money goes; Spending over time; Where the money comes from (tariffs called out); The debt limit; Your budget (toggle, checklist, pool, custom boxes, revenue levers, party presets, 10-year projection); How this works / sources.
- Sandbox math: start from the CBO baseline by category for each year; user changes apply as % or $ per year; deficit = outlays - revenues; interest recalculated from average rate on debt (CBO's projected rate) so savings compound; show debt held by the public and debt-to-GDP against the baseline line.

## Where it stands
- [x] Repo read; stack and page pattern understood.
- [x] Data sources found; Fiscal Data API confirmed reachable from the cloud session.
- [ ] Data files in `data/raw/budget/`
- [ ] `build_budget_data.py` and `assets/budget-data.js`
- [ ] History charts and breakdown
- [ ] Revenue section
- [ ] Debt limit section
- [ ] Your budget sandbox and party presets
- [ ] Nav, sitemap, service worker
- [ ] Pull request for Ryan to review

## Next steps
1. On desktop, download the OMB FY2027 historical tables zip and the CBO 2026-2036 projection files into `data/raw/budget/` and write `SOURCES.txt`.
2. Continue down the checklist above. Check every chart against the source totals (function rows should add up to total outlays each year).

## Choices for Ryan
- Section name and nav label: "The Budget" is the working name.
- Party presets need magnitudes (how much each lever moves). Plan: use documented proposals where they exist and label everything "typical positions, illustrative". Ryan may prefer direction-only presets.
- Hypothetical national lottery lever: keep, or leave lottery to the future state pages only.
