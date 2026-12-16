"""Adds the districts nine states drew for 2026 to assets/districts/120.json, with each 2026 winner.
Run from the project root after data/build_districts.py (which writes 120.json without these states):

    python3 data/build_districts_120.py <census-dir> <lewis-geojson-dir> <mapshaper-bin>

census-dir: the unzipped U.S. Census Bureau 2026 TIGER/Line files tl_2026_SS_cd120 for the states in NEW_MAPS_2026.
lewis-geojson-dir: the GeoJson folder used by build_districts.py. Census districts run out into coastal waters and the
Great Lakes, so each state is clipped to the shoreline of its 119th Congress districts, which keeps shapes and
compactness scores comparable. Re-running replaces the nine states.
"""
import glob, json, math, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
import congress_2026 as C26
from political import NAMES

CENSUS, LEWIS, MAPSHAPER = sys.argv[1:4]
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "districts", "120.json")
FIPS = {"AL": "01", "CA": "06", "FL": "12", "LA": "22", "NC": "37", "OH": "39", "TN": "47", "TX": "48", "UT": "49"}
FAM = {"D": "Democratic", "R": "Republican"}
R_EARTH = 6371.0088

def polsby_popper(g):
    """Same measure as build_districts.py: 4*pi*area / perimeter^2 on a flat projection at the district's center."""
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    pts = [p for poly in polys for ring in poly for p in ring]
    lat0 = math.radians(sum(p[1] for p in pts) / len(pts)); k = math.cos(lat0); area = per = 0.0
    for poly in polys:
        for i, ring in enumerate(poly):
            q = [(math.radians(p[0]) * k * R_EARTH, math.radians(p[1]) * R_EARTH) for p in ring]
            a = sum(q[j][0] * q[j + 1][1] - q[j + 1][0] * q[j][1] for j in range(len(q) - 1)) / 2
            area += abs(a) * (1 if i == 0 else -1)
            per += sum(math.dist(q[j], q[j + 1]) for j in range(len(q) - 1))
    return round(4 * math.pi * area / per ** 2, 3)

def ms(*args): subprocess.run([MAPSHAPER, *args], check=True, capture_output=True)

with tempfile.TemporaryDirectory() as tmp:
    new = []
    for st in C26.NEW_MAPS_2026:
        old = [f for f in glob.glob(os.path.join(LEWIS, "*_to_119.geojson")) if os.path.basename(f).replace("_", " ").startswith(NAMES[st] + " 1")]
        assert len(old) == 1, (st, old)
        shore, out = os.path.join(tmp, st + "-shore.json"), os.path.join(tmp, st + ".json")
        ms("-i", old[0], "-clean", "-dissolve2", "-o", shore, "format=geojson")
        ms("-i", os.path.join(CENSUS, f"tl_2026_{FIPS[st]}_cd120.shp"), "-clip", shore, "-filter-slivers", "min-area=1km2", "-simplify", "interval=1000", "keep-shapes",
           "-filter-fields", "CD120FP", "-o", out, "format=geojson")
        feats = [f for f in json.load(open(out))["features"] if f["properties"]["CD120FP"] != "ZZ"]
        assert len(feats) == C26.HOUSE_120[st]["seats"], (st, len(feats))
        for f in feats:
            d = int(f["properties"]["CD120FP"]); nm, p = C26.HOUSE_120_DISTRICTS[f"{st}-{d}"]
            f["properties"] = {"s": st, "d": d, "m": [[nm, FAM[p], p]], "e": 1, "pp": polsby_popper(f["geometry"])}
        new += feats
    fine, coarse, keep = (os.path.join(tmp, n) for n in ("new-fine.json", "new.json", "keep.json"))
    json.dump({"type": "FeatureCollection", "features": new}, open(fine, "w"))
    ms("-i", fine, "-simplify", "interval=2000", "keep-shapes", "-o", coarse, "format=geojson")
    ms("-i", OUT, "-o", keep, "format=geojson")
    feats = [f for f in json.load(open(keep))["features"] if f["properties"]["s"] not in C26.NEW_MAPS_2026] + json.load(open(coarse))["features"]
    both = os.path.join(tmp, "all.json"); json.dump({"type": "FeatureCollection", "features": feats}, open(both, "w"))
    ms("-i", both, "name=d", "-o", OUT, "format=topojson", "quantization=10000")
assert len(feats) == 435, len(feats)
n = {p: sum(f["properties"]["m"][0][2] == p for f in feats) for p in "DR"}
print("120th Congress:", len(feats), "districts", n)
