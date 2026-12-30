"""Writes sitemap.xml and robots.txt for search engines. Run after the other build scripts:
python3 data/build_sitemap.py

Each page's <lastmod> is the date its file last changed in git, so search engines can tell which pages are new or
updated. A file with changes not yet committed gets today's date, so run this again after committing the rebuilt pages
if you want exact dates. Generated page folders (presidents/, congress/, justices/, rulings/) are read from disk, so a
new page shows up here as soon as its builder has run.
"""
import os, sys, glob, subprocess, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
import seo
from presidents_data import PRESIDENTS
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
today = dt.date.today().isoformat()

# Top-level pages and their priority. Left out on purpose: ask.html (switched off, noindex), evals.html (about how
# Ask is tested, not history), american-ledger.html (a copy of the home page for previews; Vercel sends it with noindex).
TOP = [("index.html", "/", "1.0"), ("presidents.html", "/presidents", "0.9"), ("hill.html", "/hill", "0.9"), ("lines.html", "/lines", "0.9"),
       ("budget.html", "/budget", "0.9"), ("your-budget.html", "/your-budget", "0.8"), ("bench.html", "/bench", "0.9")]
FOLDERS = [("presidents", "0.7"), ("congress", "0.7"), ("justices", "0.6"), ("rulings", "0.6")]

def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()

def lastmod(rel):
    try:
        if git("status", "--porcelain", "--", rel): return today
        return git("log", "-1", "--format=%cs", "--", rel) or today
    except OSError:   # no git: fall back to the file's own date
        return dt.date.fromtimestamp(os.path.getmtime(os.path.join(ROOT, rel))).isoformat()

pages = [(f, p, pr) for f, p, pr in TOP if os.path.exists(os.path.join(ROOT, f))]
for folder, pr in FOLDERS:
    files = sorted(glob.glob(os.path.join(ROOT, folder, "*.html")))
    if folder == "presidents":   # same order as before (data/presidents_data.py)
        order = {k: i for i, k in enumerate(PRESIDENTS)}
        files.sort(key=lambda f: order.get(os.path.basename(f)[:-5], 999))
    for f in files:
        name = os.path.basename(f)[:-5]
        path = f"/{folder}" if name == "index" else f"/{folder}/{name}"
        pages.append((os.path.relpath(f, ROOT), path, "0.8" if name == "index" else pr))

xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
xml += [f"  <url><loc>{seo.url(p)}</loc><lastmod>{lastmod(f)}</lastmod><priority>{pr}</priority></url>" for f, p, pr in pages]
xml.append("</urlset>")
open(os.path.join(ROOT, "sitemap.xml"), "w").write("\n".join(xml) + "\n")
open(os.path.join(ROOT, "robots.txt"), "w").write(
    "User-agent: *\nAllow: /\nDisallow: /data/\nDisallow: /app/\nDisallow: /api/\nDisallow: /ledger_qa/\n\n"
    f"Sitemap: {seo.SITE}/sitemap.xml\n")
print("wrote sitemap.xml with", len(pages), "pages and robots.txt")
