"""One page per Congress: congress/<n>.html (served at /congress/<n>), written by data/build_hill.py.

Each page is plain HTML with its facts in the text itself (no script needed), so search engines can read and list it:
seats by party, who ran each chamber, the president, Speakers and Senate leaders, landmark laws, and every member by state.
Members come from Voteview's member file (data/raw/congress/members.csv) for the 1st-119th Congresses, and from
data/congress_2026.py for the newly elected 120th.
"""
import os, csv, collections, html, json
import seo
from parties import party, nice
import congress_2026 as C26

e = lambda s: html.escape(str(s), quote=True)
ORD = lambda n: f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
FAMCOLOR = {"D": "var(--dem)", "R": "var(--rep)", "F": "#c9a227", "DR": "#2f9e8f", "NR": "#d4803a", "W": "#e0a33a"}
FAMNAME = {"D": "Democrats", "R": "Republicans", "F": "Federalists", "DR": "Democratic-Republicans", "NR": "Adams / anti-Jackson", "W": "Whigs"}
MONTHS = "January February March April May June July August September October November December".split()
NONSTATE = {"USA", "DC", "PR", "GU", "VI", "AS", "MP"}

def date(iso):
    y, m, d = iso.split("-"); return f"{MONTHS[int(m) - 1]} {int(d)}, {y}"

def years(c):
    return f"{c['start'][:4]}–{c['end'][:4]}"

def order(groups, ctl=None):
    """Biggest party first; on a tie, the party that ran the chamber first."""
    return sorted(groups, key=lambda g: (-g["n"], g["g"] != ctl))

def tally(groups, vacant=0, ctl=None):
    """'Democratic 222, Republican 213' from a chamber's party list."""
    rows = order(groups, ctl)
    out = [f"{g['p']} {g['n']}" for g in rows]
    if vacant: out.append(f"{vacant} vacant")
    return ", ".join(out)

def bar(groups, vacant=0, ctl=None):
    total = sum(g["n"] for g in groups) + vacant
    segs = "".join(f'<span class="seg" style="width:{100 * g["n"] / total:.2f}%;background:{FAMCOLOR.get(g["g"], "var(--mix)")}" title="{e(g["p"])} {g["n"]}"></span>'
                   for g in order(groups, ctl))
    return f'<span class="cbar" aria-hidden="true">{segs}</span>'

def ctl_text(fam, label, chamber):
    if fam == "shared": return "Split evenly"
    return label or "No clear majority"

def load_members(raw_dir):
    rows = list(csv.DictReader(open(os.path.join(raw_dir, "members.csv"))))
    by = collections.defaultdict(lambda: collections.defaultdict(lambda: {"S": [], "H": []}))
    for r in rows:
        if r["state"] in NONSTATE or len(r["state"]) != 2: continue
        by[int(r["congress"])][r["state"]][r["chamber"]].append(r)
    return by

def member_html(r, chamber):
    name, fam = party(int(r["party"]))
    occ = int(r["occupancy"]) if r["occupancy"] else 0
    d = int(r["district"])
    where = "" if chamber == "S" else (" at large" if d in (0, 98, 99) else f" {d}")
    later = ' <span class="later">took office later</span>' if occ >= 2 else ""
    dot = f'<i class="pdot" style="background:{FAMCOLOR.get(fam, "var(--mix)")}"></i>'
    return f'<li>{dot}{e(nice(r["name"]))} <span class="cpp">{e(name)}{"" if chamber == "S" else "," + where}</span>{later}</li>'

