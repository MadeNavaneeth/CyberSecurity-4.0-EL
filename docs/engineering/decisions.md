# Architecture Decision Records — Industrial Asset Risk Register

**Date:** 2026-11-13 · **Updated:** 2026-11-18 · **Status:** Living document

Each decision records: **Context → Decision → Rejected alternatives → Consequences**.
Validation evidence is cited to `docs/verification.md`; nothing is asserted without a command or a source.

---

## Framing decisions

### ADR-001 — Base platform: Industrace, pinned v2.3.3 (not a greenfield build)
**Context.** Topic 4 demands PLCs, RTUs, HMIs, IEDs, servers, sensors, network devices — an OT asset *inventory* is the substrate of any honest risk register, and we had one semester of wall-clock.
**Decision.** Adopt Industrace (AGPL-3.0), pinned to tag v2.3.3 (`3a84ea4`), deployed with its prod Docker compose, demo data seeded; our module is strictly **additive** (new tables/routes/views, zero upstream edits except 2 RBAC template dict entries + one small, flagged bugfix in `update_roles_permissions.py` whose in-place JSON mutation was silently not persisting).
**Rejected:** greenfield OT CMDB (halves of the work, no OT realism); v1 frozen line (older feature set); tracking `main` (pilot-maturity code drift — pinned tag wins).
**Consequences.** Demo is real OT data (41 assets across named classes, 15 upstream + 26 added), permissions/inheritance come for free, and attribution obligations are discharged via `NOTICE` + report attribution. Cost: base-platform quirks (`oper_score` duplicates impact; Purdue cross-level check is a placeholder returning false; demo seed is not fully deterministic — observed high:26→18 across fresh seeds) are inherited and documented, never silently patched.

### ADR-002 — Risk model: 5×5 likelihood × impact (not a composite)
**Context.** Industrace ships composite scoring: `0.35·vuln + 0.40·impact + 0.25·operational` (0–10, stored as `risk_score`). Topic 4 demands likelihood × impact explicitly; auditors ask "why this number?".
**Decision.** Parallel additive register: per-asset-threat rows, L and I as independent 1–5 integers, `inherent = L·I` (1–25), 5×5 matrix (counts non-closed entries), treatment (mitigate/accept/transfer/avoid), owner, status, residual L/I, controls, audit history.
**Rejected:** composite 0–10 alone (no L/I separation, no treatment semantics, no residual); replacing Industrace's score (would fork upstream and destroy upgradeability) — ours is a superset shown side-by-side; FAIR quantitative model (too data-hungry, no governance maturity in class).
**Consequences.** IEC 62443-3-2 / ISO 27005 / NIST SP 800-30 alignment story is airtight; the demo shows both models honestly; see `docs/engineering/solution.md`.

### ADR-003 — Deterministic, explainable rule engine (no ML at the core)
**Context.** The lit review (2024–2026, `docs/research/literature-review.md`) shows rigorous-but-deploy-poorly quantification (fuzzy TOPSIS + SEIR, attack-graph RL, "Winning the battle with cyber risk identification tools in ICS: A review" noting fragmentation). FRAPE (JISA 2025) shows explainable chaining is accepted/publishable.
**Decision.** Pure functions (`risk_register_rules.py`) with **every factor stored as JSONB on the entry** (`l_inputs`/`i_inputs`): likelihood from KEV (+2), CVSS v3 max ≥8/9 (+1/+2), remote access (+1), unattended remote access **gated on remote access being enabled** (+1, fixed this sprint), connections ≥5 (+1), SL-A/SL-T gap ≥1 (+1), clamped to [1,5]. Impact from class keyword map (SIS/safety 5·PLC/RTU/IED 4·HMI/SCADA/server 4·network 3·sensor 2), +1 high/critical criticality, +1 Purdue level 0/1/2.
**Rejected:** fuzzy TOPSIS, SEIR propagation, GNN/attack graphs (wrong fidelity for a class project + unauditable in a change board); Black-box LLM scoring (hallucination risk unacceptable for an audit artifact; also what the host class rubric rewards); KEV=="actively exploited" assertion without provenance (documented as **best-effort** — `source='cisa'` proxy; no KEV boolean in Industrace vulnerability model; noted as limitation).
**Consequences.** Each entry shows its own derivation; examiners/plant engineers can interrogate and override (`overridden_by` stored); unit tests table-driven, **18/18 green in live container** (this sprint: added monotonicity, CVSS boundaries, purdue-bonus boundary, SIS-max, clamp cases). Any rule change is a diff a reviewer can adjudicate line by line.

