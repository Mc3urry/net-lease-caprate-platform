"""Download + decode a high-resolution US land polygon (10m) and bundle it.

The web tooling used to scaffold this repo caps fetch size, so the committed
`etl/us_land.geojson` is a coarse (110m) fallback. Run this on any machine with
internet to replace it with the crisp 10m coastline; the generator then uses it
automatically (no code change).

  python -m etl.fetch_land
"""
from __future__ import annotations
import json, sys, urllib.request
from pathlib import Path
from etl.config import US_LAND

# us-atlas (topojson/us-atlas) nation at 10m, geographic lon/lat.
NATION_10M = "https://cdn.jsdelivr.net/npm/us-atlas@3/nation-10m.json"


def decode_topojson(topo: dict, object_name: str = "nation") -> dict:
    """Minimal TopoJSON -> GeoJSON geometry decoder (no external deps)."""
    tr = topo.get("transform")
    sx, sy = (tr["scale"] if tr else (1, 1))
    tx, ty = (tr["translate"] if tr else (0, 0))
    arcs = []
    for arc in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in arc:
            x += dx; y += dy
            pts.append([x * sx + tx, y * sy + ty])
        arcs.append(pts)

    def coords(i):                       # negative index => reversed arc
        return arcs[i] if i >= 0 else arcs[~i][::-1]

    def ring(idxs):
        out = []
        for i in idxs:
            seg = coords(i)
            out.extend(seg if not out else seg[1:])
        return out

    def geom(g):
        t = g["type"]
        if t == "Polygon":
            return {"type": "Polygon", "coordinates": [ring(r) for r in g["arcs"]]}
        if t == "MultiPolygon":
            return {"type": "MultiPolygon",
                    "coordinates": [[ring(r) for r in poly] for poly in g["arcs"]]}
        if t == "GeometryCollection":
            polys = []
            for sub in g["geometries"]:
                gg = geom(sub)
                if gg["type"] == "Polygon":
                    polys.append(gg["coordinates"])
                else:
                    polys.extend(gg["coordinates"])
            return {"type": "MultiPolygon", "coordinates": polys}
        raise ValueError(f"unsupported geometry type {t}")

    return geom(topo["objects"][object_name])


def main(url: str = NATION_10M):
    print(f"downloading {url} …")
    with urllib.request.urlopen(url, timeout=90) as r:
        topo = json.loads(r.read().decode())
    geom = decode_topojson(topo)
    # sanity-check with shapely before overwriting the bundled fallback
    from shapely.geometry import shape
    poly = shape(geom)
    if not poly.is_valid:
        poly = poly.buffer(0)
    minx, miny, maxx, maxy = poly.bounds
    assert maxx < -60 and minx > -180 and 15 < maxy < 75, f"unexpected bounds {poly.bounds}"
    Path(US_LAND).write_text(json.dumps(
        {"type": "Feature", "properties": {"name": "US land (10m)"},
         "geometry": geom}))
    print(f"wrote high-res land -> {US_LAND}  bounds={[round(b,1) for b in poly.bounds]}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"fetch_land failed ({type(e).__name__}: {e}); keeping bundled 110m fallback.",
              file=sys.stderr)
        sys.exit(1)
