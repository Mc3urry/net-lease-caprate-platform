"""Build a drive-time trade area and area-weight ACS demographics into it.

Flow:  point -> isochrone (drive-time or buffer) -> tracts intersecting ->
       ACS by tract -> area-weighted aggregate.

`demographics_from_tracts` is a pure function (fully unit-tested offline).
`build` orchestrates the live providers with graceful degradation.
"""
from __future__ import annotations
from typing import Callable, Optional
import pandas as pd

from etl.sources.isochrone import isochrone


def demographics_from_tracts(poly, tracts_gdf, acs_df) -> dict:
    """Area-weight ACS values over tracts intersecting `poly`.

    tracts_gdf: GeoDataFrame[geoid, geometry]
    acs_df:     DataFrame[geoid, population, median_hh_income, ...]
    """
    acs = acs_df.set_index("geoid")
    pop_sum = 0.0
    inc_num = 0.0            # sum(income * weighted_pop) for pop-weighted mean
    weighted_pop = 0.0
    n = 0
    for row in tracts_gdf.itertuples():
        g = row.geoid
        if g not in acs.index:
            continue
        tract_area = row.geometry.area
        if tract_area <= 0:
            continue
        w = row.geometry.intersection(poly).area / tract_area
        w = max(0.0, min(1.0, w))
        if w == 0:
            continue
        pop = float(acs.loc[g, "population"] or 0)
        inc = acs.loc[g, "median_hh_income"]
        pop_sum += pop * w
        if pd.notna(inc):
            inc_num += float(inc) * pop * w
            weighted_pop += pop * w
        n += 1
    return {
        "population": int(round(pop_sum)) if n else None,
        "median_hh_income": int(round(inc_num / weighted_pop)) if weighted_pop else None,
        "n_tracts": n,
    }


def build(lat: float, lng: float, minutes: float = 10,
          tracts_provider: Optional[Callable] = None,
          acs_provider: Optional[Callable] = None) -> dict:
    poly, method = isochrone(lat, lng, minutes)
    out = {"drive_minutes": minutes, "method": method, "geom_wkt": poly.wkt}
    try:
        if tracts_provider is None:
            from etl.sources import tigerweb
            tracts_provider = tigerweb.tracts_intersecting
        if acs_provider is None:
            from etl.sources import census_acs
            acs_provider = lambda gids: census_acs.fetch_by_geoids(gids)
        tracts = tracts_provider(poly)
        acs = acs_provider(list(tracts.geoid))
        out.update(demographics_from_tracts(poly, tracts, acs))
        out["demographics_source"] = "acs"
    except Exception as e:               # offline / no key -> polygon only
        out.update(population=None, median_hh_income=None, n_tracts=0,
                   demographics_source=f"unavailable:{type(e).__name__}")
    return out
