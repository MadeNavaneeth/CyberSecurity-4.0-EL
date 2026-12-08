# Presentation outline — Industrial Asset Risk Register (~12 min + 3 min Q&A)

Audience: course panel · Style: problem → evidence → gap → build → demo → honest results · ~16 slides

| # | Slide | Content (keep sparse) |
|---|-------|----------------------|
| 1 | Title | Project name, team, course/topic, date |
| 2 | The assignment | Topic 4 statement verbatim + deliverable line (quote, don't paraphrase) |
| 3 | Why industrial assets are different | R1–R5 in one line each; Purdue model thumbnail; safety-relevant context |
| 4 | What the research says (2024–2026) | 3 bullets: standards settled (IEC 62443-3-2 / NIST SP 800-82r3 / 800-30r1); prioritization research = heavy math on testbeds (SWaT TOPSIS/SEIR); tooling fragmented (ICS risk-ID tools review) |
| 5 | The gap | Gap statement from report §2.8 (verbatim) + the “two poles” diagram: CMDBs composite score ↔ research L×I rigor ↔ **empty deployable middle** |
| 6 | What we built | One line: open-source OT CMDB (Industrace, AGPL-3.0) + additive register module; pinned v2.3.3; additive-only rule |
| 7 | Architecture | The solution.md mermaid diagram (single slide) |
| 8 | Data model | 3 tables in one small diagram (risk_entries / threat_library / risk_history) |
| 9 | Likelihood derivation | Rule table (base 1; +2 KEV; +1 CVSS≥8; +1 remote access; +1 unattended; +1 exposure≥5; +1 SL gap) — “explainable, not ML” |
| 10 | Impact derivation | Class map (SIS 5 · PLC/RTU/IED/HMI/SCADA-server 4 · network 3 · sensor 2) + criticality + Purdue bonus |
| 11 | Human in the loop | rules propose → human overrides → `overridden_by` logged; no silent automation (FRAPE precedent) |
| 12 | Demo (live) | Follow docs/demo/runbook.md §3 (6 min): matrix → cell click-through → sort/band → critical entry → new entry + Suggest → CSV export |
| 13 | Results | 12/12 tests · build ✓ · API smoke 200/201/204/404 · 60 entries · Open 24 · Critical 15 · mean inherent 9.88 → residual 5.79 (derived ~41% drop) |
| 14 | Limitations (honest) | Seeded synthetic data; single tenant; no field trial; KEV best-effort; 15 assets (target ≥40 not met); DoR unsigned; citations: DOIs resolve, content read-through before submission |
| 15 | Future work | Live KEV/NVD sync; ≥40-asset seed; residual-weighting study; exact warranties; fuzzy/SEIR quantification; treatment-effectiveness measurement; IEC 62443 SL–CVSS v4 harmonisation |
| 16 | Q&A | Backup: matrix/summary JSON verbatim; screenshots; video fallback |

## Speaker notes

- Open with the verbatim topic quote, then the gap statement as the thesis: *“There is no open-source, deployable, IEC 62443-aligned likelihood×impact register for OT assets. We built it.”*
- Composite-vs-register comparison is the intellectual heart: Industrace's 0–10 is good for sorting, but you cannot write “likelihood 4, impact 3” on an audit finding from it — our module can.
- Anticipated questions: (a) Why not NIST CSF tool? — wrong job (framework coverage, no assets). (b) Why not ML? — explainability for change boards; FRAPE precedent; human override logged. (c) AGPL — attribution retained, module is additive, notice shipped. (d) Demo risk — video + JSON fallbacks committed.
- Do not claim production use, certification, or that the seed reflects a real plant.

## Required artefacts before submission

- [ ] `docs/img/` screenshots (register, matrix, new-entry panel, CSV in Excel, asset risk tab)
- [ ] `docs/demo-backup.mp4` recorded
- [ ] Report exported to PDF (pandoc or course template)
- [ ] This deck rendered (slides.com / PowerPoint / LaTeX beamer — team choice)
- [ ] `git tag v1.0-el-demo bcf45b5` in industrace clone
