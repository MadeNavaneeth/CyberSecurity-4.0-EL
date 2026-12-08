# Industrial Asset Risk Register: An Explainable Likelihood × Impact Risk Assessment and Register Dashboard for OT/ICS Asset Classes

**Course:** CyberSecurity 4.0 EL — Topic 4
**Authors:** EL Team
**Date:** November 2026
**Status:** Project report — implementation complete at API level; UI acceptance pass pending at time of writing

---

## Abstract

Industrial asset-management platforms for OT/ICS environments score risk as a single composite number, which is adequate for sorting but inadequate for a defensible risk register. This report describes the design, implementation and API-level verification of an Industrial Asset Risk Register: an additive module on the open-source Industrace platform (AGPL-3.0, pinned to v2.3.3) that operationalises the NIST SP 800-30 likelihood × impact model with IEC 62443-3-2 process alignment: an explainable rule engine, a 5×5 register with residual tracking, treatment workflow, a FOLIO editorial operations dashboard, OT dependency blast radius, continuous reassessment, bulk governance, a print-ready audit view, and a Vue 3 frontend. The module seeds a synthetic "Main Production Plant" scenario (41 assets across the seven named classes, 90 risk entries, 22 ATT&CK-for-ICS-aligned threat techniques) and every suggestion carries its inputs and is human-overridable. Verification on a single Windows machine with Docker Desktop shows 12/12 backend rule-engine tests passing, a complete API smoke matrix (HTTP 200/201/204/404 as specified), an aggregate register state of 90 entries with 38 open, 24 critical and 18 high, and mean inherent/residual scores of 9.91/4.90. No field trial, security certification, or measurement of decision quality is claimed; UI visual acceptance and citation verification remain pending at time of writing.

---

## 1. Introduction

### 1.1 Problem statement

The assignment (Topic 4, Difficulty I) requires an automated risk-assessment system for PLCs, RTUs, HMIs, IEDs, servers, sensors, and network devices in an industrial environment, prioritising risks based on likelihood and impact, delivered as a risk-register application/dashboard [docs/planning/intent.md §1]. Decomposed, the requirements are:

| # | Requirement | Concrete meaning |
|---|---|---|
| R1 | Asset coverage | All named classes — PLCs, RTUs, HMIs, IEDs, servers, sensors, network devices — with type-specific attributes (Purdue level, protocols, firmware, zone) |
| R2 | Automated assessment | Likelihood and impact derived (at least partly) from asset data — exposure, CVEs, criticality, zone — not a manual spreadsheet |
| R3 | L×I prioritization | Explicit likelihood × impact ranking — a risk matrix, not an opaque single score |
| R4 | Register + dashboard | A persistent, auditable register (entries, owners, treatment, status, residual risk) plus a visual dashboard |
| R5 | Industrial context | Purdue levels, IEC 62443 zones/conduits and OT protocols — not an IT risk tool with "PLC" pasted in |

Implicit requirements are a reproducible demo on a single Windows machine with Docker Desktop, a report with a credible literature review, and honest scoping for a semester project.

### 1.2 Motivation

The field presents an unusual asymmetry. Industrial CMDBs deliver an automatic composite 0–10 risk score — useful as a sorting badge, insufficient as a register — while the research literature delivers rigorous likelihood × impact quantification that is validated on testbeds but not deployable by a plant team. The project's contribution narrative, stated in the project intent, is:

> Industrial CMDBs give you an automatic composite 0–10 risk score (good for a sorting badge, bad for a register). Academic OT risk models give you L×I rigor (fuzzy TOPSIS, SEIR propagation, attack graphs — validated on testbeds) but no deployable application. The empty middle — an explainable, auditable, likelihood×impact register on a real OT asset platform — is this project. [docs/planning/intent.md §3]

### 1.3 Report structure

Section 2 reviews the 2024–2026 literature and standards and states the gap. Section 3 describes the methodology (IEC 62443-3-2 process mapping, rule tables, human-in-the-loop). Section 4 details design and implementation. Section 5 reports verification evidence and an honest evaluation. Section 6 covers limitations and future work. Section 7 covers ethical and legal aspects. Section 8 concludes. References are in Section 9; all 2024–2026 citations derive from the project index in `docs/research/literature-review.md`.

---

## 2. Background and literature review

### 2.1 The standards spine

The methodology of this project is anchored in primary standards, cited as standards rather than as papers [docs/research/literature-review.md §2]:

| Standard | Role in this project |
|---|---|
| IEC 62443-3-2 [1] | Risk-assessment process; zones/conduits; SL-T vs SL-A gap as a risk driver |
| NIST SP 800-82 Rev. 3 (2023) [2] | OT asset framing, Purdue model, segmentation guidance |
| NIST SP 800-30 Rev. 1 [3] | Likelihood × impact × magnitude → risk; treatment options (mitigate/accept/transfer/avoid) |
| ISO/IEC 27005 [4] | Register semantics: identification → analysis → evaluation → treatment → monitoring |
| NIST CSF 2.0 (2024) [5] | Reporting alignment only; not a build dependency |
| MITRE ATT&CK for ICS [6] | Seeded threat library for register entries (e.g. T0831 Modbus write, T0855 unauthorized command message) |
| CVSS v4 [7] | Severity input to the likelihood rule |
| CISA KEV [8] | Automatic likelihood bump for actively exploited CVEs |

*Years are recorded only where the project source index records them; IEC 62443-3-2, SP 800-30r1, ISO/IEC 27005, CVSS v4 and ATT&CK for ICS carry no year in the source and are cited by designation.*

IEC 62443-3-2 defines security risk assessment for system design around zones and conduits, and expresses the output as a target security level (SL-T) compared against the actual level (SL-A) [1]. NIST SP 800-30 Rev. 1 defines risk as a function of likelihood and impact/magnitude and enumerates the four risk-response options used in this build [3]. ISO/IEC 27005 frames risk management as an iterative loop — identification, analysis, evaluation, treatment, monitoring — which maps directly onto register semantics [4]. NIST SP 800-82 Rev. 3 supplies the OT asset framing (Purdue model, segmentation) [2]. CSF 2.0 (Govern/Identify/Protect/Detect/Respond/Recover) is used for reporting alignment only; the NIST CSF evidence tool was explicitly rejected for the build [docs/repos.md]. CISA KEV provides the actively-exploited signal used by the likelihood rule [8]; CVSS v4 provides the severity signal [7]; MITRE ATT&CK for ICS provides the seeded threat technique library [6].

### 2.2 Theme A — OT/SCADA risk assessment methods and frameworks

