"""Data for The Budget (budget.html): spending categories, the debt limit's history, CBO's 10-year baseline and the
typical party settings for the balance-the-budget mode. Built into assets/budget-data.js by data/build_budget_data.py.

Everything is keyed so a state can be added later as another "level" next to "us" (see build_budget_data.py).
Sources are listed next to each block and in data/raw/budget/SOURCES.txt.
"""

# ---------------------------------------------------------------------------------------------------------------
# Spending by budget function. Line numbers are Monthly Treasury Statement Table 9 lines; the function codes are
# OMB's (Historical Tables 3.1 and 3.2 use the same functions). "group" sorts functions for the quick filters,
# "cbo" says which CBO baseline line each function grows with in the 10-year projection.
# ---------------------------------------------------------------------------------------------------------------
FUNCTIONS = [
    # key,          MTS line, OMB function, label,                                         group,      cbo
    ("defense",     140, "050", "Military (national defense)",                              "military", "defense"),
    ("socsec",      270, "650", "Social Security",                                          "social",   "socsec"),
    ("medicare",    250, "570", "Medicare",                                                 "social",   "medicare"),
    ("health",      240, "550", "Health (Medicaid, ACA subsidies, public health)",          "social",   "health"),
    ("income",      260, "600", "Income security (food aid, unemployment, housing aid, tax credits, federal retirement)", "social", "othermand"),
    ("veterans",    280, "700", "Veterans' benefits and services",                          "social",   "othermand"),
    ("education",   230, "500", "Education, job training and employment",                   "social",   "nondefense"),
    ("transport",   210, "400", "Transportation (highways, air, transit)",                  "other",    "nondefense"),
    ("justice",     290, "750", "Justice (courts, FBI, prisons, border enforcement)",        "other",    "nondefense"),
    ("intl",        150, "150", "International affairs (diplomacy, foreign aid)",           "other",    "nondefense"),
    ("environment", 180, "300", "Natural resources and environment",                        "other",    "nondefense"),
    ("science",     160, "250", "Science, space and technology",                            "other",    "nondefense"),
    ("community",   220, "450", "Community and regional development (disaster aid)",        "other",    "nondefense"),
    ("agriculture", 190, "350", "Agriculture (farm support)",                               "other",    "othermand"),
    ("govt",        300, "800", "General government (IRS, Congress, White House)",          "other",    "nondefense"),
    ("energy",      170, "270", "Energy",                                                   "other",    "nondefense"),
    ("commerce",    200, "370", "Commerce and housing credit (deposit insurance, postal service, small business)", "other", "othermand"),
    ("interest",    320, "900", "Net interest on the debt",                                 "interest", "interest"),
    ("offsetting",  330, "950", "Undistributed offsetting receipts (money agencies collect, counted as negative spending)", "other", "othermand"),
]
GROUPS = {"social": "Social programs", "military": "Military", "interest": "Interest", "other": "Everything else"}

# Revenue sources: key, MTS lines that add up to it, label, CBO revenue line it grows with.
REVENUES = [
    ("individual", [20],          "Individual income taxes",                       "individual"),
    ("payroll",    [50, 60, 70],  "Payroll taxes (Social Security, Medicare, unemployment)", "payroll"),
    ("corporate",  [30],          "Corporate income taxes",                        "corporate"),
    ("customs",    [100],         "Tariffs (customs duties)",                      "customs"),
    ("excise",     [80],          "Excise taxes (gas, alcohol, tobacco, airline tickets)", "other"),
    ("estate",     [90],          "Estate and gift taxes",                         "other"),
    ("misc",       [110],         "Other (Federal Reserve earnings, fees, fines)", "other"),
]

