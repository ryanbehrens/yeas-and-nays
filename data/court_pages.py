"""One page per justice (justices/<id>.html) and per landmark ruling (rulings/<id>.html), written by data/build_bench.py.

Plain HTML with the facts in the text, so search engines can read and list each page without running a script.
Everything comes from the same data as The Bench (data/court.py and data/raw/court/).
"""
import os, html
import seo

e = lambda s: html.escape(str(s), quote=True)
MONTHS = "January February March April May June July August September October November December".split()
BUCKET = {"lib": "Liberal-leaning", "con": "Conservative-leaning", "mix": "Mixed"}
BUCKET_COLOR = {"lib": "var(--dem)", "con": "var(--rep)", "mix": "var(--mix)"}
END = {"died": "Died in office", "retired": "Retired", "resigned": "Resigned", "recess appointment-not confirmed": "Recess appointment; not confirmed"}

def date(iso):
    if not iso: return ""
    parts = iso.split("-")
    if len(parts) == 1: return parts[0]
    if len(parts) == 2: return f"{MONTHS[int(parts[1]) - 1]} {parts[0]}"
    y, m, d = parts; return f"{MONTHS[int(m) - 1]} {int(d)}, {y}"

def ptxt(party):
    return "no party" if party == "No party" else party

def plink(name, pslug, up="../"):
    return f'<a href="{up}presidents/{pslug[name]}.html">{e(name)}</a>' if name in pslug else e(name)

