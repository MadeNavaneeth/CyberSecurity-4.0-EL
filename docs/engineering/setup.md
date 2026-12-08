# Reproduce this project from a clean machine

**Date:** 2026-11-12 · Tested on: Windows 11 + Docker Desktop 4.x (16 GB RAM)

## 1. Clone both repositories

```powershell
git clone https://github.com/Industrace/industrace.git industrace
cd industrace
git switch risk-register            # our module branch (created from pinned v2.3.3)
git checkout v1.0-el-demo           # optional: tagged submission state, if present
```

(The module is **additive**: new files under `backend/app/{models,routers,crud,schemas,services,init_data}/risk_register*.py`, `risk_register.py` rules module, migration `create_risk_register_models.py`, new frontend files under `src/components/risk-register/`, `src/pages/RiskRegister.vue`; plus two-line router registration and RBAC defaults. Diff vs upstream tag: `git diff 3a84ea4..risk-register`.)

## 2. Environment

Write `industrace/.env.prod` (never commit it):

```
DB_PASSWORD=<openssl rand base64 32>
CORS_ORIGINS=https://localhost,https://127.0.0.1,https://industrace.local
SSO_REDIRECT_URI=https://localhost/auth/sso/callback
SECURE_COOKIES=true
SAME_SITE_COOKIES=strict
SECRET_KEY=prod-<64 hex chars>
ENCRYPTION_KEY=<Fernet key: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())">
EXTERNAL_API_DOCS_ENABLED=false
SETUP_TOKEN=<64 hex chars>
```

Self-signed certs: `industrace/nginx/ssl/{cert.pem,key.pem}` (SAN: industrace.local, localhost, 127.0.0.1). Generate with openssl or reuse from your previous run (365-day validity).

## 3. Launch and seed

```powershell
cd industrace
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
Start-Sleep -Seconds 45
docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T backend alembic upgrade heads
docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T backend python -m app.init_data.seed_risk_register
docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T backend python -m app.init_data.seed_demo_expansion
```

Login: `admin@example.com` / `Admin@123456!` (**upstream default — rotate on first login**), then sidebar → Management → Risk Register.

## 4. Verify

See `docs/verification.md` for the full battery (unit tests, API smoke incl. filters, matrix/summary reconciliation). Expected: 12/12 backend tests pass; `/summary` shows totals for the seeded dataset (will differ if you re-seed; reconcile as in §Verification: matrix counts non-closed entries only).

## 5. Reset the demo

```powershell
docker compose -f docker-compose.prod.yml --env-file .env.prod down -v   # wipes DB
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
# then re-run step 3 (seeds are idempotent per name/technique_id)
```
