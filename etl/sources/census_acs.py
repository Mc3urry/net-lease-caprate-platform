"""American Community Survey (ACS 5-yr) client.

Pulls tract-level demographics used to enrich trade areas. The public ACS API
now requires a free key (set CENSUS_API_KEY). All functions degrade gracefully:
if no key / no network, callers fall back to cached CSV or the geocoder's
tract population.

Docs: https://www.census.gov/data/developers/data-sets/acs-5year.html
"""
from __future__ import annotations
import os
from typing import Iterable, Optional
import pandas as pd
import requests

BASE = "https://api.census.gov/data/{year}/acs/acs5"
# variable code -> friendly name
DEFAULT_VARS = {
    "B01003_001E": "population",
    "B19013_001E": "median_hh_income",
    "B01002_001E": "median_age",
    "B23025_004E": "employed",
}


def parse_acs(rows: list, var_map: dict = DEFAULT_VARS) -> pd.DataFrame:
    """Census API returns list-of-lists with a header row."""
    header, *data = rows
    df = pd.DataFrame(data, columns=header)
    geo_cols = [c for c in ("state", "county", "tract", "block group") if c in df.columns]
    df["geoid"] = df[geo_cols].agg("".join, axis=1)
    for code, name in var_map.items():
        if code in df.columns:
            df[name] = pd.to_numeric(df[code], errors="coerce")
    keep = ["geoid"] + [n for n in var_map.values() if n in df.columns]
    return df[keep]


def fetch_tracts(state: str, county: str, year: int = 2022,
                 var_map: dict = DEFAULT_VARS, key: Optional[str] = None,
                 timeout: int = 30) -> pd.DataFrame:
    key = key or os.environ.get("CENSUS_API_KEY")
    if not key:
        raise RuntimeError("CENSUS_API_KEY not set — use a cached ACS table instead.")
    params = {
        "get": "NAME," + ",".join(var_map),
        "for": "tract:*", "in": f"state:{state} county:{county}", "key": key,
    }
    r = requests.get(BASE.format(year=year), params=params, timeout=timeout)
    r.raise_for_status()
    return parse_acs(r.json(), var_map)


def fetch_by_geoids(geoids: Iterable[str], **kw) -> pd.DataFrame:
    """Fetch ACS for tracts identified by 11-digit GEOIDs (state2+county3+tract6)."""
    counties = {(g[:2], g[2:5]) for g in geoids if len(g) >= 11}
    frames = [fetch_tracts(s, c, **kw) for s, c in counties]
    out = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    return out[out.geoid.isin(set(geoids))] if len(out) else out


def load_cache(path) -> pd.DataFrame:
    return pd.read_csv(path, dtype={"geoid": str})