def members_section(n, state_names, members):
    st_rows = []
    if n in members:
        for st in sorted(members[n], key=lambda s: state_names.get(s, s)):
            m = members[n][st]
            sen = sorted(m["S"], key=lambda r: (int(r["occupancy"] or 0), int(r["icpsr"])))
            hou = sorted(m["H"], key=lambda r: (int(r["district"]), int(r["occupancy"] or 0), int(r["icpsr"])))
            st_rows.append((st, [member_html(r, "S") for r in sen], [member_html(r, "H") for r in hou]))
    elif n == 120:
        fam = {"D": ("Democratic", "D"), "R": ("Republican", "R"), "I": ("Independent", "O")}
        houses = collections.defaultdict(list)
        for k, (nm, p) in C26.HOUSE_120_DISTRICTS.items():
            st, d = k.split("-"); houses[st].append((0 if d == "AL" else int(d), nm, p))
        for st in sorted(C26.SENATE_120, key=lambda s: state_names.get(s, s)):
            sen = [f'<li><i class="pdot" style="background:{FAMCOLOR.get(fam[p][1], "var(--mix)")}"></i>{e(nm)} <span class="cpp">{fam[p][0]}, {e(status)}</span></li>'
                   for nm, p, status in C26.SENATE_120[st]]
            hou = [f'<li><i class="pdot" style="background:{FAMCOLOR.get(fam[p][1], "var(--mix)")}"></i>{e(nm)} <span class="cpp">{fam[p][0]}, {"at large" if d == 0 else d}</span></li>'
                   for d, nm, p in sorted(houses[st])]
            st_rows.append((st, sen, hou))
    if not st_rows: return ""
    lede = ("Senators and representatives elected in November 2026, by state, as called by news organizations; not yet certified."
            if n == 120 else "Everyone who served in this Congress, by state. Members marked \"took office later\" filled a seat after the Congress began.")
    body = "".join(f'<div class="cstate" id="{st.lower()}"><h3>{e(state_names.get(st, st))}</h3>'
                   + (f'<div class="cch"><b>Senate</b><ul>{"".join(s)}</ul></div>' if s else "")
                   + (f'<div class="cch"><b>House</b><ul>{"".join(h)}</ul></div>' if h else "") + "</div>"
                   for st, s, h in st_rows)
    return f"""  <section id="members" class="block">
    <h2>{"Members-elect" if n == 120 else "Members"} by state</h2>
    <p class="lede">{lede}</p>
    <div class="cstates">{body}</div>
  </section>
"""