def justice_page(p, i, order, rulings, head, foot, pslug, lean_names, today):
    name = p["name"]; st = p["stints"]; rec = p.get("record") or {}
    first, last = st[0], st[-1]
    span = f"{p['first'][:4]} to {'today' if p['current'] else p['last'][:4]}"
    role = "Chief Justice" if all(s["position"] == "chief" for s in st) else ("Associate Justice, then Chief Justice" if p["chief"] else "Associate Justice")
    appointers = []
    for s in st:
        if s["appointed_by"] not in [a for a, _ in appointers]: appointers.append((s["appointed_by"], s["party"]))
    noun = {"Democratic": "a Democrat", "Republican": "a Republican", "Federalist": "a Federalist", "Democratic-Republican": "a Democratic-Republican", "Whig": "a Whig"}
    app_txt = ", and ".join(f"{a}, {noun[pt]}" if pt in noun else f"{a}, who had no party" for a, pt in appointers)
    if len(appointers) > 1 and len({pt for _, pt in appointers}) == 1 and appointers[0][1] in noun:
        app_txt = " and ".join(a for a, _ in appointers) + ", both " + noun[appointers[0][1]][2:] + "s"
    lean = lean_names.get(p["lean"], "Not rated")
    lean_why = {"score": f"average Martin-Quinn voting score {p.get('mq_avg', 0):+.2f}", "history": "historians' assessment", "none": "not rated"}[p["method"]]
    lead = (f"{name} {'has served' if p['current'] else 'served'} on the U.S. Supreme Court {('since ' + p['first'][:4]) if p['current'] else ('from ' + span)}"
            f" as {role}, appointed by {app_txt}.")
    mine = []
    for r in rulings:
        side = "majority" if any(m["n"] == name for m in r["maj"]) else "dissent" if any(m["n"] == name for m in r["dis"]) else None
        if side: mine.append((r, side, r["author"] == name))
    rec_txt = (f" {rec['cases']:,} cases, {rec['dissents']:,} dissents and {rec['opinions_written']:,} opinions written." if rec.get("cases") else "")
    desc = lead + (f" Lean: {lean} ({lean_why})." if p["method"] != "none" else "") + rec_txt + (f" Votes in {len(mine)} landmark rulings." if mine else "")
    title = f"{name}: Supreme Court justice, appointed by {appointers[0][0]} | Yeas and Nays"
    path = f"/justices/{p['id']}"
    person = {"@context": "https://schema.org", "@type": "Person", "name": name, "birthDate": p.get("born"), "url": seo.url(path),
              "jobTitle": role, "worksFor": {"@type": "GovernmentOrganization", "name": "Supreme Court of the United States"}}
    t = [head(title, desc, "../", current="bench", path=path, image="/assets/og/bench.jpg", kind="profile",
              jsonld=[person, seo.breadcrumbs(("Yeas and Nays", "/"), ("The Bench", "/bench"), (name, path))])]
    chips = [f'<span class="chip"><span class="dot" style="background:{first["pvar"]}"></span>Appointed by a {ptxt(first["party"])} president</span>' if first["party"] != "No party"
             else '<span class="chip">Appointed by a president with no party</span>',
             f'<span class="chip">Lean: {e(lean)}</span>']
    if p["current"]: chips.append('<span class="chip">Serving today</span>')
    t.append(f"""  <nav class="crumbs"><a href="../bench.html">The Bench</a> / {e(name)}</nav>
  <section class="hero" style="grid-template-columns:1fr;padding-bottom:6px">
    <div><div class="eyebrow">Supreme Court of the United States · {e(role)} · {span}</div>
    <h1>{e(name)}</h1>
    <div class="meta">{"".join(chips)}</div>
    <p class="sum">{e(lead)}{(" " + e(p["known"])) if p.get("known") else ""}</p></div>
  </section>
""")
    facts = []
    for s in st:
        pos = "Chief Justice" if s["position"] == "chief" else "Associate Justice"
        end = END.get(s["end_reason"]) or ("Became Chief Justice" if s["ended"] and s is not st[-1] else "")
        facts.append((pos, f'{date(s["oath"])} to {date(s["ended"]) if s["ended"] else "today"}' + (f" · {end}" if end else "")))
        facts.append(("Appointed by", None, f'{plink(s["appointed_by"], pslug)} ({e(ptxt(s["party"]))})' + (f' · confirmed {e(s["conf"])}' if s.get("conf") else "")))
    if p.get("born"): facts.append(("Born", date(p["born"])))
    facts.append(("Lean", f"{lean} ({lean_why})" if p["method"] != "none" else lean))
    if rec.get("cases"):
        facts += [("Cases decided", f"{rec['cases']:,} over {rec['terms']} terms"), ("In the majority", f"{round(rec['majority_share'] * 100)}% of the time"),
                  ("Dissents", f"{rec['dissents']:,}"), ("Opinions written", f"{rec['opinions_written']:,}")]
    cells = "".join(f"<div><span>{f[0]}</span><b>{f[2] if len(f) == 3 else e(f[1])}</b></div>" for f in facts)
    t.append(f'  <div class="cfacts">{cells}</div>\n')
    notes = [x for x in (p.get("drift"), p.get("basis")) if x]
    if notes: t.append("".join(f'  <p class="note">{e(x)}</p>\n' for x in notes))
    if mine:
        items = "".join(f'<li><i class="pdot" style="background:{BUCKET_COLOR.get(r["bucket"], "var(--mix)")}"></i><a href="../rulings/{r["id"]}.html">{e(r["title"])}</a> '
                        f'<span class="cpp">{r["date"][:4]}, {e(r["split"])} · {"wrote the opinion" if wrote else "in the majority" if side == "majority" else "dissented"}</span></li>'
                        for r, side, wrote in mine)
        t.append(f"""  <section id="rulings" class="block">
    <h2>Landmark rulings</h2>
    <p class="lede">How {e(name)} voted in the landmark rulings on Yeas and Nays. The dot shows which way the ruling went: blue liberal-leaning, red conservative-leaning, gray mixed.</p>
    <ul class="plain">{items}</ul>
  </section>
""")
    prev_p = order[i - 1] if i else None; next_p = order[i + 1] if i + 1 < len(order) else None
    t.append('  <nav class="cnav" aria-label="Other justices">'
             + (f'<a href="{prev_p["id"]}.html">← {e(prev_p["name"])}</a>' if prev_p else "<span></span>")
             + '<a href="../bench.html#justices">Every justice</a>'
             + (f'<a href="{next_p["id"]}.html">{e(next_p["name"])} →</a>' if next_p else "<span></span>") + "</nav>\n")
    t.append("""  <section class="block"><div class="method"><b>Sources.</b>
    <p>Service, appointments and voting records: the Supreme Court Database (Spaeth, Epstein, Martin, Segal, Ruger &amp; Benesh) and the Federal Judicial Center. Lean since 1937: Martin-Quinn scores, averaged over every term served (below zero liberal, above zero conservative); earlier justices are a labeled historians' assessment or not rated. See <a href="../bench.html#method">how this works</a>.</p></div></section>
""")
    t.append(foot + "</body>\n</html>\n")
    return "".join(t)

