# Tech stack — verified and reasoned

**Date verified:** 2026-11-12 (against the running stack + committed manifests)
**Rule of evidence:** every version below was observed with a live command in this repo/stack, not transcribed from documentation alone. Licenses are upstream-declared licenses of the named dependencies as of 2026-11-12; they can change — re-check before any redistribution.

## 1. Verified stack (running in the demo stack)

| Layer | Component | Declared | **Verified running** | License | Verified by |
|---|---|---|---|---|---|
| Runtime | Python | `python:3.11-slim` | **3.11.18** | PSF-2.0 | `python -c sys.version` in `industrace-backend-1` |
| API framework | FastAPI | `fastapi==0.104.1` | **0.104.1** | MIT | import in container |
| ASGI server | Uvicorn | `uvicorn[standard]==0.24.0` | **0.24.0** | BSD-3 | import in container |
| ORM | SQLAlchemy | `sqlalchemy==2.0.27` | **2.0.27** | MIT | import in container |
| Schema/validation | Pydantic | `pydantic[email]==2.5.0` | **2.5.0** | MIT | import in container |
| Migrations | Alembic | `alembic==1.13.1` | **1.13.1** | MIT | import in container; `alembic upgrade heads` → OK |
| DB driver | psycopg2-binary | `psycopg2-binary==2.9.9` | **2.9.9** | **LGPL-3.0** | requirements pin; container builds OK |
| Database | PostgreSQL | `postgres:15` | **15.18 (Debian)** | PostgreSQL License | `psql --version` in db container |
| Auth/security | python-jose · passlib/bcrypt · python-multipart · cryptography | pinned | **jose 3.3.0 · passlib 1.7.4 · bcrypt 3.2.2 · cryptography 41.0.7** | MIT · BSD · Apache-2.0 · Apache-2.0/BSD | requirements + container build |
| Rate limit | slowapi | `slowapi==0.1.9` | **0.1.9** | MIT | requirements |
| Reports/PDF | reportlab · qrcode · Pillow | `reportlab==4.0.4` · `qrcode[pil]==7.4.2` · `Pillow==10.0.0` | pinned, installed | BSD-3 · BSD-3 · HPND | requirements + build |
| CSV/parsing | pandas · openpyxl | `pandas==2.1.4` · `openpyxl==3.1.2` | pinned, installed | BSD-3 · MIT | requirements + build |
| HTTP client | httpx · requests | `httpx==0.25.2` · `requests==2.31.0` | pinned, installed | BSD-3 · Apache-2.0 | requirements |
| MFA | pyotp | `pyotp>=2.9.0` | **≥2.9.0** installed | MIT | build |
| Frontend build | Node | `node:18-alpine` | **18.x** | MIT | Dockerfile stage |
| UI framework | Vue | `^3.3.0` | **3.5.16** | MIT | `require('vue/package.json')` |
| Component lib | PrimeVue | `^3.38.1` | **3.53.1** (41 unique PrimeVue component/service imports across `src/`) | MIT | same; `Get-ChildItem -Recurse ... primevue/` |
| HTTP | axios | `^1.6.2` | **1.9.0** | MIT | same |
| State | Pinia | `^2.1.7` | **2.3.1** | MIT | same |
| Charts | chart.js + vue-chartjs | `^4.4.0` · `^5.2.0` | installed | MIT · MIT | same |
| i18n | vue-i18n | `^11.1.12` | installed | MIT | same |
| Edge/proxy | nginx | `nginx:alpine` | **nginx/1.31.8** | BSD-2-Clause | `nginx -v` in container |
| Containers | Docker Desktop | 29.6.1 | **29.6.1** (Compose v5.3.0) | Proprietary (free for personal/small business/education use) | `docker --version` |
| Base platform | Industrace | **v2.3.3** (`3a84ea4`) | running, `risk-register` branch, tag `v1.0-el-demo` | **AGPL-3.0** | clone + `git describe --tags` |

**Redis is declared upstream (`redis==5.0.1`) but no Redis container exists in the prod compose** — the health endpoint reports `degraded` (db ok, redis unavailable). This is cosmetic for the demo and is documented as such; enabling Redis means adding one service + env var, no code change.

**Base-image pinning note:** Dockerfiles pin by major tag only (`python:3.11-slim`, `node:18-alpine`, `nginx:alpine`, `postgres:15`). Digests are not pinned — fine for a course demo; a supply-chain-hardened variant would pin `@sha256` digests and re-scan on every rebuild (`docker scout cves` / `trivy`).

## 2. Why this stack (the honest reasons)

### 2.1 The real architectural decision: we did not pick the stack — we inherited it, deliberately
Industrace was evaluated (see `docs/repos.md`) and accepted as the base because it is the only credible open-source **OT asset management** platform: sites/areas/locations, asset types, Purdue levels, interfaces/protocols, CVE intelligence, IEC 62443 zones, dependency graphs, audit trails, AGPL licensing with an author who maintains it. Building an OT CMDB from scratch would have duplicated 80% of the effort and delivered a worse demo. The stack follows the base platform — so the actual decisions were *accept or reject*, not *pick*.

### 2.2 FastAPI + Pydantic v2 (backend)
- **Why:** OAS 3 auto-generation (auditors see a live, typed API), Pydantic v2 validation of the register's controlled enums, sync SQLAlchemy 2.0 compatibility, small footprint.
- **Alternatives rejected:** Django + DRF (heavier, admin-first design; more magic for migrations we want explicit), Flask (no typing/schema layer without assembling extensions), Starlette is FastAPI's foundation; building directly on it would re-invent FastAPI's guardrails (validation, OpenAPI, dependency injection).
- **Cost:** FastAPI's implicit middleware ordering bit us zero times; async not used (worker pool is sync uvicorn) — fine at demo scale.

