# Commercial Real Estate Concepts Behind the Model

This platform is a technical system built on **commercial real estate fundamentals**.
This note explains the domain concepts it encodes, why each matters, and where it shows
up in the code — so the modeling choices read as real-estate reasoning, not just ML.

*Sources are the reference texts listed at the bottom. Concepts are summarized in original
wording; no book text is reproduced. The books themselves are **not** included in the repo.*

---

## 1. The cap rate (the metric everything revolves around)

**Capitalization rate = Net Operating Income ÷ Price.** It is the annual unleveraged yield
a buyer accepts for an income-producing property. Rearranged, `Price = NOI ÷ cap rate`, so a
*lower* cap rate means a *higher* price for the same income — i.e. the market sees the income
as safer or more desirable.

A cap rate is not a fact about "the dirt"; it is a **price of risk**. Its main drivers
(Linneman Ch. 9 *Use and Selection of Cap Rates*; Geltner Parts III–VI; Fruitman):

- **Tenant credit quality** — who is on the lease and how likely they are to keep paying.
- **Remaining lease term** — how long that income is contractually locked in.
- **Sector / property type** — a drive-thru QSR pad trades differently than a big-box store.
- **Rent escalations** — built-in rent growth over the lease.
- **Location & trade area** — demographics, traffic, competition.
- **Interest-rate environment** — cap rates move with the risk-free rate (10-yr Treasury).

**In the code:** cap rate is the ML **target** (`ml/features.py: TARGET = "cap_rate"`); the
features above are exactly the model inputs. The product isn't the prediction but the
**residual** — asking cap minus the model's fair cap — which flags likely mispricing
(`ml/train.py`, `docs/adr/0003`).

## 2. Net Operating Income (NOI)

NOI is rental income minus operating expenses (taxes, insurance, maintenance, management).
In a **net lease** the *tenant* pays most of those expenses, so for a single-tenant NNN asset
NOI is very close to the base rent. That is why the platform models NOI as
`rent_psf × building_sf` and treats price as `NOI ÷ cap` (Linneman Ch. 5 *Property-Level Pro
Forma*).

## 3. Net-lease structures ("who pays for what")

Net-lease deals are defined by which expenses shift from landlord to tenant
(Fruitman Ch. 3; Hunter):

| Structure | Who pays taxes / insurance / maintenance | Landlord effort |
| --- | --- | --- |
| **Gross** | Landlord | High |
| **N (single net)** | Tenant pays taxes | Medium-high |
| **NN (double net)** | Tenant pays taxes + insurance | Medium |
| **NNN (triple net)** | Tenant pays all three | Low |
| **Absolute / bondable** | Tenant pays everything incl. roof & structure | ~None |
| **Ground lease** | Tenant leases the land, owns/operates the building | ~None |

**Fee simple vs. leasehold:** owning the land+building (fee simple) vs. owning only a
leasehold interest. Ground-leased and absolute-net assets are the most "hands-off," which
is why net-lease investors prize them ("a bond wrapped in real estate," Hunter).

**In the code:** `lease_type ∈ {NNN, NN, absolute, ground}` is a model feature; the generator
gives ground/absolute a slight cap-rate tightening to reflect their lower risk.

## 4. Tenant credit — the single biggest driver

Because a net lease is a long stream of payments from one tenant, **its value is mostly the
tenant's creditworthiness** (Fruitman: "Low cap is safe… high cap is dangerous"; Hunter).
Ratings agencies classify tenants:

- **Investment grade (IG):** BBB-/Baa3 and above (e.g. Walmart AA, McDonald's BBB+). Tightest
  cap rates.
- **Sub-investment grade (sub-IG):** BB+/Ba1 and below — higher cap rates to compensate.
- **Unrated:** private companies (e.g. Chick-fil-A, Wawa); priced case-by-case. Elite private
  credits can trade near IG despite being unrated.

Industry rule of thumb: sub-IG trades **~100–350 bps wider** than comparable IG.

**In the code:** `credit_tier` and a numeric `credit_rating_num` are top model drivers;
`db/seeds/tenants.csv` assigns each tenant a tier; adding `tenant_id` lets the model learn
per-tenant premia (the fix that corrected Chick-fil-A pricing — `docs/adr/0005`).

## 5. Lease term (WALT) and escalations

**Remaining lease term** — sometimes aggregated across a portfolio as **WALT** (Weighted
Average Lease Term) — measures how long income is locked in. Longer remaining term → lower
cap rate (more certainty). **Escalations** (e.g. "10% every 5 years" or "1.5%/yr") build in
rent growth and modestly tighten cap rates (Fruitman; Linneman Ch. 4 *Fundamentals of
Commercial Leases*).

**In the code:** `remaining_term_years` and `escalation_pct` are features; the generator
lowers the cap ~4–5 bps per year of term above 10.

## 6. The 1031 like-kind exchange

Section 1031 lets an investor **defer capital-gains tax** by rolling proceeds from a sold
("relinquished") property into a "replacement" property, under strict rules (Fruitman;
Hunter, *The 1031 Exchange*):

- **45 days** to formally **identify** replacement candidates.
- **180 days** to **close**.
- To fully defer, the replacement's **value/debt must be equal or greater** ("buy equal or up").
- Investors often use it to **diversify** (different tenant, sector, geography) or trade up in
  credit/term.

**In the code:** `ml/exchange_1031.py` + the `/exchange/1031/match` endpoint compute those
deadlines and rank replacement candidates by yield, diversification, term, and value fit.

## 7. Retail-specific fundamentals (SRS is retail-first)

- **Shopping-center types:** strip, neighborhood, community, power, and **grocery-anchored**
  centers; single-tenant pads (QSR, pharmacy, convenience, auto) (ICSC; Rappaport).
- **Anchor & co-tenancy:** an anchor (grocer, big-box) draws traffic; **co-tenancy clauses**
  let smaller tenants reduce rent or leave if the anchor goes dark (ICSC Leasing).
- **CAM (Common Area Maintenance):** shared-cost reimbursements tenants pay the landlord.
- **TI (Tenant Improvement) allowance:** landlord contribution to build out a space.
- **Percentage rent:** additional rent tied to a tenant's sales above a breakpoint.
- **Merchandising mix:** curating the tenant lineup so the center performs as a whole.
- **Trade area & site selection:** the drive-time/demographic catchment around a site;
  analyzed with demographics, traffic counts, and competition (ICSC "Prospecting for
  Tenants"; Rappaport). *This is the GIS half of the platform* — trade areas and demographic
  enrichment (`etl/trade_area.py`, Census/ACS).

## 8. Deal types & how brokers operate

The four service lines the platform's clients live in (Keim; ICSC):

- **Tenant representation:** advising a retailer/occupier on where to lease or buy (site
  selection — heavily GIS-driven).
- **Owner / landlord services:** leasing and managing space on behalf of the property owner.
- **Capital markets (investment sales):** selling income-producing assets to investors —
  where cap rates and buyer/seller matching live.
- **Net lease:** the single-tenant, credit-driven niche within capital markets (SRS's flagship).

Brokers work on **commission**, owe a **fiduciary duty** to their side, and run a deal from
pitch/BOV → engagement → marketing → LOI → contract → due diligence → close. Deals run on
**hard deadlines**, and commissions pay only at closing — which is why **data accuracy and
timelines** matter so much (and why this platform has validation gates and deadline logic).

## 9. Where capital comes from

Real-estate capital is often described as **four quadrants** — private vs. public × debt vs.
equity (private equity, public equity/REITs, private debt, public debt/CMBS) (Linneman;
Geltner Part VI). Cap rates are quoted as a **spread over the 10-year Treasury**; when the
risk-free rate rises, cap rates generally widen. The platform carries `treasury_10y` as a
feature for exactly this reason.

---

## Glossary (terms used in the data & code)

| Term | Meaning |
| --- | --- |
| **Cap rate** | NOI ÷ price; the property's unleveraged yield |
| **NOI** | Net Operating Income = income − operating expenses |
| **NNN** | Triple-net lease; tenant pays taxes, insurance, maintenance |
| **Absolute / bondable** | Tenant pays *all* costs incl. structure |
| **Ground lease** | Tenant leases the land, owns the building |
| **Fee simple** | Full ownership of land + improvements |
| **IG / sub-IG** | Investment-grade (BBB-+) vs. below |
| **WALT** | Weighted Average Lease Term remaining |
| **Escalation / bump** | Contractual rent increase over the lease |
| **Residual (bps)** | Asking cap − model fair cap; the mispricing signal |
| **1031 exchange** | Tax-deferred like-kind swap (45/180-day rules) |
| **CAM** | Common Area Maintenance reimbursements |
| **TI** | Tenant Improvement allowance |
| **Percentage rent** | Rent tied to tenant sales above a breakpoint |
| **Co-tenancy** | Clause tying a tenant's rent/obligations to anchors |
| **Trade area** | Drive-time/demographic catchment around a site |
| **Cap-rate spread** | Cap rate premium over the 10-yr Treasury |
| **BOV** | Broker Opinion of Value |
| **LOI** | Letter of Intent |

## Reference texts (further reading)

- Geltner, Miller, Clayton & Eichholtz — *Commercial Real Estate Analysis and Investments*
  (valuation, DCF/NPV, mortgages, four quadrants).
- Linneman & Kirsch — *Real Estate Finance and Investments: Risks and Opportunities*
  (Ch. 4 leases, Ch. 5 pro forma, Ch. 9 cap rates).
- Fruitman — *The NNN Triple Net Property Book* (credit, term, cap rates, 1031, ground leases).
- Hunter — *The Triple Net Investor* (net-lease property classes, 1031, REITs, sale-leasebacks).
- ICSC — *Leasing for Shopping Center Non-Leasing Professionals* (leasing, pro formas, trade
  areas, lease clauses).
- Rappaport — *Investing in Retail Properties* (retail ownership, leasing, raising capital).
- Keim — *Fundamentals of Listing and Selling Commercial Real Estate* (deal types, brokerage).
- ICSC — *Fundamentals of Commercial Real Estate* (industry overview).