def ruling_page(r, i, rulings, head, foot, people_ids):
    yr = r["date"][:4]
    title = f"{r['title']} ({yr}): the ruling, the vote and who decided it | Yeas and Nays"
    author = r["author"]
    desc = f"{r['summary']} Decided {date(r['date'])}, {r['split']}" + (f", opinion by {author.rstrip('.')}." if not author.startswith("Unsigned") else ".") + f" {r['impact']}"
    path = f"/rulings/{r['id']}"
    t = [head(title, desc, "../", current="bench", path=path, image="/assets/og/bench.jpg", kind="article",
              jsonld=[{"@context": "https://schema.org", "@type": "WebPage", "name": title.split(" | ")[0], "description": desc, "url": seo.url(path),
                       "datePublished": r["date"], "about": {"@type": "Thing", "name": r["title"] + (f" ({r['cite']})" if r.get("cite") else "")},
                       "publisher": {"@type": "GovernmentOrganization", "name": "Supreme Court of the United States"}},
                      seo.breadcrumbs(("Yeas and Nays", "/"), ("The Bench", "/bench"), (r["title"], path))])]
    def who(m):
        nm = f'<a href="../justices/{m["id"]}.html">{e(m["n"])}</a>' if m.get("id") in people_ids else e(m["n"])
        return f'<li><i class="pdot" style="background:{m["pvar"]}"></i>{nm}</li>'
    au = next((m for m in r["maj"] if m["n"] == author), None)
    au_html = f'<a href="../justices/{au["id"]}.html">{e(author)}</a>' if au and au.get("id") in people_ids else e(author)
    t.append(f"""  <nav class="crumbs"><a href="../bench.html">The Bench</a> / <a href="../bench.html#rulings">Landmark rulings</a> / {e(r['title'])}</nav>
  <section class="hero" style="grid-template-columns:1fr;padding-bottom:6px">
    <div><div class="eyebrow">Supreme Court ruling · {date(r['date'])}</div>
    <h1>{e(r['title'])}</h1>
    <div class="meta"><span class="chip"><span class="dot" style="background:{BUCKET_COLOR.get(r['bucket'], 'var(--mix)')}"></span>{BUCKET.get(r['bucket'], '')}</span><span class="chip">Vote: {e(r['split'])}</span></div>
    <p class="sum">{e(r['summary'])}</p></div>
  </section>
  <div class="cfacts"><div><span>Decided</span><b>{date(r['date'])}</b></div><div><span>Vote</span><b>{e(r['split'])}</b></div>
    <div><span>Opinion by</span><b>{au_html}</b></div>{f'<div><span>Citation</span><b>' + (f'<a href="{e(r["link"])}" rel="noopener" target="_blank">{e(r["cite"])}</a>' if r.get("link") else e(r["cite"])) + '</b></div>' if r.get('cite') else ''}</div>
  <section class="block"><h2>Why it matters</h2><div class="prose"><p>{e(r['impact'])}</p></div></section>
  <section class="block"><h2>How the justices voted</h2>
    <p class="lede">Dots show the party of the president who appointed each justice.</p>
    <div class="cpage-seats"><div class="card"><h3>Majority ({len(r['maj'])})</h3><ul class="plain">{"".join(who(m) for m in r['maj'])}</ul></div>
    <div class="card"><h3>Dissent ({len(r['dis'])})</h3>{('<ul class="plain">' + "".join(who(m) for m in r['dis']) + '</ul>') if r['dis'] else '<p class="cap">No dissents</p>'}</div></div>
    {f'<p class="note">{e(r["vote_note"])}</p>' if r.get('vote_note') else ''}
  </section>
""")
    prev_r = rulings[i - 1] if i else None; next_r = rulings[i + 1] if i + 1 < len(rulings) else None
    t.append('  <nav class="cnav" aria-label="Other rulings">'
             + (f'<a href="{prev_r["id"]}.html">← {e(prev_r["title"])}</a>' if prev_r else "<span></span>")
             + '<a href="../bench.html#rulings">Every landmark ruling</a>'
             + (f'<a href="{next_r["id"]}.html">{e(next_r["title"])} →</a>' if next_r else "<span></span>") + "</nav>\n")
    t.append("""  <section class="block"><div class="method"><b>Sources.</b>
    <p>Dates, votes and authors: the Supreme Court Database (Spaeth, Epstein, Martin, Segal, Ruger &amp; Benesh). Which way a ruling leaned and why it matters: Yeas and Nays' own summary; see <a href="../bench.html#method">how this works</a>.</p></div></section>
""")
    t.append(foot + "</body>\n</html>\n")
    return "".join(t)

def build(root, people, rulings, head, foot, pslug, lean_names, today):
    order = sorted(people.values(), key=lambda p: p["first"])
    ids = {p["id"] for p in order}
    for d in ("justices", "rulings"): os.makedirs(os.path.join(root, d), exist_ok=True)
    for i, p in enumerate(order):
        open(os.path.join(root, "justices", f"{p['id']}.html"), "w").write(justice_page(p, i, order, rulings, head, foot, pslug, lean_names, today))
    rs = sorted(rulings, key=lambda r: r["date"])
    for i, r in enumerate(rs):
        open(os.path.join(root, "rulings", f"{r['id']}.html"), "w").write(ruling_page(r, i, rs, head, foot, ids))
    return len(order), len(rs)

def link_lists(people, rulings):
    """Static links for bench.html, so search engines find every page without running the page's script."""
    order = sorted(people.values(), key=lambda p: p["first"])
    return ('<details class="statelist pagelinks"><summary>A page for each justice</summary><p>'
            + " ".join(f'<a href="justices/{p["id"]}.html">{e(p["name"])}</a>' for p in reversed(order)) + "</p></details>",
            '<details class="statelist pagelinks"><summary>A page for each ruling</summary><p>'
            + " ".join(f'<a href="rulings/{r["id"]}.html">{e(r["title"])} ({r["date"][:4]})</a>' for r in sorted(rulings, key=lambda r: r["date"], reverse=True)) + "</p></details>")
