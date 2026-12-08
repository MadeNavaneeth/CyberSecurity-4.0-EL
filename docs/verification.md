# Verification — smoke tests and demo checks

**Date:** 2026-11-12 · **Status:** Module complete, NOIR UI pass + system hardening verified
**Last updated:** 2026-11-18

## 0.1 Algorithm & backend audit — 2026-11-13 (fresh sprint)

Deep-read of `backend/app/services/risk_register_rules.py`, `crud/risk_register.py`, blast/reassess routers.

**Findings and fixes**
- **Rule-engine bug (real):** the `remote_access_type == 'unattended'` likelihood bonus leaked to assets with `remote_access: false`. Fixed in module commit `8c7046b`; table-driven expectation updated; `TestSuggestedInteraction` added (KEV monotonicity, CVSS boundary ladder 7.9/8.0/8.999/9.0/10.0, Purdue bonus only-exact-levels, SIS max clamp, traceable inputs). **18/18 tests green in live container.**
- **Test-harness bug:** a duplicated `unittest.main()` mid-file would have silently skipped new tests — removed; suite now runs all cases.
- **Security review (read-only):** every new route requires `require_permission('risk_register', N)` and passes through nginx TLS; ORM-only (no raw SQL); no embedded secrets; no parallel auth layer (upstream RBAC reused); list capped (`limit ≤ 500`); CSV formula-injection neutralized; tenant scoping everywhere checked by reading every query — no cross-tenant reads found.
- **Known, documented, unchanged:** `oper_score` duplicated upstream; Purdue cross-level connection check is a placeholder upstream (returns false); KEV is a `source='cisa'` proxy (documented best-effort, no dedicated boolean in Industrace vulnerability model); `blast-radius` N+1 risk accepted at demo scale (pg_trgm recommended for prod) — flagged, not patched, per no-upstream-refactor rule.
- **Deltas acknowledged:** fresh reseed shows upstream demo non-determinism (high band 26→18; critical/totals stable; reconciliation `total − closed = inherent sum` holds at 76).
- **Policy decisions codified:** `docs/engineering/decisions.md` ADR-008 (compose always via `--env-file`) and ADR-012 (reproduce-from-zero as the primary eval after the DB-password incident).

## 0.2 System-design hardening — 2026-11-18

**Exact pagination contract.** `GET /api/risk-register` now returns the same bare array plus `X-Total-Count`. Live checks with cookie auth:

| Request | HTTP | `X-Total-Count` | Rows |
|---|---|---|---|
| `?limit=1` | 200 | 90 | 1 |
| `?limit=1&status=open` | 200 | 38 | 1 |
| `?limit=1&min_inherent_score=15&max_inherent_score=25` | 200 | 24 | 1 |
| `?limit=50&skip=50` | 200 | 90 | 40 |

**Shareable register state.** Browser verification at 1600 px and 390 px:
- Initial `/risk-register` → `90 risks`, `page 1 / 2`.
- Critical quick view → `?band=critical`, `24 risks`, `page 1 / 1`, Critical tab active.
- Page 2 → `?page=2`, `90 risks`, `page 2 / 2`.
- Search `PLC` → `?search=PLC`, `21 risks`, `page 1 / 1`.
- Sort Score → `?sort=inherent_score&dir=asc`, survives reload.
- Matrix cell L5 × I5 → `?likelihood=5&impact=5`, `2 risks`, chip `Cell L5 × I5`.
- **Copy view link** copies the current URL and shows “View link copied.”
- `?rows=100` → 90 rows, `page 1 / 1`; `?rows=25&page=2` → 25 rows, `page 2 / 4`.
- Sorted export: `sort_by=inherent_score&sort_dir=asc` → 90 rows, scores 1→25; invalid sort → 400 `INVALID_INPUT`.
- Zero horizontal document overflow at 390 px; list request count matched user actions (no route-watch loop).
- Keyboard: Tab reveals **Skip to content**; Enter moves focus to `#main-content`. Route changes focus the page region; typing in the register search survives the URL replace (focus remains on `#rr-search`).
- Communications graph: rewritten as a lightweight SVG renderer and unit-tested (3 cases). Asset detail loads with zero errors; the tab no longer requests `vis-network`; Network Map remains the only consumer of that 622 kB library.

