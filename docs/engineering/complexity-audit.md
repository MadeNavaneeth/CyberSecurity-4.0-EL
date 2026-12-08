# Complexity & Assumption Audit — Industrial Asset Risk Register

**Scope:** read-only audit of the risk-register module, the restyled frontend, and the docs. No files were modified to produce this report except this deliverable.

**Audited against:** branch `risk-register`, tag `v1.0-el-demo` = `02079e8`, outer docs repo + `industrace/` clone.

---

## Summary

1. **The module is honest and additive.** It touches exactly three backend files in `app/` (`main.py` 2 lines, `rbac_permissions.py` 14 lines, `init_roles.py` 3 lines) plus `update_roles_permissions.py` (14 lines, including a fix of an upstream silent no-op). Everything else lives in new files; `git diff --stat` against `3a84ea4` is the evidence of "we didn't break upstream."
2. **The biggest real complexity is in `RiskRegister.vue`** (~1,000 lines, ~324-line CSS block, 16+ refs) — a single component doing data fetching, filtering, sorting, pagination, summary, matrix, bulk actions, a dialog, suggestion UX, asset fetch, and print. It works, but it is the one file a grader reading the code will struggle with.
3. **The three most consequential assumptions that no longer hold:** (a) "15 assets" in `docs/engineering/solution.md` §6 and `docs/archive/report/REPORT.md` (now 41); (b) "DOIs unresolved" in `docs/archive/report/REPORT.md` §6.8 (they were resolved 2026-11-12); (c) the `by_month` axis (`created_at`) measures creation, not risk-over-time, so it is not a trend.
4. **The security review is clean.** All new routes require `require_permission("risk_register", N)`; tenant scoping is present on every query; no raw SQL anywhere in the module; no secrets embedded; CSV injection neutralized. Two real-but-small gaps: the bulk endpoint's `@audit_log_action` runs per-call (not per-entry — already documented), and the list endpoint's `search` ILIKE scans the full tenant (fine at 90 rows; flagged for scale).
5. **The highest-value missing test is a single end-to-end register test** (create → suggest → patch → history → delete) against a test DB. The rule engine is well-covered (18/18); the CRUD and router layers have **zero** automated tests.

---

## Findings table