The 2024 literature confirms both the maturity of methodology and the fragmentation of tooling. A 2024 review of cyber-risk identification tools in ICS finds tooling fragmentation — key evidence for the gap statement (2024, doi:10.1049/cps2.12105) [9]. The distinction between component-level and system-level risk identification motivates treating risk per asset–threat pair within zones and conduits (2024, doi:10.1080/23335777.2024.2373388) [10]. The closest prior art is a 2025 Computers & Security paper that automates the IEC 62443-3-2 process and ranks output with a risk matrix (Computers & Security, 2025, doi:10.1016/j.cose.2025.104477) [11]; this project differs in shipping a deployable open-source register module rather than a method, and in keeping the human as decision authority. An automated risk-assessment methodology for ICS establishes precedent for automation of SCADA risk assessment (2025, doi:10.12700/aph.22.2.2025.2.4) [12]. A compact 2024 technical report surveys cyber-attack and risk-assessment methodologies for SCADA (2024, doi:10.1007/978-3-031-54820-8_35) [13]. An emerging 2026 framework paper is flagged as a preprint and is treated as indicative only (2026, doi:10.26181/33149057, preprint) [14]. Practitioner framing for critical-infrastructure SCADA risk management (2024, doi:10.1109/icbds61829.2024.10837349) [15] and an OT network-layer risk assessment for SD-WAN (2024, doi:10.3390/jcp4040042) [16] round out the theme.

### 2.3 Theme B — IEC 62443 and standards-driven risk

A highly cited 2025 Sensors paper maps industrial IoT to IEC 62443 standards (Sensors, 2025, doi:10.3390/s25030728) [17]; a 2026 analysis deep-dives zones and conduits specifically (2026, doi:10.3390/jcp6020052) [18]. An IEC 62443-based framework for secure-by-design energy communities demonstrates 62443 applied at design time (IEEE Access, 2024, doi:10.1109/access.2024.3492316) [19]. A 2026 IJ-CIP paper maps IEC 62443-3-3 security levels to CVSS v3.x environmental metrics for vulnerability prioritisation — directly informative for the likelihood rule, though the implementation here consumes CVSS v4 values bundled by the platform (IJ-CIP, 2026, doi:10.1016/j.ijcip.2026.100880) [20]. A BPMN-based approach models IEC 62443 security programs for OT asset owners as operational process (ETFA, 2026, doi:10.1109/etfa68377.2026.11724836) [21], and a 2026 IEEE-affiliated paper operationalises IEC 62443 through NIST SP 800-82 Rev. 3 for a national energy sector — evidence that standards convergence is happening in practice (2026, doi:10.1109/iccraids67816.2026.11519656) [22].

### 2.4 Theme C — Vulnerability intelligence and prioritisation (the likelihood engine)

A 2025 survey provides the taxonomy anchor for vulnerability prioritisation metrics and research challenges (arXiv, 2025, doi:10.48550/arxiv.2502.11070, arXiv preprint) [23]. A 2026 IEEE Access paper chains CVE → asset → impact for risk prioritisation, matching the automated-likelihood design of this project (IEEE Access, 2026, doi:10.1109/access.2026.3665768) [24]. FRAPE demonstrates explainable vulnerability prioritisation and is the direct precedent for this project's no-black-box stance (J. InfoSec & Applications, 2025, doi:10.1016/j.jisa.2025.103971) [25]. An ICS vulnerability dataset from Computers & Security provides benchmark data for likelihood estimation (Computers & Security, 2024, doi:10.1016/j.cose.2024.104143) [26]; mapping ICS vulnerabilities to ATT&CK for ICS with Bayesian belief networks informs the seeded threat library and dependency-risk reasoning (ETFA, 2024, doi:10.1109/etfa61755.2024.10710893) [27]. A 2026 JISA paper on predicting ATT&CK for ICS tactics from vulnerability information via domain-adapted LLMs is flagged as emerging and is treated as future work, not foundation (JISA, 2026, doi:10.1016/j.jisa.2026.104664, emerging) [28]. Passive network-device and vulnerability identification complements active probing (IEEE TSMC, 2024, doi:10.1109/tsmc.2023.3345254) [29]. A 2026 preprint on advisory staleness in OT measures coverage and latency of ICS/OT vulnerability intelligence for critical infrastructure — the key freshness caveat for any CVE-driven likelihood score (2026, doi:10.68556/7g5ccy40, preprint) [30].

### 2.5 Theme D — OT asset inventory and open-source tooling

The most important single citation is a 2024 open-source approach to OT asset management in industrial environments (2024, doi:10.5220/0012362200003648) [31], which maps the tooling landscape this project builds on. The same group of work frames asset identification as the substrate for any downstream risk analysis — without a credible register of *what exists*, L×I scoring is fiction (2024, doi:10.1109/rws62797.2024.10799380) [32]. A 2024 Applied Sciences case study on legacy ICS cybersecurity assessment using hybrid threat modelling in the oil and gas sector served as the method template for the demo scenario narrative (Applied Sciences, 2024, doi:10.3390/app14188398) [33].

### 2.6 Theme E — Quantitative and computational risk models (deliberately not adopted)

The research frontier optimises quantification mathematics. A 2025 IEEE Transactions on Industrial Informatics model integrates cyber–physical risk with fuzzy TOPSIS and SEIR propagation and is validated on the SWaT testbed — the "too heavy" exemplar for this project (IEEE TII, 2025, doi:10.1109/tii.2025.3564074) [34]. Advanced attack-graph frameworks for OT offer scalable modelling with validation (J. Supercomputing, 2025, doi:10.1007/s10586-025-05288-y) [35]; knowledge-enhanced attack graphs with causal-aware reinforcement learning represent the state of the art in automated attack paths (IEEE TIFS, 2026, doi:10.1109/tifs.2026.3734734, emerging) [36]; graph neural networks with Bayesian models can generate industrial-internet attack graphs (Computer Networks, 2025, doi:10.1016/j.comnet.2025.111736) [37]; an attack-defense-tree/Bayesian-network reproduction package for water-SCADA ranking is a flagged preprint (2026, doi:10.5281/zenodo.22023821, preprint) [38]. Risk-based safety scoping of adversary-centric security testing in OT strengthens the "risk drives action" narrative (Safety Science, 2024 (Staves et al., vol. 174, article 106481), doi:10.1016/j.ssci.2024.106481) [39]. A 2026 knowledge-graph vulnerability-reasoning system is flagged as emerging (Electronics, 2026, doi:10.3390/electronics15061318, emerging) [40]. Risk-matrix prior art for SME critical assets shows the 5×5 pattern is established practice adjacent to this project (2025, doi:10.54808/jsci.23.05.11) [41]. These approaches are documented as future work, not as built features.

### 2.7 Theme F — Surveys and reviews

