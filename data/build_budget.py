"""Builds The Budget: budget.html (federal spending, revenue, the debt limit, and a build-your-own-budget sandbox).
Run from the project root after data/build_budget_data.py:  python3 data/build_budget.py
The page reads window.BUDGET (assets/budget-data.js); every chart is drawn by assets/budget.js. Sources are listed in
data/budget.py and in the "How this works" section below.
"""
import os, sys, html
sys.path.insert(0, os.path.dirname(__file__))
from build_presidents import head, FOOT
import seo

ROOT = os.path.join(os.path.dirname(__file__), "..")
e = lambda s: html.escape(str(s), quote=True)

DESC = ("Where federal money goes and where it comes from, year by year since 2014, with CBO's outlook to 2036; every debt limit change since 1917 "
        "and why; and a sandbox to write your own budget and see whether you can get the debt under control.")
t = [head("The Budget: federal spending, taxes, tariffs and the debt limit | Yeas and Nays", DESC, "", current="budget", path="/budget",
          image="/assets/og/site.jpg",
          jsonld=[{"@context": "https://schema.org", "@type": "CollectionPage", "name": "The Budget", "url": seo.url("/budget"), "description": DESC},
                  seo.breadcrumbs(("Yeas and Nays", "/"), ("The Budget", "/budget"))])]

UNIT_SEG = lambda id_: (f'<div class="vseg" id="{id_}" role="group" aria-label="Units">'
                        '<button type="button" data-u="usd" aria-pressed="true">Dollars</button>'
                        '<button type="button" data-u="real" aria-pressed="false">2025 dollars</button>'
                        '<button type="button" data-u="gdp" aria-pressed="false">% of GDP</button>'
                        '<button type="button" data-u="share" aria-pressed="false">% of total</button>'
                        '<button type="button" data-u="pp" aria-pressed="false">Per person</button></div>')

