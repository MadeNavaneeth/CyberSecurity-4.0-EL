# Solution — architecture & design

**Date:** 2026-11-12 · **Status:** Draft v1 · **Implementation not started**

## 1. Overview

Two layers, one product:

```
┌────────────────────────────────────────────────────────────┐
│  OUR LAYER — Risk Register module (additive, ~new code)    │
│  ┌───────────────┐  ┌────────────────┐  ┌───────────────┐  │
│  │ risk_entries  │  │ Rule engine    │  │ Vue views     │  │
│  │  (new table)  │  │  (suggest L/I) │  │  Register     │  │
│  │  Alembic mig. │  │  explainable   │  │  Heatmap 5×5  │  │
│  └──────┬────────┘  └───────┬────────┘  │  Export CSV   │  │
│         │ REST API          │            └───────────────┘  │
├─────────┴───────────────────┴──────────────────────────────┤
│  BASE — Industrace v2.3.3 (pinned, unmodified core)        │
│  FastAPI · SQLAlchemy · Vue 3 · PostgreSQL 15 · Docker     │
│  Assets · Purdue levels · Sites/Areas · CVEs · 62443 zones │
│  Business criticality · Dependencies · Audit · Print/PDF   │
└────────────────────────────────────────────────────────────┘
```

Design rules:
1. **Additive only** — new tables, new routes under `/api/v1/risk-register`, new Vue route;
   core Industrace files untouched (upgrade path stays `git pull`-clean).
2. **Explainable automation** — every suggested L or I lists its inputs; human override
   always wins and is logged (ISO 27005 monitoring; FRAPE-style explainability).
3. **Standards-mapped** — data model mirrors NIST SP 800-30 (threat × asset × L × I ×
   treatment) and IEC 62443-3-2 (zones, SL gap as likelihood/impact driver).
4. **Demo-first** — seeded plant scenario so every screen is populated on day one.

## 2. Data model (new)

`risk_entries`
| Column | Type | Notes |
|---|---|---|
| id | UUID PK | |
| tenant_id | FK | Industrace multi-tenant |
| asset_id | FK → assets | required |
| threat_id | FK → threat_library | seeded from ATT&CK for ICS |
| title / description | text | e.g. "Unauthorized command via Modbus (T0855)" |
| category | enum | unauth_access / malware / firmware / network / insider / supply_chain / hw_failure / other |
| likelihood | smallint 1–5 | suggested, overridable |
| impact | smallint 1–5 | suggested, overridable |
| inherent_score | int generated | likelihood × impact (1–25) |
| existing_controls | text[] | e.g. {network segmentation, read-only mode} |
| residual_likelihood / residual_impact / residual_score | ints | after controls |
| treatment | enum | mitigate / accept / transfer / avoid |
| owner | FK → users | |
| status | enum | open / in_progress / mitigated / accepted / closed |
| due_date | date | |
| l_inputs / i_inputs | JSONB | the exact factors used (audit) |
| overridden_by | FK → users, nullable | who overrode the suggestion |
| created_at / updated_at | timestamptz | |

`threat_library` (seeded, ~20 entries) — technique-aligned examples:
- T0831 Modbus/TCP write to PLC holding registers
- T0855 Unauthorized command message / rogue master
- T0886 Remote services to HMIs
- T0862 Supply chain compromise of engineering workstations
- T0816 DoS of network devices (switches/RTUs)
- Firmware tampering on IEDs / RTUs
- Credential theft from historian/SCADA servers
- Spoofed DNP3 outstation responses
(+ vendor advisories mapped in seed data.)

`risk_history` — immutable snapshots on every save (who/when/old→new); auditable register,
independently of Industrace's generic audit log.

## 3. Rule engine (suggestion, not automation-of-record)

