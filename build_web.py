"""Generate the offline web edition from the local public case and US Atlas."""

import math, json
import numpy as np

from routes import read_case, ROOT, sites
from geography import boundaries

dest = ROOT / "docs"
dest.mkdir(exist_ok=True)
a = read_case()


def path(lon, lat):
    rad = math.pi / 180
    lon, lat = (lon + 96) * rad, lat * rad
    n = (math.sin(29.5 * rad) + math.sin(45.5 * rad)) / 2
    c = math.cos(29.5 * rad) ** 2 + 2 * n * math.sin(29.5 * rad)
    r = math.sqrt(c - 2 * n * math.sin(lat)) / n
    return (r * math.sin(n * lon), r * math.cos(n * lon))


geo = boundaries(json.loads((ROOT / "data/states-10m.json").read_text()))
g = {
    r["State"]: [
        [path(x, y) for x, y in ring]
        for poly in r["geometry"]["coordinates"]
        for ring in poly
    ]
    for r in geo
    if r["State"] in set(a.State)
}
pts = np.array([p for rings in g.values() for ring in rings for p in ring])
low = pts.min(axis=0)
ratio = 780 / (pts.max(axis=0)[0] - low[0])
h = round((pts.max(axis=0)[1] - low[1]) * ratio) + 20


def xy(p):
    x, y = (np.array(p) - low) * ratio + 10
    return str(round(x, 1)) + "," + str(round(y, 1))


us = {
    s: "".join("M" + " ".join(xy(p) for p in ring) + "Z" for ring in rings)
    for s, rings in g.items()
}
pins = {
    r.Factory: xy(path(r.Longitude, r.Latitude)).split(",") for r in sites.itertuples()
}
a.Ordered = a.Ordered.dt.strftime("%Y-%m-%d")
cols = ["Country", "Region", "State", "Mode", "Factory", "Product", "Ordered"]
tags = {k: sorted(a[k].unique().tolist()) for k in cols}
for k in cols:
    a[k] = a[k].map({s: i for i, s in enumerate(tags[k])})
values = a[cols + ["Gap", "Scenario", "Units", "Cost", "Lines"]].values.tolist()
data = {
    "keys": tags,
    "rows": [[int(z) if z == int(z) else z for z in row] for row in values],
    "map": us,
    "pins": pins,
    "height": h,
}
(dest / "data.js").write_text(
    "const DATA=" + json.dumps(data, separators=(",", ":")) + ";\n"
)
print("map", len(us), h, "size", len((dest / "data.js").read_bytes()))
(dest / "map-license.txt").write_text((ROOT / "data/US-Atlas-LICENSE.txt").read_text())
