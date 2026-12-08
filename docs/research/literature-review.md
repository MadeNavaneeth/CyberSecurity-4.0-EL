# Research — literature review (2024–2026)

**Date:** 2026-11-12 · **Status:** Draft v1 · **⚠ Verification required before submission**

## 0. Method note (read first)

- Gathered via **OpenAlex API** (title/abstract search, 2024-01-01 → present), cross-checked
  against known standards. The in-app web search returned no results this session.
- **This is a curated shortlist, not a systematic review.** Citation counts are OpenAlex
  `cited_by_count` as of 2026-11-12 and will be stale by submission.
- **Every DOI below must be resolved and the source read before citing in the report.**
  Some 2026 entries are preprints/conference proceedings of variable quality; they are
  flagged. Do not cite a paper you have not read beyond its abstract.
- Seminal pre-2024 work (NIST SP 800-30, SP 800-82, IEC 62443-3-2, ISO 27005, CVSS,
  MITRE ATT&CK for ICS, CISA KEV) is cited from the standards themselves, not from
  secondary papers.

## 1. Problem landscape

OT and ICS estates concentrate the hardest cybersecurity problem in industry:
a decade of IT/OT convergence has put internet-reachable, remotely administered
systems in charge of physical processes, while the tools to *see* and *prioritize*
risk in that estate remain fragmented. Attacks and risk assessment in ICS are
well-reviewed territory (§3-F), but operational tooling lags methodology.

Primary reference points:

- NIST SP 800-82 Rev. 3 — Guide to Operational Technology Security (2023).
- IEC 62443-3-2 — Security risk assessment for system design (zones & conduits).
- NIST SP 800-30 Rev. 1 — Guide for Conducting Risk Assessments.
- ISO/IEC 27005 — Information security risk management.
- NIST CSF 2.0 (2024) — Govern/Identify/Protect/Detect/Respond/Recover.
- MITRE ATT&CK for ICS — technique library for the threat model.
- CISA KEV / CVSS v4 — exploitation signal and severity.

## 2. Standards alignment (the methodology spine)

| Standard | Role in this project |
|---|---|
| IEC 62443-3-2 | Risk assessment process; zones/conduits; SL-T vs SL-A gap as a risk driver |
| NIST SP 800-82r3 | OT asset framing, Purdue model, segmentation guidance |
| NIST SP 800-30r1 | Likelihood × impact × magnitude → risk; treatment options (mitigate/accept/transfer/avoid) |
| ISO/IEC 27005 | Register semantics: identification → analysis → evaluation → treatment → monitoring |
| NIST CSF 2.0 | Reporting alignment only (not a build dependency) |
| MITRE ATT&CK for ICS | Seeded threat library for register entries (e.g., T0831 Modbus write, T0855 unauthorized command message) |
| CISA KEV | Automatic likelihood bump for actively-exploited CVEs |

## 3. 2024–2026 literature index (curated, 37 entries)

### A. OT / SCADA risk assessment methods & frameworks

| # | Paper (year) | DOI | Cit.* | Relevance |
|---|---|---|---|---|
| A1 | Winning the battle with cyber risk identification tools in ICS: A review (2024) | 10.1049/cps2.12105 | 4 | Tooling fragmentation — key evidence for the gap statement |
| A2 | System-level operational cyber risks identification in ICS (2024) | 10.1080/23335777.2024.2373388 | 6 | Component vs system-level risk; motivates zone/conduit treatment |
| A3 | Safety-security convergence: Automation of IEC 62443-3-2 (Computers & Security, 2025) | 10.1016/j.cose.2025.104477 | 9 | **Closest prior art**: automates 62443-3-2, ranks with a risk matrix |
| A4 | ACSRA ICS: Automated Cyber Security Risk Assessment Methodology for ICS (2025) | 10.12700/aph.22.2.2025.2.4 | 13 | Automation precedent for SCADA risk assessment |
| A5 | Security in SCADA System: A Technical Report on Cyber Attacks and Risk Assessment Methodologies (2024) | 10.1007/978-3-031-54820-8_35 | 4 | Compact survey of risk methodologies |
| A6 | Risk Assessment Framework for the Industrial SCADA System (2026) ⚠ preprint | 10.26181/33149057 | 0 | Emerging framework work |
| A7 | Securing Critical Infrastructure: Modern SCADA Risk Management Strategies (2024) | 10.1109/icbds61829.2024.10837349 | 1 | Practitioner framing |
| A8 | A Risk Assessment Analysis to Enhance the Security of OT WAN with SD-WAN (2024) | 10.3390/jcp4040042 | 13 | OT network-layer risk assessment |

### B. IEC 62443 & standards-driven risk