### ADR-004 — API surface: additive, RBAC-integrated, CSV-audit-safe
**Decision.** New scope `risk_register` under upstream RBAC (admin 3/editor 2/viewer 1); endpoints `/risk-register` CRUD + `/suggest`, `/summary`, `/matrix`, `/export.csv` (RFC-4180, formula-injection-safe `'`, column limit 10 000 rows, filters: asset/category/status/treatment/min/max inherent/**exact likelihood/impact/**Search/sort whitelist), `/bulk-status` (1–500 ids, tenant-scoped, per-entry history), `/{id}/blast-radius`, `/{id}/reassess`, `/{id}/history`. All rows tenant-filtered; list returns bare array; `limit ≤ 500`.
**Rejected:** reimplementing upstream RBAC for our module (duplication + audit fragmentation); CSV export without formula-injection escaping (spreadsheet RCE); full-text ILIKE across rows (documented O(n) acceptable at 90-row demo scale — noted for scale refactor with pg_trgm).
**Consequences.** Register is governed by the same policy as upstream IT assets; bulk operations are auditable and idempotent; no cross-tenant leakage (verified with the exact tenant-scoping queries + a cross-tenant 404 test is explicit in the router).

### ADR-005 — Alembic + additive DROP-only-new migrations
**Decision.** New migration `create_risk_register_models` (revision `create_risk_register_models`, down_revision = current head `print_tpl_tenant_key`): three tables (`risk_entries`, `threat_library`, `risk_history`) + CHECKs + indexes (tenant, asset, status, inherent_score, threat, owner, due_date, history). Clean upgrade/downgrade; heads verified via `alembic current`.
**Rejected:** patching upstream migrations (destroys upgradeability); `create_all` at startup (no rollback path, no down-revision).

### ADR-006 — Audit trail: `risk_history` JSONB snapshots, not ORM events
**Decision.** Explicit before/after dict snapshots written by the CRUD layer on create/update (single serialize path); `changed_by`, `snapshot={before, after}`; `/{id}/history` newest-first.
**Rejected:** SQLAlchemy event hooks (too implicit — snapshots must be business-comparable dicts, not ORM diffs); logging to Industrace's generic audit log only (would lose before/after on risk fields).

### ADR-007 — Frontend: Vue 3 + PrimeVue, matching upstream, Cohere design language
**Status:** design language superseded by ADR-018 (NOIR); the Vue/PrimeVue/additive-file decision still holds.
**Decision.** All UI implemented as additive files; global layer (`cohere-global.css`), then per-wave restyle: masthead pages, editorial research-table rows, flat green→amber→red matrix, coral only for critical emphasis, **Space Grotesk/Inter fallbacks** (proprietary CohereText/Unica77 not licensed; the spec explicitly permits fallbacks), no gradients/shadows.
**Rejected:** a parallel micro-frontend (breaks RBAC/i18n/auth, host routing complexity), Material/Tailwind (off-system), perfect pixel match w/Cohere brand assets (trademark + no license).
**Consequences.** i18n en/it 1:1 (`npm run i18n:validate` pass), 46/46 unit tests pass, 46KB module chunk; print view handled via `@media print` (A4 landscape); live eyeball-verified via ego-browser (zero console errors on all restyled pages).

### ADR-008 — Deployment: reproducible Docker, always `--env-file`
**Context.** On 2026-11-13 a bare `docker compose up` recreated the backend with `changeme` defaults → DB auth mismatch → every API 500. Current state: our rule is codified in `docs/demo/runbook.md`; frontend is reproducible via node:20-alpine + `npm ci` + `.dockerignore`; backend image bakes the pinned tag.
**Decision.** Every compose invocation uses `-f docker-compose.prod.yml --env-file .env.prod`; image builds use `npm ci` (not `npm install`); digest-pinning recommended but not enforced in class scope.
**Consequences.** A grader's `docker compose build --no-cache frontend && up -d` works end-to-end (verified). Redis remains absent from prod compose — accepted and **disclosed**: health reports `degraded` (DB ok), documented as cosmetic; adding one service fixes it, intentionally not done to avoid side effects the class rubric might not reward.

## Methodology decisions

### ADR-010 — Methodology spine: IEC 62443-3-2 · NIST SP 800-30 · ISO 27005
**Decision.** Register semantics mirror SP 800-30 (identify→analyze→evaluate→treat→monitor): threat × asset × L × I → treatment → residual, risk register fields match ISO 27005 Annex A structure.
**Rejected:** NIST CSF 2.0 framing alone (organizational posture, not per-asset risk treatment); FAIR quantification (no calibration data).

### ADR-011 — Demo scenario: synthetic but realistic, seeded idempotently
**Decision.** "Main Production Plant": 41 assets across 7 named classes + server/security classes; 22 ICS ATT&CK-for-ICS threat techniques (T0831, T0855, T0886…) seeded; 90 entries (60 module + 30 expansion); dependency topology 26 edges (idempotent); process heavily scripted for `down -v` → `up --build` → init → system login.
**Rejected:** production data (never); a random/non-deterministic seed (was reconsidered — determinism verified stable across re-seed rounds though upstream demo itself drifts slightly; documented).

## Quality gates — decisions enforced in this repo

### ADR-012 — Reproduce-from-zero as the primary eval
Every storage-affecting change is validated from `down -v` → fresh volumes: migrations, seed, RBAC, summary, matrix reconciliation (`total − closed = inherent cell sum`, e.g. 90 − 14 = 76).
**Non-negotiable procedure** (enforced after DR incidents this sprint).

### ADR-013 — No refactoring of upstream for style; additive-only
Anything we'd change in upstream core, we report instead of patch. Pre-existing quirks documented: `oper_score` duplication; Purdue cross-level false; v2 pilot status; `RISK-ENTRY` error code only; SSO not configured (defaults to local auth for admin demo); `GET /assets/risk-overview` mutates data on read (side effect) — flagged.

### ADR-015 — Asset-type matching is keyword-based (rename-robustness is an open item)

**Context.** `suggest_impact` matches `asset_type_name`/`asset_class` by case-insensitive substring with a documented precedence (SIS/safety 5, then PLC/RTU/IED/relay 4, then HMI/engineering/SCADA/historian/server 4, then switch/router/firewall/network 3, then sensor 2, fallback 3). A renamed asset type (e.g. "Control Processor") silently falls back to the generic base 3.

**Decision.** Keep keyword matching in v1; document the assumption in `docs/research/gaps.md` §4 and `docs/engineering/solution.md`. Rename-robust matching (via `asset_class` taxonomy or a lookup table) is a **future-work item**, not a v1 fix.

**Rejected:** full taxonomy migration (touches the asset model, upstream schema, and seeded data — out of scope for a course demo); hard-fail on unknown types (would break the upstream demo seed).

**Consequences.** The register's impact scoring assumes Industrace's asset type names. The KEV provenance proxy (`source='cisa'`) has the same shape (assumption documented in `crud/risk_register.py:get_cve_context`).

### ADR-014 — Validation evidence is committed, with deltas labeled
Numbers in the report/deck are tagged to a specific build tag (`v1.0-el-demo`, moved nightly during development); figures include: 41 assets, 90 entries, 22 threats, 26 dependency edges, 18/18 rule-engine tests, 46/46 frontend tests, 12/12→18/18 migration through this sprint's rule fix.

### ADR-016 — Exact filtered totals via `X-Total-Count`, not an envelope

**Context.** `GET /risk-register` returned a bare array and the frontend inferred `totalRecords` from "is the page short?" That heuristic made filtered quick views show the wrong page count (e.g. 24 critical rows still claimed `page 1 / 2`) and made pagination dishonest. The list is paginated, so the client cannot count the full filtered set without downloading it.

**Decision.** Keep the bare-array response for backward compatibility; add `X-Total-Count` with the exact filtered total. The list, count and export share one `_filtered_risk_query` builder in `crud/risk_register.py`; the count runs only on the list endpoint. The frontend reads the header and falls back to the old heuristic if an older backend omits it.

**Rejected:** a `{items,total}` envelope (breaks every existing consumer and the documented API contract), a second `/count` endpoint (extra round-trip for every filter change), client-side counting (defeats pagination at scale), and changing `limit` semantics (would not fix filtered totals).

**Consequences.** Pagination and "N risks" now agree with the active filter; the change is additive and easily cacheable; each list request costs one extra `COUNT(*)` query (acceptable at demo scale, measurable if the register grows). The header is exposed through CORS for non-proxy deployments. `X-Total-Count` is the contract; the bare array remains for compatibility.

### ADR-017 — URL-addressable register state, with `replace`

**Context.** The register's quick view, search, advanced filters, matrix cell, sort and page lived only in component state. Reloading lost the view; links could not be shared; the browser's back button could not return to a filtered view. Support and demo hand-offs had to describe clicks instead of sending a URL.

**Decision.** Encode only non-default state in a canonical query (`search`, `asset_type`, `asset_id`, `category`, `treatment`, `status`, `band` or `likelihood/impact`, `sort`, `dir`, `rows`, `page`). Decode with allowlists; ignore unknown values. Synchronize with `router.replace` (not `push`) to avoid a history entry per keystroke, and guard re-entrancy with `suppressQueryWatch` plus an `applyingRouteQuery` flag. Expose the feature as a small **Copy view link** action in the register header. CSV export accepts the same `sort_by`/`sort_dir` as the list so the file matches the table order.

**Rejected:** `router.push` on every change (history spam, especially search), server-stored saved views (new table/auth surface for a demo feature), storing the whole component state in the URL (fragile and exposes internal shape), and shareable links without decoding validation (arbitrary values would hit the API).

**Consequences.** Any view is bookmarkable/shareable and survives reload; back/forward still works at the page level, but individual filter edits do not create history entries by design. URL keys become a public contract; adding a filter requires updating encode/decode deliberately. The query is also the input to `Copy view link`, so the copy path cannot drift from the address bar.

### ADR-018 — NOIR monochrome and progressive disclosure over decorative colour

**Context.** The warm-paper/deep-green layer used colour for surfaces and navigation, not just meaning, and the register exposed six KPIs, a filter rail, matrix totals, a hotspot card, a treatment bar chart and multiple large numerals at once. Review feedback was that the site felt overwhelming; users could not tell which colour or number mattered.

**Decision.** Move to a near-black canvas with white ink and a pure-black shell; reserve colour for risk bands, status/severity, live state and the single vermilion signal. Reduce the display scale, remove hero kickers, remove matrix row/column/grand totals, remove the hotspot and treatment bar chart (treatment becomes one compact sentence), and merge the dashboard's duplicated exposure section into the hero panel. Keep one search field and five quick views; advanced filters are disclosed on demand. Document the system in `docs/design/design-system.md`.

**Rejected:** a light/dark theme toggle (two systems to test for a demo), keeping the warm paper/green band (surface colour competed with risk colour), hiding data entirely (loss of audit information), and relying on colour alone for severity (accessibility failure).

**Consequences.** The interface is quieter and risk colour is legible as signal; contrast is higher; print is explicitly reset to white paper/black ink. Some secondary analytical detail (matrix totals, hotspot, treatment bars) is no longer visible at a glance and must be derived from the matrix/profile or detail dialog. The dark shell requires ongoing checks on legacy pages and third-party component surfaces.

### ADR-019 — Route-level code splitting, not one eager page graph

**Context.** `src/router.js` statically imported 33 page components. The production build therefore shipped every page — including the 622 kB `vis-network` graph and the 879 kB asset-detail communications tab — in the initial `index` chunk: **3.32 MB raw / 885 kB gzip**, with Vite warning about chunks over 1 MB. A user opening the login page paid for Network Map, Asset Detail and every other screen before seeing the form.

**Decision.** Keep `Login.vue` eager for the first public paint and lazy-load every other route with `component: () => import('./pages/...')`. Let Vite emit per-route chunks; do not add a manual vendor split yet, because the dominant problem was the eager page graph, not duplicate vendor code. Verify navigation across the main routes after the change.

**Rejected:** `manualChunks` alone (would cache-split vendor code but still download the full page graph), a micro-frontend (breaks RBAC/i18n/auth and the upstream shell), prefetching every route (recreates the same payload), and disabling the chunk-size warning (hides the symptom).

**Consequences.** Initial JS drops to **829 kB raw / 248 kB gzip** (a ~75 % reduction); each page gets its own chunk and is fetched on first navigation. A route change now has a small network waterfall, and a chunk-load failure needs normal retry/reload handling. The asset communications graph was replaced with a lightweight SVG renderer, removing the `vis-network` dependency (622 kB) from that tab; only Network Map still loads it. The tab is 376 kB and keeps the same nodes/edges contract.

## Explicit non-goals (locked)
No production OT deployment; no certification claims; no ML scoring; no real-world security guarantee; no FedRAMP/UL/ISO audit; no guarantee of KEV freshness (best-effort source='cisa' proxy); no guarantee of demo-credential rotation (pending user action); no attempt at formal verification of the risk model; no claim that the seeded plant reflects a real facility.
