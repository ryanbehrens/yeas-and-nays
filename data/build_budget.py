"""Builds The Budget: budget.html (federal spending, revenue and the debt limit) and your-budget.html (the build-your-own-budget
sandbox). Run from the project root after data/build_budget_data.py:  python3 data/build_budget.py
Both pages read window.BUDGET (assets/budget-data.js); every chart is drawn by assets/budget.js, which draws whatever parts
of the page it finds. Sources are listed in data/budget.py and in the "How this works" sections below.
"""
import os, sys, html
sys.path.insert(0, os.path.dirname(__file__))
from build_presidents import head, FOOT
import seo

ROOT = os.path.join(os.path.dirname(__file__), "..")
e = lambda s: html.escape(str(s), quote=True)
# Each script and the stylesheet carry a short fingerprint of their contents (?v=...), so a phone that saved an older copy
# (in its browser cache or the site's service worker) fetches the new one the moment a new page arrives, instead of running
# new pages with old scripts. Rebuild the pages after editing budget.js, budget-data.js or site.css so the fingerprint moves.
import hashlib
ver = lambda rel: hashlib.md5(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()[:10]
SCRIPTS = ('<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"></script>\n'
           f'<script src="assets/budget-data.js?v={ver("assets/budget-data.js")}"></script>\n'
           f'<script src="assets/budget.js?v={ver("assets/budget.js")}"></script>\n</body>\n</html>\n')
CSSV = lambda page: page.replace('href="assets/site.css"', f'href="assets/site.css?v={ver("assets/site.css")}"', 1)


def explain(id_, paras):
    """An "Explain" button for a section heading and the panel it opens. Returns (button, panel)."""
    btn = f'<button type="button" class="bexp" aria-expanded="false" aria-controls="x-{id_}">Explain</button>'
    body = "".join(f"<p>{p}</p>" for p in paras)
    return btn, f'<div class="bexplain" id="x-{id_}" hidden><div class="bexplain-in">{body}</div></div>'


def chart_pick(id_, opts):
    return (f'<div class="lpick"><label for="{id_}">Chart</label><select id="{id_}">'
            + "".join(f'<option value="{v}">{e(l)}</option>' for v, l in opts) + "</select></div>")


UNIT_SEG = lambda id_: (f'<div class="vseg" id="{id_}" role="group" aria-label="Units">'
                        '<button type="button" data-u="usd" aria-pressed="true">Dollars</button>'
                        '<button type="button" data-u="real" aria-pressed="false">2025 dollars</button>'
                        '<button type="button" data-u="gdp" aria-pressed="false">% of GDP</button>'
                        '<button type="button" data-u="share" aria-pressed="false">% of total</button>'
                        '<button type="button" data-u="pp" aria-pressed="false">Per person</button></div>')

# ---------------------------------------------------------------------------------------------------------------
# Plain-language explanations, one per section
# ---------------------------------------------------------------------------------------------------------------
X_WHERE = explain("where", [
    "<b>What you're looking at:</b> every dollar the federal government spent, sorted by what it was for. The groups are the government's own (the Office of Management and Budget calls them \"budget functions\"), so they match official reports.",
    "<b>Fiscal years</b> run October 1 to September 30. Fiscal 2026 ended September 30, 2026.",
    "<b>Who decides:</b> only about a quarter of spending is voted on each year in spending bills (most of the military, education, transportation, science). Most of the rest, like Social Security and Medicare, pays whoever qualifies under laws already on the books, with no yearly vote. Interest on the debt has to be paid no matter what.",
    "<b>The units:</b> <i>2025 dollars</i> adjusts for inflation, so older years count at what the money would buy in 2025. <i>% of GDP</i> compares spending with the size of the whole economy, the fairest way to compare years. <i>Per person</i> divides by everyone living in the U.S.",
    "<b>Why one bar is below zero:</b> \"offsetting receipts\" are money the government collects that it subtracts from spending instead of counting as taxes, such as royalties from drilling on federal land and agencies' payments into federal workers' retirement funds.",
])
X_TREND = explain("trend", [
    "<b>What you're looking at:</b> how each kind of spending changed year to year. Turn categories on and off with the buttons, or use the quick picks for whole groups.",
    "<b>The shaded years</b> are a projection by the Congressional Budget Office (CBO), Congress's nonpartisan scorekeeper. It assumes today's laws stay exactly as written. It isn't a prediction of what Congress will do.",
    "<b>Things to look for:</b> the jump in 2020 and 2021 was COVID-19 relief (checks, expanded unemployment benefits, small business loans). Social Security and Medicare grow every year as more people retire. Interest on the debt grew fastest of all after interest rates rose in 2022, and in 2024 it passed what the country spends on its military.",
    "<b>Chart types:</b> a stacked chart shows the total and each piece of it. Lines make it easier to compare categories with each other. Switch units to <i>% of GDP</i> to see whether spending is growing faster than the economy.",
])
X_REV = explain("revenue", [
    "<b>What you're looking at:</b> where federal money comes from. About half is individual income taxes.",
    "<b>Payroll taxes</b> come out of paychecks to pay for Social Security and Medicare (plus unemployment insurance). <b>Corporate taxes</b> are on company profits. <b>Tariffs</b> are taxes on imported goods, paid by the business bringing them in, which often passes the cost on in prices. <b>Excise taxes</b> are on specific things like gasoline, alcohol, tobacco and airline tickets. <b>Estate and gift taxes</b> apply only to very large inheritances and gifts. <b>Other</b> is mostly fees, fines and earnings the Federal Reserve sends to the Treasury.",
    "<b>Deficit:</b> when the government spends more than it takes in, the gap is the deficit, and it borrows to cover it. Compare the total here with total spending above: in fiscal 2026 the government took in about $5.4 trillion and spent about $7.4 trillion.",
])
X_LIMIT = explain("limit", [
    "<b>Deficit vs. debt:</b> the deficit is one year's shortfall. The debt is all the borrowing so far, added up.",
    "<b>Two measures of debt:</b> <i>debt held by the public</i> is what the government owes investors, banks, other countries and the Federal Reserve. <i>Total debt</i> adds what it owes its own trust funds, like Social Security's. The debt limit applies to nearly all of the total.",
    "<b>What the limit is:</b> a cap, set by Congress, on how much the Treasury may borrow. Congress votes on spending and taxes separately, so the limit doesn't stop new spending; it decides whether the Treasury can borrow to pay for what Congress already passed.",
    "<b>When it's reached:</b> the Treasury uses accounting moves called \"extraordinary measures\" to keep paying bills for a few months. The day those run out is called the X-date. The country has never defaulted on its debt, but close calls cost money: in 2011, a standoff led Standard &amp; Poor's to lower the U.S. credit rating for the first time.",
    "<b>The kinds of changes:</b> a <i>raise</i> sets a new, higher cap. Until 1990 Congress often added <i>temporary</i> amounts on top of a permanent limit and had to <i>extend</i> them. Since 2013 it has sometimes <i>suspended</i> the limit, so there's no cap until a set date, when it resets to whatever the debt has reached.",
])
X_SB = explain("sandbox", [
    "<b>Current law:</b> CBO's projection if nothing changes: no new laws, today's tax rates and tariffs, and programs growing as they're set up to. It's the line to beat.",
    "<b>Where your savings go:</b> every dollar your plan saves, from cutting or unchecking programs or from raising taxes, automatically goes to borrowing less, which pays down the debt. The <i>Your savings</i> box lets you send part of it back as a tax cut for everyone instead. If your changes cost more than they save, the difference is borrowed and adds to the debt.",
    "<b>Why debt-to-GDP:</b> a growing economy can carry more debt, the way a bigger paycheck can carry a bigger mortgage. If debt grows more slowly than the economy, the ratio falls, and most economists would call that under control.",
    "<b>Interest adds up:</b> every dollar you borrow costs interest next year and every year after, and every dollar you save stops costing interest. That's why small changes look bigger by 2036.",
    "<b>What it leaves out:</b> real tax and spending changes affect the economy, and a sudden big cut or tax increase could slow it. This calculator doesn't model that, so treat big swings as rough.",
])

# ---------------------------------------------------------------------------------------------------------------
# budget.html
# ---------------------------------------------------------------------------------------------------------------
DESC = ("Where federal money goes and where it comes from, year by year since 2014, with CBO's outlook to 2036, and every debt limit "
        "change since 1917 and why. Then write your own budget and see whether you can get the debt under control.")
t = [head("The Budget: federal spending, taxes, tariffs and the debt limit | Yeas and Nays", DESC, "", current="budget", path="/budget",
          image="/assets/og/site.jpg",
          jsonld=[{"@context": "https://schema.org", "@type": "CollectionPage", "name": "The Budget", "url": seo.url("/budget"), "description": DESC},
                  seo.breadcrumbs(("Yeas and Nays", "/"), ("The Budget", "/budget"))])]
t.append(f"""  <nav class="crumbs">The Budget</nav>
  <section class="hero bhero">
    <div><div class="eyebrow">Federal spending and debt</div><h1>The Budget</h1>
    <p class="sum">What Washington spends, on what, and where the money comes from. How often Congress has raised the debt limit, and why.</p></div>
    <a class="bcta" href="your-budget.html">
      <span class="bcta-k">Interactive</span>
      <b>Balance the budget yourself <span aria-hidden="true">→</span></b>
      <span class="bcta-d">You run the federal budget for ten years. Cut programs, add your own, raise or lower taxes and tariffs, and see if you can get the debt under control. Start from current law or from typical Republican or Democratic priorities.</span>
    </a>
  </section>
  <div class="tiles" id="bTiles"></div>
  <nav class="jump" aria-label="Jump to section"><a href="#where">Where it goes</a><a href="#trend">Over time</a><a href="#revenue">Where it comes from</a><a href="#limit">The debt limit</a><a href="your-budget.html" class="jcta">Your budget →</a><a href="#method">How this works</a></nav>

  <section id="where" class="block" style="border-top:0">
    <h2>Where the money goes {X_WHERE[0]}</h2>
    {X_WHERE[1]}
    <p class="lede">Every federal dollar spent, by what it's for. Pick one year or a range; a range adds the years up.</p>
    <div class="card">
      <div class="bctl">
        <div class="lpick"><label for="wFrom">From</label><select id="wFrom"></select><label for="wTo">To</label><select id="wTo"></select></div>
        {chart_pick("wChart", [("bars", "Bars"), ("tree", "Boxes (treemap)"), ("donut", "Donut")])}
      </div>
      <div class="bctl">{UNIT_SEG("wUnit")}</div>
      <div class="bctl" id="wGroups" role="group" aria-label="Show groups"></div>
      <div class="chart" id="wBars"></div>
      <p class="note" id="wNote"></p>
    </div>
    <div class="card bshare">
      <h3>Out of every $100 the government spends</h3>
      <p class="cap" id="sharCap">Each square is $1 of every $100 spent. Follows the years picked above.</p>
      <div class="chart" id="wShare"></div>
      <p class="note" id="wShareNote"></p>
    </div>
  </section>

  <section id="trend" class="block">
    <h2>Spending over time {X_TREND[0]}</h2>
    {X_TREND[1]}
    <p class="lede">Pick what to compare. Shaded years are the Congressional Budget Office's projection under current law.</p>
    <div class="card">
      <div class="bctl">
        {chart_pick("tChart2", [("area", "Stacked area"), ("bars", "Stacked bars"), ("lines", "Lines")])}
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
    <h2>Where the money comes from {X_REV[0]}</h2>
    {X_REV[1]}
    <p class="lede">Federal revenue by source. Tariffs are highlighted.</p>
    <div class="card">
      <div class="bctl">
        {chart_pick("rChart2", [("bars", "Stacked bars"), ("area", "Stacked area"), ("lines", "Lines"), ("donut", "Donut (one year)")])}
        <div class="lpick" id="rYearWrap" hidden><label for="rYear">Year</label><select id="rYear"></select></div>
        <div class="vseg" id="rUnit" role="group" aria-label="Units"><button type="button" data-u="usd" aria-pressed="true">Dollars</button><button type="button" data-u="gdp" aria-pressed="false">% of GDP</button><button type="button" data-u="share" aria-pressed="false">% of total</button></div>
        <label class="bcheck" id="rProjWrap"><input type="checkbox" id="rProj" checked> Show CBO projection</label>
      </div>
      <div class="chart" id="rChart"></div>
      <div class="legend" id="rLeg"></div>
      <p class="note" id="rNote"></p>
    </div>
    <div class="card blottery" id="lottery"></div>
  </section>

  <section id="limit" class="block">
    <h2>The debt limit {X_LIMIT[0]}</h2>
    {X_LIMIT[1]}
    <p class="lede">The most the Treasury may borrow, set by Congress. Raising it doesn't approve new spending: it lets the Treasury pay for spending and tax cuts Congress already passed. When the limit isn't raised in time, the government risks missing payments.</p>
    <div class="tiles" id="lTiles"></div>
    <div class="card">
      <div class="bctl">
        {chart_pick("lChart2", [("line", "Limit vs. debt (lines)"), ("area", "Limit vs. debt (filled)"), ("changes", "Size of each change (bars)")])}
        <div class="vseg" id="lScale" role="group" aria-label="Scale"><button type="button" data-s="lin" aria-pressed="true">Dollars</button><button type="button" data-s="log" aria-pressed="false">Growth (log scale)</button></div>
        <div class="lpick"><label for="lFrom">From</label><select id="lFrom"></select></div>
      </div>
      <div class="chart" id="lChart"></div>
      <div class="legend" id="lLeg"></div>
      <p class="note" id="lChartNote"></p>
    </div>
    <h3 class="sub3">Every change since 1917, and what was going on</h3>
    <div class="bctl">
      <div class="bchips" id="lKinds" role="group" aria-label="Kind of change"></div>
    </div>
    <div class="bctl">
      <div class="lpick"><input type="search" id="lFind" placeholder="Search: war, COVID, tax..." aria-label="Search the list"></div>
      <button type="button" class="pbtn sm" id="lOpenAll">Open all decades</button><button type="button" class="pbtn sm" id="lCloseAll">Close all</button>
    </div>
    <div class="ldecs" id="lList"></div>
    <p class="note" id="lCount"></p>
  </section>

  <section class="block bpromo">
    <a class="bcta wide" href="your-budget.html">
      <span class="bcta-k">Interactive</span>
      <b>Think you can do better? Balance the budget yourself <span aria-hidden="true">→</span></b>
      <span class="bcta-d">Take the numbers above and make the choices: what to cut, what to add, which taxes and tariffs to change. See what happens to the debt by 2036.</span>
    </a>
  </section>

  <section id="method" class="block">
    <div class="method"><b>How this works.</b>
      <p><b>Spending and revenue, fiscal 2014–2026</b>: U.S. Treasury, <i>Monthly Treasury Statement</i>, Table 9 (receipts and outlays by source and budget function), September of each year, from the Fiscal Data API. Each year's categories add up to Treasury's totals. Categories are OMB's budget functions; "offsetting receipts" are fees and payments the government collects that are counted as negative spending, so the categories sum to total spending.</p>
      <p><b>Projections, fiscal 2027–2036</b>: Congressional Budget Office, <i>The Budget and Economic Outlook: 2026 to 2036</i> (February 2026), Tables 1-1 and 1-3. CBO projects groups (Social Security, Medicare, other health, other mandatory, defense, nondefense, interest); each category here grows at its group's rate, scaled so the totals match CBO. Debt starts from Treasury's actual end of fiscal 2026 and follows CBO's yearly deficits. Projections assume current law, including the 2025 tax and spending law and tariffs in effect when CBO wrote it.</p>
      <p><b>Debt limit</b>: Office of Management and Budget, <i>Historical Tables</i>, Table 7.3 (changes from 1940 to 2005); the laws themselves for later changes, checked against Treasury's <i>Monthly Statement of the Public Debt</i>, Table II; the 1917 and 1939 laws themselves. Total debt: Treasury's Historical Debt Outstanding, with Debt to the Penny for September 30, 2026.</p>
      <p><b>Lottery</b>: U.S. Census Bureau, <i>Annual Survey of State Government Finances</i>, lottery ticket sales and prizes, fiscal 2024.</p>
      <p><b>Other figures</b>: the same series as The Ledger: fiscal-year GDP from the Bureau of Economic Analysis (2026 is CBO's estimate), the consumer price index for 2025 dollars, and Census Bureau population. 2026 inflation and population aren't final yet, so the 2025 dollars and per person views stop at 2025.</p>
    </div>
  </section>
""")
t.append(FOOT)
t.append(SCRIPTS)
open(os.path.join(ROOT, "budget.html"), "w").write(CSSV("".join(t)))
print("built budget.html")

# ---------------------------------------------------------------------------------------------------------------
# your-budget.html
# ---------------------------------------------------------------------------------------------------------------
DESC2 = ("Balance the federal budget yourself: change what each program gets from 2027 to 2036, cut programs, add your own, "
         "set taxes and tariffs, and compare your debt with CBO's current-law outlook and typical Republican and Democratic plans.")
t = [head("Your Budget: balance the federal budget yourself | Yeas and Nays", DESC2, "", current="budget", path="/your-budget",
          image="/assets/og/site.jpg",
          jsonld=[{"@context": "https://schema.org", "@type": "WebApplication", "name": "Your Budget", "url": seo.url("/your-budget"),
                   "description": DESC2, "applicationCategory": "EducationalApplication", "operatingSystem": "Any"},
                  seo.breadcrumbs(("Yeas and Nays", "/"), ("The Budget", "/budget"), ("Your Budget", "/your-budget"))])]
t.append(f"""  <nav class="crumbs"><a href="budget.html">The Budget</a> › Your Budget</nav>
  <section class="hero" style="grid-template-columns:1fr;padding-bottom:6px">
    <div><div class="eyebrow">Interactive</div><h1>Your Budget</h1>
    <p class="sum">You're in charge of the federal budget from fiscal 2027 to 2036. Under current law, the debt grows faster than the economy every year. Can you bring it under control, and what would you give up to do it?</p></div>
  </section>

  <section class="block" style="border-top:0">
    <details class="bhow"><summary><h2>How to play</h2><span class="m">8 steps</span></summary>
    <ol class="bsteps">
      <li><b>Pick a starting point.</b> Start from current law, or load typical Republican or Democratic priorities and change them.</li>
      <li><b>Move the sliders.</b> Each program's slider raises or cuts what it gets every year, as a percent of what current law gives it. Tap <i>↺ Reset</i> next to a slider to put just that one back to current law.</li>
      <li><b>Uncheck what you'd stop funding.</b> All of its money counts as savings. Turn on <i>Show what's set by law</i> to see which programs run automatically under existing law and which Congress sets each year, with a line where current law puts each slider.</li>
      <li><b>Add your own items.</b> Name a program and what it costs per year, like border security or child care.</li>
      <li><b>Set taxes and tariffs.</b> Bring in more or less from each source, or try a national lottery and choose how big. Open <i>Taxes on the highest earners</i> to raise or lower top tax rates, add a surtax on high incomes, or change the rates on investment income and corporate profits.</li>
      <li><b>Decide where your savings go.</b> Every dollar you save pays down the debt automatically. In <i>Your savings</i> you can send part of it back as a tax cut for everyone instead.</li>
      <li><b>Watch the result.</b> The boxes at the top show, in dollars, how much your changes save or put you in the red, this year and over ten years. The usual test: by 2036, debt is a smaller share of the economy than it is today. Turn on <i>Set budget goals</i> to pick your own targets: each box turns green once you hit its goal and says how much more you'd need to save if you haven't. Tap the <i>i</i> on <i>Debt-to-GDP</i> or <i>Interest</i> to see why they move the way they do.</li>
      <li><b>See what it would do.</b> <i>What your plan would do</i> lists who would pay more, what would get less and what happens to the debt. Download it as a summary or a spreadsheet. Tap the <i>i</i> on any slider to see what that program pays for and what cutting it would mean.</li>
    </ol>
    </details>
  </section>

  <section id="sandbox" class="block">
    <h2>Your plan {X_SB[0]}</h2>
    {X_SB[1]}
    <div class="bctl">
      <div class="vseg" id="sPreset" role="group" aria-label="Starting point">
        <button type="button" data-p="base" aria-pressed="true">Current law</button>
        <button type="button" data-p="R" aria-pressed="false">Typical Republican</button>
        <button type="button" data-p="D" aria-pressed="false">Typical Democratic</button>
      </div>
      <label class="bcheck"><input type="checkbox" id="sCompare"> Show both party plans on the charts</label>
      {chart_pick("sChart", [("lines", "Lines"), ("bars", "Bars")])}
    </div>
    <div class="card bparty" id="sParty" hidden></div>
    <label class="bcheck goaltoggle"><input type="checkbox" id="sGoalOn"> Set budget goals</label>
    <div class="bscore" id="sScore" aria-live="polite"></div>
    <div class="sgoals" id="sGoals" hidden>
      <p class="cap">Type a goal or slide it under any box: the most you'd accept in 2036 (or over ten years, for deficits). Leave one blank to skip it. The gray number and the small line on each slider show where current law ends up. Each box turns green once you meet its goal and shows how much more you'd need to save if you haven't; the sliders turn green when every goal is met.</p>
      <div class="tiles sgoalrow">
        <div class="sgoal" data-gk="debt"><label for="g-debt">Debt goal</label><span class="gin"><b>$</b><input type="number" id="g-debt" inputmode="decimal" step="0.5" data-goal="debt" aria-label="Goal for debt in 2036, trillions of dollars"><i>trillion</i></span><span class="grange"><input type="range" min="20" max="70" step="0.5" data-goalr="debt" aria-label="Goal for debt in 2036, trillions of dollars, slider"><i class="glaw" title="Current law"></i></span></div>
        <div class="sgoal" data-gk="ratio"><label for="g-ratio">Debt-to-GDP goal</label><span class="gin"><input type="number" id="g-ratio" inputmode="decimal" step="1" data-goal="ratio" aria-label="Goal for debt-to-GDP in 2036, percent"><i>% of GDP</i></span><span class="grange"><input type="range" min="40" max="140" step="1" data-goalr="ratio" aria-label="Goal for debt-to-GDP in 2036, percent, slider"><i class="glaw" title="Current law"></i></span></div>
        <div class="sgoal" data-gk="def"><label for="g-def">Ten-year deficits goal</label><span class="gin"><b>$</b><input type="number" id="g-def" inputmode="decimal" step="0.5" data-goal="def" aria-label="Goal for total deficits over ten years, trillions of dollars; negative means a surplus"><i>trillion</i></span><span class="grange"><input type="range" min="-10" max="35" step="0.5" data-goalr="def" aria-label="Goal for total deficits over ten years, trillions of dollars; negative means a surplus, slider"><i class="glaw" title="Current law"></i></span></div>
        <div class="sgoal" data-gk="int"><label for="g-int">Interest goal</label><span class="gin"><b>$</b><input type="number" id="g-int" inputmode="decimal" step="0.1" data-goal="int" aria-label="Goal for interest in 2036, trillions of dollars"><i>trillion</i></span><span class="grange"><input type="range" min="0" max="3" step="0.1" data-goalr="int" aria-label="Goal for interest in 2036, trillions of dollars, slider"><i class="glaw" title="Current law"></i></span></div>
      </div>
      <div class="gquick"><span class="m">Quick goals:</span><button type="button" class="pbtn sm" data-gq="stop">Stop debt growing faster than the economy</button><button type="button" class="pbtn sm" data-gq="half">Halve ten-year deficits</button><button type="button" class="pbtn sm" data-gq="bal">No deficits over ten years</button><button type="button" class="pbtn sm" data-gq="clear">Clear goals</button></div>
    </div>
    <div class="tinfo"><div class="sinfotxt" id="si-ratio" hidden></div><div class="sinfotxt" id="si-int" hidden></div></div>
    <div class="sgrid">
      <div class="sside">
        <div class="card">
          <h3>Spending, per year</h3>
          <p class="cap">Slide to change a program from its current-law path. Uncheck to stop funding it. Dollar amounts are for fiscal 2027: green saves money, red costs money.</p>
          <label class="bcheck lawtoggle"><input type="checkbox" id="sLaw"> Show what's set by law</label>
          <p class="cap lawleg" id="sLawLeg" hidden><span class="lawtag by">§ By law</span> runs automatically under existing law, like Social Security checks, until Congress changes the law. <span class="lawtag yr">↻ Yearly</span> is set by Congress each year in spending bills. Taxes, tariffs and the top-earner rates below are all set by existing law, so they carry the <span class="lawtag by">§ By law</span> tag too. The <i class="lawkey"></i> line on every slider marks <b>current law</b>: what that program gets, or that tax brings in, if nothing changes. It shows on every slider, whatever its tag, and you can slide past it.</p>
          <div id="sSpend"></div>
          <div class="sadd">
            <h3>Your own items</h3>
            <p class="cap">New spending, in today's dollars per year (grows with the economy).</p>
            <div id="sCustom"></div>
            <form id="sAddForm" class="saddrow"><input id="sAddName" placeholder="e.g. Border security, Child care" aria-label="New item name" maxlength="60" required><input id="sAddAmt" type="number" min="1" max="3000" step="1" placeholder="$ billions" aria-label="Billions of dollars per year" required><button type="submit" class="pbtn">Add</button></form>
          </div>
        </div>
        <div class="card">
          <h3>Taxes and tariffs, per year</h3>
          <p class="cap">Change how much each source brings in. Rates aren't modeled: +10% means 10% more money from that source.</p>
          <div id="sRev"></div>
          <div class="shead slot"><label class="bcheck"><input type="checkbox" id="sLottery"> Start a national lottery</label><button type="button" class="sinfo" data-info="lot" aria-expanded="false" aria-controls="si-lot" aria-label="What a national lottery means">i</button></div>
          <div class="sinfotxt" id="si-lot" hidden><p id="sLotAmt"></p><p>Lotteries are run by 45 states today; a national one would compete with them, so some of this money would come out of state budgets. Lower-income households tend to spend a bigger share of their income on tickets.</p></div>
          <div class="srow lot" id="sLotRow" hidden><label class="sname" for="sLotSize"><span>How big</span></label><input type="range" id="sLotSize" min="25" max="300" step="25" value="100" aria-label="Size of the national lottery, as a percent of what all state lotteries keep together"><span class="sval" id="sLotVal"></span><p class="cap">Percent of what all state lotteries keep together after prizes.</p></div>
          <details class="srich" id="sRichBox">
            <summary>Taxes on the highest earners <span class="m" id="sRichSum"></span></summary>
            <p class="cap">Change tax rates directly, in percentage points. Estimates are the Joint Committee on Taxation's, from CBO's December 2026 options report, for a 2-point change; other sizes are scaled from that, so big changes are rougher. These add to the sliders above.</p>
            <div id="sRich"></div>
          </details>
        </div>
        <div class="card spool" id="sPool"></div>
        <button type="button" class="pbtn" id="sReset">Start over</button>
      </div>
      <div class="sside">
        <div class="card"><h3>Debt held by the public</h3><p class="cap">Trillions of dollars at the end of each fiscal year.</p><div class="chart" id="sDebt"></div><div class="legend" id="sLeg1"></div></div>
        <div class="card"><div class="shead"><h3>Debt as a share of the economy</h3><button type="button" class="sinfo" data-info="ratio2" aria-expanded="false" aria-controls="si-ratio2" aria-label="What debt-to-GDP means">i</button></div><p class="cap">Debt held by the public ÷ GDP. The usual yardstick for whether debt is "under control" is whether this stops rising.</p><div class="sinfotxt" id="si-ratio2" hidden></div><div class="chart" id="sRatio"></div><div class="legend" id="sLeg2"></div></div>
        <div class="card"><h3>Yearly deficit or surplus</h3><p class="cap">Billions of dollars. Below zero is a deficit.</p><div class="chart" id="sDef"></div><div class="legend" id="sLeg3"></div></div>
      </div>
    </div>
    <div class="sgoalbar" id="sGoalBar" hidden aria-live="polite"></div>
    <div class="card sconseq" id="sConseq">
      <h3>What your plan would do</h3>
      <p class="cap">Every change from current law, biggest first, with what it means for the people who pay or the programs that get the money. Hypothetical: it assumes nobody changes what they do in response.</p>
      <div id="sCqBody"></div>
      <div class="cqdl"><button type="button" class="pbtn" id="sDlTxt">Download summary</button><button type="button" class="pbtn" id="sDlCsv">Download spreadsheet</button></div>
    </div>
    <p class="note">This is a simple calculator, not a forecast. It doesn't model how the economy reacts: big tax or spending changes would change growth, interest rates and how much each tax brings in. Interest is the one thing it does adjust: more debt means more interest at CBO's projected rates, and less debt means less. Your plan and goals are saved in this browser.</p>
  </section>

  <section id="method" class="block">
    <div class="method"><b>How this works.</b>
      <p><b>Current law</b>: Congressional Budget Office, <i>The Budget and Economic Outlook: 2026 to 2036</i> (February 2026), starting from Treasury's actual spending, revenue and debt for fiscal 2026. See <a href="budget.html#method">The Budget</a> for how each category's path is built.</p>
      <p><b>The math</b>: your percent changes apply to each year's current-law amount from fiscal 2027 on. Your savings each year are what your cuts, unchecked programs, tax increases and lottery bring in, minus what your new spending and tax cuts cost. Savings pay down debt unless you send a share back as a tax cut for everyone; a shortfall is borrowed. The tax rate levers use the Joint Committee on Taxation's estimates in CBO's <i>Options for Reducing the Deficit: 2027 to 2036</i> (December 2026), scaled per percentage point and spread over the years in line with that tax's current-law path. Extra interest each year is CBO's average interest rate times the extra debt at the end of the year before. A national lottery at 100% is assumed to keep what all state lotteries kept together in 2024 (U.S. Census Bureau), growing with the economy, and the size slider scales that; in practice it would compete with them. <i>What your plan would do</i> repeats each change in plain words; the notes behind each <i>i</i> button are this site's general descriptions of what each category pays for. <i>Goals</i>: the amount each box says you'd still need is extra savings each year from fiscal 2027, growing with the economy and all paying down debt, on top of your plan; it's found by trying amounts until the goal is just met. <i>Set by law</i> follows CBO's baseline: a category is marked by law when CBO projects it with mandatory spending (Social Security, Medicare, Medicaid and other programs that pay out automatically under existing law) and yearly when CBO projects it with discretionary spending, set in annual appropriations. Several categories mix both; the mark shows where most of the money sits.</p>
      <p><b>Party plans</b>: positions from the 2024 Republican and Democratic platforms (The American Presidency Project, UC Santa Barbara). The percentage sizes are this site's illustration of each platform's direction, not either party's official budget, and neither party has published a full 10-year budget with these numbers.</p>
    </div>
  </section>
""")
t.append(FOOT)
t.append(SCRIPTS)
open(os.path.join(ROOT, "your-budget.html"), "w").write(CSSV("".join(t)))
print("built your-budget.html")