| # | Paper (year) | DOI | Cit.* | Relevance |
|---|---|---|---|---|
| B1 | Mapping of Industrial IoT to IEC 62443 Standards (Sensors, 2025) | 10.3390/s25030728 | 42 | Highly-cited standards mapping |
| B2 | Security Aspects of Zones and Conduits in IEC 62443 (2026) | 10.3390/jcp6020052 | 9 | Zones/conduits deep-dive |
| B3 | An IEC 62443-Based Framework for Secure-by-Design Energy Communities (IEEE Access, 2024) | 10.1109/access.2024.3492316 | 17 | 62443 applied at design time |
| B4 | Mapping IEC 62443-3-3 SLs to CVSS v3.x environmental metrics for smart-grid vulnerability prioritization (IJ-CIP, 2026) | 10.1016/j.ijcip.2026.100880 | 1 | SL↔CVSS linkage — informs the likelihood rule |
| B5 | BPMN-Based Approach for Modeling IEC 62443 Security Programs for OT Asset Owners (ETFA, 2026) | 10.1109/etfa68377.2026.11724836 | 0 | 62443 as an operational process for asset owners |
| B6 | Operationalizing IEC 62443 Through NIST SP 800-82 Rev. 3: A Localized OT Security Framework for Indonesia's Energy Sector (2026) | 10.1109/iccraids67816.2026.11519656 | 1 | Standards convergence in practice |

### C. Vulnerability intelligence & prioritization (likelihood engine)

| # | Paper (year) | DOI | Cit.* | Relevance |
|---|---|---|---|---|
| C1 | A Survey on Vulnerability Prioritization: Taxonomy, Metrics, and Research Challenges (2025) | 10.48550/arxiv.2502.11070 | 33 | Taxonomy anchor for the prioritization section |
| C2 | Vulnerability Management Chaining: An Integrated Framework for Efficient Cybersecurity Risk Prioritization (IEEE Access, 2026) | 10.1109/access.2026.3665768 | 35 | CVE→asset→impact chaining; matches our auto-L design |
| C3 | FRAPE: A Framework for Risk Assessment, Prioritization and Explainability of vulnerabilities (J. InfoSec & Applications, 2025) | 10.1016/j.jisa.2025.103971 | 9 | **Explainable** prioritization — our no-black-box stance, with precedent |
| C4 | ICS-LTU2022: A dataset for ICS vulnerabilities (Computers & Security, 2024) | 10.1016/j.cose.2024.104143 | 15 | Benchmark data for likelihood estimation |
| C5 | Mapping ICS Vulnerabilities: Prioritization and Risk Propagation Using MITRE ATT&CK and Bayesian Belief Networks (ETFA, 2024) | 10.1109/etfa61755.2024.10710893 | 7 | ATT&CK for ICS + propagation — informs threat library & dependency risk |
| C6 | VulnTACT: Predicting ATT&CK for ICS Tactics/Techniques from Vulnerability Information Using Domain-Adapted LLMs (JISA, 2026) ⚠ emerging | 10.1016/j.jisa.2026.104664 | 0 | Future work: LLM-assisted mapping |
| C7 | ANDVI: Automated Network Device and Vulnerability Identification in SCADA/ICS by Passive Monitoring (IEEE TSMC, 2024) | 10.1109/tsmc.2023.3345254 | 22 | Passive discovery — complements Industrace probes |
| C8 | Advisory Staleness in OT: Measuring Coverage and Latency of ICS/OT Vulnerability Intelligence for Critical Infrastructure (2026) ⚠ preprint | 10.68556/7g5ccy40 | 0 | Freshness limits of CVE/KEV-based scoring |

### D. OT asset inventory & open-source tooling (the base platform's niche)

| # | Paper (year) | DOI | Cit.* | Relevance |
|---|---|---|---|---|
| D1 | An Open-Source Approach to OT Asset Management in Industrial Environments (2024) | 10.5220/0012362200003648 | 3 | **Most important single cite** — open-source OT asset tooling landscape |
| D2 | The Growth of Asset Identification in OT Environments and Remaining Challenges (2024) | 10.1109/rws62797.2024.10799380 | 2 | Asset identification as the substrate for risk work |
| D3 | Legacy ICS Cybersecurity Assessment Using Hybrid Threat Modeling — An Oil and Gas Sector Case Study (Applied Sciences, 2024) | 10.3390/app14188398 | 19 | Method template for the demo scenario |

### E. Quantitative / computational risk models (what we are deliberately NOT doing)