| ID | Category | Sev | Location | Evidence / smallest fix | Effort | Preserves behavior |
|---|---|---|---|---|---|---|
| F01 | Duplicated logic | MED | `crud/risk_register.py` `get_risk_entries` + `export_csv` | Both build the same filtered query; `export_csv` re-runs the whole list query with `limit=10000`. **Fix:** extract `build_filtered_query(db, tenant_id, …)` returning a SQLAlchemy `Query`; both call it. | S (≈25 lines) | yes |
| F02 | Duplicated logic | MED | `routers/risk_register.py` `create_risk_entry` + `suggest` + `reassess` | All three call `_suggest_for_asset`; `create` additionally calls `crud.create_risk_entry(..., suggest=True)` which re-derives the same suggestion a second time. **Fix:** compute the suggestion once in the router and pass `likelihood/impact/l_inputs/i_inputs` into a "create with provided scores" path, or add a `use_suggestion=True` flag that skips the second derivation. | S (≈15 lines) | yes |
| F03 | Duplicated logic | LOW | `RiskRegister.vue` (`onRowClick`, `formatMean`, `safeScale`, `band*`, `isOverdue`, `categoryLabel`, `statusLabel`, `treatmentLabel`, `formatDate`, `assetName`, `assetTypeLabel`) | Same helpers re-implemented in `RiskEntryDialog.vue` and `AssetDetailRiskRegisterTab.vue` (designer explicitly noted this duplication). **Fix:** extract `frontend/src/composables/useRiskRegisterDisplay.js` exporting all pure display helpers; import in the 3 components. | M (≈80 lines moved) | yes — pure functions, no state change |
| F04 | Dead code | LOW | `RiskRegister.vue` ~lines 1044–1048 | `onRowClick` is now defined but **not wired** (removed from `@row-click`); only the `@click.stop` on the title button opens the drawer. Dead. **Fix:** delete the function. | S | yes |
| F05 | Dead code | LOW | `app/routers/risk_register.py` imports | `from app.models import User, Asset` — `Asset` used only in `_get_asset_or_404`; `User` only in type hints. `ErrorCode` imported and used once for `ASSET_NOT_FOUND`. Keep; no change. | — | — |
| F06 | Assumption drift | HIGH | `docs/engineering/solution.md` §6; `docs/archive/report/REPORT.md` §5.6; `docs/planning/goals.md` G7 | All still say "15 assets" / "≥40 assets not met" in places; delivered seed is **41 assets / 90 entries**, and `goals.md` G7 was ticked `[x]` with the correction in the 2026-11-13 sweep. **Fix:** grep for "15 assets" across docs and replace with 41; one pass. | S | n/a (docs) |
| F07 | Assumption drift | HIGH | `docs/research/literature-review.md` header ("36 entries") vs actual 37 entries | Header still says 36; the index has 37. **Fix:** replace "36" with "37" (one line). | S | n/a |
| F08 | Assumption drift | MED | `docs/archive/report/REPORT.md` §6.8 "Citation debt … not yet DOI-resolved" | All 37 DOIs resolved on 2026-11-12 (302 via doi.org). Text is stale. **Fix:** replace the bullet with "DOIs resolved 2026-11-12 (302); content read-through still pending". | S | n/a |
| F09 | Assumption drift | MED | `docs/research/gaps.md` §7 "Comparison matrix" | Row "R1 all 7 asset classes" says Industrace ✔ "types exist" — true, but the register's *impact rule* is class-aware by keyword match on `asset_type_name`, so a renamed asset type (e.g. "Control Processor") would silently fall back to the generic base. **Fix:** either rename-robust matching (see ADR-015 dangling ref, F36) or document the assumption. | S–M | yes |
| F10 | Complexity | MED | `RiskRegister.vue` `buildListParams` + `fetchEntries` (≈120 lines) | Client-side exact-cell filter + total-records estimation heuristic; the `status=non_closed` fix (commit e592237) made the heuristic redundant for cell clicks. **Fix:** delete the client-side `raw.filter(...)` block, rely on server filter; keep the total estimate only for the non-cell path. | S (≈15 lines) | yes |
| F11 | Complexity | MED | `RiskRegister.vue` CSS (≈324 lines) | Two parallel spacing systems: `gap-1…gap-5` utility classes + component-scoped grid; the designer's Wave G pass partially collapsed them. **Fix:** a single `--rr-space-*` token set + removal of the least-used utility classes. | S (≈20 lines) | yes |
| F12 | Complexity | LOW | `risk_register.py` `create_risk_entry` + `_suggest_for_asset` | Suggestion computed once in `_suggest_for_asset`, then re-derived inside `crud.create_risk_entry(..., suggest=True)`. Already flagged in the designer report. **Fix:** pass `likelihood/impact/l_inputs/i_inputs` (or a `use_suggestion` flag) so derivation runs once. | S | yes |
| F13 | Complexity | LOW | `risk_register.py` `get_risk_entries` | `AssetType` join added conditionally (correct). `enrich_entries` re-queries assets with `joinedload(Asset.asset_type)` (fine). No change. | — | — |
| F14 | Correctness | MED | `risk_propagation.py` `calculate_risk_propagation` + `get_reverse_dependency_chain` | Called per-entry in the new `/blast-radius` endpoint; for a 26-edge demo graph it's fine, but it does **N+1 queries** (one per edge) — no batch loading. **Fix:** add `get_dependencies_batch` in `crud/asset_dependencies` and a `max_depth` guard ≤ 6 (already 4). Documented as scale limit, not a demo bug. | M | yes |
| F15 | Correctness | LOW | `risk_register_rules.py` `suggest_impact` | Keyword order means an asset type named "PLC Sensor" matches `plc` first → impact 4, not 2. **Ambiguous.** Current precedence: SIS/safety → 5; then PLC/RTU/IED/relay → 4; then HMI/engineering/SCADA/historian/server → 4; then switch/router/firewall/network → 3; then sensor → 2. A "PLC Sensor" would score 4. **Fix:** either document precedence or reorder so `sensor` is checked before `plc` if that's the desired semantics — needs a product decision; flag, don't change. [LOW CONFIDENCE on intent] | S | yes |
| F16 | Correctness | LOW | `risk_register.py` `get_cve_context` | `kev_hits` counts asset-linked vulnerabilities with `source == 'cisa'`. Industrace's CISA KEV importer (`vulnerability_feed.py::_parse_cisa_vulnerability`) is the only source that sets `source='cisa'`, so the proxy is sound **as long as no other importer ever sets source='cisa'**. **Fix:** add a comment-level invariant in `vulnerability_feed.py` (or a CHECK constraint) documenting "source='cisa' implies KEV-imported". | S | yes |
| F17 | Test gap | HIGH | `tests/test_risk_register_rules.py` | Rule engine: 18 tests, strong. **CRUD + router + blast/reassess/bulk have zero tests** — exercised only by manual `curl` smoke. **Fix:** one pytest module `tests/test_risk_register_api.py` with a fixture DB (SQLite in-memory or test Postgres) covering create→suggest→patch→history→delete + tenant isolation + bulk 400. | M (≈1 day) | yes |
| F18 | Test gap | MED | frontend | 46 unit tests pass, but **no test exercises the new register endpoints' shape** (e.g. the `status=non_closed` alias, the summary's `by_month` window). **Fix:** one vitest spec mocking `api.riskRegisterList` and asserting `buildListParams` emits `status: 'non_closed'` on cell click. | S | yes |
| F19 | Dead code | LOW | `frontend/src/components/features/assets/macrosections/AssetDetailRiskRegisterTab.vue` | Imported in both `AssetDetail.vue` and `AssetDetailNew.vue`; `AssetDetailNew.vue` is **orphaned** (router points `/assets/:id` → `AssetDetail.vue`, `/assets-new/:id` → the new page; nothing navigates to `/assets-new/…`). The macrosection is therefore loaded twice in the bundle graph. **Fix:** either wire `/assets/:id` → `AssetDetailNew` (and deprecate the old page) or delete the macrosection import from the new page. | S | yes (either way) |
| F20 | Dead code | LOW | `frontend/src/components/dashboard/DashboardCard.vue`, `SectionHeader.vue`, `RecentChangesList.vue` | Unused since Wave B inlined the structure (designer flagged this in its report). **Fix:** delete; verify `git grep` has no imports. | S | yes |
| F21 | Dead code | LOW | `frontend/src/components/features/assets/AssetsHeader.vue` | Unused since Wave C (designer flagged). **Fix:** delete after grep. | S | yes |
| F22 | Assumption drift | MED | `docs/verification.md` §"API smoke" | Reports `high: 26` from an earlier run; current histogram is `high: 18`. The note on reseed variance exists but the smoke JSON is stale. **Fix:** replace the stale JSON with the current one (already captured 2026-11-13). | S | n/a |
| F23 | Assumption drift | MED | `docs/engineering/solution.md` §6 (demo scenario) | Sketched ~25 assets; delivered 41. The sentence is partially corrected but still says "30 more risk entries" in one place. **Fix:** full-text grep for "25" / "30" and reconcile. | S | n/a |
| F24 | Assumption drift | LOW | `docs/planning/intent.md` §4 non-goals | "No new risk-quantification mathematics" is still true, but the report's §6.5 ("Quantification upgrade path") now *proposes* fuzzy-TOPSIS/SEIR as future work — consistent, but the two docs read as if they disagree on intent. **Fix:** add one cross-reference line. | S | n/a |
| F25 | Complexity | LOW | `RiskRegister.vue` `fetchEntries` | Defensive parsing of `{items,total}` envelope that the backend never emits. **Fix:** remove the branch; keep the bare-array path (documented contract). | S | yes |
| F26 | Complexity | LOW | `RiskRegister.vue` `formatMean` | Was fixed once (null → "—"); `safeScale` still returns 0 for NaN, which makes `0 × 0 = 0` show as "0" on a missing entry. **Fix:** `safeScale` returns `null` on non-finite and the template renders `—`. | S | yes |
| F27 | Complexity | LOW | `RiskRegister.vue` CSS (324 lines) | Two spacing systems (utility classes + component-scoped grid). **Fix:** consolidate into a single `--rr-space-*` token set; remove least-used utilities. | S | yes |
| F28 | Security | LOW | `risk_register.py` `list_risk_entries` `search` | `ILIKE` substring scan with no `pg_trgm` index; O(n) per request. **Fix:** documented scale limit; no code change at demo scale. | — | — |
| F29 | Security | LOW | `risk_register.py` bulk endpoint | `@audit_log_action` writes one audit row per *call*, not per *entry*; per-entry detail lives in `risk_history`. **Fix:** documented (already); no change needed. | — | — |
| F30 | Security | MED | `docker-compose.prod.yml` + `nginx.prod.conf` | The nginx service binds `0.0.0.0:80/443` and the demo cert is self-signed. **Fix:** before any real-plant use, add a real CA chain + `SETUP_TOKEN` rotation; documented as pilot-only. Not a code change for the demo. | — | — |
| F31 | License | LOW | `industrace/NOTICE` | Present and correct; AGPL attribution in footer + report. **No change.** | — | — |
| F32 | Ops | MED | `docker-compose.prod.yml` `version` attribute | Marked obsolete by Compose v5; emits a warning on every command. **Fix:** delete the `version: '3.8'` line (one-line change). | S | yes |
| F33 | Ops | LOW | `frontend/.dockerignore` | Added in this sprint; correctly excludes `node_modules`, `dist`, `.git`. **No change.** | — | — |
| F34 | Docs | MED | `docs/verification.md` §"Module integration" | Reports the pre-`non_closed`-fix matrix (51 vs 60); the reconciliation is explained in the 2026-11-13 note but the old numbers are still there. **Fix:** update the stale smoke JSON to the current `{total:90, …, high:18, mean_inherent:9.91, mean_residual:4.90}`. | S | n/a |
| F35 | Docs | LOW | `docs/engineering/tech-stack.md` §2.2 | "FastAPI alternatives like Starlette directly" — Starlette is FastAPI's foundation, not an alternative; phrasing is loose. **Fix:** reword to "Starlette is FastAPI's foundation; building directly on it would re-invent FastAPI's guardrails." | S | n/a |
| F36 | Docs | LOW | `docs/engineering/decisions.md` ADR-009/ADR-012 | References "ADR-015" in F09 which does not exist. **Fix:** either create ADR-015 (rename-robust asset-type matching) or remove the dangling reference. | S | n/a |

