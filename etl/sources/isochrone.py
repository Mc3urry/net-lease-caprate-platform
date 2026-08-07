"""Drive-time trade-area polygons.

Primary: OpenRouteService isochrones (free key: ORS_API_KEY).
Fallback: a speed-scaled geographic buffer (no key, pure shapely) so the
pipeline always produces a trade-area polygon, clearly labelled approximate.
"""
from __future__ import annotations
import os
import math
from typing import Optional
import requests
from shapely.geometry import shape, Point
from shapely.geometry.polygon import Polygon

ORS_URL = "https://api.openrouteservice.org/v2/isochrones/driving-car"
URBAN_MPH = 30.0  # avg surface-street speed for the buffer fallback


def _buffer_polygon(lat: float, lng: float, minutes: float,
                    mph: float = URBAN_MPH) -> Polygon:
    miles = minutes / 60.0 * mph
    dlat = miles / 69.0
    dlng = miles / (69.0 * max(0.1, math.cos(math.radians(lat))))
    # 64-point ellipse approximating the reachable area
    pts = [(lng + dlng * math.cos(t), lat + dlat * math.sin(t))
           for t in [i * 2 * math.pi / 64 for i in range(64)]]
    return Polygon(pts)


def isochrone(lat: float, lng: float, minutes: float = 10,
              key: Optional[str] = None, timeout: int = 30):
    """Return (polygon, method). Falls back to buffer if ORS unavailable."""
    key = key or os.environ.get("ORS_API_KEY")
    if key:
        try:
            body = {"locations": [[lng, lat]], "range": [int(minutes * 60)],
                    "range_type": "time"}
            r = requests.post(ORS_URL, json=body,
                              headers={"Authorization": key}, timeout=timeout)
            r.raise_for_status()
            return shape(r.json()["features"][0]["geometry"]), "ors_drivetime"
        except Exception:
            pass
    return _buffer_polygon(lat, lng, minutes), "buffer_approx"
