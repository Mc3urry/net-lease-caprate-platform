"""Land-mask tests: TopoJSON decoder + generated points stay on land."""
import json, pathlib
from shapely.geometry import shape, Point
from shapely import prepared
from etl.fetch_land import decode_topojson
from etl.config import US_LAND
from etl import synthetic

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_topojson_decoder_square():
    topo = {"transform": {"scale": [1, 1], "translate": [0, 0]},
            "arcs": [[[0, 0], [2, 0], [0, 2], [-2, 0], [0, -2]]],
            "objects": {"nation": {"type": "Polygon", "arcs": [[0]]}}}
    p = shape(decode_topojson(topo))
    assert p.is_valid and abs(p.area - 4.0) < 1e-9


def test_bundled_land_polygon_valid():
    gj = json.load(open(US_LAND))
    poly = shape(gj["features"][0]["geometry"])
    assert poly.buffer(0).is_valid
    minx, miny, maxx, maxy = poly.bounds
    assert maxx < -60 and 15 < maxy < 75          # continental US + AK/HI extent


def test_generated_points_on_land():
    gj = json.load(open(US_LAND))
    P = prepared.prep(shape(gj["features"][0]["geometry"]).buffer(0))
    df = synthetic.generate(1500, seed=5)
    water = [r.deal_id for r in df.itertuples() if not P.contains(Point(r.lng, r.lat))]
    assert water == [], f"{len(water)} points fell in water"