# ---------------------------------------------------------------------------------------------------------------
# CBO, The Budget and Economic Outlook: 2026 to 2036 (February 2026), Table 1-1 and table 1-3, billions of dollars,
# fiscal years. https://www.cbo.gov/publication/61882 (report PDF: https://www.cbo.gov/system/files/2026-02/61882-Outlook-2026.pdf)
# The split of mandatory and discretionary spending into programs is given for 2025, 2026, 2027 and 2036 only; for
# 2028-2035 build_budget_data.py fills it in by moving each program's share of its total in a straight line from 2027 to
# 2036. Replace with CBO's 10-year budget projections spreadsheet when it can be downloaded.
# ---------------------------------------------------------------------------------------------------------------
CBO_YEARS = list(range(2025, 2037))
CBO = {
    "rev_individual": [2656, 2751, 2947, 3044, 3193, 3339, 3461, 3594, 3744, 3903, 4072, 4249],
    "rev_payroll":    [1748, 1826, 1897, 1970, 2048, 2132, 2216, 2302, 2389, 2478, 2570, 2666],
    "rev_corporate":  [452, 404, 419, 433, 452, 477, 493, 510, 526, 539, 552, 576],
    "rev_customs":    [195, 418, 421, 424, 417, 412, 405, 389, 382, 382, 390, 402],
    "rev_other":      [183, 197, 201, 201, 209, 235, 293, 334, 351, 368, 388, 408],
    "rev_total":      [5235, 5596, 5885, 6071, 6320, 6595, 6869, 7130, 7391, 7669, 7972, 8301],
    "mandatory":      [4168, 4529, 4783, 5005, 5067, 5375, 5582, 5835, 6277, 6437, 6545, 7028],
    "discretionary":  [1872, 1880, 1882, 1929, 1948, 1989, 2024, 2063, 2111, 2147, 2187, 2244],
    "interest":       [970, 1039, 1108, 1218, 1324, 1432, 1548, 1670, 1784, 1904, 2019, 2144],
    "outlays":        [7010, 7449, 7772, 8151, 8340, 8796, 9155, 9569, 10172, 10487, 10751, 11416],
    "deficit":        [-1775, -1853, -1887, -2080, -2020, -2201, -2286, -2439, -2781, -2819, -2779, -3115],
    "debt_public":    [30172, 32095, 34005, 36093, 38103, 40280, 42528, 44922, 47644, 50394, 53103, 56152],
    "gdp":            [30362, 31902, 33315, 34666, 36010, 37391, 38813, 40277, 41796, 43373, 45012, 46712],
    "rate":           [3.4, 3.4, 3.4, 3.5, 3.6, 3.7, 3.8, 3.9, 3.9, 3.9, 3.9, 3.9],   # average interest rate on debt held by the public, %
}
# Program detail CBO gives (years 2025, 2026, 2027, 2036).
CBO_PROGRAMS = {
    "socsec":     {2025: 1575, 2026: 1666, 2027: 1769, 2036: 2747},
    "medicare":   {2025: 988,  2026: 1063, 2027: 1140, 2036: 1970},
    "health":     {2025: 832,  2026: 845,  2027: 845,  2036: 1145},   # Medicaid, CHIP and marketplace subsidies
    "othermand":  {2025: 773,  2026: 955,  2027: 1029, 2036: 1166},
    "defense":    {2025: 893,  2026: 885,  2027: 901,  2036: 1100},
    "nondefense": {2025: 980,  2026: 996,  2027: 981,  2036: 1144},
}

# Actual debt held by the public at the end of fiscal year 2026 (Treasury, Debt to the Penny, 2026-09-30), and total
# public debt the same day. https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/debt_to_penny
DEBT_2026 = {"public": 32425012546390.57, "total": 40171825101340.31, "date": "2026-09-30"}
# Room under the limit at the latest monthly statement (Treasury, Monthly Statement of the Public Debt, Table II).
DEBT_LIMIT_NOW = {"date": "2026-11-30", "limit_mil": 41103995.660231, "subject_mil": 40704497.6723277, "room_mil": 399497.987903267}

# State lotteries (for the lottery note and the hypothetical national lottery lever). U.S. Census Bureau, "Sales of
# Lottery Tickets Nearly Doubled and Prizes More Than Doubled From 2008 to 2024" (April 2026), from the Annual Survey of
# State Government Finances: fiscal 2024 ticket sales $104.7B, prizes $70.2B, net lottery revenue $34.5B, 45 states.
# https://www.census.gov/library/stories/2026/04/state-lottery-ticket-sales-soar.html
LOTTERY = {"year": 2024, "sales": 104.7, "prizes": 70.2, "net": 34.5, "states": 45, "net_2008": 20.6,
           "url": "https://www.census.gov/library/stories/2026/04/state-lottery-ticket-sales-soar.html"}