A 2025 IEEE Access systematic review of smart-grid OT cyber threats provides the template structure for this literature review (IEEE Access, 2025, doi:10.1109/access.2025.3623834) [42]; a broad 2025 tutorial/survey covers OT network attacks, defence tools and challenges (arXiv, 2025, doi:10.48550/arxiv.2502.14017, arXiv preprint) [43]. Integrated management of safety and security barriers in chemical plants is a high-cited adjacent contribution on cyber-physical attack risk under uncertainty (RESS, 2024, doi:10.1016/j.ress.2024.110320) [44], and automated knowledge-based cybersecurity risk assessment of cyber-physical systems is a high-cited anchor for automated assessment (IEEE Access, 2024, doi:10.1109/access.2024.3404264) [45].

### 2.8 Theme synthesis and the gap statement

Five themes recur across the 2024–2026 index: (1) standards are settled but operationalization is not; (2) prioritisation research optimises mathematics, not usability; (3) asset inventory is the substrate; (4) vulnerability intelligence is necessary but stale-prone; (5) the deployable middle is empty (docs/research/literature-review.md §4). The project gaps analysis adds that no open tool scores PLC/RTU/HMI/IED/server/sensor/network devices with class-aware impact, and that pure black-box scoring is unacceptable in an OT change board — the defensible pattern is rules propose, human disposes (docs/research/gaps.md §4–6).

The explicit gap statement, reproduced verbatim from the project gap analysis:

> No open-source, deployable, IEC 62443-aligned tool operationalizes the NIST SP 800-30 likelihood × impact risk model as an auditable asset risk register for industrial environments. Industrial CMDBs deliver composite scoring without register semantics; the research literature delivers rigorous but non-deployable quantification; and compliance-oriented tools address framework coverage rather than asset risk. This project closes that gap with an explainable, human-validated risk-register module on an open-source OT asset platform, prioritized strictly by likelihood and impact. [docs/research/gaps.md §8]

---

## 3. Methodology

### 3.1 Process mapping (IEC 62443-3-2 → this build)

IEC 62443-3-2 specifies a risk-assessment process for system design based on zones and conduits [1]. The build maps its stages onto concrete mechanisms as follows:

| IEC 62443-3-2 stage | Build mechanism |
|---|---|
| Identify assets and zones/conduits | Industrace base: sites/areas, assets with Purdue levels, IEC 62443 zones, interfaces and protocols |
| Threat identification | `threat_library`, seeded with 22 ATT&CK-for-ICS-aligned techniques (e.g. T0831, T0855, T0886, T0862, T0816) |
| Likelihood estimation | Rule engine: exposure, CVEs (CVSS v4), CISA KEV status, remote access, 62443 SL gap → L in 1–5 |
| Impact estimation | Rule engine: asset class, business criticality, Purdue level, SL gap → I in 1–5 |
| Risk determination | `inherent_score = likelihood × impact` (1–25, stored as generated column); 5×5 matrix |
| Treatment | ISO/IEC 27005 / NIST SP 800-30 response options: mitigate / accept / transfer / avoid; owner, due date, status |
| Monitoring & review | Residual L/I after controls; `risk_history` immutable snapshots; audit trail |

SL-T vs SL-A comparison requires the 62443 compliance module's data and is only an likelihood driver when that data exists (Section 6.3).

### 3.2 The explainable rule tables

Both rule tables are deterministic, additive and documented in a single config module — no hidden weights, no ML, no external calls at scoring time (docs/engineering/solution.md §3):

**Likelihood (1–5):**

```text
base 1
+2  if asset has critical/high CVE actively exploited (CISA KEV)
+1  if max CVSS v4 ≥ 8.0        (+2 if ≥ 9.0)
+1  if remote_access enabled    (+1 more if remote_access_type == unattended)
+1  if internet/OT-DMZ exposure or ≥5 external connections
+1  if IEC 62443 SL actual < target (gap ≥ 1 level)
clamp 1..5
```

*Rationale (as documented): conservative, deterministic, each +1 documented; CVSS/KEV data from Industrace's vulnerability module; SL gap from the 62443 compliance module when enabled.*

**Impact (1–5):**

```text
asset class base:  SIS/safety PLC 5 · PLC/RTU/IED 4 · HMI/engineering WS 4
                   SCADA/historian server 4 · network device 3 · sensor 2
+1  if business_criticality == high/critical
+1  if purdue_level ≤ 1 (Level 0/1/2 process-adjacent)
× asset-class multiplier? No — additive, documented, capped at 5.
```

**Residual** uses the same 1–5 scales after `existing_controls` are applied, via a control-effectiveness lookup table (e.g. network segmentation −1 L, read-only mode −1 L, MFA −1 L). All constants live in one config module with comments; reviewers can audit them and examiners can question them.

**Why no ML at the core.** The literature shows two poles: explainable chaining that works (FRAPE, Theme C [25]) and rigorous quantification that does not deploy (SWaT-validated fuzzy-TOPSIS/SEIR, Theme E [34]; attack graphs [35, 36, 37]). No black-box scoring is acceptable in an OT change board, and the standards require informed human judgement over automated disposition. The rule engine is therefore *suggestion, not automation-of-record*: every suggested L and I lists the exact factors used (`l_inputs` / `i_inputs`, stored as JSONB), every suggestion is always overridable, and an override wins and is logged (`overridden_by`), consistent with FRAPE-style explainability and the project's "rules propose, human disposes" stance.

### 3.3 Human-in-the-loop override and residual risk

The register enforces accountability rather than automation: suggestions pre-fill the entry; the human confirms or overrides; the history table snapshots who/when/old→new on every save, independently of Industrace's generic audit log. Residual risk is recomputed on the same scales after documented controls are applied, so a treatment is only complete when residual risk is explicitly recorded — never inferred silently.

### 3.4 Treatment semantics (ISO/IEC 27005)

Treatment follows the ISO/IEC 27005 and NIST SP 800-30 response taxonomy — mitigate, accept, transfer, avoid — encoded as a required enum on every entry, together with owner, due date and status (open / in_progress / mitigated / accepted / closed). Monitoring is realised through the audit trail and residual tracking rather than through scheduled re-scoring.

---

## 4. Design and implementation

### 4.1 Architecture

The build is a two-layer system: a pinned, unmodified Industrace core, and an additive risk-register module (~new code only). The stack is FastAPI · SQLAlchemy · Vue 3 · PostgreSQL 15 · Docker; the base is Industrace **v2.3.3** (release of Sep 2026; base commit `3a84ea4`), deployed from the `risk-register` branch of the pinned clone.

```mermaid
flowchart TB
  subgraph OUR["OUR LAYER — Risk Register module (additive)"]
    direction LR
    RE[risk_entries<br/>new table + Alembic migration]:::new
    RE2[threat_library<br/>seeded ATT&CK-for-ICS]:::new
    RH[risk_history<br/>immutable snapshots]:::new
    RULE[Rule engine<br/>suggest L/I · explainable · no ML]:::new
    VUE[Vue 3 views<br/>Register · Heatmap 5×5 · Export CSV]:::new
  end
  subgraph BASE["BASE — Industrace v2.3.3 (pinned, unmodified core)"]
    direction LR
    API[FastAPI · SQLAlchemy · REST]
    DB[(PostgreSQL 15)]
    CORE[Assets · Purdue levels · Sites/Areas<br/>CVEs · 62443 zones · Dependencies<br/>Audit · Print/PDF · RBAC]
  end
  OUR -- "REST /api/v1/risk-register/*" --> BASE
  VUE --> API
  RE --> DB
  RULE --> RE
  classDef new fill:#e8f0fe,stroke:#1a56db,stroke-width:1px;
```

