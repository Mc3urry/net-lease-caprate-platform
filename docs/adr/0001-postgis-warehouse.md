# ADR 0001 — PostGIS as the spatial system of record
**Status:** accepted
## Context
Deals are inherently spatial (location drives trade area, demographics, comps).
We need relational integrity (tenants→leases→comps) *and* spatial queries
(nearest comps, trade-area joins).
## Decision
Use PostgreSQL + PostGIS as the single warehouse. GiST indexes on all `geom`.
Relational FKs enforce the tenant/lease/comp graph; check constraints gate cap
rate and term ranges at write time.
## Consequences
+ One engine for relational + spatial; SQL-testable in CI.
+ Mirrors the SRS "cloud-based relational database" mandate (deploy to RDS/Supabase).
− Requires PostGIS in CI (provided as a service container).