# Taxes on high earners and corporations, for the "Taxes on the highest earners" levers in Your Budget. CBO, Options for
# Reducing the Deficit: 2027 to 2036 (December 2026), estimates by the Joint Committee on Taxation. Each option CBO scored
# is a 2-percentage-point change taking effect January 2027; "ten_year" is its 2027-2036 revenue gain in billions and
# "first_year" its 2027 gain. The sandbox scales each one in a straight line per point (so 1 point = half the estimate)
# and spreads the ten-year total over the years in line with the revenue source named in "base". Big changes are rougher:
# people change how and when they take income when rates move a lot, and CBO's estimates are for 2 points only.
TAX_OPTIONS = [
    {"key": "top_rate", "base": "individual", "label": "Top two income tax brackets (35% and 37%)", "unit": "points",
     "min": -5, "max": 10, "scored": 2, "ten_year": 353.3, "first_year": 24.5,
     "about": "The rates on the highest slices of income, about $250,000 and up for single filers.",
     "url": "https://www.cbo.gov/budget-options/62984",
     "who": "The highest earners", "now": 37, "rate_name": "top income tax rate",
     "up": "Takes more from each extra dollar earned above about $250,000. Lowering it is a tax cut for the same people."},
    {"key": "surtax", "base": "individual", "label": "Surtax on income over $300,000 ($600,000 for couples)", "unit": "points",
     "min": 0, "max": 10, "scored": 2, "ten_year": 455.4, "first_year": None,
     "about": "An extra tax on adjusted gross income above the threshold, on top of regular rates.",
     "url": "https://www.cbo.gov/budget-options/62985",
     "who": "People with income over $300,000 ($600,000 for couples)", "now": 0, "rate_name": "surtax",
     "up": "Only income above the line is taxed: a single person with $400,000 of income would pay it on $100,000."},
    {"key": "capgains", "base": "individual", "label": "Capital gains and dividends (top rate 20%)", "unit": "points",
     "min": -5, "max": 10, "scored": 2, "ten_year": 129.0, "first_year": 2.6,
     "about": "Tax on profits from selling stock and other investments held over a year, and on most dividends. Most of it is paid by high earners.",
     "url": "https://www.cbo.gov/budget-options/62992",
     "who": "Investors with large capital gains and dividends", "now": 20, "rate_name": "top capital gains rate",
     "up": "Investors keep less when they sell at a profit. Some would hold on to investments longer to put off the tax, which is why each point brings in less than you might expect."},
    {"key": "corp_rate", "base": "corporate", "label": "Corporate income tax rate (now 21%)", "unit": "points",
     "min": -6, "max": 7, "scored": 2, "ten_year": 309.8, "first_year": 18.1,
     "about": "The rate on corporate profits. Economists generally find it falls mostly on shareholders, and partly on workers.",
     "url": "https://www.cbo.gov/budget-options/62998",
     "who": "Corporations and their shareholders", "now": 21, "rate_name": "corporate tax rate",
     "up": "Companies keep less profit, which can mean lower dividends or stock prices, and partly lower wages. Lowering it does the opposite."},
]
TAX_OPTIONS_REPORT = {"title": "CBO, Options for Reducing the Deficit: 2027 to 2036 (December 2026)",
                      "url": "https://www.cbo.gov/system/files/2026-12/62259-budget-options.pdf"}

# Plain words for "What your plan would do" in Your Budget: what each spending category pays for, and who pays each
# revenue source. Written for this site from the category names above (OMB budget functions); no figures.
PAYS = {
    "defense": "troops' pay, weapons, bases and military operations",
    "socsec": "monthly retirement, survivor and disability checks",
    "medicare": "health insurance for people 65 and older and some people with disabilities",
    "health": "Medicaid, ACA marketplace subsidies and public health agencies like the CDC and NIH",
    "income": "food aid (SNAP), unemployment benefits, housing aid, refundable tax credits and federal retirees' pensions",
    "veterans": "veterans' disability pay, pensions, VA health care and GI Bill benefits",
    "education": "aid to schools, Pell Grants, student loans and job training",
    "transport": "highways, air traffic control, transit and rail",
    "justice": "federal courts, the FBI, federal prisons and border and immigration enforcement",
    "intl": "embassies, diplomacy and foreign aid",
    "environment": "national parks, public lands, water projects and pollution control",
    "science": "NASA, the National Science Foundation and other research",
    "community": "disaster relief (FEMA) and local development grants",
    "agriculture": "farm subsidies, crop insurance and farm research",
    "govt": "the IRS, Congress, the White House and other central offices",
    "energy": "energy research, nuclear cleanup and federal power programs",
    "commerce": "deposit insurance, the Postal Service and small business loans",
}
REV_WHO = {  # key: [who, what they'd pay, a note or ""]
    "individual": ["People", "in income taxes", ""],
    "payroll": ["Workers and employers", "in payroll taxes", ""],
    "corporate": ["Corporations", "in corporate income taxes", ""],
    "customs": ["Importers", "in tariffs", "Importers often pass tariffs on to shoppers in higher prices."],
    "excise": ["Buyers of gas, alcohol, tobacco and airline tickets", "in excise taxes", ""],
    "estate": ["Large estates", "in estate and gift taxes", ""],
    "misc": ["Fees, fines and Federal Reserve earnings", "", ""],
}