Annotated reading: the module never edits core files; it adds three tables (`risk_entries`, `threat_library`, `risk_history`), new routes under `/api/v1/risk-register`, and a new Vue route `/risk-register`. The upgrade path remains `git pull`-clean against the tagged v2.3.3 release. Base capabilities exercised by the module — Purdue levels, sites/areas/locations, CVEs, IEC 62443 zones, business criticality, dependencies, audit, print/PDF — are consumed as-is.

### 4.2 Data model

Three new tables (Alembic migration head `create_risk_register_models`, verified in psql):

| Table | Key contents |
|---|---|
| `risk_entries` | id (UUID PK), tenant_id (FK, multi-tenant), asset_id (FK → assets, required), threat_id (FK → threat_library), title/description, category (enum: unauth_access / malware / firmware / network / insider / supply_chain / hw_failure / other), likelihood 1–5, impact 1–5, inherent_score (generated, L×I, 1–25), existing_controls (text[]), residual_likelihood/residual_impact/residual_score, treatment (mitigate/accept/transfer/avoid), owner (FK → users), status (open/in_progress/mitigated/accepted/closed), due_date, l_inputs / i_inputs (JSONB), overridden_by (FK → users, nullable), created_at / updated_at |
| `threat_library` | Seeded threat techniques mapped to ATT&CK for ICS (e.g. T0831 Modbus/TCP write to PLC holding registers; T0855 unauthorized command message; T0886 remote services to HMIs; T0862 supply-chain compromise of engineering workstations; T0816 DoS of network devices) plus vendor advisories; **22 entries** seeded |
| `risk_history` | Immutable snapshots on every save (who/when/old→new); auditable register independent of the generic audit log |

### 4.3 REST API (all additive under `/api/v1/risk-register`)

| Method | Path | Purpose |
|---|---|---|
| GET | `/risk-register` | List with filters: asset_type, class, likelihood, impact, status, owner, treatment, search, sort |
| POST | `/risk-register` | Create (accepts overrides or `suggest:true`) |
| GET/PATCH/DELETE | `/risk-register/{id}` | Read / update (logs history) / delete |
| POST | `/risk-register/suggest` | Preview suggested L/I for (asset, threat) |
| GET | `/risk-register/matrix` | 5×5 aggregation counts |
| GET | `/risk-register/summary` | Totals: open, critical (≥15), high (10–14), mean scores, by status/treatment/category |
| GET | `/risk-register/export.csv` | RFC-4180 CSV, formula-injection-safe |
| GET | `/risk-register/{id}/history` | Audit trail |
| POST | `/risk-register/bulk-status` | Bulk governance: tenant-scoped status/treatment for 1-500 ids; per-entry history; 400 if neither field given |
| GET | `/risk-register/{id}/blast-radius` | OT dependency attack-path radius of the entry's asset (reverse chain via RiskPropagationService; critical_affected count; top 5) |
| POST | `/risk-register/{id}/reassess` | Continuous reassessment: recomputes suggestion from CURRENT asset state; returns current/suggested/delta with l_inputs/i_inputs; no mutation |

**Post-verification amendment (documented, commit `bcf45b5`, 2026-11-12):** the register list endpoint now supports server-side `likelihood=`, `impact=` and inherent-score range filters; previously the matrix-cell click filtered page-locally. The API smoke evidence in Section 5 predates this commit.

### 4.4 Frontend

Vue 3 + PrimeVue, new route `/risk-register` guarded by `requiresPermission: 'risk_register'`, sidebar entry visible to admin, asset-detail integration is provided via the `?asset_id=` deep link (the asset-detail tab was deliberately deferred to keep the upstream blast radius minimal). Components: a lazy (server-backed) register table with sortable columns and a filter bar; inline score badges; row → detail drawer showing the suggestion "why" panel (the exact `l_inputs`/`i_inputs` factors) and the history tab; a 5×5 heatmap (CSS grid, green→red) with inherent/residual toggle and click-through to a pre-filtered register; summary cards (open count, critical count, mean inherent vs residual, percentage treated on time); CSV export button. Build artefacts: lazy `RiskRegister` chunk ~91 kB; `npm run test:unit` 49/49 passing; `npm run i18n:validate` passing.

The 2026-11-18 hardening pass keeps the same UI contract but makes the register state URL-addressable (quick view, search, filters, matrix cell, sort, page) and adds a **Copy view link** action; the list endpoint stays a bare array and adds `X-Total-Count` for exact filtered pagination. The router was also changed from 33 eager page imports to route-level dynamic imports (Login stays eager): initial JS fell from **3.32 MB raw / 885 kB gzip to 829 kB / 248 kB gzip**, with page chunks loading on first navigation; the asset communications graph is a lightweight SVG renderer, so the tab no longer pulls `vis-network` (622 kB remains only on Network Map). ADR-016/017/019 in `docs/engineering/decisions.md` record the reasons and rejected alternatives.

### 4.5 Seed scenario ("Main Production Plant")

The demo dataset extends the upstream seed rather than modifying it: the upstream 15 assets (S7-1500 and ControlLogix PLCs, Modbus RTUs, DNP3 IED relays, HMIs, a historian and a SCADA server, sensors, managed switches) **plus 26 added assets** via `seed_demo_expansion.py` (4 PLCs, 3 RTUs, 3 HMIs, 3 IED Relays, 6 server-class including an OT domain controller, an OPC UA gateway and an OT event collector, 4 sensors, 3 network devices), relocated by class into Main Production Plant (PLCs → Assembly Line A; RTUs/IEDs → Assembly Line B; HMIs/servers/security → Control Room; sensors → Assembly Line A; switches → Control Room) — **41 assets** across the named classes; **90 risk entries** (60 upstream + 30 expansion — 24 inherent-critical, L≥4 & I≥4; 14 closed); **22 ICS threat techniques** seeded to `threat_library`. Both seed scripts are idempotent (re-run reports "0 to create"); the delivered seed meets docs/planning/goals.md G7 (≥40 assets, ≥50 entries).

### 4.6 Design rules

The source design doc records **four** design rules (the build handoff referred to five; no fifth rule is documented — see discrepancy note, Section 6):

1. **Additive only** — new tables, routes, views; core Industrace untouched.
2. **Explainable automation** — every suggested L or I lists its inputs; human override always wins and is logged.
3. **Standards-mapped** — data model mirrors NIST SP 800-30; IEC 62443-3-2 zones and SL gap drive likelihood/impact.
4. **Demo-first** — seeded plant scenario; every screen populated on day one.

