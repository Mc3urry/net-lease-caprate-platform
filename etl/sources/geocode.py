"""Census Geocoder client — address -> coordinates + census geography.

Free, no API key. Returns lat/lng plus the 2020 tract and block-group GEOIDs
we later use to join ACS demographics and build trade areas.

Docs: https://geocoding.geo.census.gov/geocoder/
"""
from __future__ import annotations
import json
from dataclasses import dataclass, asdict
from typing import Optional
import requests

GEOCODER = "https://geocoding.geo.census.gov/geocoder/geographies/onelineaddress"
PARAMS = {"benchmark": "Public_AR_Current", "vintage": "Census2020_Current", "format": "json"}


@dataclass
class GeoResult:
    matched_address: str
    lat: float
    lng: float
    state: str
    zip: str
    city: str
    tract_geoid: str          # 11-digit
    blockgroup_geoid: str     # 12-digit
    tract_pop100: Optional[int]


def parse(payload: dict) -> Optional[GeoResult]:
    matches = payload.get("result", {}).get("addressMatches", [])
    if not matches:
        return None
    m = matches[0]
    c = m["coordinates"]
    comp = m.get("addressComponents", {})
    geos = m.get("geographies", {})
    tract = (geos.get("Census Tracts") or [{}])[0]
    block = (geos.get("Census Blocks") or [{}])[0]
    bg = None
    if block.get("GEOID"):
        bg = block["GEOID"][:12]     # state2+county3+tract6+bg1
    return GeoResult(
        matched_address=m.get("matchedAddress", ""),
        lat=float(c["y"]), lng=float(c["x"]),
        state=comp.get("state", ""), zip=comp.get("zip", ""), city=comp.get("city", ""),
        tract_geoid=tract.get("GEOID", ""), blockgroup_geoid=bg or "",
        tract_pop100=tract.get("POP100"),
    )


def geocode(address: str, timeout: int = 20) -> Optional[GeoResult]:
    r = requests.get(GEOCODER, params={**PARAMS, "address": address}, timeout=timeout)
    r.raise_for_status()
    return parse(r.json())


if __name__ == "__main__":
    import sys
    res = geocode(sys.argv[1] if len(sys.argv) > 1
                  else "1600 Amphitheatre Parkway, Mountain View, CA")
    print(json.dumps(asdict(res) if res else None, indent=2))
