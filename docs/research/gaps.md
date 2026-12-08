# Gaps — what exists, what doesn't, and what this project closes

**Date:** 2026-11-12 · **Status:** Draft v1

## 1. Gap 1 — Methodology exists, tools don't

IEC 62443-3-2, NIST SP 800-30 and ISO/IEC 27005 all describe risk as
**likelihood × impact → treatment → monitor**. None of them ships an application.
The field's energy (2024–2026) went into *quantification mathematics* — fuzzy TOPSIS,
SEIR propagation, attack graphs, GNN/Bayesian inference (see `research.md` §E) —
validated on testbeds (SWaT, SWAT, WADI), not into deployable registers.

**Consequence:** a student project can contribute an honest, standards-aligned
*operationalization* without pretending to advance the math.

## 2. Gap 2 — Industrial CMDBs score, they don't register

Industrace (our base) computes an automatic **composite 0–10 risk score**
(weights: vulnerability/exposure 35%, business impact 40%, operational 25%, plus
dependency propagation; levels: <4 low, 4–6.9 medium, ≥7 high). Strengths: zero-effort,
refreshable, explainable-ish. Weaknesses as a *register*:

- No **likelihood** and **impact** as separate, overridable fields — you cannot say
  "likelihood 4, impact 3" or re-baseline one axis.
- No **threat/vulnerability pairing** per entry (it scores the asset, not the asset-threat).
- No **treatment workflow** (mitigate/accept/transfer/avoid), owner, due date, or status.
- No **residual risk** tracking after controls are applied.
- No **5×5 matrix** visualization or register export for audit.

Academic prototypes have L×I but no deployable app, no auth, no audit trail, no UI.
**The middle is empty** — and it is exactly the deliverable Topic 4 asks for.

## 3. Gap 3 — NIST CSF evidence tooling ≠ risk register

The `nist-csf-evidence-gap-analysis-tool` (MIT, Node.js CLI) answers *"does our policy
portfolio show coverage of CSF 2.0 outcomes?"* It is document-driven, AI-assisted, and
excellent at that narrow job. It contains **no asset model, no likelihood/impact, no
threat entries, no treatment workflow, no dashboard for asset risk** — i.e. it fails
R2–R4 of the problem statement. Including it would dilute the build and the report.
(Verdict details: `repos.md`.)

## 4. Gap 4 — Asset-class asymmetry

No open tool scores PLCs/RTUs/HMIs/IEDs/servers/sensors/network devices with
**class-aware impact** (a safety-instrumented PLC vs a historian vs a temperature sensor
are not equivalent). Industrace stores `business_criticality` but applies the same
weighting everywhere; our module adds an asset-class multiplier on impact
(documented, constants in config, not hidden weights).

## 5. Gap 5 — Explainability and human authority

C3 (FRAPE) and the CSF tool both demonstrate the defensible pattern:
**AI/rules propose, human disposes.** Pure black-box scoring is unacceptable in an OT
change board. Our rule engine derives L and I from named, logged inputs
(CVSS/KEV/remote access/exposure → L; criticality/class/Purdue/SL-gap → I), every
suggestion carries its inputs, and a human override wins and is logged. This is a
*feature of the design*, not a limitation to apologize for.

## 6. Gap 6 — Freshness and provenance of vulnerability intelligence

C8 shows ICS advisory data lags exploit activity. Any likelihood score derived from
CVEs must state its sources (NVD, CISA KEV, vendor advisories) and refresh cadence —
otherwise "automated" means "confidently stale". We record data provenance per
suggestion and document refresh limits.

## 7. Summary matrix — problem statement vs. existing options

| Requirement | Industrace alone | NIST CSF tool | Academic prototypes | **This project** |
|---|---|---|---|---|
| R1 all 7 asset classes | ✔ (types exist) | ✘ | partial | ✔ Industrace + class-aware module |
| R2 automated assessment | ✔ composite only | ✔ AI-assisted (docs) | ✔ research-grade | ✔ explainable L/I rules + human override |
| R3 L×I prioritization | ✘ composite 0–10 | ✘ | ✔ | ✔ native 5×5 register |
| R4 register + dashboard | partial (list views) | ✔ offline HTML report | ✘ | ✔ dedicated views + heatmap + CSV/PDF |
| R5 IEC 62443 context | ✔ zones/SL engine | ✘ | partial | ✔ SL-gap → impact driver |
| Auditability | ✔ native | ✔ human review | n/a | ✔ native + register log |
| Deployable by a student team | ✔ | ✔ | ✘ (mostly) | ✔ |

## 4.5 Asset-class matching robustness (audit note)

Impact scoring keys off `asset_type_name` by case-insensitive substring (SIS/safety 5 -> PLC/RTU/IED 4 -> ... -> sensor 2). A renamed asset type (e.g. 'Control Processor') silently falls back to the generic base 3. The register already accepts an `asset_class` override in the asset dict; the gap is that upstream assets do not populate it. Documented as ADR-015 and listed as a future-work item. See `docs/engineering/decisions.md`.

## 8. The gap statement (report-ready)

> No open-source, deployable, IEC 62443-aligned tool operationalizes the NIST SP 800-30
> likelihood × impact risk model as an auditable asset risk register for industrial
> environments. Industrial CMDBs deliver composite scoring without register semantics;
> the research literature delivers rigorous but non-deployable quantification; and
> compliance-oriented tools address framework coverage rather than asset risk. This
> project closes that gap with an explainable, human-validated risk-register module on
> an open-source OT asset platform, prioritized strictly by likelihood and impact.
