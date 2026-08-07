# ADR 0004 — Real ingest: Census geocoder, ACS, drive-time trade areas
**Status:** accepted (M1)
## Context
M0 ran on a synthetic generator. M1 ingests real external listings and enriches
each with location intelligence, without any paid data or scraping.
## Decision
- **Geocoding:** US Census Geocoder (`onelineaddress`) — free, no key; returns
  coordinates plus 2020 tract/block GEOIDs (block-group derived as GEOID[:12]).
- **Demographics:** ACS 5-yr API (needs free `CENSUS_API_KEY`), area-weighted
  over the tracts intersecting each trade area.
- **Trade area:** OpenRouteService isochrones (`ORS_API_KEY`) with a
  speed-scaled geographic **buffer fallback** (pure shapely, no key) so a
  polygon is always produced — provenance recorded in `trade_area_method`.
- **Graceful degradation:** every external call is wrapped; on failure the
  pipeline records `demographics_source = unavailable:<reason>`, fills flagged
  placeholders, and still completes. This keeps CI green offline.
- **Loads:** chunked `INSERT ... ON CONFLICT DO UPDATE` (idempotent re-runs);
  the conflict key is never overwritten.
## Consequences
+ Runs live with two free keys; runs offline in CI via fixtures + fallbacks.
+ Honest provenance columns show which rows are truly enriched vs. placeheld.
− Buffer fallback is circular, not road-network accurate; ACS needs a key for
  real demographics. Both are clearly labelled, not silently faked.