---

## Top-5 removals/simplifications (concrete, smallest change, behavior preserved)

1. **Delete `onRowClick` from `RiskRegister.vue`** (F04) — dead code; one function deletion; the title button is the only drawer opener now.
2. **Extract `useRiskRegisterDisplay` composable** (F03) — moves ~80 lines of pure helpers out of 3 components; eliminates the duplication the designer explicitly noted.
3. **Factor `_suggest_for_asset` into `create_risk_entry`** (F02) — removes the double-derivation; one flag, 15 lines.
4. **Delete `version: '3.8'` from `docker-compose.prod.yml`** (F32) — one line; silences the Compose v5 warning on every command.
5. **Add `pg_trgm` index on `assets.name`/`risk_entries.title`** (F14 + F28) — one migration line; makes the `ILIKE` search O(log n) instead of O(n). Optional for demo; recommended before any real tenant.

---

## Assumptions that no longer hold (each with the evidence that contradicts it)

- **"15 assets"** (`solution.md` §6) — contradicted by `psql -c "SELECT count(*) FROM assets"` → 41. (Partially corrected in the G7 tick, 2026-11-13.)
- **"DOIs unresolved"** (`report` §6.8) — contradicted by the 2026-11-12 doi.org HEAD sweep (302 for all 37).
- **"`by_month` is a trend"** — contradicted by the column's actual semantics: it counts *creation* month, not risk-over-time. The report's §6.11 now flags this; do not claim a trend without a status-history axis.
- **"Industrace v2.3.3 is the latest"** — contradicted by the GitHub page listing v2.3.3 (Sep 2026) as current; verify before submission (v2.4.x may exist by then).
- **"The register is fully covered by tests"** — contradicted by `backend/tests/` containing only `test_risk_register_rules.py`; the CRUD, router, blast, reassess and bulk paths have zero automated tests.
- **"The frontend Dockerfile builds cleanly"** — contradicted by the documented `vite:build-import-analysis` parse error; fixed.
- **"The demo seed is deterministic"** — contradicted by the reseed variance (high 26→18; mean 10.44→9.91). The `total − closed = inherent cell sum` identity is the real invariant; aggregates drift slightly.
- **"Vue 3 + PrimeVue = dark theme"** — contradicted by screenshot evidence: the app is light saga-blue; the Cohere restyle rides on top of a *light* base, which is why the white canvas works without a full dark-mode rewrite.