**Likelihood (1–5) from:**
```
base 1
+2  if asset has critical/high CVE actively exploited (CISA KEV)
+1  if max CVSS v4 ≥ 8.0        (+2 if ≥ 9.0)
+1  if remote_access enabled    (+1 more if remote_access_type == unattended)
+1  if internet/OT-DMZ exposure or ≥5 external connections
+1  if IEC 62443 SL actual < target (gap ≥ 1 level)
clamp 1..5
```
Rationale: conservative, deterministic, each +1 documented. CVSS/KEV data from
Industrace's vulnerability module; SL gap from the 62443 compliance module (when enabled).

**Impact (1–5) from:**
```
asset class base:  SIS/safety PLC 5 · PLC/RTU/IED 4 · HMI/engineering WS 4
                   SCADA/historian server 4 · network device 3 · sensor 2
+1  if business_criticality == high/critical
+1  if purdue_level ≤ 1 (Level 0/1/2 process-adjacent)
× asset-class multiplier? No — additive, documented, capped at 5.
```

**Residual** = same 1–5 scales after `existing_controls` applied; control-effectiveness
lookup table (e.g. segmentation −1 L, read-only mode −1 L, MFA −1 L). All constants live
in one config module with comments — reviewers can audit them, examiners can question them.

**No hidden weights. No ML. No external calls at scoring time.**

## 4. API (new, additive)

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/risk-register` | list w/ filters: asset_type, class, likelihood, impact, status, owner, treatment, search, sort |
| POST | `/api/v1/risk-register` | create (accepts overrides or `suggest:true`) |
| GET/PATCH/DELETE | `/api/v1/risk-register/{id}` | read / update (logs history) / delete |
| POST | `/api/v1/risk-register/suggest` | preview suggested L/I for (asset, threat) |
| GET | `/api/v1/risk-register/matrix` | 5×5 aggregation counts |
| GET | `/api/v1/risk-register/summary` | totals: open, critical (≥15), high (10–14), mean scores, by class/treatment/status |
| GET | `/api/v1/risk-register/export.csv` | RFC-4180 CSV, formula-injection-safe |
| GET | `/api/v1/risk-register/{id}/history` | audit trail |

## 5. Frontend (Vue 3, new route `/risk-register`)

- **Register view:** sortable table, filter bar (class, asset type, status, treatment,
  owner, score band), inline badges, row → detail drawer (suggestion inputs, history).
- **5×5 heatmap:** CSS grid; cells colored green→red; click → register pre-filtered to
  that L×I cell; toggle inherent/residual.
- **Summary cards:** open count, critical, mean inherent vs residual, % treated on time.
- **Asset integration:** asset detail gains "Risk Register" tab (entries for this asset +
  add-entry button).
- **Export:** CSV button; PDF via existing Industrace print kit if time allows.

## 6. Demo scenario ("Main Production Plant" — seeded)

3 sites exist upstream; extend demo seed:
- 1 Siemens S7-1500 PLC (AS-300 line, Purdue L1, safety-adjacent) → high inherent risk
- 1 Rockwell ControlLogix PLC + 2 Modbus RTUs (pumps/valves)
- 2 IED relays (feeder protection, DNP3)
- 2 HMIs (main + local), 1 historian server + 1 SCADA server
- ~12 sensors (temp/pressure/flow), 3 network devices (managed switches, OT DMZ router)
- ≥50 register entries: mix across classes/statuses/treatments, 3–4 "critical" (L≥4,I≥4)
- Result: heatmap populates, filters demo well, auditor sees realistic workflow.

## 7. Testing & verification

- Backend: pytest — rule engine unit tests (table-driven), API integration tests,
  migration up/down, CSV injection safety.
- Frontend: build + lint; manual script for demo path.
- E2E smoke: `docker compose up` → login → register page loads with seed data < 60 s.
- Evidence for report: screenshots of every screen, API docs at /api/docs, test output.

## 8. What is deliberately NOT in the build

- No modifications to Industrace core scoring (we show both models side-by-side;
  report explains why L×I is the primary and their composite is context).
- No live CVE feed integration beyond what Industrace already bundles (demo uses seeded
  CVEs + KEV flags; live feeds documented as future work).
- No multi-plant RBAC redesign, no SSO, no probe redeployment.
- No claims of production readiness (report §Limitations says so explicitly).