**Quality gates.** `npm run build` green; 49/49 frontend unit tests; `npm run i18n:validate` green; backend `py_compile` green. ADR-016/017/018/019 record the reasons and rejected alternatives.

**Initial-load performance.** 33 page components were statically imported by `router.js`; after converting every route except Login to `() => import(...)`, the initial `index` chunk fell from **3.32 MB raw / 885 kB gzip to 829 kB / 248 kB gzip**. Browser navigation across `/app`, `/assets`, `/risk-register`, `/compliance`, `/network-map` and `/audit-logs` produced zero console errors or failed chunk requests.

## 0. Environment

- Docker Desktop 4.x, daemon via `desktop-linux`, 16 GB RAM available
- Industrace pinned clone: `industrace/` branch `risk-register` (base: v2.3.3 `3a84ea4`)
- Stack: `docker compose -f docker-compose.prod.yml --env-file .env.prod up -d [--build]`
- Self-signed cert `industrace/nginx/ssl/{cert,key}.pem`; openssl-generated SAN: industrace.local, localhost, 127.0.0.1
- **Admin credential is the upstream default (`admin@example.com` / `Admin@123456!`) — rotate before submission/demo.** Set via UI on first login or reset via Industrace admin.

## 1. Baseline (already verified 2026-11-12)

| Check | Command | Result |
|---|---|---|
| Frontend serves | `curl.exe -sk -o NUL -w "%{http_code}" https://localhost/` | 200 text/html |
| Backend health | `curl.exe -sk https://localhost/api/health` | 200, db ok (redis unavailable — prod compose ships no Redis; cosmetic) |
| Migrations | backend logs | applied; empty DB → init; demo data seeded ("SYSTEM INITIALIZATION COMPLETED") |

## 2. Module integration (executed 2026-11-12 — results)

