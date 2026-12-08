# Progress log — Industrial Asset Risk Register

Chronological record of what was built, measured, and fixed. Newest last.

## 2026-11-12 — Sprint 1: foundations

- Problem statement decomposed (R1–R5) in `docs/planning/intent.md`; stakeholders saved: demo + report, 1–2 months, Windows/Docker
- Literature sweep (OpenAlex, 2024–2026): 37 papers across 6 themes; **all DOIs resolve** (HTTP 302, doi.org 2026-11-12); 2 venue mismatches corrected against Crossref (E6 → Safety Science, IJ-CIP expanded); journal index committed in `docs/research/literature-review.md`
- Gap analysis: open-source OT asset platforms exist (Industrace), academic L×I rigor exists (SWaT-validated fuzzy/SEIR/attack graphs) — the deployable likelihood×impact *register* did not (`docs/research/gaps.md`)
- Industrace v2.3.3 pinned, Docker deployed, upstream demo data seeded. **Result:** app at `https://localhost` (200 + db ok; Redis absent by design, health degraded-cosmetic)
- **`risk-register` module built:** ThreatLibrary / RiskEntry / RiskHistory + Alembic migration; explainable rule engine (KEV/CVSS/remote access/SL-gap → L; class/criticality/Purdue → I); REST API (`/risk-register`: CRUD, suggest, summary, matrix, CSV export, history); RBAC `risk_register` (admin 3 / editor 2 / viewer 1); 22 seeded ATT&CK-for-ICS threats; 12/12 rule tests

## 2026-11-12 — Sprint 2: verification and honest numbers