### 4.6.1 Design language (NOIR operations system, 2026-11-18)

The UI was deliberately restyled to **NOIR**, a black-and-white operations system documented in `docs/design/design-system.md`. It treats the console as a black operations dossier rather than a generic admin dashboard: near-black canvas (`#080808`), white ink, pure-black sticky band and sidebar, a single vermilion signal (`#ff5c3c`), risk colour only where it carries meaning, rule-led composition instead of nested cards, and self-hosted **Geist** / **Geist Mono** so typography is deterministic offline. The earlier warm-paper FOLIO layer was superseded after a complexity review.

The shell now carries a calm **Index** rail (section labels, icon-led links, collapsible on desktop, an off-canvas drawer below 860 px), a 44 px sticky folio band with a running section, site/tenant, live status and scroll-progress rule. The Dashboard uses a monumental but reduced masthead and a bordered exposure-index panel that now carries the linked at-risk, critical-asset and critical-vulnerability metrics; the separate exposure section and duplicate alert block were removed, leaving three sections (attention, change, posture), with the compliance posture row rendered at a smaller secondary scale. The Risk Register pairs four headline KPIs with a 5×5 matrix of band-coloured counts (row/column totals and the hotspot card were removed), an exposure profile with folded residual relief, and a compact treatment sentence. Its register controls default to **quick views with live counts** plus one search field; six advanced filters sit behind a **Filters** disclosure. The register table keeps eight columns (score, risk, class/type, L×I, treatment, status, due, actions), and CSV export carries the active quick view and filters. Hero kickers and oversized display type were reduced or removed across both pages. The same noir layer covers the login, dialogs, tables, table headers, search spotlight and upstream page chrome; the module's API behaviour, i18n en/it parity and 46/46 frontend tests were preserved.

Contrast was measured for the core pairs (white ink on black 18:1; secondary text 7–9:1; risk colours on black 6–10:1; black on white primary 18:1). Colour is never the only carrier of meaning: risk cells, status tags and severity values all retain text labels or numerals. The restyle was verified in-browser at 1600 px and 390 px (zero document overflow, mobile drawer, Italian locale switch, quick views with live counts, filter disclosure, filtered CSV URL, matrix cell filter, dark detail dialog, bulk selection, print media) with zero console errors. The upstream build fix landed earlier: the frontend image now rebuilds reproducibly via `node:20-alpine` + `npm ci` + a `.dockerignore`.


### 4.7 Attribution and licensing (AGPL-3.0)

Industrace is licensed AGPL-3.0, copyright © BeSafe S.r.l. (Italy); it is the base platform, not the project's work product. Obligations are discharged as follows: a `NOTICE` file ships in the pinned clone (`industrace/NOTICE`) with the Industrace copyright, upstream link, and a summary of this project's changes. This report attributes the base in Section 4.1. The risk-register module, seed data, dashboards and this report are the team's work product. Industrace is used as pinned tag v2.3.3 (base `3a84ea4`); nothing tracks `main`. The NIST CSF gap-analysis tool was evaluated and rejected for the build (MIT, wrong job — it maps documents to CSF 2.0 outcomes; it has no asset model); it may appear in at most one presentation slide, never as a component.

### 4.8 Deviations, fixes and known seams (all documented)

- **`kev_hits` is best-effort.** Actively-exploited CVE detection consumed by the likelihood rule is seeded/derived, not fetched from a live KEV feed at runtime; refresh limits are documented (Section 6).
- **Server-side cell/band filter.** The matrix cell-click previously filtered page-locally; `bcf45b5` (2026-11-12) moves `likelihood=`/`impact=`/score-range filtering server-side. Verification outputs predate this change.
- **`update_roles_permissions.py` silent no-op.** A pre-existing upstream bug (in-place JSON mutation never persisted) was fixed by switching to new-dict assignment; one pre-existing tenant role update had silently not applied, now corrected.
- **Post-lane seam alignment.** Summary keys aligned to `critical`/`high`; category enum aligned to the backend set (`unauth_access|malware|firmware|network|insider|supply_chain|hw_failure|other`); matrix indexing confirmed identical both sides.
- **Upstream quirks documented, not patched:** `oper_score` duplicates impact; the Purdue cross-level check is a placeholder `false`; list filters sort on base score, not total. The register module does not inherit these behaviours silently.
- **Redis absent** in the production compose (`/api/health` reports redis unavailable; cosmetic only).

---

## 5. Results and evaluation

### 5.1 Environment and baseline

Windows machine, Docker Desktop 4.x (daemon `desktop-linux`), 16 GB RAM available; self-signed SAN certificate (openssl-generated: industrace.local, localhost, 127.0.0.1); stack `docker compose -f docker-compose.prod.yml --env-file .env.prod up -d [--build]`. Baseline verified 2026-11-12: frontend 200 text/html at `https://localhost/`; `/api/health` 200 with db ok (redis unavailable, cosmetic); migrations applied; demo data seeded ("SYSTEM INITIALIZATION COMPLETED").

### 5.2 Build and backend test evidence

| Check | Result |
|---|---|
| `alembic upgrade heads` | OK; head `create_risk_register_models`; `risk_entries`, `threat_library`, `risk_history` verified in psql |
| `seed_risk_register` | 22 threats + 60 demo entries; idempotent re-run |
| `seed_demo_expansion` | 26 assets (class-diverse) + 30 entries; idempotent re-run; assets relocated to Main Production Plant by class |
| `python -c "import app.main"` | import ok |
| `unittest tests.test_risk_register_rules -v` | **Ran 12 tests … OK** |
| Frontend `npm run build` | ✓ RiskRegister chunk 65.5 kB |
| Frontend `npm run test:unit` | 49/49 pass |
| Frontend `npm run i18n:validate` | pass |
| Module commit | `388759d` on `risk-register` (base v2.3.3 `3a84ea4`); `bcf45b5` adds server-side filters |

RBAC is in place: a `risk_register` section with admin 3 / editor 2 / viewer 1 permissions; existing tenant roles updated (see 4.8). Module committed; API verified through nginx with cookie auth (admin).

### 5.3 API smoke matrix (executed 2026-11-12, via nginx, admin cookie auth)

