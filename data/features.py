"""Feature switches for the site, kept in features.json at the project root.

  "ask": Ask the Ledger. When false, every page hides its Ask links and boxes, ask.html shows a
         "coming soon" note, and api/ask.py refuses questions without calling the model.

To turn a feature on or off: edit features.json, then run
    python3 data/features.py
which shows or hides the marked parts of every page in place. No other rebuild is needed.

How pages mark their parts: an element with data-feature="ask" shows only when ask is on, and
one with data-feature="!ask" shows only when it is off. Hidden parts get the hidden attribute
(site.css and index.html both style [hidden] as display:none). The page builders call attrs()
and apply() so rebuilt pages come out matching the switch.
"""
import json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PATH = os.path.join(ROOT, "features.json")


def load():
    """The switches from features.json. A missing or unreadable file means everything is off."""
    try:
        with open(PATH) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def enabled(name, flags=None):
    return (load() if flags is None else flags).get(name) is True


def attrs(name, flags=None):
    """Attributes for an element that belongs to a feature, e.g. ' data-feature="ask" hidden'."""
    on = enabled(name.lstrip("!"), flags)
    show = (not on) if name.startswith("!") else on
    return f' data-feature="{name}"' + ("" if show else " hidden")


_TAG = re.compile(r'<([a-zA-Z][\w-]*)(\s[^<>]*?)?\sdata-feature="(!?[\w-]+)"([^<>]*?)(\s?/?)>')
_HIDDEN = re.compile(r'\shidden(?=\s|$)')


def apply(text, flags=None):
    """Sets or clears hidden on every data-feature element in an HTML string."""
    flags = load() if flags is None else flags

    def fix(m):
        tag, before, name, after, end = m.group(1), m.group(2) or "", m.group(3), m.group(4), m.group(5)
        before, after = _HIDDEN.sub("", before), _HIDDEN.sub("", after)
        return f"<{tag}{before}{attrs(name, flags)}{after}{end}>"

    return _TAG.sub(fix, text)


def pages():
    skip = {".git", "node_modules", ".vercel"}
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in skip]
        for f in files:
            if f.endswith(".html"):
                yield os.path.join(d, f)


def main():
    flags = load()
    changed = 0
    for p in pages():
        with open(p, encoding="utf-8") as f:
            old = f.read()
        new = apply(old, flags)
        if new != old:
            with open(p, "w", encoding="utf-8") as f:
                f.write(new)
            changed += 1
            print("updated", os.path.relpath(p, ROOT))
    on = ", ".join(k for k, v in sorted(flags.items()) if v is True) or "none"
    print(f"features on: {on}. {changed} page(s) updated.")


if __name__ == "__main__":
    sys.exit(main())