- `alembic upgrade heads` → **OK**; head = `create_risk_register_models`; tables `risk_entries`, `threat_library`, `risk_history` verified in psql
- `python -m app.init_data.seed_risk_register` → **22 threats + 60 demo entries**; re-run idempotent ("0 to create")
- `python -c "import app.main"` → **import ok**
- `python -m unittest tests.test_risk_register_rules -v` → **Ran 12 tests … OK**
- **Cohere restyle + build fix (2026-11-12, commit `c44df36`, tag `v1.0-el-demo`):** full editorial restyle of register module (white canvas, Deep Green masthead with in-band stats, research-table rows, flat matrix, Space Grotesk/Inter fallbacks, pill CTAs, underlined secondary actions). Live eyeball verified, zero console errors, 46/46 tests, i18n ok. Build: standard compose path now reproduces the image end-to-end (node:20-alpine + npm ci + .dockerignore — previously `npm install` in node:18-alpine + host node_modules copy produced a silent vite parse error). Served bundle spot-checked: chunks RiskRegister-334d39cc.js/0c19b0b9.css carry the redesign (rr-masthead, research-table, hex tokens). One known mismatch: matrix cell (4x4) shows 8 counts while the 4x4 filtered table lists 10 rows — both endpoints unchanged; flagged for later reconciliation.
- **OT blast radius + continuous reassessment (2026-11-12, commit `07311f0`, tag `v1.0-el-demo`):** 26 OT dependency edges seeded (idempotent) — SCADA Server blast radius honestly reports 0; S7-1500 entry shows **4 dependents / 3 critical / depth 2** (SCADA Server, Data Historian, OPC UA Gateway, Historian Backup Server) with risk chips linking to asset pages. Re-assess panel: Current L4×I5=20 → Suggested L2×I5=10 with factor breakdown; Apply PATCHes and refreshes drawer+row; baseline restored after test via API PATCH (19 extra history rows on 1 entry — append-only, acceptable). Row-click regression FOUND: `@row-click` never opened the drawer (PrimeVue selectionMode=multiple swallows it; verify by real mouse input, not synthetic JS clicks); fixed by making the title cell an explicit button, row body = selection only.
- **Bulk governance + print view (2026-11-12, commit `3e93137`, tag `v1.0-el-demo`):** `POST /api/risk-register/bulk-status` (ids 1..500, tenant-scoped, per-entry history, 400 on empty apply, restores baseline: verified via real mouse-driven UI flow select → apply → restore → open 38 / in_progress 18 / mitigated 12); bulk-action bar on the register table (selection clears on reload, no stale ids); Print button + A4-landscape `@page` print CSS (shell chrome/cards/filters/matrix hidden, compact audit sheet; date + open-risk total + filtered-view flag in print header); frontend build OK, 46/46 tests, i18n validated. NOTE: synthetic JS clicks hit detached table nodes — always verify via genuine mouse input.
- **Asset-detail integration + aging (2026-11-12, commit `767ab96`):** `/summary` now returns `overdue` (24), `due_30d` (7), `by_month` (zero-filled Jun-Nov 2026); cross-checked vs psql. Risk Register tab added to BOTH asset pages: `/assets/:id` (live route; TabPanel after Risk, label `assets.macroSections.riskRegister`, verified in browser: tab visible, panel renders 4 entries for SCADA Server, mean inherent 11.5, Open full register deep-link goes to `/risk-register?asset_id=...`) and `/assets-new/:id` (lazy macrosections panel). Register page: 6th overdue accent card with `due_30d` caption + 6-bar `by_month` sparkline. Visual QA pass (dead Tailwind classes, focus-visible rings, overdue contrast). Frontend tests 46/46; i18n validate passed; build OK; note the i18n validator does not scan the riskRegister namespace (pre-existing gap).
- **Seed expansion (2026-11-12, commit `97acc3a`):** `python -m app.init_data.seed_demo_expansion` → 26 assets (class-diverse: 4 PLC, 3 RTU, 3 HMI, 3 IED Relay, 6 server-class + 1 OT DC + 1 event collector + 1 patch server, 4 sensors, 3 network) + 30 entries (8 critical, 5 closed); idempotent re-run; assets relocated to Main Production Plant by class (PLCs→Assembly Line A; RTUs/IEDs→Assembly Line B; HMIs/servers/security→Control Room; sensors→Assembly Line A; switches→Control Room). Final: **41 assets, 90 entries**; matrix re-captured and reconciled (90 − 14 closed = 76 = inherent cell sum). **Fresh-clone reseed (2026-11-12, from zero after `down -v` + init + re-seed):** 41 assets / 90 entries / 14 closed / by_month/overdue identical; high & means differ from pre-wipe observation (26→18; 10.44→9.91) — upstream demo seed not fully deterministic; current histogram verified self-consistent via psql. Zero-touch path now works: fresh DB → login → summary 200 (risk_register granted via init_roles templates, fixed in the same commit). Use `docs/engineering/setup.md` verbatim for grading. Latest summary: `{total:90, open:38, critical:24, high:18, by_status:{open:38,in_progress:18,mitigated:12,accepted:8,closed:14}, by_treatment:{mitigate:57,accept:15,transfer:11,avoid:7}, mean_inherent:9.91, mean_residual:4.90, overdue:24, due_30d:7}`
- Matrix reconciliation: `/matrix` counts non-closed entries only (60 total − 9 closed per summary `by_status` = 51 non-closed = inherent cell sum). Endpoints consistent.
- API smoke (via nginx, cookie auth, admin@example.com): login **200**; `GET /risk-register?limit=2` **200** (60 rows); `/matrix` **200** `{inherent:[[1,1,0,1,8],[0,3,0,1,10],[1,1,2,3,3],[0,2,2,4,2],[3,0,1,0,2]], …}`; `/summary` **200** `{total:60, open:24, critical:15, high:17, mean_inherent:9.88, mean_residual:5.79, …}`; `/suggest` **200** (HMI example: L=1 via attended remote access, I=5 via class HMI + Purdue 0 bonus); `/export.csv` **200**, 61 lines, RFC-4180, formula-injection-safe; create **201**; patch **200**; history **200**; delete **204**; post-delete get **404** `RISK_ENTRY_NOT_FOUND`
- RBAC in place: `risk_register` section (admin 3 / editor 2 / viewer 1); existing tenant roles updated (one pre-existing silent-noop bug in `update_roles_permissions.py` fixed — new-dict assignment instead of in-place JSON mutation)
- Frontend: `npm run build` ✓ (RiskRegister chunk 65.5 kB); `npm run test:unit` 46/46 pass; `npm run i18n:validate` pass; routes `/risk-register` with `requiresPermission: 'risk_register'`; sidebar entry visible to admin
- Known seam fixed post-lanes: summary keys aligned (`critical`/`high`), category enum aligned to backend (`unauth_access|malware|firmware|network|insider|supply_chain|hw_failure|other`), matrix indexing confirmed identical both sides
- **Module committed on `risk-register` branch: `388759d`** (initial) and **`bcf45b5`** (server-side `likelihood=`/`impact=` + `min_inherent_score`/`max_inherent_score` filters — the band filter previously sent `min_score`/`max_score`, which were silently ignored; now: band=critical returns exactly 15 rows, 5×5 cell click returns 2 rows, export.csv honors the same params)