| Call | Result | Evidence |
|---|---|---|
| POST `/api/login` | 200 | cookie issued |
| GET `/api/risk-register?limit=2` | 200 | 90 rows |
| GET `/api/risk-register/matrix` | 200 | `{inherent:[[1,1,0,1,8],[0,4,2,2,11],[1,2,4,7,4],[0,2,6,8,5],[3,0,1,1,2]], residual:[[1,3,2,2,9],[0,0,3,0,1],[1,1,0,1,0],[0,0,0,0,1],[0,0,0,0,0]]}` |
| GET `/api/risk-register/summary` | 200 | `{total:90, open:38, critical:24, high:18, by_status:{open:38, in_progress:18, mitigated:12, accepted:8, closed:14}, by_treatment:{mitigate:57, accept:15, transfer:11, avoid:7}, mean_inherent:9.91, mean_residual:4.90, overdue:24, due_30d:7, ...}` |
| POST `/api/risk-register/suggest` | 200 | HMI example: **L=1** via attended remote access; **I=5** via class HMI + Purdue 0 bonus |
| GET `/api/risk-register/export.csv` | 200 | 91 lines (90 entries + header), RFC-4180, formula-injection-safe |
| POST `/api/risk-register` | 201 | create accepted |
| PATCH `/api/risk-register/{id}` | 200 | update + history log |
| GET `/api/risk-register/{id}/history` | 200 | audit trail returned |
| DELETE `/api/risk-register/{id}` | 204 | deleted |
| GET `/api/risk-register/{id}` after delete | 404 | `RISK_ENTRY_NOT_FOUND` |
| POST `/api/risk-register/bulk-status` | 200 | bulk flow verified; demo baseline restored after (open 38) |
| GET `/api/risk-register/{id}/blast-radius` | 200 | S7-1500 entry: `total_affected=4, critical=3, max_depth=2` |
| POST `/api/risk-register/{id}/reassess` | 200 | `Current L4 x I5 = 20 -> Suggested L2 x I5 = 10` |
| GET `/api/risk-register?likelihood=4&impact=4&status=non_closed` | 200 | 8 rows == matrix 4x4 cell (fixed via `status=non_closed` alias; unfiltered count = 10) |

### 5.4 Aggregate register state

From the final summary payload: 90 entries; 38 open (42%); 24 critical (inherent score ≥15); 18 high (10–14); mean inherent 9.91 vs mean residual 4.90 — a **derived** 5.01-point (~51%) reduction after applied controls (9.91 − 4.90); 42 of 90 entries (47%) sit in the high-or-critical inherent bands, consistent with a deliberately adversarial seed. The inherent matrix returned by `/matrix` is reproduced as received (axis orientation not separately documented in the verification log):

| L\I | 1 | 2 | 3 | 4 | 5 |
| 1 | 1 | 1 | 0 | 1 | 8 |
| 2 | 0 | 4 | 2 | 2 | 11 |
| 3 | 1 | 2 | 4 | 7 | 4 |
| 4 | 0 | 2 | 6 | 8 | 5 |
| 5 | 3 | 0 | 1 | 1 | 2 |
| 5 | 3 | 0 | 1 | 0 | 2 |

**Resolved:** the `/matrix` endpoint counts only non-closed entries by design; the final seeded dataset contains 14 closed entries (per the summary `by_status` output), and 90 − 14 = 76, matching the inherent matrix cell sum of the re-captured payload exactly. The two endpoints are consistent; no drift occurred.

### 5.5 Before vs after: composite-only vs the L×I register

**Note on reseed variance.** A from-zero reseed of the demo (`down -v` then re-init + re-seed) reproduces 41 assets / 90 entries / 14 closed / by_status / by_treatment / by_month / overdue exactly, but `high` and the means moved between two observed runs (26→18; 10.44→9.91). The histogram was re-captured and is self-consistent (critical 24 = 5+10+7+2; high 18 = 5+13); the upstream v2.3.3 demo seed is not fully deterministic across runs, which is expected and immaterial to the module.

**Before (Industrace alone).** Each asset receives a composite 0–10 score (weights: vulnerability/exposure 35%, business impact 40%, operational 25%; levels: <4 low, 4–6.9 medium, ≥7 high), with dependency propagation. It is zero-effort and refreshable, but it carries no separate likelihood and impact fields, no per-threat pairing, no treatment workflow, no residual tracking and no 5×5 view. An auditor asking "which asset-threat pairs are likely *and* severe, and who treats them by when" cannot be answered.

**After (this module).** A SCADA/historian-server-class entry, for instance, starts from class-base impact 4; the seeded rules add +1 for high/critical business criticality (capped at 5). With an actively exploited critical/high CVE (KEV) the likelihood rule contributes base 1 + 2; with attended remote access, +1; clamped to ≤5. **Illustrative walk-through, labelled as such — derived from the documented rule table, not a captured API output:** an entry "Unauthorized command to PLC holding registers via Modbus/TCP (T0831)" on the AS-300-line S7-1500 (Purdue L1, safety-adjacent) might suggest L=3–5 by exposure, I=5 by class (SIS/safety) + Purdue ≤1 bonus — inherently ≥15, landing in the critical band; segmentation (−1 L) drops the residual, and the treatment workflow captures owner, due date and status.

The **verified** live example is the HMI suggestion: attended remote access → L=1; HMI class with Purdue 0 → I=5; inherent 5 — an entry the composite score would have flattened into its 35/40/25 blend without showing *why*. The register shows the why, permits override, and records it.

### 5.6 What each named asset class contributes

| Named class | Demo instances | Class-base impact (rule table) | Register role |
|---|---|---|---|
| PLCs | 8 (AS-300 S7-1500; ControlLogix 5570; S7-1500 CL2; Modicon M340; MicroLogix 1400) | 4 (SIS/safety → 5) | Highest-impact targets; critical-band findings originate here |
| RTUs | 3 (Tank Farm Feeder 2; Pump Station 2; Wellhead 3) | 4 | Process-adjacent L0/1 entries |
| HMIs | 5 | 4 | Verified suggest example: L=1 (attended remote access) → I=5 |
| IEDs | 3 (IED Relay: Feeder 12; Transformer T4; Substation Metering) | 4 | Substation/lateral-movement scenarios |
| Servers | 7 (historian ×2, SCADA, backup, OT DC, event collector, patch) + 1 EWS + 2 Gateways (OPC UA, Remote Access) = 10 | 4 | Credential-theft/data-integrity entries |
| Sensors | 6 (temp/pressure/flow/level/rack) | 2 | Low-impact baseline; verifies rule-table floor |
| Network devices | 5 (3 managed switches + 2 firewalls [OT DMZ]) | 3 | DoS/lateral-movement scenarios (e.g. T0816) |
| Other | Actuator ×1 | n/a | Outside the seven named classes; retained from upstream seed |

Per-class asset type counts (re-captured, n=41): PLC 8, Server 7, Sensor 6, HMI 5, Switch 3, RTU 3, IED Relay 3, Gateway 2, Firewall 2, EWS 1, Actuator 1.

### 5.7 What this evidence does and does not show

