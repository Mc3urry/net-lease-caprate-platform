# User Guide — Using the App by Role

The web app (http://localhost:8080) is a national net-lease deal-screening map with
role-based tools. Access differs by role, and the rules are **enforced by the API**,
not just hidden in the UI — a locked action returns HTTP 403 even if called directly.

## 1. Signing in

On load you get a login screen. Use the **quick sign-in buttons** for the five demo
roles, or type a username/password (for the demo, **password = username**).

After signing in, the right-hand panel shows **who you are**, a **capability matrix**
(`predict ✓/✕`, `1031 match ✓/✕`, `explain ✓/✕`), and only the tools your role can use.
Use **sign out** (top of the panel) to switch roles.

## 2. What each role can do

| Capability | admin | analyst | broker | client | readonly |
| --- | :---: | :---: | :---: | :---: | :---: |
| View map, filters, summary, model metrics | ✓ | ✓ | ✓ | ✓ | ✓ |
| **Predict** a fair cap rate | ✓ | ✓ | ✓ | ✕ | ✕ |
| **1031** replacement matching | ✓ | ✓ | ✓ | ✓ | ✕ |
| **Explain** a deal ("Why this cap?") | ✓ | ✓ | ✓ | ✕ | ✕ |

Locked tools are **hidden** for that role; if a role has no tools, the whole "Tools"
section disappears.

## 3. The tools

### Map + filters — *all roles*
- Every dot is a live listing, colored by signal: **green = underpriced** (asking cap
  above the model's fair cap), **yellow = fair**, **red = rich**. Dot **size = price**;
  dense areas roll up into **clusters** showing a count and average residual.
- **Click a deal** for its popup: tenant, credit tier, remaining term, asking vs. model
  cap, residual (bps), and price.
- **Filters** (left panel): **Signal** buttons (All / Under / Fair / Rich), a **Sector**
  dropdown, and a **Min mispricing (bps)** slider. The map and the summary counts update
  live. Example screen: *"Underpriced" + sector "pharmacy" + slider 100* = every pharmacy
  deal trading ≥100 bps above the model.
- **Summary** shows how many listings match, the count by signal, and average |residual|.
- **Top underpriced** lists the highest-residual deals — **click one to zoom** to it.
- **Model panel** shows the model version, MAE (bps), R², and the top global drivers
  (credit tier, sector, term).

### Predict a fair cap rate — *analyst / broker / admin*
Under **Tools → Predict fair cap rate**: pick a **sector** and **credit tier**, set
**remaining term** and **rent $/sf**, and click **Predict**. The model returns the
**fair cap rate** for that profile. Use it to sanity-check an asking cap before you dig in.
*(client / readonly: this tool is hidden; the API returns 403 if called.)*

### 1031 replacement match — *analyst / broker / client / admin*
Under **Tools → 1031 replacement match**: enter the **relinquished price**, a target
**sector**, and a **state**, then **Find replacements**. You get the **45-day identify /
180-day close deadlines** plus a ranked list of candidate replacement properties (equal-or-
greater value, diversified by tenant/sector/geography, higher-yield first).
*(readonly: hidden; API returns 403.)*

### "Why this cap?" deal explainability — *analyst / broker / admin*
Click any deal on the map to open its popup, then click the **"Why this cap?"** action.
The popup updates with the model's **fair cap** and the **top drivers** for that specific
deal (e.g., credit tier, remaining term, sector) and how each pushed the cap up or down.
*(client / readonly: the action doesn't appear; the API returns 403.)*

## 4. Try it by role (quick tour)
1. Sign in as **analyst** → filter to *Underpriced ≥ 150 bps*, click the top deal, hit
   **"Why this cap?"**, then run a **Predict** and a **1031 match**. (Full access.)
2. Sign out, sign in as **client** → Predict and Explain are gone; **1031 match** remains.
3. Sign out, sign in as **readonly** → the Tools section is gone entirely; you can still
   explore the map, filters, and summary.

> Roles map to real workflows: **readonly/client** approximate client-facing access,
> **analyst/broker** the internal deal team, **admin** full platform control.