```powershell
cd "D:\Projects\CyberSecurity 4.0 EL\industrace"
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build backend frontend nginx
docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T backend alembic upgrade heads
docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T backend python -m app.init_data.seed_risk_register
docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T backend python -c "import app.main; print('import ok')"
docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T backend python -m unittest tests.test_risk_register_rules -v

# API smoke
curl.exe -sk -c "$env:TEMP\rr_cookies.txt" -X POST https://localhost/api/login `
  -d "email=admin@example.com&password=Admin@123456!"
curl.exe -sk -b "$env:TEMP\rr_cookies.txt" "https://localhost/api/risk-register?limit=3"
curl.exe -sk -b "$env:TEMP\rr_cookies.txt" https://localhost/api/risk-register/matrix
curl.exe -sk -b "$env:TEMP\rr_cookies.txt" https://localhost/api/risk-register/summary
curl.exe -sk -b "$env:TEMP\rr_cookies.txt" -o "$env:TEMP\register.csv" -w "csv http=%{http_code} bytes=%{size_download}\n" https://localhost/api/risk-register/export.csv
```

## 3. UI acceptance pass — 2026-11-12 (ego-browser, agent-driven, DOM-semantic)

App at `https://localhost` (cert interstitial accepted in the agent browser's dedicated Chromium profile; no system trust changes). Login `admin@example.com` OK → sidebar shows Risk Register → `/risk-register`:

- Summary cards render real numbers (38 open / 24 critical / 26 high / 10.4 vs 5.0 means) ✅
- 5×5 matrix renders all L×I cells with counts from the live DB ✅; clicking the L5×I5 cell applies filter `likelihood=5&impact=5` → chip "Cell L5 × I5" + table narrows to the 2 entries (list shows "Modify Parameter — SCADA Server", 25 / 5×5 / Accept / Open) ✅; "Clear all" present ✅
- Detail drawer opens from a row → all fields render (INHERENT 25 "Critical", RESIDUAL —, asset link, CATEGORY, DUE DATE, CREATED/UPDATED, EXISTING CONTROLS, HISTORY list) ✅
- New entry dialog → asset dropdown lists all 41 options → selecting "SCADA Server" + **Suggest** fills L=2 ("Unlikely") × I=5 ("Catastrophic"), inherent 10, and renders "Why this suggestion" (LIKELIHOOD FACTORS incl. "Connections +2", "Final …") ✅; closed without saving ✅
- CSV export through the real cookie session: `page.fetch('/api/risk-register/export.csv')` → 200, 36 225 bytes, 91 lines, RFC-4180 header ✅ (saved as `docs/img/risk-register.csv`)
- **Screenshots NOT captured this session**: `Page.captureScreenshot` timed out consistently (high-level and raw CDP) in the agent environment; screenshots must be grabbed locally by a human (5 shots, per §4).
- No console/page errors observed; PrimeVue table + dialogs behaved correctly throughout.



Login → sidebar "Risk Register" → verify: summary cards populated → 5×5 heatmap click → table filters → open drawer → edit entry (change status) → refresh shows persistence → history tab shows change → New entry with "Suggest" auto-fill → Export CSV downloads.

## 4. Report evidence to capture

- Screenshots: register view, heatmap before/after an edit, detail drawer with suggestion inputs, CSV in Excel, API docs at `https://localhost/docs` (only if EXTERNAL_API_DOCS_ENABLED were true — it is false in prod; use Swagger via dev compose or screenshot the OpenAPI JSON instead)
- `pytest` output; `git log --oneline` of the module branch; `docker compose ps`