# The "i" notes on each Your Budget slider: what cutting a program would mean in practice, and what raising or
# lowering each revenue source means. Written for this site in general terms; no figures (the page adds the dollars).
CUT = {
    "defense": "Fewer troops, ships, aircraft or weapons programs, less training and maintenance, or closed bases.",
    "socsec": "Smaller monthly checks for current or future retirees, survivors and people with disabilities, or a later retirement age. Many retirees get most of their income from Social Security.",
    "medicare": "Lower payments to doctors, hospitals and drug companies, higher premiums or copays for people on Medicare, or a later age to qualify. Doctors paid less may take fewer Medicare patients.",
    "health": "Mostly Medicaid, which covers low-income families, people with disabilities and most nursing home care, and ACA marketplace subsidies, so fewer people would have health insurance. Also less medical research and disease control.",
    "income": "Smaller or fewer benefits for food aid, unemployment, housing and refundable tax credits, which mostly go to low-income families, or lower pensions for federal retirees.",
    "veterans": "Lower disability pay or pensions, longer waits or fewer services at VA hospitals and clinics, or smaller GI Bill benefits.",
    "education": "Less federal money for schools serving low-income students and students with disabilities, smaller Pell Grants and fewer job training programs. Most school money comes from states and towns, not Washington.",
    "transport": "Fewer highway and bridge repairs, less money for transit and rail, and slower upgrades to air traffic control.",
    "justice": "Fewer federal agents, prosecutors and judges, and less border and immigration enforcement.",
    "intl": "Less foreign aid, including health and food programs abroad, and fewer diplomats and embassies.",
    "environment": "Less upkeep of national parks and public lands, fewer water and flood control projects, and less pollution cleanup and enforcement.",
    "science": "Fewer NASA missions and fewer research grants to universities and labs.",
    "community": "Less disaster relief after hurricanes, floods and fires, and fewer local development grants.",
    "agriculture": "Smaller farm subsidies and less crop insurance support, which can matter a lot to farms in a bad year, and less farm research.",
    "govt": "A smaller IRS, which may collect less of the tax that's owed, and leaner central offices.",
    "energy": "Less energy research and slower cleanup of old nuclear weapons sites.",
    "commerce": "Less for the Postal Service and small business loans. This category swings a lot from year to year because of deposit insurance.",
}
REV_INFO = {  # key: [what it is, if you raise it, if you lower it]
    "individual": ["Tax on wages, salaries, investment income and many small businesses' profits. It's the government's biggest source of money.",
                   "Higher rates or fewer deductions and credits, so most households would pay more.", "A tax cut for most households."],
    "payroll": ["Taxes on wages that pay for Social Security and Medicare, split between workers and employers.",
                "More taken from each paycheck, or taxing wages above the cap that applies today.", "Bigger paychecks, but less money for Social Security and Medicare."],
    "corporate": ["Tax on corporate profits.", "Companies keep less profit, which can mean lower dividends or stock prices, and partly lower wages.", "Companies keep more profit."],
    "customs": ["Taxes on imported goods, paid by the importer.", "Higher prices on imported goods and on things made from them, and other countries may answer with tariffs of their own.", "Cheaper imports."],
    "excise": ["Taxes on specific things: gas, alcohol, tobacco, airline tickets and a few others.", "Higher prices on those things.", "Lower prices on those things."],
    "estate": ["Tax on very large estates when someone dies, and on very large gifts. Only a small share of estates pay it.", "Bigger estates pay more, or the tax starts at a smaller estate.", "Heirs to large estates keep more."],
    "misc": ["Federal Reserve earnings, fees and fines.", "Higher fees and fines.", "Lower fees and fines."],
}