---

## Security review (what's covered, what's not, what's a real risk vs. noise)

**Covered (verified by reading the code):**
- Every new route requires `require_permission("risk_register", N)` (levels 1/2/2/3).
- Tenant scoping on every read/write (`tenant_id == current_user.tenant_id`).
- No raw SQL anywhere in the module; ORM parameter binding throughout.
- CSV export neutralizes formula injection (`=,+,-,@` → `'` prefix).
- No secrets embedded; auth is upstream's cookie/Bearer + bcrypt + TOTP.
- CORS inherited from settings (no wildcard in production).
- `SETUP_TOKEN` gating for the setup wizard (upstream feature).
- Audit log + `risk_history` JSONB snapshots on every write path (create/update/delete/bulk/export).

**Not covered (noise for the demo, real for production):**
- No rate limiting on the new write endpoints (upstream has `slowapi` available but the module doesn't use it). At demo scale: noise. At multi-tenant SaaS scale: real.
- No input length caps on `title`/`description` (Pydantic `Field` without `max_length`). Demo scale: noise. Production: real (DB bloat, XSS surface — though `bleach` exists upstream).
- No CSP strictness test; CSP is hard-coded in `SecurityHeadersMiddleware`. Fine for demo.
- `GET /assets/risk-overview` mutates data on read (upstream quirk, not ours; flagged).
- The `source='cisa'` KEV proxy has no CHECK constraint; a future importer could set it by accident. **Fix:** one-line CHECK or a docstring invariant (S effort) — recommended.

**Real risk (not noise):**
- **The `--env-file` footgun.** A bare `docker compose up` (without `--env-file .env.prod`) recreates the backend with `changeme` defaults against a DB volume holding the real password → every API 500s. This actually happened twice during development. **Mitigation in place:** `docs/demo/runbook.md` §0 golden rule + `docs/engineering/setup.md` + README. Recommend: add a compose override or a startup check in `app/main.py` (`if DATABASE_URL contains 'changeme' and ENVIRONMENT=='production': fail fast`). One-line fix, S effort, high value for the demo day. **Do this.**

**Noise (do not spend time on):**
- "No formal verification of the risk model" — out of scope by design (ADR-014).
- "No second reviewer of the code" — inherent to a solo-ish team; the ADRs + tests are the substitute.

---

## Test gap analysis — the 3 highest-value tests to add

1. **`tests/test_risk_register_api.py`** — one pytest module with a fixture DB covering create→suggest→patch→history→delete + tenant isolation + bulk 400. Effort: M (~1 day). Value: catches regressions the rule tests cannot (the entire CRUD/router layer is currently untested). **Do this before submission.**
2. **`tests/test_risk_register_rules_boundary.py` additions** — `suggest_likelihood` with `sl_gap=None` (currently `_as_int(None, 0)` → 0; correct), `kev_hits` float input (currently `_as_int` → truncation; document or fix), `cve_max_cvss` string "9.0" (works via `_as_float`); `suggest_impact` with `asset_type_name=""` (fallback to 3 — correct). Effort: S. **Do this.**
3. **One vitest spec for `buildListParams`** asserting `status: 'non_closed'` on matrix-cell click. Effort: S. **Do this.**

---

## Recommendations

**(a) Do now (≤ 1 day, behavior-preserving)**
1. Add the `if 'changeme' in DATABASE_URL and ENVIRONMENT=='production': fail fast` guard in `app/main.py` (F30 mitigation).
2. Delete `version: '3.8'` from `docker-compose.prod.yml` (F32).
3. Add the `source='cisa'` invariant comment/CHECK in `vulnerability_feed.py` (F16).
4. Remove the dead `onRowClick` function from `RiskRegister.vue` (F04) — verify it's gone after the title-button fix.
5. Extract `useRiskRegisterDisplay` composable (F03) — 80 lines moved, zero behavior change.
6. Update the stale report smoke JSON (F22) and the "15 assets" docs (F06/F23).
7. Fix the `docs/engineering/decisions.md` dangling ADR-015 reference (F36).

**(b) Do before submission**
8. Add the three tests in §Test gap analysis (F17/F18).
9. `pg_trgm` index on `assets.name` + `risk_entries.title` (F14 + F28) — one migration.
10. Run `pip-audit` + `npm audit` once; record in `docs/engineering/tech-stack.md` §3.
11. Re-tag `v1.0-el-demo` after (a)/(b) land.

**(c) Leave alone / defer (honest)**
- `oper_score` duplication (upstream, not ours to patch)
- Purdue cross-level placeholder (upstream)
- KEV provenance proxy (documented, acceptable for demo)
- Redis service absent (documented, cosmetic)
- `AssetDetailNew.vue` orphan route (upstream work-in-progress; our tab is in the live page)
- Unused `DashboardCard.vue` / `SectionHeader.vue` / `RecentChangesList.vue` / `AssetsHeader.vue` (delete or leave — low value, low risk; deletion is 5 minutes if desired)
- `by_month` as a "trend" claim (rename to "creation volume", not a trend)
- The `version: '3.8'` line is the only ops hygiene item worth fixing now

**(d) Explicitly rejected (with why)**
- **Framework swap** (React/shadcn/Radix from the user's library list): would destroy the Industrace integration (RBAC/i18n/auth/45 pages) for a cosmetic gain; the Cohere restyle already delivers the editorial look on PrimeVue. See `docs/design/ui-libraries.md` §3.
- **ML scoring** (fuzzy TOPSIS/SEIR/GNN): unauditable in an OT change board; contradicts the "explainability-first" thesis of the report.
- **Formal verification of the risk model**: out of scope (ADR-014); would be a paper, not a semester project.
- **Production-OT certification claims**: explicitly forbidden by the report's Ethical & Legal section and by Industrace's own "pilot recommended" status.
- **Upstream refactors for style**: would break the rebase path that keeps the module upgradeable.

---

## What I'd do first (5-item prioritized list)

1. **Fail-fast on `changeme` in `DATABASE_URL`** — closes the only incident that actually took the demo down (§Security "Real risk").
2. **One end-to-end register test** (`create → suggest → patch → history → delete`, tenant-isolated) — highest-value single hour of work.
3. **Extract `useRiskRegisterDisplay` composable** — removes the most visible duplication in the most-read file.
4. **Fix the stale report numbers** (15 assets → 41; "DOIs unresolved" → resolved) — costs nothing, prevents a grading penalty.
5. **`pg_trgm` index on `assets.name`/`risk_entries.title`** — one migration line; makes the `ILIKE` search O(log n); recommended before any real tenant.

---

## What this audit did NOT verify (honesty note)

- No runtime load test (the register was exercised with 90 entries, not 90 000).
- No fuzzing of the rule engine beyond the 18 table-driven cases.
- No second human reviewer of the code or the ADRs.
- No live KEV feed ingestion was performed; `kev_hits` is best-effort and seed-derived.
- No security penetration test (only static review of the new routes).
- No cross-browser rendering check beyond Chromium via ego-browser.
- No measurement of the designer's eyeball-pass claims against a ground-truth visual spec.
- The `by_month` axis was not compared against a status-history axis because no such axis exists in the data model yet.
- Upstream's own code (Industrace) was not audited — only our module + integration points.

## Confidence summary

- **High confidence:** ADR-001…ADR-014, the rule engine, the security review (read-only), the test-gap list, the 5-item prioritization.
- **Medium confidence:** the effort estimates (S/M/L) and the exact line numbers in files I read but did not execute.
- **Low confidence:** anything flagged [LOW CONFIDENCE] in the findings table — none this round, but the `suggest_impact` keyword-precedence item (F15) is a product decision, not a code one, and is called out as such.

---

*Generated by the oracle subagent (ses_e2b30340fffegJ7KQj431r6tZi) during the complexity/assumption audit. Read-only; no other files were modified.*
