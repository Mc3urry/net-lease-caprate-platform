# Architecture & Workflows

Visual reference for how the platform is put together and how data / requests flow.
All diagrams are Mermaid and render directly on GitHub.

## 1. System architecture

```mermaid
flowchart TD
  subgraph SRC["Data sources"]
    A1["County assessor sales"]
    A2["Boulder Group cap-rate benchmarks"]
    A3["Census geocoder + ACS demographics"]
    A4["OSRM drive-time isochrones"]
    A5["CoStar / Crexi / Placer.AI (production)"]
  end

  SRC --> ETL["ETL — GeoPandas<br/>geocode · trade areas · validation · chunked upserts"]
  ETL --> DB[(PostGIS warehouse)]

  subgraph SERVE["Serving"]
    ML["ML — scikit-learn<br/>cap-rate model · residual · anomaly"]
    API["FastAPI<br/>JWT · 5-role RBAC · REST + GeoJSON"]
  end

  DB --> ML
  DB --> API
  ML --> API
  API --> WEB["React + ArcGIS JS SDK<br/>clustered deal map · filters · role-gated tools"]
  MON["Monitoring<br/>Prometheus /metrics · PSI drift"] -.-> API
```

## 2. Deal-scoring / mispricing pipeline

The model learns a *fair* cap rate from closed comps, then scores live listings. The
**residual** (asking − fair) is the signal.

```mermaid
flowchart LR
  C["Closed comps (cap rate known)"] --> TR["Train GBR model"]
  TR --> FAIR{{"Fair cap rate"}}
  L["Live listings (asking cap)"] --> PR["Predict fair cap"]
  FAIR --> PR
  PR --> RES["Residual = asking - fair (bps)"]
  RES -->|+25 bps or more| U["🟢 UNDERPRICED"]
  RES -->|within 25 bps| F["🟡 FAIR"]
  RES -->|-25 bps or less| K["🔴 RICH"]
  RES --> ISO["IsolationForest outliers"]
```

## 3. Real ingest workflow (M1)

Each external listing is geocoded and enriched with a drive-time trade area before entering
the warehouse. A validation gate blocks bad data.

```mermaid
flowchart LR
  I["Listing / assessor CSV"] --> G["Geocode address<br/>Census geocoder"]
  G --> TA["Build drive-time<br/>trade area (OSRM / buffer)"]
  TA --> ACS["Area-weight ACS<br/>demographics over tracts"]
  ACS --> J["Join tenant credit<br/>+ 10-yr Treasury"]
  J --> V{"Validation gate<br/>cap · term · geo · NOI vs price"}
  V -->|pass| UP["Chunked upsert to PostGIS"]
  V -->|fail| X["Abort load"]
  UP --> SCORE["Score vs. model → residual + signal"]
```

## 4. Authentication & role-based access

Access is enforced by the API — a locked action returns **403** even if called directly.

```mermaid
sequenceDiagram
  actor U as User (browser)
  participant API as FastAPI
  U->>API: POST /auth/token (username / password)
  API-->>U: JWT (carries role)
  U->>API: GET /deals/map/geojson (Bearer)
  API-->>U: 200 scored listings
  U->>API: POST /predict (Bearer)
  alt role is admin, analyst or broker
    API-->>U: 200 fair cap rate
  else client or readonly
    API-->>U: 403 forbidden
  end
```

## 5. Role → capability map

```mermaid
flowchart LR
  M1031["1031 match"]
  admin --> View & Predict & M1031 & Explain
  analyst --> View & Predict & M1031 & Explain
  broker --> View & Predict & M1031 & Explain
  client --> View & M1031
  readonly --> View
```

*See [USER_GUIDE.md](USER_GUIDE.md) for how to use each tool.*

## 6. 1031 exchange matcher

```mermaid
flowchart TD
  S["Sell relinquished property"] --> ID["Day 45 — identify replacements"]
  ID --> CL["Day 180 — close"]
  S --> RULE{"Replacement value >= relinquished?"}
  RULE -->|yes| DEFER["Full tax deferral"]
  RULE -->|no| BOOT["Partial deferral (boot taxed)"]
  S --> RANK["Matcher ranks candidates:<br/>yield + diversification + term + value fit"]
  RANK --> OUT["Ranked replacements + deadlines"]
```

---

*Concept definitions behind these flows are in [CRE_CONCEPTS.md](CRE_CONCEPTS.md);
design decisions are recorded as ADRs in [adr/](adr/).*
