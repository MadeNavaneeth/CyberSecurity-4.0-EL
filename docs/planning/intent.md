# Intent — why this project exists

**Date:** 2026-11-12 · **Status:** Draft v1

## 1. The assignment (verbatim)

> Industrial Asset Risk Register: Create an automated risk-assessment system for
> PLCs, RTUs, HMIs, IEDs, servers, sensors, and network devices in an industrial
> environment. Prioritize risks based on likelihood and impact.
>
> Deliverable: Risk-register application/dashboard · Difficulty: I · Topic 4

## 2. Problem statement, decomposed

| # | Requirement | What it means concretely |
|---|---|---|
| R1 | **Asset coverage** | All named classes: PLCs, RTUs, HMIs, IEDs, servers, sensors, network devices — with type-specific attributes (Purdue level, protocols, firmware, zone) |
| R2 | **Automated assessment** | Not a manual spreadsheet: likelihood & impact derived (at least partly) from asset data — exposure, CVEs, criticality, zone |
| R3 | **L×I prioritization** | Explicit likelihood × impact ranking — a risk matrix, not an opaque single score |
| R4 | **Register + dashboard** | A persistent, auditable register (entries, owners, treatment, status, residual risk) plus a visual dashboard |
| R5 | **Industrial context** | Purdue levels, IEC 62443 zones/conduits, OT protocols — otherwise it is an IT risk tool with "PLC" pasted in |

Implicit requirements: reproducible demo on a single Windows machine with Docker;
a report with a credible literature review; honest scoping for a semester project.

## 3. Intent

Build a **working, demonstrable system** that satisfies R1–R5 by **standing on
Industrace** (the only credible open-source OT asset platform found) and adding the
missing piece: an **IEC 62443-3-2 / NIST SP 800-30 style likelihood × impact risk
register**, automated where automation is defensible, human-validated everywhere.

The project intent is **engineering excellence on top of real open source**, not a
greenfield toy. The contribution narrative for the report:

> Industrial CMDBs give you an automatic composite 0–10 risk score (good for a
> sorting badge, bad for a register). Academic OT risk models give you L×I rigor
> (fuzzy TOPSIS, SEIR propagation, attack graphs — validated on testbeds) but no
> deployable application. The empty middle — an explainable, auditable,
> likelihood×impact register on a real OT asset platform — is this project.

## 4. Non-goals (explicit scope cuts)

(Note: the report's §6.5 'Quantification upgrade path' proposes fuzzy-TOPSIS/SEIR as future work; that is consistent with this non-goal — the *methodology* is studied and cited, but no new risk-quantification mathematics was implemented.)

- No production OT deployment; lab/demo environment only (Industrace itself is
  "pilot recommended", never certified for live plants).
- No new risk-quantification mathematics (no fuzzy logic/SEIR/GNN implementation —
  documented as future work in the report).
- No NIST CSF 2.0 gap-analysis tool integration (at most a mapping slide).
- No rebranding of Industrace as original work — attribution per AGPL-3.0.
- No multi-plant enterprise rollout, RBAC redesign, or SSO work.

## 5. Assumptions

- Team is small (2–4); 1–2 month timeline; weekly cadence.
- Demo machine: Windows with Docker Desktop (≥8 GB RAM allocated).
- Industrace pinned to a tagged release (v2.3.3), not `main`.
- Report format: academic style with bibliography (BibTeX/APA — team to confirm).
- Slides + ~10–15 min live demo are part of the grade.