| # | Paper (year) | DOI | Cit.* | Relevance |
|---|---|---|---|---|
| E1 | A Novel Quantitative Risk Assessment Model for ICS Integrating the Cyber–Physical Domain (IEEE TII, 2025) | 10.1109/tii.2025.3564074 | 8 | Fuzzy-TOPSIS + SEIR propagation, SWaT-validated — the "too heavy" exemplar |
| E2 | Advanced attack graph framework for OT: scalable modeling, validation, and risk mitigation (J. Supercomputing, 2025) | 10.1007/s10586-025-05288-y | 4 | Attack graphs as rigorous-but-complex alternative |
| E3 | Attack Path Discovery for Industrial Control Systems Based on Knowledge-Enhanced Attack Graphs and Causal-Aware Reinforcement Learning (IEEE TIFS, 2026) ⚠ emerging | 10.1109/tifs.2026.3734734 | 1 | State of the art in automated attack paths |
| E4 | Automatic generation of industrial internet attack graphs with graph neural networks and Bayesian models (Computer Networks, 2025) | 10.1016/j.comnet.2025.111736 | 2 | GNN/Bayesian attack-graph generation |
| E5 | ADT-BN-WW: attack-defense trees and Bayesian networks for water-SCADA cyber risk ranking (2026 reproduction package) ⚠ preprint | 10.5281/zenodo.22023821 | 0 | Bayesian ADT risk ranking |
| E6 | Risk-based safety scoping of adversary-centric security testing on OT (Social Science Computer Review, 2024) | 10.1016/j.ssci.2024.106481 | 13 | Risk → action scoping; strengthens "risk drives testing" narrative |
| E7 | ICC-VulKG-TAER: Industrial Control Component Vulnerability Knowledge Graph-Based Target Attack Entity Reasoning (Electronics, 2026) ⚠ emerging | 10.3390/electronics15061318 | 1 | Knowledge-graph vuln reasoning |
| E8 | Aligning SME Critical Assets with Cyber Risks Using a Matrix Model (2025) | 10.54808/jsci.23.05.11 | 1 | Risk-matrix prior art (SME, adjacent) |

### F. Surveys & reviews (structures the lit-review chapter)

| # | Paper (year) | DOI | Cit.* | Relevance |
|---|---|---|---|---|
| F1 | Next-Generation Smart Grid Cybersecurity: A Systematic Review of OT Cyber Threats, AI-Driven Defense, Cyber Deception Techniques, and Emerging Security Strategies (IEEE Access, 2025) | 10.1109/access.2025.3623834 | 31 | Systematic-review template (method for our §2) |
| F2 | Cyber security of OT networks: A tutorial, survey of attacks and overview of current state of defense tools, protocols, & challenges (2025) | 10.48550/arxiv.2502.14017 | 22 | Broad OT background |
| F3 | Integrated management of safety and security barriers in chemical plants to cope with emerging cyber-physical attack risks under uncertainties (RESS, 2024) | 10.1016/j.ress.2024.110320 | 44 | Safety–security barrier management (high-cited adjacent) |
| F4 | Automated Knowledge-Based Cybersecurity Risk Assessment of Cyber-Physical Systems (IEEE Access, 2024) | 10.1109/access.2024.3404264 | 45 | High-cited anchor for "automated assessment" |

\* OpenAlex citation counts as of 2026-11-12 — will change; do not treat as static.

## 0.1 DOI resolution check — 2026-11-12

All 37 DOIs in this file were requested via HTTPS HEAD at `https://doi.org/<doi>` on
2026-11-12 and every one returned HTTP 302 (registered, resolvable). This verifies
**existence of the DOI**, not the content of the paper — venue, year and peer-review
status above were taken from OpenAlex and still require a human read-through. The ⚠
preprint/emerging flags stand until then.

## 4. Theme synthesis (for the report's §2)

1. **Standards are settled; operationalization is not.** IEC 62443-3-2 defines the process;
   NIST SP 800-30 defines likelihood×impact; nobody ships the practitioner tool. (B1–B6, A3)
2. **Prioritization research optimizes math, not usability.** C1–C3 show an explainable
   chaining approach is viable; E1–E5 show the cost of going full-quantitative (fuzz, SEIR,
   GNNs, testbeds) — indefensible for a plant meeting, let alone a semester demo.
3. **Asset inventory is the substrate** (D1–D3, C7) — without a credible register of
   *what exists*, L×I scoring is fiction. Industrace provides this layer for free.
4. **Vulnerability intelligence is necessary but stale-prone** (C4, C8) — any CVE-driven
   likelihood must declare its data sources and their freshness.
5. **The deployable middle is empty** (A1, D1, A3) — no open-source, IEC 62443-aligned,
   likelihood×impact register exists on top of a real OT asset platform. This is the gap.

## 5. Bibliography handling

- Keep this file as the master list; mirror into the report's BibTeX/APA references.
- For each cited paper: resolve DOI → read abstract minimum → note venue + peer-review
  status (flagged ⚠ preprints must not be presented as established results).
- Standards cited as standards (IEC, NIST, ISO), not as papers.