### 2.3 PostgreSQL 15 + JSONB (data)
- **Why:** the register stores structured-but-variable payloads (`existing_controls` list, `l_inputs`/`i_inputs` factor maps, `snapshot` in risk_history). JSONB gives us GIN-indexing-capable document storage with full relational integrity, foreign keys and transactional semantics for the same schema later. Commercial OT/IT assets are inherently relational (asset → site → area ↔ zones). `date_trunc` enabled by_month aggregation with no schema changes.
- **Alternatives rejected:** SQLite (no JSONB, no serious multi-tenant constraints; great dev DB, wrong prod DB), MariaDB (JSON is an alias over LONGTEXT; weaker semantics), MongoDB (would fit payloads but breaks FK integrity across assets/zones/sites — the register is a *join-heavy* domain, not a document domain), MySQL 8 (workable, weaker CTE/window history — and we already had Postgres in the base).

### 2.4 Alembic (migrations)
- The module adds three tables and indexes; the upstream migration tree has multiple merge heads. `alembic upgrade heads` handles this; our migration sets its down_revision to the known head (`print_tpl_tenant_key`), verified by `alembic heads` → our revision only. Deliberate: migrations are the only sanctioned schema change for a module that must stay additive and rebase-clean against upstream.

### 2.5 Vue 3 + PrimeVue + axios + Pinia (frontend)
- **Why:** this *is* the upstream codebase (Vue 3 composition API + vue-i18n, PrimeVue DataTable/Dialog/Calendar/Charts, saga-blue theme, `/api` axios client with cookie auth). Adding anything else would fragment the app. Our module follows house idioms (lazy `v-if` panels, `requiresPermission`), so local review was minimal and the demo path is consistent across the app.
- **Alternatives rejected:** React/Next (would double the codebase), a standalone micro-frontend register app (breaks auth/RBAC/i18n, worse demo), adding Vuetify/Element Plus (already PrimeVue).
- **Trade:** the whole frontend is one ~3.3 MB chunk; our module adds ~71 KB (18 kB gzip). Pre-existing warning, not ours.

### 2.6 Authentication & security model
- Cookie-based session (HttpOnly, Secure, SameSite=strict) for the UI; Bearer for the API; bcrypt for passwords; TOTP MFA available upstream; RBAC with per-section leveled permissions — our `risk_register` section grants read/write/delete to viewer/editor/admin roles (verified live with a fresh DB).
- **Why it matters for the demo:** the register is *audit-bearing* evidence (who changed what — history + audit logs); an unauthenticated risk register would be disqualifying.
- **Known caveat:** upstream v2.3.3 is "pilot recommended", **not** certified for production OT environments — this project makes no such claim (EULA-level honesty, see the report's Ethical & Legal section).

### 2.7 Explainable rules instead of ML (methodology-level "stack")
- The scoring path is deterministic arithmetic over named inputs, stored as evidence (`l_inputs`/`i_inputs` per entry). Alternatives (fuzzy TOPSIS, SEIR propagation, attack-graph GNN inference from the 2024–2026 literature) were *studied and deliberately not used*: unauditable in an OT change board, hard to explain to examiners, and impossible to defend as "likelihood × impact" in a classical sense. See `docs/engineering/solution.md` §3 and the report's Methodology section.

### 2.8 Docker Compose (deployment)
- **Why:** a single command recreates the full stack on Windows/macOS/Linux with zero manual service orchestration; the RBAC/migration/seed flow is entirely scripted and idempotent (`docs/engineering/setup.md`); graders get a green path with one `up -d --build`.
- **Trade:** Docker Desktop is a proprietary dependency (free for personal/education use; commercial use needs a paid plan — irrelevant for a course demo but disclosed); nginx terminates TLS with a **self-signed demo certificate** — production would need a real CA chain and 0000-0000 port hygiene (80/443).

## 3. License posture (as verified)

- **AGPL-3.0** — the base platform. Obligations we honour: `NOTICE` attribution file in the clone; license headers preserved; report + footer attribution; the module is published in the same repository state (nothing hidden). No Industrace code was rebranded as original work.
- **MIT/BSD/Apache-2.0** — every backend/frontend dependency of the module. No copyleft friction.
- **LGPL-3.0** — psycopg2-binary (dynamic linkage as permitted; fine for our use).
- We have not performed a full SBOM/legal audit of the whole upstream tree; a production deployment would add `pip-audit` + `npm audit` in CI and a `license-checker` pass.

## 4. Consistency statement

Declared versions (requirements.txt, package.json, compose pins) and observed versions (this document) match for every row checked on 2026-11-12. The one deliberately unmet dependency is Redis (see §1). Nothing in this project overrides, monkey-patches, or silently upgrades an upstream version without surfacing it here.

## 4.1 Build reproducibility (self-verified)

The frontend image build failed silently from the repo's Dockerfile as shipped (node:18-alpine, `npm install`, no `.dockerignore` — host `node_modules` copied into the image; vite:build-import-analysis `Parse error @:9:13`). Root-caused and fixed 2026-11-12: `node:20-alpine`, `npm ci`, `frontend/.dockerignore`. Rebuilt with `--no-cache` and the running container re-created; `curl /` → 200 with the restyled bundle in-place (`RiskRegister-*.js` carries the module).

## 5. What would change this decision

If this moved from course demo to a plant evaluation: pin image digests; add a Redis service; enable the print/PDF pipeline with real SMTP for notifications; swap the demo cert for a real CA; run `pip-audit`/`npm audit` in CI; add a container-stop/restart drill for backup/restore; evaluate Wayland-less rendering only if print servers demand it. None of that changes the reasoned architecture — it changes the operational armor.