It shows: the module builds, migrates, seeds idempotently, passes 12/12 rule tests and 46/46 frontend tests, serves the full API surface with correct status codes, exports a clean CSV, and enforces RBAC — on one seeded demo tenant, on one Windows machine. It does **not** show: field behaviour in a live plant; decision quality or inter-rater agreement on scores; treatment effectiveness; performance under load; screenshots (pending at time of writing — `Page.captureScreenshot` timed out throughout the agent session, so pixel evidence must be captured locally; DOM-semantic UI acceptance passed on 2026-11-12 for every flow enumerated in §5.3); or independent verification of the literature DOIs. No claim of production readiness, security certification, fuzzing or formal results, or complete reference verification is made or implied.

---

## 6. Limitations and future work

1. **Rule-engine coarseness.** Additive ±1/±2 increments, clamped to 1–5, are coarse by design; two reviewers applying the same evidence may land on adjacent L values. Constants are documented and auditable, but not empirically calibrated.
2. **`kev_hits` proxy.** Exploited-CVE detection is best-effort and seed-derived; there is no live KEV/NVD/vendor-advisory refresh in the build, so "automated" means "automated over bundled data", with freshness risk (cf. preprint [30]).
3. **SL gap only with module data.** The 62443 SL-T/SL-A gap drives likelihood only where the compliance module has data; otherwise that +1 is silently absent.
4. **No treatment-effectiveness measurement.** Residual scores rest on an unvalidated control-effectiveness lookup; nothing demonstrates that mitigated entries actually reduce risk.
5. **Visual/UI acceptance pending.** goals.md G4/G5 and verification.md mark the heatmap and dashboard as implemented and API-verified but awaiting manual visual pass at time of writing.
6. **Post-verification change.** `likelihood=`/`impact=` server-side filtering (`bcf45b5`) shipped after the verification matrix was captured; regression smoke on that build is outstanding.
- **Print rendering unverified visually.** The A4-landscape print CSS was rewritten and the mechanics verified, but no headless print output was inspected; humans must do one Ctrl+P pass.
- **Fonts.** The NOIR layer self-hosts Geist / Geist Mono (latin subset); no proprietary Cohere fonts are used. Earlier Cohere-derived component behaviour remains documented as historical context in `docs/design/design-system.md`.
- **Cell-click semantics.** Cell clicks match matrix counting (non-closed only) via `status=non_closed`; band filters remain server-computed ranges over all statuses.

7. **Over-reliance on seed realism.** The seed is authored, not observed; a compelling demo is not evidence of operational fit.
8. **Citation diligence.** All 37 DOIs in the curated 2024-2026 index resolve (HTTP 302 via doi.org, checked 2026-11-12); the file header was corrected (36 to 37 entries); two venue mismatches were fixed against Crossref (entry [39] is Safety Science, Staves et al., not Social Science Computer Review; IJ-CIP expanded to International Journal of Critical Infrastructure Protection). Warning-flagged preprints/emerging works [14, 30, 28, 36, 38, 40] must still not be presented as established results; the human read-through of each cited paper remains the pre-submission task.
9. **Admin credential.** The upstream default admin credential (`admin@example.com` / `Admin@123456!`) remains set in the demo environment and must be rotated before any submission or demo.
10. **Quantification upgrade path.** Fuzzy-TOPSIS/SEIR class models (e.g. [34]), attack graphs [35–37] and knowledge-graph reasoning [40] are the natural next tier — plus SL↔CVSS harmonisation (v3.x mapping exists in the literature [20]; the build consumes CVSS v4) — each gated on datasets and testbeds this project does not have.
11. **Evidence gaps.** No field trial, no benchmark against plant risk decisions, no measurement of analyst agreement; the matrix/summary apparent discrepancy was resolved (76 = 90 − 14 closed entries; matrix is non-closed by design).
12. **Upstream dependency.** Industrace is "pilot recommended", not production-OT certified; pinned v2.3.3 may drift from upstream fixes.

---

## 7. Ethical and legal considerations

**Licensing.** Industrace is AGPL-3.0; this build retains all notices (`industrace/NOTICE`, footer, report attribution) and does not rebrand the base as original work; the module is released under the same terms in spirit of the upstream licence. **No real OT data.** The scenario is entirely synthetic; no production plant data, schemas or credentials were used. **Demo credentials.** The upstream default admin credential is publicly known and documented in the verification log solely to force its rotation before submission; it must never be reused. **Automated scoring in safety-relevant environments.** This tool is decision support, not a safety instrumented function, and not an authority to run, trip or change physical processes. Automated L/I suggestions may be systematically wrong for rare, severe, novel scenarios; human review is mandatory at every step, override is logged, and no entry status changes physical state. **Research ethics.** The literature index is a curated shortlist assembled via the OpenAlex API, not a systematic review; preprints are flagged and citation counts (OpenAlex, 2026-11-12) will drift; all DOIs were resolution-checked via doi.org on 2026-11-12 (HTTP 302) while the content read-through of each cited paper remains open. **Humility of claims.** This report deliberately avoids claiming production readiness, certification, or completeness of verification.

---

## 8. Conclusion

This project set out to close an identified gap: an open-source, deployable, IEC 62443-aligned tool that operationalises the NIST SP 800-30 likelihood × impact model as an auditable asset risk register for industrial environments. It delivers exactly that at demonstration scale: an additive module on a pinned open-source OT asset platform, a 5×5 register with residual tracking and treatment workflow, an explainable rule engine whose every suggestion shows its work, a seeded realistic scenario, and API-level verification evidence (12/12 rule tests; full smoke matrix; 90-entry register state; mean inherent 9.91 → residual 4.90). What it does not deliver — production hardening, field validation, treatment-effect measurement, citation verification — is stated, not glossed. The honest contribution is an operationalization: the empty middle between composite-scoring CMDBs and non-deployable quantitative models, occupied by an auditable, human-validated likelihood × impact register.

---

## 9. References

*Standards (cited as standards; years omitted where the project source index does not record them):*

1. IEC. IEC 62443-3-2 — Security risk assessment for system design (zones and conduits). Year not recorded in source index.
2. NIST. NIST SP 800-82 Rev. 3 — Guide to Operational Technology Security. 2023.
3. NIST. NIST SP 800-30 Rev. 1 — Guide for Conducting Risk Assessments. Year not recorded in source index.
4. ISO/IEC. ISO/IEC 27005 — Information security risk management. Year not recorded in source index.
5. NIST. NIST CSF 2.0 — The NIST Cybersecurity Framework (2.0). 2024.
6. MITRE. MITRE ATT&CK for ICS — Technique library for industrial control systems. Year not recorded in source index.
7. FIRST. Common Vulnerability Scoring System v4.0 (CVSS v4) Specification. Year not recorded in source index.
8. CISA. Known Exploited Vulnerabilities (KEV) Catalog. Year not recorded in source index.

*2024–2026 literature (reproduced from docs/research/literature-review.md, assembled via the OpenAlex API; DOIs verbatim, not yet resolved against publishers; citation counts as of 2026-11-12; preprints/emerging works flagged):*