# ---------------------------------------------------------------------------------------------------------------
# The debt limit. 1940-2004: OMB Historical Tables, Table 7.3 "Statutory Limits on Federal Debt: 1940-Current"
# (FY2006 Budget, U.S. Government Printing Office, https://www.govinfo.gov/content/pkg/BUDGET-2006-TAB/html/BUDGET-2006-TAB-9-3.htm).
# 2006 on: the limit set by each law, checked against Treasury's Monthly Statement of the Public Debt
# (data/raw/budget/mspd_statutory_debt_limit.csv). Limits in billions of dollars; None = suspended (no dollar limit).
# Where a law set staged or temporary limits, "limit" is the one in force right after it passed and the note says
# what came next. "why" is the context: what was happening and what the law was part of. Raising the limit lets the
# Treasury pay for spending and tax laws Congress already passed; it doesn't approve new spending by itself.
# ---------------------------------------------------------------------------------------------------------------
DEBT_LIMIT = [
    # date, limit ($B), law, kind, why
    ("1917-09-24", None, "Second Liberty Bond Act", "origin", "World War I. Congress lets the Treasury issue bonds up to set amounts without approving each issue: the start of the debt limit."),
    ("1939-07-20", 45, "Public Debt Act of 1939", "origin", "Congress replaces the separate limits on bonds and bills with one overall limit, much like today's."),
    ("1940-06-25", 49, "54 Stat. 526", "raise", "Rearmament before World War II: adds $4 billion of National Defense Series bonds."),
    ("1941-02-19", 65, "55 Stat. 7", "raise", "World War II buildup, before Pearl Harbor."),
    ("1942-03-28", 125, "56 Stat. 189", "raise", "World War II."),
    ("1943-04-11", 210, "57 Stat. 63", "raise", "World War II."),
    ("1944-06-09", 260, "58 Stat. 272", "raise", "World War II."),
    ("1945-04-03", 300, "59 Stat. 47", "raise", "World War II's last year; the limit now also covers debt the government guarantees."),
    ("1946-06-26", 275, "60 Stat. 316", "cut", "After the war: the limit is lowered to $275 billion."),
    ("1954-08-28", 281, "68 Stat. 895", "temporary", "Temporary $6 billion increase after the Korean War."),
    ("1955-06-30", 281, "69 Stat. 241", "extend", "Keeps the 1954 temporary increase another year."),
    ("1956-07-09", 278, "70 Stat. 519", "temporary", "Smaller temporary increase; back to $275 billion in July 1957."),
    ("1958-02-26", 280, "72 Stat. 27", "temporary", "Recession of 1957-58: temporary $5 billion increase."),
    ("1958-09-02", 288, "72 Stat. 1758", "raise", "Permanent limit set at $283 billion, plus the temporary $5 billion."),
    ("1959-06-30", 295, "73 Stat. 156", "raise", "Permanent limit $285 billion plus a temporary $10 billion."),
    ("1960-06-30", 293, "74 Stat. 290", "temporary", "Temporary increase for another year."),
    ("1961-06-30", 298, "75 Stat. 148", "temporary", "Temporary increase for another year."),
    ("1962-03-13", 300, "76 Stat. 23", "temporary", "Another $2 billion temporary increase."),
    ("1962-07-01", 308, "76 Stat. 124", "temporary", "Staged temporary limits ($308B, then $305B, then $300B) through mid-1963."),
    ("1963-05-29", 307, "77 Stat. 90", "temporary", "Staged temporary limits through August 1963."),
    ("1963-08-27", 309, "77 Stat. 131", "temporary", "Temporary limit for three months."),
    ("1963-11-26", 315, "77 Stat. 342", "temporary", "Temporary limit until mid-1964."),
    ("1964-06-29", 324, "78 Stat. 225", "temporary", "Temporary increase for a year."),
    ("1965-06-24", 328, "79 Stat. 172", "temporary", "Temporary increase for a year."),
    ("1966-06-24", 330, "80 Stat. 221", "temporary", "Vietnam War buildup."),
    ("1967-03-02", 336, "81 Stat. 4", "temporary", "Vietnam War."),
    ("1967-06-30", 358, "81 Stat. 99", "raise", "Vietnam War and Great Society programs; the limit is redefined and rises $7 billion each July."),
    ("1969-04-07", 365, "83 Stat. 7", "raise", "Permanent limit $365 billion plus a temporary $12 billion."),
    ("1970-06-30", 380, "84 Stat. 368", "raise", "Recession of 1969-70: permanent limit $380 billion plus a temporary $15 billion."),
    ("1971-03-17", 400, "85 Stat. 5", "raise", "Permanent limit $400 billion plus a temporary $30 billion."),
    ("1972-03-15", 450, "86 Stat. 63", "temporary", "Temporary $20 billion more."),
    ("1972-07-01", 450, "86 Stat. 406", "extend", "Extends the temporary limit to October."),
    ("1972-10-27", 465, "86 Stat. 1324", "temporary", "Temporary increase to mid-1973."),
    ("1973-07-01", 465, "86 Stat. 1324", "extend", "Extends the temporary limit to November."),
    ("1973-12-03", 475.7, "87 Stat. 691", "temporary", "Oil crisis and recession begin."),
    ("1974-06-30", 495, "88 Stat. 285", "temporary", "Recession of 1973-75."),
    ("1975-02-19", 577, "89 Stat. 5", "temporary", "Recession of 1973-75."),
    ("1975-06-30", 577, "89 Stat. 246", "extend", "Extends the temporary limit."),
    ("1975-11-14", 595, "89 Stat. 693", "temporary", "Temporary increase."),
    ("1976-03-15", 627, "90 Stat. 217", "temporary", "Temporary increase."),
    ("1976-06-30", 636, "90 Stat. 793", "temporary", "Staged temporary limits up to $700 billion through September 1977."),
    ("1977-10-04", 752, "91 Stat. 1090", "temporary", "Temporary increase."),
    ("1978-03-27", 752, "92 Stat. 185", "extend", "Extends the temporary limit."),
    ("1978-08-03", 798, "92 Stat. 419", "temporary", "Temporary increase."),
    ("1979-04-02", 830, "93 Stat. 8", "temporary", "Temporary increase."),
    ("1979-09-29", 879, "93 Stat. 589", "temporary", "Temporary increase. The same year the House adopts the Gephardt Rule, which raises the limit automatically when a budget passes."),
    ("1980-05-30", 879, "94 Stat. 421", "extend", "Short extension."),
    ("1980-06-06", 879, "94 Stat. 439", "extend", "Short extension."),
    ("1980-06-28", 925, "94 Stat. 598", "temporary", "Recession of 1980."),
    ("1980-12-19", 935.1, "94 Stat. 3261", "temporary", "Temporary increase."),
    ("1981-02-07", 985, "95 Stat. 4", "temporary", "Temporary increase."),
    ("1981-09-30", 999.8, "95 Stat. 955", "temporary", "One-day increase."),
    ("1981-09-30", 1079.8, "95 Stat. 956", "temporary", "The limit passes $1 trillion. 1981 tax cuts and defense buildup."),
    ("1982-06-28", 1143.1, "96 Stat. 130", "temporary", "Recession of 1981-82."),
    ("1982-09-30", 1290.2, "96 Stat. 1156", "temporary", "Recession of 1981-82."),
    ("1983-05-26", 1389, "97 Stat. 196", "raise", "Permanent and temporary limits merged into one."),
    ("1983-11-21", 1490, "97 Stat. 1012", "raise", "Deficits near 6% of GDP."),
    ("1984-05-25", 1520, "98 Stat. 217", "raise", ""),
    ("1984-07-06", 1573, "98 Stat. 313", "raise", ""),
    ("1984-10-13", 1823.8, "98 Stat. 2206", "raise", ""),
    ("1985-11-14", 1903.8, "99 Stat. 814", "temporary", "Short-term increase during the fight over Gramm-Rudman-Hollings."),
    ("1985-12-12", 2078.7, "99 Stat. 1037", "raise", "Passed with the Gramm-Rudman-Hollings Act, which set deficit targets and automatic cuts."),
    ("1986-08-21", 2111, "100 Stat. 818", "raise", ""),
    ("1986-10-21", 2300, "100 Stat. 1874", "temporary", ""),
    ("1987-05-15", 2320, "101 Stat. 308", "temporary", ""),
    ("1987-07-30", 2320, "101 Stat. 542", "extend", ""),
    ("1987-08-10", 2352, "101 Stat. 550", "temporary", ""),
    ("1987-09-29", 2800, "101 Stat. 754", "raise", "Passed with the revised Gramm-Rudman-Hollings deficit targets."),
    ("1989-08-07", 2870, "103 Stat. 182", "temporary", "Savings and loan crisis."),
    ("1989-11-08", 3122.7, "103 Stat. 830", "raise", "Savings and loan crisis."),
    ("1990-08-09", 3195, "104 Stat. 403", "temporary", "A string of short extensions during the 1990 budget summit."),
    ("1990-10-02", 3195, "104 Stat. 878", "extend", ""),
    ("1990-10-09", 3195, "104 Stat. 894", "extend", ""),
    ("1990-10-19", 3195, "104 Stat. 1030", "extend", ""),
    ("1990-10-25", 3195, "104 Stat. 1075", "extend", ""),
    ("1990-10-28", 3230, "104 Stat. 1086", "temporary", ""),
    ("1990-11-05", 4145, "104 Stat. 1388-560", "raise", "Part of the Omnibus Budget Reconciliation Act of 1990: tax increases, spending caps and pay-as-you-go rules."),
    ("1993-04-06", 4370, "107 Stat. 42", "temporary", ""),
    ("1993-08-10", 4900, "107 Stat. 312", "raise", "Part of the Omnibus Budget Reconciliation Act of 1993 (tax increases and spending cuts)."),
    ("1996-02-08", 4900, "110 Stat. 55", "exempt", "Government shutdown fight: lets the Treasury pay March Social Security benefits outside the limit."),
    ("1996-03-12", 4900, "110 Stat. 825", "exempt", "More temporary exemptions for Social Security benefits and trust fund investments."),
    ("1996-03-29", 5500, "110 Stat. 875", "raise", "Ends the 1995-96 standoff; passed with the line-item veto."),
    ("1997-08-05", 5950, "111 Stat. 648", "raise", "Part of the Balanced Budget Act of 1997. Surpluses follow from 1998 to 2001, and the limit doesn't change for five years."),
    ("2002-06-28", 6400, "116 Stat. 734", "raise", "Recession, the 2001 tax cuts and post-9/11 spending end the surpluses."),
    ("2003-05-27", 7384, "117 Stat. 710", "raise", "Iraq War and the 2003 tax cuts; the largest increase to that date."),
    ("2004-11-19", 8184, "118 Stat. 2337", "raise", "Wars in Iraq and Afghanistan; Medicare drug benefit."),
    ("2006-03-20", 8965, "Public Law 109-182", "raise", "Wars in Iraq and Afghanistan; Hurricane Katrina."),
    ("2007-09-29", 9815, "Public Law 110-91", "raise", ""),
    ("2008-07-30", 10615, "Housing and Economic Recovery Act (Public Law 110-289)", "raise", "Mortgage crisis: rescue of Fannie Mae and Freddie Mac."),
    ("2008-10-03", 11315, "Emergency Economic Stabilization Act (Public Law 110-343)", "raise", "Financial crisis: the bank rescue fund (TARP)."),
    ("2009-02-17", 12104, "American Recovery and Reinvestment Act (Public Law 111-5)", "raise", "Great Recession: the $787 billion stimulus."),
    ("2009-12-28", 12394, "Public Law 111-123", "raise", "Short-term increase."),
    ("2010-02-12", 14294, "Public Law 111-139", "raise", "Passed with the Statutory Pay-As-You-Go Act."),
    ("2011-08-02", 14694, "Budget Control Act of 2011 (Public Law 112-25)", "raise", "Ends the 2011 standoff two days before the Treasury ran out of room: spending caps and automatic cuts (the sequester). Raised in three steps, to $16,394 billion by January 2012. S&P downgraded U.S. debt three days later."),
    ("2013-02-04", None, "No Budget, No Pay Act (Public Law 113-3)", "suspend", "First suspension instead of a dollar amount: the limit is set aside until May 19, 2013, then reset to $16,699 billion to cover what was borrowed."),
    ("2013-10-17", None, "Continuing Appropriations Act, 2014 (Public Law 113-46)", "suspend", "Ends the 16-day government shutdown; suspends the limit to February 2014."),
    ("2014-02-15", None, "Temporary Debt Limit Extension Act (Public Law 113-83)", "suspend", "Suspended to March 2015, then reset to $18,113 billion."),
    ("2015-11-02", None, "Bipartisan Budget Act of 2015 (Public Law 114-74)", "suspend", "Suspended to March 2017 (reset to $19,809 billion) with a two-year budget deal raising spending caps."),
    ("2017-09-08", None, "Public Law 115-56", "suspend", "Passed with Hurricane Harvey disaster aid; suspended to December 2017 (reset to $20,456 billion)."),
    ("2018-02-09", None, "Bipartisan Budget Act of 2018 (Public Law 115-123)", "suspend", "Suspended to March 2019 (reset to $21,988 billion) with higher defense and nondefense caps."),
    ("2019-08-02", None, "Bipartisan Budget Act of 2019 (Public Law 116-37)", "suspend", "Suspended to July 2021. COVID-19 relief laws passed in 2020-21 while it was suspended; reset to $28,401 billion on August 1, 2021."),
    ("2021-10-14", 28881, "Public Law 117-50", "raise", "Short-term $480 billion increase."),
    ("2021-12-16", 31381, "Public Law 117-73", "raise", "$2.5 trillion increase."),
    ("2023-06-03", None, "Fiscal Responsibility Act of 2023 (Public Law 118-5)", "suspend", "Ends the 2023 standoff: suspended to January 1, 2025 with caps on discretionary spending; reset to $36,104 billion on January 2, 2025."),
    ("2025-07-04", 41104, "Public Law 119-21 (the 2025 reconciliation act, called the One Big Beautiful Bill Act)", "raise", "Largest dollar increase ever, $5 trillion, in the law that made the 2017 tax cuts permanent and cut Medicaid and food aid spending."),
]

