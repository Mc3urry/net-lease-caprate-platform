"""Census TIGERweb (GeoServices) — tract polygons intersecting a geometry.

No key required. Used to find which tracts fall inside a trade-area polygon so
we can area-weight ACS demographics. Supports a local GeoJSON cache for offline
runs/tests.
"""
from __future__ import annotations
from typing import Optional
import json
import requests
import geopandas as gpd
from shapely.geometry import mapping

# TIGERweb 'Tracts_Blocks' service, Census Tracts layer
TRACTS_LAYER = ("https://tigerweb.geo.census.gov/arcgis/rest/services/"
                "TIGERweb/Tracts_Blocks/MapServer/4/query")


def tracts_intersecting(poly, layer_url: str = TRACTS_LAYER,
                        timeout: int = 30) -> gpd.GeoDataFrame:
    minx, miny, maxx, maxy = poly.bounds
    params = {
        "geometry": f"{minx},{miny},{maxx},{maxy}",
        "geometryType": "esriGeometryEnvelope", "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "GEOID", "returnGeometry": "true", "f": "geojson",
    }
    r = requests.get(layer_url, params=params, timeout=timeout)
    r.raise_for_status()
    gdf = gpd.GeoDataFrame.from_features(r.json()["features"], crs="EPSG:4326")
    return gdf[gdf.intersects(poly)].copy()


def load_cache(path) -> gpd.GeoDataFrame:
    return gpd.read_file(path)