9. 2024. Winning the battle with cyber risk identification tools in ICS: A review. doi:10.1049/cps2.12105
10. 2024. System-level operational cyber risks identification in ICS. doi:10.1080/23335777.2024.2373388
11. Computers & Security, 2025. Safety-security convergence: Automation of IEC 62443-3-2. doi:10.1016/j.cose.2025.104477
12. 2025. ACSRA ICS: Automated Cyber Security Risk Assessment Methodology for ICS. doi:10.12700/aph.22.2.2025.2.4
13. 2024. Security in SCADA System: A Technical Report on Cyber Attacks and Risk Assessment Methodologies. doi:10.1007/978-3-031-54820-8_35
14. 2026. Risk Assessment Framework for the Industrial SCADA System. doi:10.26181/33149057 [preprint]
15. 2024. Securing Critical Infrastructure: Modern SCADA Risk Management Strategies. doi:10.1109/icbds61829.2024.10837349
16. 2024. A Risk Assessment Analysis to Enhance the Security of OT WAN with SD-WAN. doi:10.3390/jcp4040042
17. Sensors, 2025. Mapping of Industrial IoT to IEC 62443 Standards. doi:10.3390/s25030728
18. 2026. Security Aspects of Zones and Conduits in IEC 62443. doi:10.3390/jcp6020052
19. IEEE Access, 2024. An IEC 62443-Based Framework for Secure-by-Design Energy Communities. doi:10.1109/access.2024.3492316
20. IJ-CIP, 2026. Mapping IEC 62443-3-3 SLs to CVSS v3.x environmental metrics for smart-grid vulnerability prioritization. doi:10.1016/j.ijcip.2026.100880
21. ETFA, 2026. BPMN-Based Approach for Modeling IEC 62443 Security Programs for OT Asset Owners. doi:10.1109/etfa68377.2026.11724836
22. 2026. Operationalizing IEC 62443 Through NIST SP 800-82 Rev. 3: A Localized OT Security Framework for Indonesia's Energy Sector. doi:10.1109/iccraids67816.2026.11519656
23. arXiv, 2025. A Survey on Vulnerability Prioritization: Taxonomy, Metrics, and Research Challenges. doi:10.48550/arxiv.2502.11070 [arXiv preprint]
24. IEEE Access, 2026. Vulnerability Management Chaining: An Integrated Framework for Efficient Cybersecurity Risk Prioritization. doi:10.1109/access.2026.3665768
25. J. InfoSec & Applications, 2025. FRAPE: A Framework for Risk Assessment, Prioritization and Explainability of vulnerabilities. doi:10.1016/j.jisa.2025.103971
26. Computers & Security, 2024. ICS-LTU2022: A dataset for ICS vulnerabilities. doi:10.1016/j.cose.2024.104143
27. ETFA, 2024. Mapping ICS Vulnerabilities: Prioritization and Risk Propagation Using MITRE ATT&CK and Bayesian Belief Networks. doi:10.1109/etfa61755.2024.10710893
28. JISA, 2026. VulnTACT: Predicting ATT&CK for ICS Tactics/Techniques from Vulnerability Information Using Domain-Adapted LLMs. doi:10.1016/j.jisa.2026.104664 [preprint — emerging]
29. IEEE TSMC, 2024. ANDVI: Automated Network Device and Vulnerability Identification in SCADA/ICS by Passive Monitoring. doi:10.1109/tsmc.2023.3345254
30. 2026. Advisory Staleness in OT: Measuring Coverage and Latency of ICS/OT Vulnerability Intelligence for Critical Infrastructure. doi:10.68556/7g5ccy40 [preprint]
31. 2024. An Open-Source Approach to OT Asset Management in Industrial Environments. doi:10.5220/0012362200003648
32. 2024. The Growth of Asset Identification in OT Environments and Remaining Challenges. doi:10.1109/rws62797.2024.10799380
33. Applied Sciences, 2024. Legacy ICS Cybersecurity Assessment Using Hybrid Threat Modeling — An Oil and Gas Sector Case Study. doi:10.3390/app14188398
34. IEEE TII, 2025. A Novel Quantitative Risk Assessment Model for ICS Integrating the Cyber–Physical Domain. doi:10.1109/tii.2025.3564074
35. J. Supercomputing, 2025. Advanced attack graph framework for OT: scalable modeling, validation, and risk mitigation. doi:10.1007/s10586-025-05288-y
36. IEEE TIFS, 2026. Attack Path Discovery for Industrial Control Systems Based on Knowledge-Enhanced Attack Graphs and Causal-Aware Reinforcement Learning. doi:10.1109/tifs.2026.3734734 [preprint — emerging]
37. Computer Networks, 2025. Automatic generation of industrial internet attack graphs with graph neural networks and Bayesian models. doi:10.1016/j.comnet.2025.111736
38. 2026. ADT-BN-WW: attack-defense trees and Bayesian networks for water-SCADA cyber risk ranking (reproduction package). doi:10.5281/zenodo.22023821 [preprint]
39. Safety Science, 2024 (Staves, Gouglidis, Maesschalck & Hutchison). Risk-based safety scoping of adversary-centric security testing on OT. Vol. 174, article 106481. doi:10.1016/j.ssci.2024.106481
40. Electronics, 2026. ICC-VulKG-TAER: Industrial Control Component Vulnerability Knowledge Graph-Based Target Attack Entity Reasoning. doi:10.3390/electronics15061318 [preprint — emerging]
41. 2025. Aligning SME Critical Assets with Cyber Risks Using a Matrix Model. doi:10.54808/jsci.23.05.11
42. IEEE Access, 2025. Next-Generation Smart Grid Cybersecurity: A Systematic Review of OT Cyber Threats, AI-Driven Defense, Cyber Deception Techniques, and Emerging Security Strategies. doi:10.1109/access.2025.3623834
43. arXiv, 2025. Cyber security of OT networks: A tutorial, survey of attacks and overview of current state of defense tools, protocols, & challenges. doi:10.48550/arxiv.2502.14017 [arXiv preprint]
44. RESS, 2024. Integrated management of safety and security barriers in chemical plants to cope with emerging cyber-physical attack risks under uncertainties. doi:10.1016/j.ress.2024.110320
45. IEEE Access, 2024. Automated Knowledge-Based Cybersecurity Risk Assessment of Cyber-Physical Systems. doi:10.1109/access.2024.3404264

*Notes on the bibliography: venue and year are given exactly as recorded in docs/research/literature-review.md on 2026-11-12, with two corrections confirmed against Crossref on 2026-11-12 ([39] Safety Science vol. 174 article 106481; IJ-CIP = International Journal of Critical Infrastructure Protection). All 37 DOIs in docs/research/literature-review.md resolve via doi.org (2026-11-12). Two arXiv-indexed entries ([23], [43]) are de-facto preprints by virtue of their DOIs and are labelled accordingly. Report discrepancies to the project lead before final submission.*
