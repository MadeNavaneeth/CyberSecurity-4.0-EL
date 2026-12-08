# Goals — objectives, success criteria, deliverables

**Date:** 2026-11-12 · **Status:** Draft v1

## 1. Primary goal

Deliver a working **Industrial Asset Risk Register** — an application/dashboard that
automatically assesses the risk of named OT asset classes and prioritizes them by
**likelihood × impact** — plus a report situating it in 2024–2026 research.

## 2. Measurable success criteria

### Functional (must pass for a demo)
- [x] G1. All seven named asset classes representable (PLC, RTU, HMI, IED, server, sensor, network device) with type-specific fields.
- [x] G2. Risk register CRUD: threat, asset, likelihood 1–5, impact 1–5, inherent score (L×I), controls, residual L/I, treatment (mitigate/accept/transfer/avoid), owner, status, due date, notes.
- [x] G3. Automated likelihood suggestion (explainable rules: CVE/CVSS v4, CISA KEV, remote access, exposure, Purdue reachability) and impact suggestion (business criticality, asset class, Purdue level, 62443 SL gap) — always overridable by a human.
- [x] G4.  (server-side `likelihood=`/`impact=` filter; visual pass pending) Prioritization views: 5×5 likelihood×impact matrix (click-through to filtered register), sortable/filterable register, per-class breakdown.
- [x] G5.  (API-verified; visual pass pending) Dashboard: summary cards (open risks, critical count, mean inherent/residual), heatmap, trend/aging view.
- [x] G6. CSV export of the register (PDF via Industrace print system if time permits).
- [x] G7.  (41 assets across all seven classes + server/security; 90 risk entries) Seed dataset: realistic plant scenario (e.g. "Main Production Plant") with ≥40 assets across classes and ≥50 risk entries — dashboard looks alive on day one.
- [x] G8. Audit trail: who changed what, when (Industrace native + register entries).

### Non-functional
- [x] G9. Single-command demo bring-up on Windows + Docker (`make prod`-style), documented in README.
- [x] G10. Register module is **additive** (new tables/routes/views); Industrace core untouched → clean rebase/upgrade path.
- [~] G11. No secrets in repo (verified: `.env.prod`, `nginx/ssl/` git-ignored upstream). **Pending: rotate upstream default admin credential before submission.** AGPL notices intact (`industrace/NOTICE`).

### Report / presentation
- [ ] G12. Report with literature review grounded in ≥30 references (see `research.md`), gap statement, methodology mapped to IEC 62443-3-2 / NIST SP 800-30 / ISO 27005, architecture, results (before/after prioritization), limitations, bibliography.
- [ ] G13. ~10–15 min presentation: problem → research → gap → demo → results → future work.
- [ ] G14. Backup demo video + screenshots for presentation-day failure.

## 3. Deliverables

| # | Deliverable | Owner | Target |
|---|---|---|---|
| D1 | This documentation set (`README.md`, `docs/*.md`) | Team | Week 0 |
| D2 | Deployed Industrace (pinned v2.3.3) + extended demo dataset | Infra/Backend | Week 1 |
| D3 | Backend risk-register module (models, Alembic migration, REST API, rule engine, tests) | Backend | Weeks 2–3 |
| D4 | Frontend risk-register view + 5×5 heatmap + CSV export | Frontend | Weeks 4–5 |
| D5 | Polish: demo scenario, print/PDF, attribution, README | Team | Week 6 |
| D6 | Report (lit review → results) + slides | All | Week 7 |
| D7 | Rehearsal + submission + backup video | All | Week 8 |

## 4. Mapping to the marking rubric (assumed; confirm with supervisor)

| Rubric dimension | Where it is evidenced |
|---|---|
| Problem understanding | `intent.md`, report §1–2 |
| Literature awareness | `research.md`, report §2 |
| Originality / gap | `gaps.md`, report §2.6 |
| Implementation | D3–D6, live demo |
| Documentation | this repo, report |
| Presentation | G13, D7 |

## 5. Risks to the goals (tracked in `plan.md`)

- Docker/Desktop issues on Windows → mitigate: early Wk-1 bring-up, record video fallback.
- Industrace upstream breakage → pin tag, never track `main`.
- Scope creep into rewriting Industrace → the register module only; core untouched.
- "It's just Industrace" critique → the report leads with the gap analysis and the custom module as OUR contribution.
- Citation rot → verify every DOI in `research.md` before final submission.


## State as of 2026-11-13

All G1–G11 verified delivered (API smoke + UI flows + 46/46 frontend tests + 12/12 backend tests; zero-touch fresh-clone reproduced). G4/G5 visual pass done (FOLIO editorial redesign, mobile drawer, print sheet). G12 (report) drafted and synced — refs DOIs verified; read-through pending. G13/G14 pending. See `docs/planning/progress.md` for the chronological build log.

