"""Decode quantized TopoJSON arcs to inline GeoJSON for Vega Lite."""


def boundaries(geo):
    sx, sy = geo["transform"]["scale"]
    ox, oy = geo["transform"]["translate"]
    arcs = []
    for arc in geo["arcs"]:
        x = y = 0
        coords = []
        for dx, dy in arc:
            x += dx
            y += dy
            coords.append([round(x * sx + ox, 5), round(y * sy + oy, 5)])
        arcs.append(coords)

    def stitch(ids):
        xy = []
        for k in ids:
            pts = arcs[k] if k >= 0 else arcs[~k][::-1]
            xy.extend(pts[1:] if xy else pts)
        return xy

    features = []
    for state in geo["objects"]["states"]["geometries"]:
        if int(state["id"]) > 56:
            continue
        parts = state["arcs"]
        if state["type"] == "Polygon":
            parts = [parts]
        coords = [[stitch(ring) for ring in poly] for poly in parts]
        features.append(
            dict(
                type="Feature",
                State=state["properties"]["name"],
                geometry={"type": "MultiPolygon", "coordinates": coords},
            )
        )
    return features
