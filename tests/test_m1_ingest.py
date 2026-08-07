"""Offline-safe tests for the M1 real-ingest modules (fixtures + pure logic)."""
import json, pathlib
import pandas as pd
from shapely.geometry import Polygon, box

from etl.sources.geocode import parse
from etl.sources.census_acs import parse_acs
from etl.sources.isochrone import isochrone, _buffer_polygon
from etl.sources.assessor import load_listings, NORMALIZED
from etl.upsert import build_upsert_sql
from etl.trade_area import demographics_from_tracts

FIX = pathlib.Path(__file__).parent / "fixtures"
ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_geocode_parses_real_shape():
    g = parse(json.load(open(FIX / "geocode_sample.json")))
    assert g.lat == 37.423120361623 and g.lng == -122.083521249656
    assert g.state == "CA" and g.zip == "94043"
    assert g.tract_geoid == "06085504601"
    assert g.blockgroup_geoid == "060855046011"   # derived from block GEOID[:12]


def test_acs_parser_builds_geoid_and_numerics():
    rows = [["NAME", "B01003_001E", "B19013_001E", "state", "county", "tract"],
            ["T1", "4200", "82000", "06", "085", "504601"]]
    df = parse_acs(rows)
    assert df.loc[0, "geoid"] == "06085504601"
    assert df.loc[0, "population"] == 4200
    assert df.loc[0, "median_hh_income"] == 82000


def test_isochrone_buffer_scales_with_time():
    small = _buffer_polygon(32.8, -96.8, 5)
    big = _buffer_polygon(32.8, -96.8, 15)
    assert big.area > small.area
    poly, method = isochrone(32.8, -96.8, 10)   # no ORS key -> buffer
    assert method == "buffer_approx" and poly.area > 0


def test_assessor_normalizes_columns():
    df = load_listings(ROOT / "data" / "samples" / "listings_sample.csv")
    assert list(df.columns) == NORMALIZED
    assert len(df) == 12
    assert df["price"].notna().all()


def test_upsert_sql_is_idempotent():
    sql = build_upsert_sql("comps", ["deal_id", "price", "cap_rate"], ["deal_id"])
    assert "ON CONFLICT (deal_id)" in sql
    assert "price=EXCLUDED.price" in sql and "cap_rate=EXCLUDED.cap_rate" in sql
    assert "deal_id=EXCLUDED.deal_id" not in sql   # never overwrite the key


def test_trade_area_area_weighting():
    # trade area = left half-unit square; two tracts split it 50/50 by area
    poly = box(0, 0, 0.5, 1)
    tracts = pd.DataFrame({
        "geoid": ["A", "B"],
        "geometry": [box(0, 0, 1, 1), box(1, 0, 2, 1)],  # A overlaps 50%, B 0%
    })
    import geopandas as gpd
    tracts = gpd.GeoDataFrame(tracts, geometry="geometry", crs="EPSG:4326")
    acs = pd.DataFrame({"geoid": ["A", "B"],
                        "population": [1000, 500],
                        "median_hh_income": [80000, 60000]})
    d = demographics_from_tracts(poly, tracts, acs)
    assert d["population"] == 500          # 1000 * 0.5 weight from tract A only
    assert d["median_hh_income"] == 80000  # only A contributes
    assert d["n_tracts"] == 1