def build(root, raw_dir, congresses, laws, state_names, head, foot, pslug):
    os.makedirs(os.path.join(root, "congress"), exist_ok=True)
    members = load_members(raw_dir)
    laws_by = collections.defaultdict(list)
    for l in laws:
        if l.get("congress"): laws_by[int(l["congress"])].append(l)
    nums = [c["n"] for c in congresses]
    written = []
    for i, c in enumerate(congresses):
        n = c["n"]; elect = c.get("elect")
        hs, ss = sum(g["n"] for g in c["house"]), sum(g["n"] for g in c["senate"]) + c.get("senate_vacant", 0)
        pres = c["presidents"]
        pres_names = ", then ".join(p["name"] for p in pres)
        spk = ", then ".join(s["name"] for s in c["speakers"]); ldr = ", then ".join(s["name"] for s in c["leaders"])
        hctl = ctl_text(c["house_ctl"], c["house_label"], "House"); sctl = ctl_text(c["senate_ctl"], c["senate_label"], "Senate")
        gov = {"unified": f"Unified government: {FAMNAME.get(c['gov_fam'], 'one party')} held the White House, House and Senate",
               "divided": "Divided government: no one party held the White House, House and Senate", "none": ""}[c["gov"]]
        lw = sorted(laws_by.get(n, []), key=lambda l: l["date"])

        if elect:
            title = f"The {ORD(n)} Congress ({years(c)}): who won the House and Senate | Yeas and Nays"
            lead = (f"The {ORD(n)} Congress was elected on November 3, {int(c['start'][:4]) - 1}, and is sworn in on {date(c['start'])}. "
                    f"House: {tally(c['house'], 0, c['house_ctl'])}. Senate: {tally(c['senate'], c.get('senate_vacant', 0), c['senate_ctl'])}.")
        else:
            title = f"The {ORD(n)} Congress ({years(c)}): seats, leaders and members | Yeas and Nays"
            lead = (f"The {ORD(n)} Congress met from {date(c['start'])} to {date(c['end'])}"
                    + (f", with {pres_names} as president" if pres_names else "") + ". "
                    f"House: {tally(c['house'], 0, c['house_ctl'])}. Senate: {tally(c['senate'], c.get('senate_vacant', 0), c['senate_ctl'])}.")
        desc = lead + (f" Speaker: {spk}." if spk else "") + (" Every member by state" + (" and the landmark laws it passed." if lw else "."))
        path = f"/congress/{n}"
        jsonld = [{"@context": "https://schema.org", "@type": "WebPage", "name": title.split(" | ")[0], "url": seo.url(path), "description": desc,
                   "about": {"@type": "GovernmentOrganization", "name": f"{ORD(n)} United States Congress"}},
                  seo.breadcrumbs(("Yeas and Nays", "/"), ("The Hill", "/hill"), (f"{ORD(n)} Congress", path))]
        t = [head(title, desc, "../", current="hill", path=path, image="/assets/og/hill.jpg", jsonld=jsonld)]
        chips = [f'<span class="chip">House: {e(hctl)}</span>', f'<span class="chip">Senate: {e(sctl)}</span>']
        if gov: chips.append(f'<span class="chip">{e(gov.split(":")[0])}</span>')
        t.append(f"""  <nav class="crumbs"><a href="../hill.html">The Hill</a> / {ORD(n)} Congress</nav>
  <section class="hero" style="grid-template-columns:1fr;padding-bottom:6px">
    <div><div class="eyebrow">United States Congress · {date(c['start'])} to {date(c['end'])}{" · members-elect" if elect else ""}</div>
    <h1>The {ORD(n)} Congress</h1>
    <div class="meta">{"".join(chips)}</div>
    <p class="sum">{e(lead)}{(" " + e(gov) + ".") if gov else ""}</p></div>
  </section>
""")
        pres_links = ", ".join((f'<a href="../presidents/{pslug[p["name"]]}.html">{e(p["name"])}</a>' if p["name"] in pslug else e(p["name"]))
                               + f' ({e(p["party"])})' for p in pres)
        facts = [("House seats", f"{hs}"), ("Senate seats", f"{ss}"),
                 ("House control", hctl), ("Senate control", sctl)]
        t.append('  <div class="cpage-seats">'
                 f'<div class="card"><h3>House of Representatives</h3><p class="cap">{e(tally(c["house"], 0, c["house_ctl"]))}</p>{bar(c["house"], 0, c["house_ctl"])}</div>'
                 f'<div class="card"><h3>Senate</h3><p class="cap">{e(tally(c["senate"], c.get("senate_vacant", 0), c["senate_ctl"]))}</p>{bar(c["senate"], c.get("senate_vacant", 0), c["senate_ctl"])}</div></div>\n')
        t.append('  <div class="cfacts">' + "".join(f"<div><span>{k}</span><b>{e(v)}</b></div>" for k, v in facts)
                 + (f'<div><span>President</span><b>{pres_links}</b></div>' if pres else "")
                 + f'<div><span>Speaker of the House</span><b>{e(spk) if spk else ("Not yet chosen" if elect else "—")}</b></div>'
                 + f'<div><span>Senate majority leader</span><b>{e(ldr) if ldr else ("Not yet chosen" if elect else "No formal leader yet" if n < 63 else "—")}</b></div>'
                 + "</div>\n")
        if c.get("note"):
            t.append(f'  <p class="note">{e(c["note"])}</p>\n')
        if lw:
            items = "".join(f'<details class="item"><summary><span class="t">{e(l["title"])}</span><span class="m">{date(l["date"])}'
                            + (f' · House {e(l["vote"]["house"])}' if (l.get("vote") or {}).get("house") else "")
                            + (f' · Senate {e(l["vote"]["senate"])}' if (l.get("vote") or {}).get("senate") else "") + '</span></summary>'
                            + f'<div class="body"><span>{e(l.get("summary") or "")}</span>' + (f'<span><b>Impact.</b> {e(l["impact"])}</span>' if l.get("impact") else "") + "</div></details>"
                            for l in lw)
            t.append(f"""  <section id="laws" class="block">
    <h2>Landmark laws</h2>
    <p class="lede">Laws and amendments from this Congress that are on the Yeas and Nays timeline.</p>
    <div class="list">{items}</div>
  </section>
""")
        t.append(members_section(n, state_names, members))
        prev_n = nums[i - 1] if i else None; next_n = nums[i + 1] if i + 1 < len(nums) else None
        t.append('  <nav class="cnav" aria-label="Other Congresses">'
                 + (f'<a href="{prev_n}.html">← {ORD(prev_n)} Congress</a>' if prev_n else "<span></span>")
                 + f'<a href="../hill.html#c-{n}">See it on The Hill</a>'
                 + (f'<a href="{next_n}.html">{ORD(next_n)} Congress →</a>' if next_n else "<span></span>") + "</nav>\n")
        t.append(f"""  <section class="block"><div class="method"><b>Sources.</b>
    <p>Seats: party divisions at the start of the Congress, from the Office of the House Historian and the Senate Historical Office. Leaders: the House and Senate historians. Members: {"news organizations' calls of the 2026 races, as listed on The Hill" if elect else "Voteview's member file (Jeffrey B. Lewis, Keith Poole, Howard Rosenthal and others, UCLA)"}. Non-voting delegates are not listed.</p></div></section>
""")
        t.append(foot)
        t.append("</body>\n</html>\n")
        open(os.path.join(root, "congress", f"{n}.html"), "w").write("".join(t))
        written.append(n)
    return written

def link_list(congresses, up=""):
    """Static links to every Congress page, for hill.html (crawlable without running the page's script)."""
    return ('<details class="statelist pagelinks"><summary>A page for each Congress</summary><p>'
            + " ".join(f'<a href="{up}congress/{c["n"]}.html">{ORD(c["n"])} ({years(c)})</a>' for c in reversed(congresses)) + "</p></details>")