t.append(f"""  <nav class="crumbs">The Budget</nav>
  <section class="hero" style="grid-template-columns:1fr;padding-bottom:6px">
    <div><div class="eyebrow">Federal spending and debt</div><h1>The Budget</h1>
    <p class="sum">What Washington spends, on what, and where the money comes from. How often Congress has raised the debt limit, and why. Then write your own budget and see whether you can do better.</p></div>
  </section>
  <div class="tiles" id="bTiles"></div>
  <nav class="jump" aria-label="Jump to section"><a href="#where">Where it goes</a><a href="#trend">Over time</a><a href="#revenue">Where it comes from</a><a href="#limit">The debt limit</a><a href="#sandbox">Your budget</a><a href="#method">How this works</a></nav>

  <section id="where" class="block" style="border-top:0">
    <h2>Where the money goes</h2>
    <p class="lede">Every federal dollar spent, by what it's for. Pick one year or a range; a range adds the years up.</p>
    <div class="card">
      <div class="bctl">
        <div class="lpick"><label for="wFrom">From</label><select id="wFrom"></select><label for="wTo">To</label><select id="wTo"></select></div>
        {UNIT_SEG("wUnit")}
      </div>
      <div class="bctl" id="wGroups" role="group" aria-label="Show groups"></div>
      <div class="chart" id="wBars"></div>
      <p class="note" id="wNote"></p>
    </div>
  </section>

  <section id="trend" class="block">
    <h2>Spending over time</h2>
    <p class="lede">Pick what to compare. Dashed years are the Congressional Budget Office's projection under current law.</p>
    <div class="card">
      <div class="bctl">
        <div class="vseg" id="tView" role="group" aria-label="Chart style"><button type="button" data-v="stack" aria-pressed="true">Stacked</button><button type="button" data-v="lines" aria-pressed="false">Lines</button></div>
        {UNIT_SEG("tUnit")}
      </div>
      <div class="bctl">
        <div class="lpick"><label for="tFrom">From</label><select id="tFrom"></select><label for="tTo">To</label><select id="tTo"></select></div>
        <div class="bquick" id="tQuick" role="group" aria-label="Quick picks"></div>
      </div>
      <div class="bchips" id="tChips" role="group" aria-label="Categories"></div>
      <div class="chart" id="tChart"></div>
      <p class="note" id="tNote"></p>
    </div>
  </section>

  <section id="revenue" class="block">
    <h2>Where the money comes from</h2>
    <p class="lede">Federal revenue by source. Tariffs are highlighted.</p>
    <div class="card">
      <div class="bctl">
        <div class="vseg" id="rUnit" role="group" aria-label="Units"><button type="button" data-u="usd" aria-pressed="true">Dollars</button><button type="button" data-u="gdp" aria-pressed="false">% of GDP</button><button type="button" data-u="share" aria-pressed="false">% of total</button></div>
        <label class="bcheck"><input type="checkbox" id="rProj" checked> Show CBO projection</label>
      </div>
      <div class="chart" id="rChart"></div>
      <div class="legend" id="rLeg"></div>
      <p class="note" id="rNote"></p>
    </div>
    <div class="card blottery" id="lottery"></div>
  </section>

  <section id="limit" class="block">
    <h2>The debt limit</h2>
    <p class="lede">The most the Treasury may borrow, set by Congress. Raising it doesn't approve new spending: it lets the Treasury pay for spending and tax cuts Congress already passed. When the limit isn't raised in time, the government risks missing payments.</p>
    <div class="tiles" id="lTiles"></div>
    <div class="card">
      <div class="bctl">
        <div class="vseg" id="lScale" role="group" aria-label="Scale"><button type="button" data-s="lin" aria-pressed="true">Dollars</button><button type="button" data-s="log" aria-pressed="false">Growth (log scale)</button></div>
        <div class="lpick"><label for="lFrom">From</label><select id="lFrom"></select></div>
      </div>
      <div class="chart" id="lChart"></div>
      <div class="legend" id="lLeg"></div>
      <p class="note">Shaded spans: the limit was suspended, so there was no dollar cap. When a suspension ends, the limit resets to the debt reached by then.</p>
    </div>
    <h3 class="sub3">Every change since 1917, and what was going on</h3>
    <div class="bctl">
      <div class="bchips" id="lKinds" role="group" aria-label="Kind of change"></div>
      <div class="lpick"><label for="lDec">Decade</label><select id="lDec"></select><input type="search" id="lFind" placeholder="Search: war, COVID, tax..." aria-label="Search the list"></div>
    </div>
    <div class="list" id="lList"></div>
    <p class="note" id="lCount"></p>
  </section>

  <section id="sandbox" class="block">
    <h2>Your budget</h2>
    <p class="lede">You're in charge from fiscal 2027 to 2036. Change what each program gets, uncheck programs to free up their money, add your own, and set taxes and tariffs. The charts compare your plan with CBO's current-law outlook. Can you bring the debt under control?</p>
    <div class="bctl">
      <div class="vseg" id="sPreset" role="group" aria-label="Starting point">
        <button type="button" data-p="base" aria-pressed="true">Current law</button>
        <button type="button" data-p="R" aria-pressed="false">Typical Republican</button>
        <button type="button" data-p="D" aria-pressed="false">Typical Democratic</button>
      </div>
      <label class="bcheck"><input type="checkbox" id="sCompare"> Show both party plans on the charts</label>
    </div>
    <div class="card bparty" id="sParty" hidden></div>
    <div class="bscore" id="sScore" aria-live="polite"></div>
    <div class="sgrid">
      <div class="sside">
        <div class="card">
          <h3>Spending, per year</h3>
          <p class="cap">Slide to change a program from its current-law path. Uncheck to stop funding it; its money goes in your pool.</p>
          <div id="sSpend"></div>
          <div class="sadd">
            <h3>Your own items</h3>
            <p class="cap">New spending, in today's dollars per year (grows with the economy). Your pool pays for these first.</p>
            <div id="sCustom"></div>
            <form id="sAddForm" class="saddrow"><input id="sAddName" placeholder="e.g. Border security, Child care" aria-label="New item name" maxlength="60" required><input id="sAddAmt" type="number" min="1" max="3000" step="1" placeholder="$ billions" aria-label="Billions of dollars per year" required><button type="submit" class="pbtn">Add</button></form>
          </div>
        </div>
        <div class="card">
          <h3>Taxes and tariffs, per year</h3>
          <p class="cap">Change how much each source brings in. Rates aren't modeled: +10% means 10% more money from that source.</p>
          <div id="sRev"></div>
          <label class="bcheck slot"><input type="checkbox" id="sLottery"> Start a national lottery <span class="m" id="sLotAmt"></span></label>
        </div>
        <div class="card spool" id="sPool"></div>
        <button type="button" class="pbtn" id="sReset">Start over</button>
      </div>
      <div class="sside">
        <div class="card"><h3>Debt held by the public</h3><p class="cap">Trillions of dollars at the end of each fiscal year.</p><div class="chart" id="sDebt"></div><div class="legend" id="sLeg1"></div></div>
        <div class="card"><h3>Debt as a share of the economy</h3><p class="cap">Debt held by the public ÷ GDP. The usual yardstick for whether debt is "under control" is whether this stops rising.</p><div class="chart" id="sRatio"></div><div class="legend" id="sLeg2"></div></div>
        <div class="card"><h3>Yearly deficit or surplus</h3><p class="cap">Billions of dollars. Below zero is a deficit.</p><div class="chart" id="sDef"></div><div class="legend" id="sLeg3"></div></div>
      </div>
    </div>
    <p class="note">This is a simple calculator, not a forecast. It doesn't model how the economy reacts: big tax or spending changes would change growth, interest rates and how much each tax brings in. Interest is the one thing it does adjust: more debt means more interest at CBO's projected rates, and less debt means less.</p>
  </section>

  <section id="method" class="block">
    <div class="method"><b>How this works.</b>
      <p><b>Spending and revenue, fiscal 2014–2026</b>: U.S. Treasury, <i>Monthly Treasury Statement</i>, Table 9 (receipts and outlays by source and budget function), September of each year, from the Fiscal Data API. Each year's categories add up to Treasury's totals. Categories are OMB's budget functions; "offsetting receipts" are fees and payments the government collects that are counted as negative spending, so the categories sum to total spending.</p>
      <p><b>Projections, fiscal 2027–2036</b>: Congressional Budget Office, <i>The Budget and Economic Outlook: 2026 to 2036</i> (February 2026), Tables 1-1 and 1-3. CBO projects groups (Social Security, Medicare, other health, other mandatory, defense, nondefense, interest); each category here grows at its group's rate, scaled so the totals match CBO. Debt starts from Treasury's actual end of fiscal 2026 and follows CBO's yearly deficits. Projections assume current law, including the 2025 tax and spending law and tariffs in effect when CBO wrote it.</p>
      <p><b>Debt limit</b>: Office of Management and Budget, <i>Historical Tables</i>, Table 7.3 (changes from 1940 to 2005); the laws themselves for later changes, checked against Treasury's <i>Monthly Statement of the Public Debt</i>, Table II; the 1917 and 1939 laws themselves. Total debt: Treasury's Historical Debt Outstanding, with Debt to the Penny for September 30, 2026.</p>
      <p><b>Lottery</b>: U.S. Census Bureau, <i>Annual Survey of State Government Finances</i>, lottery ticket sales and prizes, fiscal 2024.</p>
      <p><b>Party plans</b>: positions from the 2024 Republican and Democratic platforms (The American Presidency Project, UC Santa Barbara). The percentage sizes are this site's illustration of each platform's direction, not either party's official budget, and neither party has published a full 10-year budget with these numbers.</p>
      <p><b>Other figures</b>: the same series as The Ledger: fiscal-year GDP from the Bureau of Economic Analysis (2026 is CBO's estimate), the consumer price index for 2025 dollars, and Census Bureau population. 2026 inflation and population aren't final yet, so the 2025 dollars and per person views stop at 2025.</p>
      <p><b>The sandbox</b>: your percent changes apply to each year's current-law amount from fiscal 2027 on. Money from unchecked programs goes in a pool that pays for your own items first; you choose how much of the rest pays down debt or goes back as tax cuts. Extra interest each year is CBO's average interest rate times the extra debt at the end of the year before. A national lottery is assumed to keep what all state lotteries kept in 2024, growing with the economy; in practice it would compete with them.</p>
    </div>
  </section>
""")
t.append(FOOT)
t.append('<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"></script>\n'
         '<script src="assets/budget-data.js"></script>\n<script src="assets/budget.js"></script>\n</body>\n</html>\n')
open(os.path.join(ROOT, "budget.html"), "w").write("".join(t))
print("built budget.html")