- Full API smoke: login 200, list/suggest/matrix/export/summary 200, create 201, patch 200, delete 204, post-delete 404 — `docs/verification.md`
- Seed expansion → **41 assets, 90 entries**; relocation by class into Main Production Plant; reseed variance documented (upstream demo seed isn't fully deterministic)
- **Matrix/summary consistency:** `/matrix` non-closed = 90 − 14 = 76; the apparent 51-vs-60 discrepancy was resolved formally (not a bug)
- `init_roles.py` root-cause fix: fresh DBs get `risk_register` permission (the bug silently produced 403s on every fresh stack)
- Frontend Docker build root-caused and fixed: node:18-alpine + `npm install` + host `node_modules` copied in = silent vite parse error → **node:20-alpine + `npm ci` + `.dockerignore`**; `--no-cache` rebuild verified

## 2026-11-12 — Sprint 3: features from the research

- **Bulk governance:** `POST /risk-register/bulk-status` (tenant-scoped, per-entry history, restore-verified); UI: multi-select + bulk bar
- **OT dependency blast radius:** 26 edges seeded idempotently; reverse-dependency chain on every entry; S7-1500 shows 4 affected / 3 critical / depth 2; dead-leaf assets report 0 honestly
- **Continuous reassessment:** recomputes suggestion from current state (`Current L4×I5=20 → Suggested L2×I5=10`); Apply = PATCH + refresh; stale hint via `overridden_by`
- **Print-ready audit view:** A4 landscape `@page`, chrome hidden, one Ctrl+P pass pending
- **Cohere design system** adopted for the module (`docs/design/design-system.md`): white editorial canvas, Deep Green masthead with in-band stats, research-table rows, flat heatmap, pill CTAs; Space Grotesk/Inter fallbacks; zero console errors; tests stay 46/46
- **Cell-click semantics fix:** matrix counts non-closed only ⇒ table cell-click now sends `status=non_closed` (8 = 8, verified)
- **Row-click bug found and fixed:** `@row-click` never opened the drawer; title cell is now an explicit button, row body = selection only

## 2026-11-13 — Sprint 4: docs coherence

- Tech stack verified live (`docs/engineering/tech-stack.md`): every running version observed in-container, licenses tabled, alternatives documented
- Report updated to the shipped feature set + reconciled numbers; .docx/.pdf regenerated; limitations honestly extended (print-unverified, font fallback)
- DECK updated: research extras, verified counts, reseed-variance note, build-fix claim

## 2026-11-13 — Waves A-E: app-wide Cohere rollout

- **Wave A** global layer (`cohere-global.css` imported once, ~13% fewer bytes than legacy dark): canvas #fbfaf7, near-black sidebar + coral active, pill CTAs, hairline tables, violet input focus, flat everywhere, no gradients — zero JS logic changes
- **Wave B** Dashboard (`/`): editorial masthead (white canvas, monumental type, 2px baseline), KPI strip as rule-separated research-table rows, unframed recent-changes list, severity-only color
- **Wave C** Assets list (`/assets`): masthead + editorial filter rail (mono labels) + research-table rows; selection bar; virtual column sorting unchanged; 49/49 tests
- **Wave D** Asset Detail (`/assets/:id`): underlined mono back-link, masthead (kicker + giant h1 + RISK SCORE rail), hairline meta strip, two editorial info grids, minimal ink-underline tabs (14 tabs kept), no horizontal overflow; print intact
- **Wave E** Login (`/login`): editorial split spread, Deep Green doorway band + white 22px form card (contact-form-card pattern), pill CTA; input/focus alignment verified live; 2px focus rings; `prefers-reduced-motion` safe; 390px no overflow
- **Wave G** Audit Logs (`/audit-logs`) — evidence-trail masthead + editorial filter rail + CSS-only cell styling (time right-aligned muted mono; action/entity uppercase; 15 rows verified; 0 console errors; backup tag `backup-pre-waveg`; limitation: raw `body-*` slots in BaseDataTable not forwarded for this table)
- **Wave H** Vulnerabilities list (`/vulnerabilities`) — masthead + research-table + fixed empty state (PrimeVue `emptyMessage` prop ignored in 3.38 → added `#empty` slot); KEV chip via `source === 'cisa'` (1,779 CISA KEV rows ingested into demo); CVSS `—` muted; severity outline chips; i18n keys added en/it (`strings.kicker`, `strings.kev`). Detail + Feeds deferred (540/500 lines) — Wave I
- **Wave I** Vulnerability Detail (`/vulnerabilities/:id`) — editorial masthead (CVE id kicker, Space Grotesk 64px h1, 2px hairline rule), severity-in-band stat strip, mono tabs; verified live on CVE-2026-124194 (title 64px Space Grotesk, tabs mono uppercase, body Inter, zero console errors)
- **Wave J** Vulnerability Feeds — pending (500 lines)
- **Wave F** Compliance (`/compliance`) — masthead, KPI rows, hairline gap table (live at :443 after frontend recreate; bundle hash index-35be47a6.js) — demo data intact (41/90, health db ok)
- **Wave H+1** Media enrichment — real product screenshots (docs/img/) as 22px media cards: Dashboard split-hero + Login doorway; image loading verified via DOM (`img.complete`/`naturalWidth`), zero console errors, no horizontal overflow; honest captions ('Main Production Plant (demo tenant)')
- **Wave F+** remaining routes (exports, sites, audit logs, print) — pending, in order
- **Incident (closed):** a stray `docker compose up` recreated the backend WITHOUT `.env.prod` → DB password mismatch → 401/500s everywhere (Wave E verified error path, flagged correctly). Backend recreated WITH env-file; db untouched; demo data intact. Rule: every compose call must use `-f docker-compose.prod.yml --env-file .env.prod`
- **Build note:** frontend now builds reproducibly (node:20-alpine, npm ci, .dockerignore) — the old path failed silently with a vite parse error

## 2026-11-15 — Sprint 5: algorithm audit + hardening

- **Rule-engine bug fixed:** unattended likelihood bonus no longer leaks to assets with remote access disabled; 18/18 tests (added 6 boundary/edge cases)
- **Security hardening:** rate-limit on register writes via upstream `slowapi` pattern; input length caps on title (255) / description (4000); KEV invariant comment; fail-fast guard on `changeme` in DATABASE_URL (production); compose `version:` line removed
- **Docs:** `docs/engineering/decisions.md` ADR-015 (rename-robust matching); tech-stack §4.1 build reproducibility; verification audit section; gaps §4.5 robustness note; intent.md cross-ref to report §6.5
- **Outer-repo commits:** decision log + complexity audit + verification refresh

## 2026-11-16 — Sprint 6: FOLIO visual redesign

- **New design layer:** `frontend/src/static/folio.css` replaces the Cohere surface treatment with warm paper, ink, a deep-green band, vermilion signal accent, earth-tone risk bands, self-hosted Geist / Geist Mono, square controls, rule-led composition and zero decorative shadows/gradients.
- **Shell:** app padding moved into a `.page-content` wrapper so the full-bleed pages can own their edges; body margin reset; sidebar is now a calmer *Index* rail (typographic wordmark, section labels, icon-led links, compact tenant/language/logout footer), collapsible to 64 px on desktop and an off-canvas drawer below 860 px with scrim, Escape close, `inert` while hidden and a fixed **Index** trigger.
- **FolioBand:** sticky 44 px masthead with folio number, running section, site/tenant, date, live dot, back-to-top and a real scroll-progress rule (window-scroll aware after the shell change).
- **Dashboard:** editorial hero (display numeral + exposure panel), rule-divided 4-column signal grids for exposure/attention/posture, recent-change ledger, dark register door; the duplicate alerts block was removed so the page ends on the defensible/compliance signals. Existing recalculation/API behaviour untouched.
- **Risk Register:** full-bleed masthead with four headline KPIs and two primary actions; exposure profile / treatment mix / hotspot (residual relief folded into the profile); 5×5 matrix with row/column totals; **quick views with live counts** (All / Critical / High / Open / In progress); one search field plus a **Filters** disclosure for the six advanced fields; contextual Export/Print; eight-column register table; filtered CSV export; swipe cue on mobile; print sheet preserved. Secondary metrics and columns were deliberately removed from the default view.
- **Login:** square paper form card, self-hosted type, fixed icon/input padding, band and CTA alignment; live preview image refreshed from the new build.
- **Validation:** `npm run build` green; 46/46 unit tests; `npm run i18n:validate` green; browser audit at 1600 px and 390 px (zero document overflow, drawer open/close, Italian locale switch, quick views with live counts, filter disclosure, filtered CSV URL, matrix cell filter, detail dialog, bulk selection, print media); refreshed `docs/img/risk-register.png`, `docs/img/dashboard.png`, `docs/img/login.png` and `docs/img/mobile-risk-register.png`.
- **Deployment:** production frontend image rebuilt (`docker compose -f docker-compose.prod.yml --env-file .env.prod build frontend`) and only the frontend container recreated; the served bundle (`static/index-f50d5a92.js`, `static/index-22298a3a.css`) contains the FOLIO tokens and simplified shell, while backend/db remained untouched.
- **Scope note:** upstream pages outside the demo path inherit the new tokens, typography, controls, tables, login and shell but keep their existing layouts.

## 2026-11-18 — Sprint 7: NOIR simplification

- **Palette pivot:** `folio.css` tokens moved from warm paper / deep green to a near-black canvas (`#080808`), white ink, pure-black band and sidebar, and a single vermilion signal (`#ff5c3c`). Colour is now reserved for risk, status, severity and live state; everything else is black, white or hairline grey. PrimeVue surface variables (`--surface-*`) were remapped so older tables, headers and cards inherit the noir shell instead of reverting to white.
- **Complexity reduction:** removed the hero kickers and reduced headline scales (`clamp(52px, 6.2vw, 92px)` on the register, `clamp(54px, 6.4vw, 96px)` on the dashboard); removed matrix row/column/grand totals, the hotspot card and the treatment bar chart (treatment is now one compact sentence); merged the dashboard's duplicated exposure section into the hero panel (three linked metrics) and made the posture row a smaller secondary signal grid. The dashboard now has three sections instead of five.
- **Dark component pass:** table headers/toolbars, tags, dropdowns, dialogs, toasts, the global search spotlight, login form, asset table chips, compliance scope note and remaining legacy white panels were retuned. Risk matrix cells are black-tinted with band-coloured counts rather than solid blocks.
- **Validation:** `npm run build` green; 46/46 unit tests; `npm run i18n:validate` green; browser audit at 1600 px and 390 px (zero document overflow, dark table headers, dark login, dark detail dialog, quick views, filter disclosure, filtered CSV URL, assets/compliance/vulnerabilities sanity pass); refreshed `docs/img/risk-register.png`, `docs/img/dashboard.png`, `docs/img/login.png` and `docs/img/mobile-risk-register.png`.
- **Deployment:** production frontend image rebuilt and only the frontend container recreated; served bundle `static/index-9117d4a6.js`, `static/index-c5d1ad95.css` contains the noir tokens and theme metadata. Backend/db remain untouched.

## 2026-11-18 — Sprint 8: system-design hardening

- **Exact pagination:** `GET /risk-register` remains a bare array but now returns `X-Total-Count`; list/count/export share one filter builder. Filtered pages no longer borrow the unfiltered total (Critical is `24 risks`, `page 1 / 1`; the old heuristic said 1 / 2). Frontend falls back to the heuristic if the header is absent. ADR-016.
- **Shareable views:** quick view, search, advanced filters, matrix cell, sort, page and page size are encoded as a canonical query (`?band=critical`, `?page=2`, `?search=PLC`, `?likelihood=5&impact=5`, `?sort=...&dir=...`, `?rows=100`). Decoding is allowlisted, sync uses `router.replace` with an applying guard, and a header **Copy view link** action copies the current URL. ADR-017. CSV export now accepts the active `sort_by`/`sort_dir`, so the downloaded file matches the table order.
- **Initial-load performance:** 33 static page imports in `router.js` were replaced by route-level dynamic imports (Login stays eager). Initial JS fell from **3.32 MB / 885 kB gzip to 829 kB / 248 kB gzip**; page chunks load on first navigation. ADR-019.
- **Keyboard entry:** a focus-visible **Skip to content** link now targets `#main-content`; verified with Tab → Enter (active element becomes the page content). Authenticated route changes move focus to the page region, while query-only register updates preserve the focused search input.
- **Per-page optimization:** the asset communications graph was replaced with a lightweight SVG renderer. The Communications tab no longer pulls `vis-network`; the 622 kB library remains only on Network Map. The tab is 376 kB and renders from the same nodes/edges contract; the Login media card now uses a valid `figure > img + figcaption` structure.
- **Design decisions documented:** ADR-018 records the NOIR/progressive-disclosure decision (semantic-only colour, removed totals/hotspot/treatment bars, merged dashboard exposure); ADR-016/017/019 record the API, URL and code-splitting trade-offs.
- **Validation:** backend `py_compile`; live API header checks (90 / 38 / 24 / 90 across filters); browser checks for quick views, page 2, search, sort, cell URL, rows page size, copy-link toast, sorted export URL, deep-link reload and lazy routes; zero document overflow; `npm run build` green; 49/49 tests; i18n green.
- **Deployment:** backend and frontend images rebuilt with the env-file; backend recreated for the count header, frontend recreated for lazy routes and URL state. Served frontend `static/index-03246db4.js` / `static/index-dcf31709.css`; initial index chunk 829 kB raw / 248 kB gzip.
- **Ops check:** after a Docker Desktop restart the backend came up with empty `ENCRYPTION_KEY` / `SECRET_KEY` values and failed closed; it was force-recreated with `--env-file .env.prod`, both secrets verified non-empty (44 / 69 chars), and `/api/health` plus login returned 200.

## Open items (owner = user/team)

- Print-view spot-check · admin credential rotation · screenshots · backup video
- Report format spec → final formatting · 37 papers' content read-through
- **Target state:** tag `v1.0-el-demo` = working tree at time of submission

