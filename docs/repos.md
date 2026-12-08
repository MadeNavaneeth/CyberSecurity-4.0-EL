# Repositories — candidate evaluation

**Date:** 2026-11-12 · **Status:** Draft v1

Navaneeth proposed two repositories as "solid, industry-grade" foundations. Verdicts
below, measured against R1–R5 (`intent.md`) and the problem statement.

## Repo 1 — Industrace ✅ anchor platform

https://github.com/Industrace/industrace · **AGPL-3.0** · FastAPI + Vue 3 + PostgreSQL + Docker

**What it is:** open-source Industrial Asset Management System (CMDB for ICS) —
sites/areas/locations, assets with interfaces, network topology, IEC 62443 zones,
CVE vulnerability intelligence, **automatic composite risk scoring (0–10)** with
dependency propagation, RBAC, audit trail, print/PDF, SSO, i18n, REST API, Docker deploy
with demo data. Latest: v2.3.3 (Sep 2026).

**Fit to the topic:**
| Requirement | Evidence | Verdict |
|---|---|---|
| R1 asset classes | Asset types for PLC/HMI/switch/sensor/server demos; interfaces, protocols, Purdue level | ✔ |
| R2 automation | `risk_scoring.py` (35/40/25 weights), `risk_propagation.py`, recalc APIs | ✔ composite, not L/I |
| R3 L×I prioritization | **Absent** — single 0–10 score, no likelihood/impact fields | ✘ → our module |
| R4 register semantics | **Absent** — no entries, treatment, owner, residual, status | ✘ → our module |
| R5 62443 context | Zones/conduits, SL-T/SL-A, compliance engine (optional module) | ✔ |
| Demoability | `make prod`, demo dataset included, default creds (documented to rotate) | ✔ |

**Caveats (must be stated in README/report):**
- v2 line is "**pilot recommended**", explicitly *not* production-OT certified; fine for lab/demo.
- AGPL-3.0: keep copyright/license notices; don't claim Industrace as our code.
- Heavy stack: Docker Desktop + ≥8 GB RAM; first boot pulls images.
- Pin tag **v2.3.3**; do not track `main` (breaking changes are likely mid-pilot).
- Known scoring quirks (documented upstream): `oper_score` duplicates impact; Purdue
  cross-level check is a placeholder `false`; list filters sort on base score, not total.
  We document, we don't silently patch.

**Decision: ADOPT as base platform.** Custom module adds likelihood × impact, register
semantics, 5×5 dashboard, CSV/PDF export. ~40–60% of the work is deployment,
data authoring, and presentation — which is exactly what a Topic-4 project wants.

## Repo 2 — nist-csf-evidence-gap-analysis-tool ❌ out of scope

https://github.com/MarianoFacundoArch/nist-csf-evidence-gap-analysis-tool · **MIT** · Node.js CLI

**What it is:** a genuinely impressive, offline-capable CLI that maps an
organization's *documents* to all 106 NIST CSF 2.0 Subcategories using an "inverted
RAG" pipeline (local embeddings + LLM), with verbatim-quote verification in code and a
mandatory human-review step. Outputs: Current Profile JSON, gap-analysis Markdown,
evidence CSV, self-contained `dashboard.html`. npm-installable, MIT, well-documented.

**Fit to the topic:** it addresses **framework outcome coverage**, not **asset risk**.
No asset model, no PLC/RTU/HMI/IED/server/sensor/network classes, no likelihood, no
impact, no 5×5, no treatment workflow. Fails R2, R3, R4 outright. It would only serve
as a decorative "compliance angle" — a forced fit that weakens an otherwise clean project.

**Decision: REJECT for the build.** Permitted use: **one presentation slide** mapping
asset capability → CSF 2.0 **ID.AM** (asset inventory) and **ID.RA** (risk assessment)
outcomes. The CSF tool itself is not installed, not demoed, not cited as a component.

## Scorecard (weighted, honest)

| Criterion (weight) | Industrace | CSF tool |
|---|---|---|
| Domain fit to Topic 4 (40%) | 9/10 | 2/10 |
| Deployability on Windows + Docker (20%) | 8/10 | 9/10 |
| Demo impact (20%) | 8/10 | 4/10 |
| Licensing safety for class project (10%) | 7/10 (AGPL — attribution needed) | 10/10 (MIT) |
| Effort to integrate (10%) | 7/10 | n/a — wrong job |
| **Weighted** | **8.2** | **4.0** |

## Attribution plan (report + repo)

- Report §Implementation: "Industrace (AGPL-3.0) is the base platform;
  the risk-register module, seed data, dashboards and report are our work product."
- Repo root: `NOTICE` file with Industrace copyright + upstream link + our changes.