# ---------------------------------------------------------------------------------------------------------------
# Typical party settings for the balance-the-budget mode. Directions come from each party's 2024 platform (quoted);
# the sizes are illustrative, rough settings chosen by this site, not scored plans. Both use the same sliders and the
# same math, and the page draws no conclusion about which is better.
# Platforms: American Presidency Project, UC Santa Barbara.
#   https://www.presidency.ucsb.edu/documents/2024-republican-party-platform
#   https://www.presidency.ucsb.edu/documents/2024-democratic-party-platform
# Levers: spending functions and revenue sources, % change from the CBO baseline each year.
# ---------------------------------------------------------------------------------------------------------------
PARTY_URL = {"R": "https://www.presidency.ucsb.edu/documents/2024-republican-party-platform",
             "D": "https://www.presidency.ucsb.edu/documents/2024-democratic-party-platform"}
PARTIES = {
    "R": {"name": "Typical Republican priorities", "short": "Republican",
          "summary": "Keep taxes low, build up the military, use tariffs, protect Social Security and Medicare, and cut other spending.",
          "spend": {"defense": 5, "education": -15, "intl": -10, "environment": -10, "energy": -10, "community": -10, "health": -5, "income": -5},
          "rev": {"customs": 25, "individual": -2},
          "why": [
              ("Military +5%", "\"We will build a Military bigger, better, and stronger than ever before.\""),
              ("Social Security and Medicare unchanged", "\"...will not cut one penny from Medicare or Social Security.\""),
              ("Education −15%", "\"We are going to close the Department of Education in Washington, D.C. and send it back to the States.\""),
              ("Other programs −5 to −10%", "Pledges \"reining in wasteful spending\"; party budgets have traditionally aimed cuts at foreign aid, energy and environment programs and Medicaid growth."),
              ("Tariffs +25%", "\"Republicans will support baseline Tariffs on Foreign-made goods.\""),
              ("Income taxes −2%", "\"...make permanent the provisions of the Trump Tax Cuts and Jobs Act\" (already in the baseline since 2025) and \"eliminate Taxes on Tips.\""),
          ]},
    "D": {"name": "Typical Democratic priorities", "short": "Democratic",
          "summary": "Raise taxes on the wealthiest and corporations, protect and expand Social Security, Medicare and health coverage, and invest in education and family programs.",
          "spend": {"health": 5, "income": 5, "education": 15, "transport": 5, "environment": 5, "community": 5},
          "rev": {"corporate": 25, "individual": 4, "customs": -40},
          "why": [
              ("Social Security and Medicare unchanged", "\"We reject any effort to privatize Social Security or to cut any of the benefits...\"; Medicare drug price negotiation savings stay in the baseline."),
              ("Health +5%", "Premium tax credits: \"will fight to make them permanent.\""),
              ("Income security +5%", "\"We'll keep pushing to restore the expanded Child Tax Credit and Earned Income Tax Credit.\""),
              ("Education +15%, infrastructure +5%", "\"...make trade school and community college free for every American\"; \"rebuilding our roads, bridges, ports...\""),
              ("Corporate taxes +25%", "Corporate rate: \"raise that rate back to 28 percent.\""),
              ("Individual income taxes +4%", "\"...make billionaires pay a minimum income tax rate of 25 percent, raising $500 billion in 10 years.\""),
              ("Tariffs −40%", "Opposes \"extreme import tariffs that will make life more expensive for folks nationwide.\""),
          ]},
}
