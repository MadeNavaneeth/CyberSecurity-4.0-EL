# Plan — timeline, milestones, risks

**Date:** 2026-11-12 · **Status:** Draft v1 · **Team sizes assumed: 2–4**

## 1. Eight-week timeline

| Week | Milestone | Tasks | Exit criteria |
|---|---|---|---|
| 0 | Docs & decisions (now) | This repo; confirm rubric; pin v2.3.3; verify Docker Desktop (≥8 GB); book demo machine | README + docs merged; Navaneeth aligned |
| 1 | Base deploy | Clone Industrace; `make prod`; rotate demo admin creds; enable 62443 module; import upstream demo seed; first screenshots | App reachable on localhost; 3 sites/8 assets visible |
| 2–3 | Backend module | Alembic migration; models; rule engine (+ unit tests); REST API; CSV export; seed extensions (40+ assets, 50+ entries) | pytest green; API docs show `/risk-register/*` |
| 4–5 | Frontend module | Register view; 5×5 heatmap; summary cards; asset-detail tab; filters; CSV button | All G1–G6 demoable end-to-end |
| 5–6 | Polish & hardening | `NOTICE`; footer attribution; PDF kit attempt; demo script; fresh-clone rehearsal | Clean-machine bring-up works |
| 7 | Report & slides | Lit review (from research.md — 30+ refs, all verified); methodology (IEC 62443-3-2/800-30); architecture; results; limitations; bibliography; 10–12 min deck | Draft report reviewed by all members |
| 8 | Rehearse & submit | Full run-through; record 3-min backup video; fix rough edges; submit | Submission done |

Parallelization: report lit review (Weeks 1–7, slow drip) ∥ implementation (Weeks 2–6).
Backend and frontend split after API contract is frozen (end of Week 2).

## 2. Team lanes (suggested split)

| Lane | Owner | Scope |
|---|---|---|
| Backend/infra | Member 1 | Docker, Industrace ops, migration, API, rule engine, tests, CSV |
| Frontend | Member 2 | Vue views, heatmap, asset tab, visual polish (ask @designer for layout review) |
| Data/scenario | Member 3 | Seed content (plant narrative, CVE/KEV flags, threat library), report figures |
| Report/QA | Member 4 (or shared) | Literature review, verification of citations, slides, rehearsal |

## 3. Risks & mitigations

| Risk | L | I | Mitigation |
|---|---|---|---|
| Docker Desktop pain on Windows (WSL2, 8 GB cap, port conflicts) | M | H | Wk-1 spike; document fixlog; keep a Linux VM fallback |
| Industrace pin drift / upstream breakage | M | M | Pin v2.3.3; never `main`; vendor the compose file |
| AGPL attribution missed → marks lost | L | H | `NOTICE`, footer, README section, first commit review |
| Report becomes "just Industrace screenshots" | M | H | Report leads with gap analysis; custom module is the star |
| Citation errors | M | M | Verify every DOI Wk7; flag preprints (⚠ in research.md) |
| Scope creep (fuzzy logic, probes, SSO) | H | M | This plan is the contract; new ideas → `docs/future-work.md`, not the build |
| Demo-day network/Docker failure | L | H | Backup video + screenshots; exported PDF register printed |
| Weak demo narrative | M | M | Script around one plant story, one "critical" find, one treatment |
| CVE/KEV data staleness questioned by examiner | M | L | Documented provenance + refresh limits (research.md C8, gaps.md §6) |

## 4. Definition of done (project-level)

- [ ] Fresh clone → `./start-demo.sh` (or documented steps) brings up the full app ≤ 10 min
- [ ] G1–G14 in `goals.md` all checked
- [ ] Report submitted; slides submitted; video backup recorded
- [ ] All citations verified; all ⚠ flags resolved or acknowledged
- [ ] `NOTICE` present; AGPL obligations satisfied

## 5. Immediate next actions

1. Team confirms rubric/deadline + decides report format (Word/LaTeX/Markdown→PDF).
2. Verify Docker Desktop and free disk/RAM on the demo machine.
3. Create the project repo (this folder) under version control; commit this doc set.
4. Week 1 spike: Industrace up; screenshots into `docs/img/`.
5. Verify DOI list in `research.md` (Wk 1, parallel to deploy).
